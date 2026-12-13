// SPDX-License-Identifier: GPL-3.0-or-later
import catalog from "../../../catalog/games.json";
import { record } from "./library";

const games = new Map(catalog.games.filter(g=>g.rights.status==="authorized"&&g.distribution==="github_release").map(g=>[g.id,g.title]));
const scopes = ["private","friends","public"];
const flags = ["enabled","discoverable","presence_enabled","activity_enabled","notify_requests","notify_shares"] as const;
const scopeKeys = ["profile_scope","favorites_scope","recent_scope","friends_scope"] as const;
const defaults = {enabled:0,discoverable:0,presence_enabled:0,activity_enabled:0,notify_requests:1,notify_shares:1,profile_scope:"private",favorites_scope:"private",recent_scope:"private",friends_scope:"private",public_id:null,suspended:0};
type Value = string|number|null;
type Reply = (data:unknown,status?:number)=>Response;
const available = (g:unknown):g is string => typeof g==="string"&&games.has(g);
const identifier = (x:unknown):x is string=>typeof x==="string"&&/^[a-f0-9]{32}$/.test(x);
const publicFields = "p.public_id,p.username,p.display_name,p.avatar";
const notBlocked = "NOT EXISTS(SELECT 1 FROM social_blocks b WHERE (b.owner_id=? AND b.target_id=p.user_id) OR (b.owner_id=p.user_id AND b.target_id=?))";
const searchable = "p.discoverable=1 AND p.profile_scope='public' AND p.visibility='public'";
const allowScope=(scope:unknown,visibility:unknown,friend:boolean)=>scope==="public"&&visibility==="public"||friend&&(scope==="friends"||scope==="public"&&visibility==="public");
const listGames=(v:unknown)=>Array.isArray(v)?v.filter(available).slice(0,50).map(id=>({id,title:games.get(id)})):[];
const asRow=(v:unknown)=>record(v);
export async function socialExport(db:D1Database,id:string){
 const rows=await db.batch<Record<string,unknown>>([
  db.prepare("SELECT public_id,enabled,discoverable,profile_scope,favorites_scope,recent_scope,friends_scope,presence_enabled,activity_enabled,notify_requests,notify_shares FROM social_preferences WHERE user_id=?").bind(id),
  db.prepare("SELECT p.public_id,e.state,e.created_at,CASE WHEN e.sender_id=e.owner_id THEN 'outgoing' ELSE 'incoming' END AS direction FROM social_contacts e JOIN social_people p ON p.user_id=e.peer_id WHERE e.owner_id=?").bind(id),
  db.prepare("SELECT game_id,created_at FROM social_activity WHERE user_id=? AND created_at>unixepoch()-2592000 ORDER BY created_at DESC LIMIT 1000").bind(id),
  db.prepare("SELECT p.public_id FROM social_blocks b JOIN social_preferences p ON p.user_id=b.target_id WHERE b.owner_id=?").bind(id),
  db.prepare("SELECT s.id,s.kind,s.game_id,s.created_at,s.expires_at,p.public_id FROM social_shares s JOIN social_people p ON p.user_id=s.recipient_id JOIN social_contacts e ON e.owner_id=s.sender_id AND e.peer_id=s.recipient_id AND e.state='friends' WHERE s.sender_id=? AND s.expires_at>unixepoch()").bind(id),
  db.prepare("SELECT kind,reason,game_id,created_at FROM social_reports WHERE reporter_id=?").bind(id),
  db.prepare("SELECT s.id,s.kind,s.game_id,s.created_at,s.expires_at,p.public_id FROM social_shares s JOIN social_people p ON p.user_id=s.sender_id JOIN social_contacts e ON e.owner_id=s.recipient_id AND e.peer_id=s.sender_id AND e.state='friends' WHERE s.recipient_id=? AND s.expires_at>unixepoch()").bind(id),
  db.prepare("SELECT n.id,n.kind,n.created_at,n.read_at,n.share_id,s.game_id,p.public_id FROM social_notifications n JOIN social_contacts e ON e.owner_id=n.recipient_id AND e.peer_id=n.actor_id JOIN social_people p ON p.user_id=n.actor_id JOIN social_people me ON me.user_id=n.recipient_id LEFT JOIN social_shares s ON s.id=n.share_id WHERE n.recipient_id=? AND n.created_at>unixepoch()-2592000 AND ((n.kind='request' AND e.state='pending' AND e.sender_id=n.actor_id AND me.notify_requests=1) OR (n.kind='accepted' AND e.state='friends' AND me.notify_requests=1) OR (n.kind IN ('recommendation','invitation') AND e.state='friends' AND me.notify_shares=1 AND s.expires_at>unixepoch()))").bind(id)
 ]);
 return {preferences:rows[0].results[0]??null,relations:rows[1].results,activity:rows[2].results,blocks:rows[3].results,sent_shares:rows[4].results.filter(r=>available(r.game_id)),reports:rows[5].results,received_shares:rows[6].results.filter(r=>available(r.game_id)),notifications:rows[7].results.filter(r=>r.game_id===null||available(r.game_id))};
}
export async function cleanSocial(db:D1Database){
 await db.batch([
  db.prepare("DELETE FROM social_relations WHERE state='pending' AND created_at<=unixepoch()-1209600"),
  db.prepare("DELETE FROM social_cooldowns WHERE until_at<=unixepoch()"),
  db.prepare("DELETE FROM social_share_cooldowns WHERE until_at<=unixepoch()"),
  db.prepare("DELETE FROM social_presence WHERE updated_at<=unixepoch()-300"),
  db.prepare("DELETE FROM social_activity WHERE created_at<=unixepoch()-2592000"),
  db.prepare("DELETE FROM social_shares WHERE expires_at<=unixepoch()"),
  db.prepare("DELETE FROM social_notifications WHERE created_at<=unixepoch()-2592000"),
  db.prepare("DELETE FROM social_reports WHERE created_at<=unixepoch()-7776000"),
  db.prepare("DELETE FROM social_moderation_events WHERE created_at<=unixepoch()-7776000")
 ]);
}
export async function socialRoute(db:D1Database,id:string,url:URL,method:string,body:Record<string,unknown>,json:Reply,err:(code:string,status:number)=>Response,playerOrigin:string|null=null){
 const p=url.pathname.replace(/^\/api\/v1\/social/,"");
 const sql=(s:string,...v:Value[])=>db.prepare(s).bind(...v);
 const all=async(s:string,...v:Value[])=>(await sql(s,...v).all()).results;
 const first=(s:string,...v:Value[])=>sql(s,...v).first();
 const ok=()=>json({ok:true});
 const unavailable=()=>err("unavailable",404);
 const offset=Number(url.searchParams.get("offset")??0);
 if(!Number.isSafeInteger(offset)||offset<0||offset>500)return err("invalid_page",400);
 const page=(rows:unknown[])=>json({items:rows.slice(0,20),next:rows.length>20&&offset<500?offset+20:null});
 if(p==="/preferences"&&method==="GET")return json({...await first("SELECT * FROM social_preferences WHERE user_id=?",id).then(row=>row?Object.fromEntries(Object.entries(row).filter(([k])=>k!=="user_id")):defaults),player_origin:playerOrigin});
 if(p==="/preferences"&&method==="PUT"){
  if(flags.some(k=>typeof body[k]!=="boolean")||scopeKeys.some(k=>typeof body[k]!=="string"||!scopes.includes(String(body[k]))))return err("invalid_preferences",400);
  if(body.enabled===true&&!await first("SELECT 1 FROM profiles WHERE user_id=?",id))return err("profile_required",409);
  await sql("INSERT INTO social_preferences(user_id,enabled,discoverable,presence_enabled,activity_enabled,notify_requests,notify_shares,profile_scope,favorites_scope,recent_scope,friends_scope) VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET enabled=excluded.enabled,discoverable=excluded.discoverable,presence_enabled=excluded.presence_enabled,activity_enabled=excluded.activity_enabled,notify_requests=excluded.notify_requests,notify_shares=excluded.notify_shares,profile_scope=excluded.profile_scope,favorites_scope=excluded.favorites_scope,recent_scope=excluded.recent_scope,friends_scope=excluded.friends_scope",id,...flags.map(k=>Number(body[k])),...scopeKeys.map(k=>String(body[k]))).run();return ok();
 }
 // Blocking remains accessible even after disabling social features.
 if(p==="/blocks"&&method==="GET")return page(await all("SELECT p.public_id FROM social_blocks b JOIN social_preferences p ON p.user_id=b.target_id WHERE b.owner_id=? ORDER BY p.public_id LIMIT 21 OFFSET ?",id,offset));
 if(p==="/blocks"&&method==="DELETE"){
  if(!identifier(body.target))return err("invalid_target",400);
  await sql("DELETE FROM social_blocks WHERE owner_id=? AND target_id=(SELECT user_id FROM social_preferences WHERE public_id=?)",id,body.target).run();return ok();
 }
 if(p==="/blocks"&&method==="POST"){
  if(!identifier(body.target))return err("invalid_target",400);
  // A known random public ID can be blocked even if discovery was disabled. No disclosure on miss.
  if(await first("SELECT 1 FROM social_blocks WHERE owner_id=? GROUP BY owner_id HAVING count(*)>=500",id))return err("interaction_limited",409);
  await sql("INSERT OR IGNORE INTO social_blocks(owner_id,target_id) SELECT ?,user_id FROM social_preferences WHERE public_id=? AND user_id<>? AND (SELECT count(*) FROM social_blocks WHERE owner_id=?)<500",id,body.target,id,id).run();return ok();
 }
 const me=await first("SELECT public_id FROM social_people WHERE user_id=?",id);
 if(!me)return err("social_disabled",403);
 if(p==="/search"&&method==="GET"){
  const q=(url.searchParams.get("q")??"").trim().toLowerCase();
  if(!/^[a-z0-9_]{3,24}$/.test(q)&&!identifier(q))return err("invalid_search",400);
  return page(await all("SELECT "+publicFields+",e.state,CASE WHEN e.sender_id=? THEN 'outgoing' WHEN e.sender_id IS NOT NULL THEN 'incoming' END AS direction FROM social_people p LEFT JOIN social_contacts e ON e.owner_id=? AND e.peer_id=p.user_id WHERE (p.username=? OR p.public_id=?) AND p.user_id<>? AND "+searchable+" AND "+notBlocked+" LIMIT 21 OFFSET ?",id,id,q,q,id,id,id,offset));
 }
 if(p==="/friends"&&method==="GET"){
  const kind=url.searchParams.get("kind")??"friends";
  const order=url.searchParams.get("sort")==="display"?"p.display_name COLLATE NOCASE,p.username":"p.username";
  if(!["friends","incoming","outgoing"].includes(kind))return err("invalid_kind",400);
  return page((await all("SELECT "+publicFields+",e.state,CASE WHEN e.sender_id=? THEN 'outgoing' ELSE 'incoming' END AS direction,CASE WHEN e.state='friends' AND p.presence_enabled=1 AND z.updated_at>unixepoch()-300 THEN z.status END AS presence,CASE WHEN e.state='friends' AND p.presence_enabled=1 AND z.updated_at>unixepoch()-300 THEN z.game_id END AS game_id FROM social_contacts e JOIN social_people p ON p.user_id=e.peer_id LEFT JOIN social_presence z ON z.user_id=p.user_id WHERE e.owner_id=? AND e.state=? AND (?='friends' OR (?='outgoing')=(e.sender_id=?)) ORDER BY "+order+" LIMIT 21 OFFSET ?",id,id,kind==="friends"?"friends":"pending",kind,kind,id,offset)).map(r=>({...r,game_id:available(r.game_id)?r.game_id:null})));
 }
 if(p==="/profile"&&method==="GET"){
  const target=url.searchParams.get("id");
  if(!identifier(target))return err("invalid_target",400);
  const row=await first("SELECT "+publicFields+",p.biography,p.visibility,p.profile_scope,p.favorites_scope,p.recent_scope,p.friends_scope,p.presence_enabled,e.state,l.data,z.status,z.game_id,z.updated_at,z.started_at FROM social_people p LEFT JOIN social_contacts e ON e.owner_id=? AND e.peer_id=p.user_id LEFT JOIN libraries l ON l.user_id=p.user_id LEFT JOIN social_presence z ON z.user_id=p.user_id WHERE p.public_id=? AND p.user_id<>? AND (e.peer_id IS NOT NULL OR ("+searchable+")) AND "+notBlocked,id,target,id,id,id);
  if(!row)return unavailable();
  const friend=row.state==="friends", result:Record<string,unknown>={public_id:row.public_id,username:row.username,display_name:row.display_name,avatar:row.avatar,state:row.state};
  if(allowScope(row.profile_scope,row.visibility,friend))result.biography=row.biography;
  const library=typeof row.data==="string"?asRow(JSON.parse(row.data)):{};
  if(allowScope(row.favorites_scope,row.visibility,friend)){
   result.favorites=listGames(library.favorites);
   const originals=new Set(catalog.games.filter(g=>g.creator==="Flash Archive").map(g=>g.id));
   result.originals=(result.favorites as {id:string}[]).filter(g=>originals.has(g.id));
  }
  if(allowScope(row.friends_scope,row.visibility,friend))result.mutual_friends=await all("SELECT "+publicFields+" FROM social_contacts e JOIN social_people p ON p.user_id=e.peer_id JOIN social_preferences owner ON owner.user_id=e.owner_id WHERE owner.public_id=? AND e.state='friends' AND EXISTS(SELECT 1 FROM social_contacts v WHERE v.owner_id=? AND v.peer_id=e.peer_id AND v.state='friends') ORDER BY p.username LIMIT 20",target,id);
  if(library.historyEnabled===true&&allowScope(row.recent_scope,row.visibility,friend))result.recent=listGames(library.recent);
  if(friend&&row.presence_enabled===1&&typeof row.updated_at==="number"&&row.updated_at>Math.floor(Date.now()/1000)-300){
   result.presence={status:row.status,...(available(row.game_id)?{game_id:row.game_id,title:games.get(row.game_id),started_at:Math.floor(Number(row.started_at)/60)*60}:{})};
  }
  return json(result);
 }
 if(p==="/requests"&&method==="POST"){
  if(!identifier(body.target))return err("invalid_target",400);
  // No auto-accept on a crossed request. The original pending row is retained.
  const target=await first("SELECT p.user_id FROM social_people p WHERE p.public_id=? AND p.user_id<>? AND "+searchable+" AND "+notBlocked,body.target,id,id,id);
  if(!target||typeof target.user_id!=="string")return unavailable();
  const peer=target.user_id;
  const existing=await first("SELECT state FROM social_contacts WHERE owner_id=? AND peer_id=?",id,peer);
  if(existing)return ok();
  try{await sql("INSERT INTO social_relations(low_id,high_id,sender_id,state) VALUES(min(?,?),max(?,?),?,'pending')",id,peer,id,peer,id).run();}
  catch(e){if(await first("SELECT 1 FROM social_contacts WHERE owner_id=? AND peer_id=?",id,peer))return ok();if(String(e).includes("social_denied"))return err("interaction_limited",409);throw e;}
  return ok();
 }
 if(p==="/requests"&&method==="PUT"){
  if(!identifier(body.target)||!["accept","decline","cancel","remove"].includes(String(body.action)))return err("invalid_action",400);
  const peer=await first("SELECT user_id FROM social_people WHERE public_id=?",body.target);
  if(!peer||typeof peer.user_id!=="string"||peer.user_id===id)return unavailable();
  const x=peer.user_id;
  const filter="low_id=min(?,?) AND high_id=max(?,?) AND EXISTS(SELECT 1 FROM social_contacts WHERE owner_id=? AND peer_id=?)";
  const params=[id,x,id,x,id,x];
  const statement=body.action==="accept"?"UPDATE social_relations SET state='friends',created_at=unixepoch() WHERE "+filter+" AND state='pending' AND sender_id<>?":
   "DELETE FROM social_relations WHERE "+filter+(body.action==="remove"?" AND state='friends'":body.action==="cancel"?" AND state='pending' AND sender_id=?":" AND state='pending' AND sender_id<>?");
  const changed=await sql(statement,...params,...(body.action==="remove"?[]:[id])).run();
  return changed.meta.changes?ok():unavailable();
 }
 if(p==="/presence"&&method==="PUT"){
  if(!["online","away","busy","invisible","playing"].includes(String(body.status))||(body.status==="playing"&&!available(body.game_id)))return err("invalid_presence",400);
  if(body.status==="invisible"){await sql("UPDATE social_preferences SET presence_enabled=0 WHERE user_id=?",id).run();return ok();}
  const g=body.status==="playing"?String(body.game_id):null;
  const result=await sql("INSERT INTO social_presence(user_id,status,game_id,updated_at,started_at) SELECT user_id,?,?,unixepoch(),unixepoch() FROM social_people WHERE user_id=? AND presence_enabled=1 ON CONFLICT(user_id) DO UPDATE SET status=excluded.status,game_id=excluded.game_id,updated_at=excluded.updated_at,started_at=CASE WHEN social_presence.status=excluded.status AND social_presence.game_id IS excluded.game_id AND social_presence.updated_at>unixepoch()-300 THEN social_presence.started_at ELSE excluded.started_at END WHERE social_presence.updated_at<=unixepoch()-60 OR social_presence.status<>excluded.status OR social_presence.game_id IS NOT excluded.game_id",String(body.status),g,id).run();
  return result.meta.changes?ok():err("presence_disabled_or_limited",409);
 }
 if(p==="/activity"&&method==="POST"){
  if(!available(body.game_id))return err("invalid_game",400);
  const result=await sql("INSERT INTO social_activity(user_id,game_id) SELECT user_id,? FROM social_people WHERE user_id=? AND activity_enabled=1 AND (SELECT count(*) FROM social_activity WHERE user_id=? AND created_at>unixepoch()-86400)<20 AND NOT EXISTS(SELECT 1 FROM social_activity WHERE user_id=? AND game_id=? AND created_at>unixepoch()-3600)",body.game_id,id,id,id,body.game_id).run();
  return result.meta.changes?ok():err("activity_disabled_or_limited",409);
 }
 if(p==="/activity"&&method==="GET"){
  const own=url.searchParams.get("own")==="1";
  const rows=await all("SELECT a.id,a.game_id,a.created_at,"+publicFields+" FROM social_activity a JOIN social_people p ON p.user_id=a.user_id WHERE p.activity_enabled=1 AND a.created_at>unixepoch()-2592000 AND "+(own?"a.user_id=?":"EXISTS(SELECT 1 FROM social_contacts WHERE owner_id=? AND peer_id=a.user_id AND state='friends' AND created_at<a.created_at)")+" ORDER BY a.created_at DESC,a.id LIMIT 21 OFFSET ?",id,offset);
  return page(rows.filter(r=>available(r.game_id)));
 }
 if(p==="/activity"&&method==="DELETE"){
  if(body.id!==undefined&&!identifier(body.id))return err("invalid_id",400);
  await sql("DELETE FROM social_activity WHERE user_id=?"+(body.id?" AND id=?":""),id,...(typeof body.id==="string"?[body.id]:[])).run();return ok();
 }
 if(p==="/shares"&&method==="POST"){
  if(!identifier(body.target)||!available(body.game_id)||!["recommendation","invitation"].includes(String(body.kind)))return err("invalid_share",400);
  try{
   const result=await sql("INSERT INTO social_shares(sender_id,recipient_id,kind,game_id,expires_at) SELECT ?,p.user_id,?,?,unixepoch()+? FROM social_people p JOIN social_contacts e ON e.peer_id=p.user_id AND e.owner_id=? AND e.state='friends' WHERE p.public_id=? AND (SELECT count(*) FROM social_shares WHERE sender_id=? AND created_at>unixepoch()-86400)<30",id,String(body.kind),body.game_id,body.kind==="invitation"?604800:2592000,id,body.target,id).run();return result.meta.changes?ok():unavailable();
  }catch(e){if(String(e).includes("social_denied"))return err("interaction_limited",409);throw e;}
 }
 if(p==="/shares"&&method==="GET"){
  const sent=url.searchParams.get("sent")==="1";
  const rows=await all("SELECT s.id,s.kind,s.game_id,s.created_at,s.expires_at,"+publicFields+" FROM social_shares s JOIN social_people p ON p.user_id=s."+(sent?"recipient_id":"sender_id")+" JOIN social_contacts e ON e.owner_id=? AND e.peer_id=p.user_id AND e.state='friends' WHERE s."+(sent?"sender_id":"recipient_id")+"=? AND s.expires_at>unixepoch() ORDER BY s.created_at DESC,s.id LIMIT 21 OFFSET ?",id,id,offset);
  return page(rows.filter(r=>available(r.game_id)));
 }
 if(p==="/shares"&&method==="DELETE"){
  if(!identifier(body.id))return err("invalid_id",400);
  await sql("DELETE FROM social_shares WHERE id=? AND (sender_id=? OR recipient_id=?)",body.id,id,id).run();return ok();
 }
 if(p==="/notifications"&&method==="GET"){
  const rows=await all("SELECT n.id,n.kind,n.created_at,n.read_at,n.share_id,s.game_id,"+publicFields+" FROM social_notifications n JOIN social_people p ON p.user_id=n.actor_id JOIN social_contacts e ON e.owner_id=n.recipient_id AND e.peer_id=n.actor_id LEFT JOIN social_shares s ON s.id=n.share_id JOIN social_people me ON me.user_id=n.recipient_id WHERE n.recipient_id=? AND n.created_at>unixepoch()-2592000 AND ((n.kind='request' AND e.state='pending' AND e.sender_id=n.actor_id AND me.notify_requests=1) OR (n.kind='accepted' AND e.state='friends' AND me.notify_requests=1) OR (n.kind IN ('recommendation','invitation') AND e.state='friends' AND me.notify_shares=1 AND s.expires_at>unixepoch())) ORDER BY n.created_at DESC,n.id LIMIT 21 OFFSET ?",id,offset);
  return page(rows.filter(r=>r.game_id===null||available(r.game_id)));
 }
 if(p==="/notifications"&&(method==="PUT"||method==="DELETE")){
  if(!identifier(body.id))return err("invalid_id",400);
  await sql(method==="PUT"?"UPDATE social_notifications SET read_at=coalesce(read_at,unixepoch()) WHERE recipient_id=? AND id=?":"DELETE FROM social_notifications WHERE recipient_id=? AND id=?",id,body.id).run();return ok();
 }
 if(p==="/reports"&&method==="POST"){
  if(!["spam","impersonation","abuse","other"].includes(String(body.reason)))return err("invalid_reason",400);
  let target:unknown,kind="profile",game:Value=null;
  if(identifier(body.share_id)){
   const share=await first("SELECT s.sender_id,s.kind,s.game_id FROM social_shares s JOIN social_contacts e ON e.owner_id=s.recipient_id AND e.peer_id=s.sender_id AND e.state='friends' WHERE s.id=? AND s.recipient_id=? AND s.expires_at>unixepoch()",body.share_id,id);
   if(!share)return unavailable();target=share.sender_id;kind=String(share.kind);game=String(share.game_id);
  }else if(identifier(body.target)){
   const person=await first("SELECT p.user_id FROM social_people p LEFT JOIN social_contacts e ON e.owner_id=? AND e.peer_id=p.user_id WHERE p.public_id=? AND p.user_id<>? AND (e.peer_id IS NOT NULL OR ("+searchable+")) AND "+notBlocked,id,body.target,id,id,id);
   if(!person)return unavailable();target=person.user_id;
  }else return err("invalid_target",400);
  if(typeof target!=="string")return unavailable();
  await sql("INSERT OR IGNORE INTO social_reports(reporter_id,target_id,kind,reason,game_id) SELECT ?,?,?,?,? WHERE EXISTS(SELECT 1 FROM social_people WHERE user_id=?) AND EXISTS(SELECT 1 FROM social_people WHERE user_id=?) AND NOT EXISTS(SELECT 1 FROM social_blocks WHERE (owner_id=? AND target_id=?) OR (owner_id=? AND target_id=?)) AND (SELECT count(*) FROM social_reports WHERE reporter_id=? AND created_at>unixepoch()-86400)<10",id,target,kind,String(body.reason),game,id,target,id,target,target,id,id).run();return ok();
 }
 return err("not_found",404);
}
