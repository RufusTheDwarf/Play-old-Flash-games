// SPDX-License-Identifier: GPL-3.0-or-later
import { makeAuth,configured,type Bindings } from "./auth";
import { games,initial,record,validateLibrary,validateProfile } from "./library";
import { socialRoute, socialExport, cleanSocial } from "./social";

const security = {"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer",
 "Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
 "X-Frame-Options":"DENY","Cross-Origin-Opener-Policy":"same-origin","Cross-Origin-Resource-Policy":"same-origin",
 "Permissions-Policy":"camera=(), microphone=(), geolocation=()"};
function json(value:unknown,status=200){return Response.json(value,{status,headers:security});}
function error(code:string,status:number){return json({error:code},status);}
function secure(response:Response){const h=new Headers(response.headers);for(const [k,v] of Object.entries(security))h.set(k,v);return new Response(response.body,{status:response.status,headers:h});}
async function readBody(req:Request){
 if (req.headers.get("Content-Type")?.split(";")[0]!=="application/json" || !req.body) throw new TypeError("Invalid content type");
 const reader=req.body.getReader();let size=0;const decoder=new TextDecoder();let text="";
 try{for(;;){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>65536)throw new TypeError("Body too large");text+=decoder.decode(value,{stream:true});}text+=decoder.decode();return record(JSON.parse(text));}
 catch{await reader.cancel();throw new TypeError("Invalid JSON");}finally{reader.releaseLock();}
}
async function rate(env:Bindings,key:string,limit:number,period:number){
 const cryptoKey=await crypto.subtle.importKey("raw",new TextEncoder().encode(env.BETTER_AUTH_SECRET!),{name:"HMAC",hash:"SHA-256"},false,["sign"]);
 const digest=Array.from(new Uint8Array(await crypto.subtle.sign("HMAC",cryptoKey,new TextEncoder().encode(key))),b=>b.toString(16).padStart(2,"0")).join("");
 const now=Math.floor(Date.now()/1000/period)*period;
 const row=await env.DB.prepare("INSERT INTO rate_windows(key,window,hits) VALUES(?,?,1) ON CONFLICT(key) DO UPDATE SET window=excluded.window,hits=CASE WHEN rate_windows.window=excluded.window THEN rate_windows.hits+1 ELSE 1 END WHERE rate_windows.window<>excluded.window OR rate_windows.hits<? RETURNING hits").bind(digest,now,limit).first();
 return !!row;
}
async function accountData(db:D1Database,id:string){
 const profile=await db.prepare("SELECT username,display_name,biography,avatar,visibility FROM profiles WHERE user_id=?").bind(id).first();
 const library=await db.prepare("SELECT revision,data FROM libraries WHERE user_id=?").bind(id).first<{revision:number,data:string}>();
 return {profile,library:library?{revision:library.revision,data:JSON.parse(library.data)}:{revision:0,data:initial}};
}
export default {
 async fetch(req:Request,env:Bindings,ctx:ExecutionContext):Promise<Response>{
 try{
 const url=new URL(req.url), p=url.pathname, method=req.method;
 if(url.origin!==env.APP_ORIGIN || !configured(env))return error("service_unavailable",503);
 if(!p.startsWith("/api/"))return method==="GET"||method==="HEAD"?secure(await env.ASSETS.fetch(req)):error("method",405);
 if(req.headers.has("Authorization") || (req.headers.get("Sec-Fetch-Site") && req.headers.get("Sec-Fetch-Site")!=="same-origin"))return error("origin",403);
 if(method!=="GET" && (req.headers.get("Origin")!==env.APP_ORIGIN || req.headers.get("X-Archive-Request")!=="1"))return error("origin",403);
 const body=method==="GET"?{}:await readBody(req);
 const auth=makeAuth(env,ctx);
 if(p==="/api/v1/auth/request" || p==="/api/v1/auth/verify"){
  if(method!=="POST")return error("method",405);
  const email=typeof body.email==="string"?body.email.trim().toLowerCase():"";
  if(email.length>254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || (env.APP_MODE==="local"&&!email.endsWith(".test")))return error("invalid_email",400);
  const send=p.endsWith("/request"), action=send?"send":"verify";
  const ip=env.APP_MODE==="local"?"local":req.headers.get("CF-Connecting-IP");
  if(!ip)return error("service_unavailable",503);
  if(!await rate(env,action+":ip:"+ip,send?10:30,600) || !await rate(env,action+":email:"+email,send?3:8,600) ||
     (send&&!await rate(env,"global-mail",500,86400)))return error("rate_limit",429);
  if(!send && (typeof body.otp!=="string" || !/^\d{8}$/.test(body.otp)))return error("invalid_code",400);
  const path=send?"/email-otp/send-verification-otp":"/sign-in/email-otp";
  const res=await auth.handler(new Request(env.APP_ORIGIN+"/api/auth"+path,{method:"POST",headers:req.headers,
   body:JSON.stringify(send?{email,type:"sign-in"}:{email,otp:body.otp,name:"Player"})}));
  if(!res.ok)return error(send?"email_unavailable":"invalid_code",send?503:401);
  // Never return the library's session token or user object to the browser.
  const headers=new Headers(security);for(const cookie of res.headers.getSetCookie())headers.append("Set-Cookie",cookie);
  headers.set("Content-Type","application/json");return new Response('{"ok":true}',{headers});
 }
 // No generic Better Auth router is exposed.
 const s=await auth.api.getSession({headers:req.headers});
 if(!s || !s.user.emailVerified)return error("unauthenticated",401);
 const id=s.user.id, db=env.DB;
 if(method!=="GET" && !await rate(env,"write:"+id,120,600))return error("rate_limit",429);
 if(p.startsWith("/api/v1/social/")){
  if(env.APP_MODE!=="local"&&env.SOCIAL_PRODUCTION_APPROVED!=="yes")return error("service_unavailable",503);
  let playerOrigin:string|null=env.APP_MODE==="local"?"http://127.0.0.1:8080":null;
  if(env.APP_MODE!=="local"&&env.SOCIAL_PLAYER_ORIGIN){try{const player=new URL(env.SOCIAL_PLAYER_ORIGIN);if(player.protocol==="https:"&&player.origin===env.SOCIAL_PLAYER_ORIGIN&&player.origin!==env.APP_ORIGIN)playerOrigin=player.origin;}catch{/* invalid optional origin stays disabled */}}

  const search=p==="/api/v1/social/search";
  if(!await rate(env,"social:"+(search?"search:":method==="GET"?"read:":"write:")+id,search?10:method==="GET"?60:30,60))return error("rate_limit",429);
  if(method==="POST"&&["/api/v1/social/requests","/api/v1/social/shares","/api/v1/social/reports"].includes(p)&&!await rate(env,"social:daily:"+p+":"+id,p.endsWith("/reports")?10:30,86400))return error("rate_limit",429);
  return await socialRoute(db,id,url,method,body,json,error,playerOrigin);
 }
 if(p==="/api/v1/account" && method==="GET")return json({id,email:s.user.email,createdAt:s.user.createdAt,...await accountData(db,id),games});
 if(p==="/api/v1/account/profile" && method==="PUT"){
  const v=validateProfile(body);
  try{await db.prepare("INSERT INTO profiles(user_id,username,display_name,biography,avatar,visibility) VALUES(?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET username=excluded.username,display_name=excluded.display_name,biography=excluded.biography,avatar=excluded.avatar,visibility=excluded.visibility").bind(id,v.username,v.display_name,v.biography,v.avatar,v.visibility).run();}
  catch(e){if(String(e).includes("UNIQUE"))return error("username_taken",409);throw e;}
  return json({ok:true});
 }
 if(p==="/api/v1/library" && method==="PUT"){
  const rev=body.revision;
  if(typeof rev!=="number"||!Number.isSafeInteger(rev)||rev<0)return error("invalid_revision",400);
  const data=validateLibrary(body.data);
  await db.prepare("INSERT OR IGNORE INTO libraries(user_id,revision,data) VALUES(?,0,?)").bind(id,JSON.stringify(initial)).run();
  const updated=await db.prepare("UPDATE libraries SET revision=revision+1,data=? WHERE user_id=? AND revision=? RETURNING revision").bind(JSON.stringify(data),id,rev).first();
  return updated?json(updated):error("revision_conflict",409);
 }
 if(p==="/api/v1/account/sessions" && method==="GET"){
  const rows=await db.prepare("SELECT id,createdAt,expiresAt FROM session WHERE userId=? AND expiresAt>? ORDER BY createdAt DESC LIMIT 100").bind(id,new Date().toISOString()).all();
  return json({current:s.session.id,sessions:rows.results});
 }
 if(p==="/api/v1/account/sessions" && method==="DELETE"){
  if(body.other===true)await db.prepare("DELETE FROM session WHERE userId=? AND id<>?").bind(id,s.session.id).run();
  else if(typeof body.id==="string" && body.id!==s.session.id)await db.prepare("DELETE FROM session WHERE userId=? AND id=?").bind(id,body.id).run();
  else return error("invalid_session",400);
  return json({ok:true});
 }
 if(p==="/api/v1/account/export" && method==="GET")return json({version:1,user:{id,email:s.user.email,createdAt:s.user.createdAt},...await accountData(db,id),social:await socialExport(db,id)});
 if(p==="/api/v1/account/delete" && method==="POST"){
  if(body.confirm!=="DELETE" || Date.now()-new Date(s.session.createdAt).getTime()>300000)return error("recent_sign_in_required",403);
  // Cascading foreign keys remove profile, library, sessions and account records.
  const res=await auth.handler(new Request(env.APP_ORIGIN+"/api/auth/delete-user",{method:"POST",headers:req.headers,body:"{}"}));
  if(!res.ok)return error("delete_failed",400);
  return secure(res);
 }
 if(p==="/api/v1/auth/logout" && method==="POST")return secure(await auth.handler(new Request(env.APP_ORIGIN+"/api/auth/sign-out",{method:"POST",headers:req.headers,body:"{}"})));
 return error("not_found",404);
 }catch(e){return e instanceof TypeError?error("invalid_input",400):error("service_unavailable",503);}
 },
 async scheduled(_event:ScheduledController,env:Bindings){
  if(!configured(env))return;
  const now=new Date().toISOString();
  await cleanSocial(env.DB);
  await env.DB.batch([env.DB.prepare("DELETE FROM verification WHERE expiresAt<?").bind(now),env.DB.prepare("DELETE FROM session WHERE expiresAt<?").bind(now),env.DB.prepare("DELETE FROM rate_windows WHERE window<?").bind(Math.floor(Date.now()/1000)-172800)]);
 }
};
