// Run only against real local OTP-backed Worker sessions.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const fixtures=process.env.SOCIAL_FIXTURE_FILE?JSON.parse(readFileSync(process.env.SOCIAL_FIXTURE_FILE,"utf8")):null;
const origin="http://127.0.0.1:8787";
async function api(path,method="GET",body,cookie=""){
 const res=await fetch(origin+"/api/v1"+path,{method,headers:{...(method==="GET"?{}:{Origin:origin,"Content-Type":"application/json","X-Archive-Request":"1"}),...(cookie?{Cookie:cookie}:{})},...(body===undefined?{}:{body:JSON.stringify(body)})});
 return {status:res.status,data:await res.json(),cookies:res.headers.getSetCookie().map(c=>c.split(";")[0]).join("; ")};
}
async function login(name){
 if(fixtures){assert.ok(fixtures[name]?.cookie);return fixtures[name].cookie;}
 const email=name+Date.now()+"@example.test";assert.equal((await api("/auth/request","POST",{email})).status,200);
 let mail;for(let i=0;i<40;i++){mail=await fetch("http://127.0.0.1:8026/mail?email="+encodeURIComponent(email));if(mail.ok)break;await new Promise(r=>setTimeout(r,250));}
 assert.equal(mail.status,200,"inherited local OTP delivery");
 const otp=(await mail.text()).match(/\b\d{8}\b/)[0];
 const res=await api("/auth/verify","POST",{email,otp});assert.equal(res.status,200);return res.cookies;
}
const pref={enabled:true,discoverable:true,profile_scope:"public",favorites_scope:"friends",recent_scope:"private",friends_scope:"private",presence_enabled:true,activity_enabled:true,notify_requests:true,notify_shares:true};
assert.equal((await api("/social/friends")).status,401);
const actors={};for(const name of ["social_a","social_b","social_c"]){
 const cookie=await login(name);assert.equal((await api("/account/profile","PUT",{username:name,display_name:name,biography:"Fictional test",avatar:"orange",visibility:"public"},cookie)).status,200);
 assert.equal((await api("/social/preferences","PUT",pref,cookie)).status,200);
 actors[name]={cookie,id:(await api("/social/preferences","GET",undefined,cookie)).data.public_id};
}
const a=actors.social_a,b=actors.social_b,c=actors.social_c;
assert.equal((await api("/social/requests","POST",{target:b.id},a.cookie)).status,200);
assert.equal((await api("/social/requests","PUT",{target:a.id,action:"accept"},b.cookie)).status,200);
assert.equal((await api("/social/friends","GET",undefined,c.cookie)).data.items.length,0);
assert.equal((await api("/social/presence","PUT",{status:"playing",game_id:"orbit-scout"},b.cookie)).status,200);
assert.equal((await api("/social/profile?id="+b.id,"GET",undefined,a.cookie)).data.presence.game_id,"orbit-scout");
assert.equal((await api("/social/profile?id="+b.id,"GET",undefined,c.cookie)).data.presence,undefined);
await api("/social/blocks","POST",{target:b.id},a.cookie);
assert.equal((await api("/social/profile?id="+b.id,"GET",undefined,a.cookie)).status,404);
for(let i=0;i<10;i++)assert.equal((await api("/social/search?q=social_b","GET",undefined,c.cookie)).status,200);
assert.equal((await api("/social/search?q=social_b","GET",undefined,c.cookie)).status,429);
await api("/auth/logout","POST",{},c.cookie);assert.equal((await api("/social/friends","GET",undefined,c.cookie)).status,401);
console.log(fixtures?"Three signed fixture sessions passed actual Worker HTTP checks (OTP not tested).":"Three OTP-authenticated accounts passed social HTTP checks");
