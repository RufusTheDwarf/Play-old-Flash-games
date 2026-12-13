// SPDX-License-Identifier: GPL-3.0-or-later
// Direct service tests use SQLite with a D1-shaped adapter, not a production auth bypass.
import test from "node:test";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { createRequire } from "node:module";
import { mkdtempSync,mkdirSync,readFileSync,writeFileSync,copyFileSync,rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import ts from "typescript";

const temp=mkdtempSync(join(tmpdir(),"flash-social-"));
const src=join(temp,"services/accounts/src");
mkdirSync(src,{recursive:true});mkdirSync(join(temp,"catalog"));
copyFileSync("../../catalog/games.json",join(temp,"catalog/games.json"));
writeFileSync(join(temp,"package.json"),'{"type":"commonjs"}');
for(const name of ["library","social"]){
 const code=ts.transpileModule(readFileSync("src/"+name+".ts","utf8"),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022,esModuleInterop:true}}).outputText;
 writeFileSync(join(src,name+".js"),code);
}
const {socialRoute,cleanSocial,socialExport}=createRequire(import.meta.url)(join(src,"social.js"));
process.on("exit",()=>rmSync(temp,{recursive:true,force:true}));
function setup(){
 const db=new DatabaseSync(":memory:");db.exec("PRAGMA foreign_keys=ON");
 for(const name of ["0001_auth.sql","0002_library.sql","0003_social.sql"])db.exec(readFileSync("migrations/"+name,"utf8"));
 function wrap(sql,values=[]){return {bind:(...args)=>wrap(sql,args),first:async()=>db.prepare(sql).get(...values)??null,all:async()=>({results:db.prepare(sql).all(...values)}),run:async()=>({meta:{changes:Number(db.prepare(sql).run(...values).changes)}})};}
 const binding={prepare:sql=>wrap(sql),batch:async stmts=>{db.exec("BEGIN");try{const results=[];for(const stmt of stmts){try{results.push(await stmt.all());}catch(e){throw e;}}db.exec("COMMIT");return results;}catch(e){db.exec("ROLLBACK");throw e;}}};
 const users=["alice","bob","carol","dave"];
 for(const id of users){db.prepare("INSERT INTO user(id,name,email,emailVerified,createdAt,updatedAt) VALUES(?,?,?,1,?,?)").run(id,id,id+"@example.test","2026-01-01","2026-01-01");db.prepare("INSERT INTO profiles(user_id,username,display_name,biography,visibility) VALUES(?,?,?,?,?)").run(id,id,id.toUpperCase(),"Bio "+id,"public");}
 const json=(d,status=200)=>Response.json(d,{status}),err=(error,status)=>json({error},status);
 const call=async(id,path,method="GET",body={})=>{const r=await socialRoute(binding,id,new URL("http://test.invalid/api/v1/social"+path),method,body,json,err);return {status:r.status,data:await r.json()};};
 const pref={enabled:true,discoverable:true,profile_scope:"public",favorites_scope:"private",recent_scope:"private",friends_scope:"private",presence_enabled:false,activity_enabled:false,notify_requests:true,notify_shares:true};
 const enable=async(id,extra={})=>{assert.equal((await call(id,"/preferences","PUT",{...pref,...extra})).status,200);return (await call(id,"/preferences")).data.public_id;};
 const ids={};
 const init=async()=>{for(const u of users)ids[u]=await enable(u);};
 const action=(id,target,action)=>call(id,"/requests","PUT",{target:ids[target],action});
 const request=(id,target)=>call(id,"/requests","POST",{target:ids[target]});
 const friends=async(id)=>(await call(id,"/friends")).data.items;
 const pair=async(a,b)=>{assert.equal((await request(a,b)).status,200);assert.equal((await action(b,a,"accept")).status,200);};
 return {db,binding,call,enable,init,ids,action,request,friends,pair,pref};
}
test("default private; exact lookup; three-user isolation and no email disclosure",async()=>{
 const s=setup();assert.equal((await s.call("alice","/friends")).status,403);
 await s.init();await s.enable("carol",{discoverable:false,profile_scope:"private"});
 assert.deepEqual((await s.call("alice","/search?q=carol")).data.items,[]);
 assert.equal((await s.call("alice","/profile?id="+s.ids.carol)).status,404);
 assert.equal((await s.call("alice","/search?q=alice%40example.test")).status,400);
 const result=await s.call("alice","/search?q=bob");assert.equal(result.data.items.length,1);assert.ok(!JSON.stringify(result).includes("@example.test"));
 assert.equal((await s.request("alice","alice")).status,404);
 assert.equal((await s.request("alice","carol")).status,404);
 await s.pair("alice","bob");assert.equal((await s.friends("alice"))[0].username,"bob");assert.equal((await s.friends("bob"))[0].username,"alice");assert.equal((await s.friends("carol")).length,0);
 assert.equal((await s.action("carol","bob","remove")).status,404);
});
test("crossed requests, duplicate prevention, acceptance by receiver and cleanup",async()=>{
 const s=setup();await s.init();
 await Promise.all([s.request("alice","bob"),s.request("bob","alice")]);
 const pair=s.db.prepare("SELECT * FROM social_relations").all();assert.equal(pair.length,1);assert.equal(pair[0].state,"pending");
 const sender=pair[0].sender_id,receiver=sender==="alice"?"bob":"alice";
 assert.equal((await s.action(sender,receiver,"accept")).status,404);
 assert.equal((await s.action(receiver,sender,"accept")).status,200);
 assert.equal((await s.friends(sender)).length,1);
 assert.equal((await s.action(receiver,sender,"remove")).status,200);assert.equal((await s.friends(sender)).length,0);
 assert.equal((await s.request(sender,receiver)).status,409);
 await s.request("carol","dave");assert.equal((await s.action("carol","dave","cancel")).status,200);
 await s.request("carol","bob");assert.equal((await s.action("bob","carol","decline")).status,200);
 assert.equal(s.db.prepare("SELECT count(*) n FROM social_relations").get().n,0);
});
test("block dominates discovery, presence, shares and notifications; unblock never restores",async()=>{
 const s=setup();await s.init();await s.enable("bob",{presence_enabled:true,activity_enabled:true});await s.pair("alice","bob");
 assert.equal((await s.call("bob","/presence","PUT",{status:"playing",game_id:"orbit-scout"})).status,200);
 assert.equal((await s.call("alice","/profile?id="+s.ids.bob)).data.presence.game_id,"orbit-scout");
 assert.equal((await s.call("carol","/profile?id="+s.ids.bob)).data.presence,undefined);
 assert.equal((await s.call("bob","/shares","POST",{target:s.ids.alice,kind:"recommendation",game_id:"orbit-scout"})).status,200);
 const share=(await s.call("alice","/shares")).data.items[0];
 assert.equal((await s.call("carol","/shares","DELETE",{id:share.id})).status,200);
 assert.equal((await s.call("alice","/shares")).data.items.length,1);
 await s.call("alice","/blocks","POST",{target:s.ids.bob});
 assert.equal((await s.call("alice","/profile?id="+s.ids.bob)).status,404);assert.equal((await s.call("bob","/search?q=alice")).data.items.length,0);
 assert.equal((await s.call("alice","/notifications")).data.items.length,0);assert.equal((await s.call("bob","/shares?sent=1")).data.items.length,0);
 assert.equal((await s.request("bob","alice")).status,404);
 await s.call("alice","/blocks","DELETE",{target:s.ids.bob});assert.equal((await s.friends("bob")).length,0);
});
test("live field permissions, invisible across devices, stale presence and no retroactive activity",async()=>{
 const s=setup();await s.init();await s.enable("bob",{presence_enabled:true,activity_enabled:true,favorites_scope:"friends",recent_scope:"friends"});
 s.db.prepare("INSERT INTO libraries(user_id,data) VALUES(?,?)").run("bob",JSON.stringify({favorites:["orbit-scout"],recent:["summit-sums"],historyEnabled:true}));
 await s.call("bob","/activity","POST",{game_id:"orbit-scout"});s.db.exec("UPDATE social_activity SET created_at=unixepoch()-60");
 await s.pair("alice","bob");assert.deepEqual((await s.call("alice","/activity")).data.items,[]);
 assert.equal((await s.call("alice","/profile?id="+s.ids.bob)).data.favorites[0].id,"orbit-scout");
 assert.equal((await s.call("carol","/profile?id="+s.ids.bob)).data.favorites,undefined);
 await s.call("bob","/presence","PUT",{status:"playing",game_id:"summit-sums"});
 s.db.exec("UPDATE social_presence SET updated_at=unixepoch()-301");
 assert.equal((await s.call("alice","/profile?id="+s.ids.bob)).data.presence,undefined);
 await s.call("bob","/presence","PUT",{status:"online"});
 await s.call("bob","/presence","PUT",{status:"invisible"});
 assert.equal((await s.call("bob","/presence","PUT",{status:"online"})).status,409);
 assert.equal((await s.call("alice","/profile?id="+s.ids.bob)).data.presence,undefined);
 await s.enable("bob",{favorites_scope:"private",activity_enabled:false});assert.equal((await s.call("alice","/profile?id="+s.ids.bob)).data.favorites,undefined);
 assert.equal(s.db.prepare("SELECT count(*) n FROM social_activity").get().n,0);
});
test("share expiry, IDOR, report isolation, dedupe and account deletion cascade",async()=>{
 const s=setup();await s.init();await s.pair("alice","bob");
 assert.equal((await s.call("alice","/shares","POST",{target:s.ids.carol,kind:"invitation",game_id:"orbit-scout"})).status,404);
 assert.equal((await s.call("alice","/shares","POST",{target:s.ids.bob,kind:"invitation",game_id:"local-personal"})).status,400);
 assert.equal((await s.call("alice","/shares","POST",{target:s.ids.bob,kind:"invitation",game_id:"orbit-scout"})).status,200);
 const n=(await s.call("bob","/notifications")).data.items.find(x=>x.kind==="invitation");
 assert.ok(n);await s.call("carol","/notifications","PUT",{id:n.id});assert.equal((await s.call("bob","/notifications")).data.items.find(x=>x.id===n.id).read_at,null);
 await s.call("bob","/notifications","PUT",{id:n.id});assert.ok((await s.call("bob","/notifications")).data.items.find(x=>x.id===n.id).read_at);
 assert.equal((await s.call("carol","/reports","POST",{share_id:n.share_id,reason:"spam"})).status,404);
 assert.equal((await s.call("bob","/reports","POST",{share_id:n.share_id,reason:"spam"})).status,200);
 assert.equal((await socialExport(s.binding,"alice")).reports.length,0);assert.equal((await socialExport(s.binding,"bob")).reports.length,1);
 await s.call("bob","/shares","DELETE",{id:n.share_id});
 assert.equal((await s.call("alice","/shares","POST",{target:s.ids.bob,kind:"invitation",game_id:"orbit-scout"})).status,409);
 await s.call("alice","/shares","POST",{target:s.ids.bob,kind:"recommendation",game_id:"summit-sums"});
 s.db.exec("UPDATE social_shares SET created_at=unixepoch()-100,expires_at=unixepoch()-1");
 assert.equal((await s.call("bob","/shares")).data.items.length,0);
 await cleanSocial(s.binding);
 s.db.prepare("DELETE FROM user WHERE id=?").run("bob");
 for(const table of ["social_relations","social_shares","social_notifications","social_reports"])assert.equal(s.db.prepare("SELECT count(*) n FROM "+table).get().n,0);
 assert.equal((await s.friends("alice")).length,0);
});
test("disable and suspension purge graph, presence and activity; blocks survive",async()=>{
 const s=setup();await s.init();await s.pair("alice","bob");await s.call("alice","/blocks","POST",{target:s.ids.carol});
 await s.enable("alice",{enabled:false});assert.equal((await s.friends("bob")).length,0);assert.equal((await s.call("alice","/blocks")).data.items.length,1);
 await s.enable("alice");assert.equal((await s.friends("alice")).length,0);
 s.db.prepare("UPDATE social_preferences SET suspended=1 WHERE user_id=?").run("alice");
 assert.equal((await s.call("alice","/friends")).status,403);
 assert.equal((await s.call("bob","/search?q=alice")).data.items.length,0);
});

test("bounded search and list queries against 500 fictional profiles",async()=>{
 const s=setup();await s.init();
 const insertUser=s.db.prepare("INSERT INTO user(id,name,email,emailVerified,createdAt,updatedAt) VALUES(?,?,?,1,?,?)");
 const insertProfile=s.db.prepare("INSERT INTO profiles(user_id,username,display_name,visibility) VALUES(?,?,?,'public')");
 const insertPrefs=s.db.prepare("INSERT INTO social_preferences(user_id,enabled,discoverable,profile_scope) VALUES(?,1,1,'public')");
 s.db.exec("BEGIN");for(let i=0;i<500;i++){const id="fixture_"+String(i).padStart(4,"0");insertUser.run(id,id,id+"@example.test","2026-01-01","2026-01-01");insertProfile.run(id,id,id);insertPrefs.run(id);}s.db.exec("COMMIT");
 for(let i=0;i<100;i++){const r=await s.call("alice","/search?q=fixture_"+String(i).padStart(4,"0"));assert.equal(r.data.items.length,1);}
 assert.equal((await s.call("alice","/search?q=fixture")).data.items.length,0);
 assert.equal((await s.call("alice","/search?q=fixture_0001&offset=501")).status,400);
});

test("incoming request pagination and notification cap with fictional fan-in",async()=>{
 const s=setup();await s.init();
 const insertUser=s.db.prepare("INSERT INTO user(id,name,email,emailVerified,createdAt,updatedAt) VALUES(?,?,?,1,?,?)");
 const insertProfile=s.db.prepare("INSERT INTO profiles(user_id,username,display_name,visibility) VALUES(?,?,?,'public')");
 const insertPrefs=s.db.prepare("INSERT INTO social_preferences(user_id,enabled,discoverable,profile_scope) VALUES(?,1,1,'public')");
 for(let i=0;i<45;i++){const id="peer_"+String(i).padStart(3,"0");insertUser.run(id,id,id+"@example.test","2026-01-01","2026-01-01");insertProfile.run(id,id,id);insertPrefs.run(id);assert.equal((await s.call(id,"/requests","POST",{target:s.ids.alice})).status,200);}
 const first=(await s.call("alice","/friends?kind=incoming")).data;assert.equal(first.items.length,20);assert.equal(first.next,20);
 const second=(await s.call("alice","/friends?kind=incoming&offset=20")).data;assert.equal(second.items.length,20);
 const third=(await s.call("alice","/friends?kind=incoming&offset=40")).data;assert.equal(third.items.length,5);assert.equal(third.next,null);
 assert.equal(new Set([...first.items,...second.items,...third.items].map(x=>x.public_id)).size,45);
 const notifications=(await s.call("alice","/notifications")).data;assert.equal(notifications.items.length,20);assert.equal(notifications.next,20);
 const ins=s.db.prepare("INSERT INTO social_notifications(recipient_id,actor_id,kind) VALUES('alice','bob','request')");for(let i=0;i<510;i++)ins.run();
 assert.equal(s.db.prepare("SELECT count(*) n FROM social_notifications WHERE recipient_id='alice'").get().n,500);
});
