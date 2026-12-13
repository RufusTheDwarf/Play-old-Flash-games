import test from "node:test";
import assert from "node:assert/strict";
const origin="http://127.0.0.1:8787";
async function call(path,method="GET",body,cookie="",headers={}){
 return fetch(origin+"/api/v1"+path,{method,headers:{...(method==="GET"?{}:{Origin:origin,"Content-Type":"application/json","X-Archive-Request":"1"}),...(cookie?{Cookie:cookie}:{}),...headers},...(body===undefined?{}:{body:JSON.stringify(body)})});
}
async function login(email){
 assert.equal((await call("/auth/request","POST",{email})).status,200);
 let mail;for(let i=0;i<40;i++){mail=await fetch("http://127.0.0.1:8026/mail?email="+encodeURIComponent(email));if(mail.ok)break;await new Promise(r=>setTimeout(r,250));}assert.equal(mail.status,200,"OTP delivery to local inbox");
 const otp=(await mail.text()).match(/\b\d{8}\b/)[0];
 const res=await call("/auth/verify","POST",{email,otp});assert.equal(res.status,200);
 assert.deepEqual(await res.json(),{ok:true});
 assert.equal((await call("/auth/verify","POST",{email,otp})).status,401);
 const cookies=res.headers.getSetCookie();assert.ok(cookies.some(c=>/HttpOnly/i.test(c)));
 return cookies.map(c=>c.split(";")[0]).join("; ");
}
test("verified sessions, ownership, CAS, privacy and deletion",async()=>{
 assert.equal((await call("/account")).status,401);
 assert.equal((await call("/auth/request","POST",{email:"x@example.test"},"",{Origin:"https://evil.invalid"})).status,403);
 const a=await login("a"+Date.now()+"@example.test"),b=await login("b"+Date.now()+"@example.test");
 const aa=await (await call("/account","GET",undefined,a)).json();
 const bb=await (await call("/account","GET",undefined,b)).json();assert.notEqual(aa.id,bb.id);
 const data={favorites:["orbit-scout"],language:"fr",theme:"dark",quality:"high",historyEnabled:false,recent:["summit-sums"]};
 assert.equal((await call("/library","PUT",{revision:0,data},a)).status,200);
 assert.equal((await call("/library","PUT",{revision:0,data},a)).status,409);
 assert.equal((await call("/library","PUT",{revision:1,data:{...data,favorites:["not-canonical"]}},a)).status,400);
 const exp=await (await call("/account/export","GET",undefined,a)).json();assert.deepEqual(exp.library.data.recent,[]);assert.equal(exp.user.id,aa.id);assert.ok(!JSON.stringify(exp).includes("token"));
 assert.deepEqual((await (await call("/account","GET",undefined,b)).json()).library.data.favorites,[]);
 const s=await (await call("/account/sessions","GET",undefined,a)).json();
 assert.equal((await call("/account/sessions","DELETE",{id:s.current},b)).status,200);
 assert.equal((await call("/account","GET",undefined,a)).status,200);
 assert.equal((await call("/account/delete","POST",{confirm:"DELETE"},a)).status,200);
 assert.equal((await call("/account","GET",undefined,a)).status,401);
 assert.equal((await call("/account","GET",undefined,b)).status,200);
 assert.equal((await call("/auth/logout","POST",{},b)).status,200);
 assert.equal((await call("/account","GET",undefined,b)).status,401);
});
