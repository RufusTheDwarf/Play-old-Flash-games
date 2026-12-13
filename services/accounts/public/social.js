// SPDX-License-Identifier: GPL-3.0-or-later
const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
const time=x=>new Date(Number(x)*1000).toLocaleString();
const errors={
 unavailable:["Not available.","Indisponible."],social_disabled:["Enable social features first.","Activez d’abord les fonctions sociales."],
 profile_required:["Create your account profile first.","Créez d’abord votre profil."],rate_limit:["Too many requests. Try later.","Trop de requêtes. Réessayez plus tard."],
 interaction_limited:["Interaction unavailable or temporarily limited.","Interaction indisponible ou temporairement limitée."],
 presence_disabled_or_limited:["Presence disabled or updated recently.","Présence désactivée ou actualisée récemment."],
 activity_disabled_or_limited:["Activity disabled or publication limit reached.","Activité désactivée ou limite de publication atteinte."]
};
export function renderSocial(main,api,t,account){
 const panel=el("section"),nav=el("nav"),content=el("div"),status=el("p");
 panel.className="social-panel";nav.className="social-nav";nav.setAttribute("aria-label",t("Social navigation","Navigation sociale"));status.className="social-status";status.setAttribute("role","status");status.setAttribute("aria-live","polite");
 panel.append(nav,status,content);main.append(panel);
 let tab="settings",generation=0,pending=false,profileId=null,searchText="",heartbeat=null,sort="username",playerOrigin=null;
 const msg=x=>{status.textContent=x;};
 const report=e=>{const labels=errors[e.message];msg(labels?t(...labels):t("Request failed. Refresh and try again.","Échec de la requête. Actualisez et réessayez."));};
 const route=(path,method="GET",body)=>api("/social"+path,method,body);
 const btn=(label,fn)=>{const b=el("button",label);b.type="button";b.disabled=pending;b.onclick=async()=>{if(pending)return;pending=true;panel.setAttribute("aria-busy","true");for(const c of panel.querySelectorAll("button"))c.disabled=true;msg("");try{await fn();}catch(e){report(e);}finally{pending=false;panel.removeAttribute("aria-busy");for(const c of panel.querySelectorAll("button"))c.disabled=false;}};return b;};
 const select=(parent,label,options,value)=>{const l=el("label",label),s=el("select");for(const [v,n] of options){const o=el("option",n);o.value=v;s.append(o);}s.value=value;l.append(s);parent.append(l);return s;};
 const field=(parent,label,value="")=>{const l=el("label",label),i=el("input");i.value=value;l.append(i);parent.append(l);return i;};
 const check=(parent,label,value)=>{const l=el("label"),i=el("input");i.type="checkbox";i.checked=Boolean(value);l.append(i,document.createTextNode(" "+label));parent.append(l);return i;};
 const games=account.games.map(g=>[g.id,g.title]);
 const gameLink=id=>{const title=account.games.find(g=>g.id===id)?.title||id;
 if(!playerOrigin)return el("span",title);
 const a=el("a",title);a.href=playerOrigin+"/#/game/"+encodeURIComponent(id);a.target="_blank";a.rel="noopener noreferrer";return a;};
 const showProfile=id=>{profileId=id;return open("profile");};
 const presenceLabel=v=>({online:t("Online (recent)","En ligne (récent)"),away:t("Away","Absent"),busy:t("Busy","Occupé"),playing:t("Playing (declared)","En jeu (déclaré)"),invisible:t("Invisible","Invisible")})[v]||t("Not shared","Non partagé");
 function person(row,parent=content){
  const box=el("article"),identity=el("div"),avatar=el("span");
  box.className="social-row";identity.className="identity";avatar.className="avatar "+(["orange","blue","violet"].includes(row.avatar)?row.avatar:"orange");avatar.setAttribute("aria-hidden","true");
  identity.append(avatar,el("strong",row.display_name||row.username),el("p","@"+row.username));if(row.presence)identity.append(el("p",presenceLabel(typeof row.presence==="string"?row.presence:row.presence.status)));
  if(row.game_id&&row.presence)identity.append(gameLink(row.game_id));box.append(identity);parent.append(box);return box;
 }
 const block=async id=>{if(confirm(t("Block this account and remove its relationship?","Bloquer ce compte et supprimer la relation ?"))){await route("/blocks","POST",{target:id});await open("friends");}};
 function actions(row,box){
  const id=row.public_id;box.append(btn(t("Profile","Profil"),()=>showProfile(id)));
  if(row.state==="friends")box.append(btn(t("Remove friend","Retirer l’ami"),async()=>{if(confirm(t("Remove this friendship?","Retirer cette amitié ?"))){await route("/requests","PUT",{target:id,action:"remove"});await open(tab);}}));
  else if(row.state==="pending"){
   if(row.direction==="incoming"){for(const [action,label] of [["accept",t("Accept","Accepter")],["decline",t("Decline","Refuser")]])box.append(btn(label,async()=>{await route("/requests","PUT",{target:id,action});await open(tab);}));}
   else box.append(btn(t("Cancel request","Annuler la demande"),async()=>{await route("/requests","PUT",{target:id,action:"cancel"});await open(tab);}));
  }else box.append(btn(t("Send request","Envoyer une demande"),async()=>{await route("/requests","POST",{target:id});await open(tab);}));
  box.append(btn(t("Block","Bloquer"),()=>block(id)));
 }
 const heading=(en,fr)=>content.append(el("h2",t(en,fr)));
 async function paged(path,draw,parent=content){
  let next=0;const token=generation;
  const load=async()=>{const r=await route(path+(path.includes("?")?"&":"?")+"offset="+next);if(token!==generation||!panel.isConnected)return;if(!r.items.length&&next===0)parent.append(el("p",t("Nothing here yet.","Rien pour le moment.")));for(const row of r.items)draw(row,parent);next=r.next;more.hidden=next===null;};
  const more=btn(t("More","Plus"),load);await load();parent.append(more);
 }
 function stopPresence(){if(heartbeat!==null){clearInterval(heartbeat);heartbeat=null;}}
 const observer=new MutationObserver(()=>{if(!panel.isConnected){stopPresence();observer.disconnect();}});observer.observe(main,{childList:true});
 const reasonOptions=()=>[["spam","Spam"],["impersonation",t("Impersonation","Usurpation")],["abuse",t("Abuse","Abus")],["other",t("Other","Autre")]];
 async function open(name){
  tab=name;const token=++generation;content.replaceChildren();msg(t("Loading…","Chargement…"));
  for(const b of nav.querySelectorAll("button")){if(b.dataset.tab===tab)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");}
  try{
  if(tab==="settings"){
   heading("Social settings","Paramètres sociaux");const p=await route("/preferences");if(token!==generation)return;
   playerOrigin=p.player_origin;
   content.append(el("p",t("Optional. Disabling social features removes relationships, shared activity and presence. Blocks remain.","Facultatif. Désactiver les fonctions sociales supprime les relations, activités partagées et la présence. Les blocages sont conservés.")));
   if(p.public_id){const c=el("p");c.append(document.createTextNode(t("Public identifier: ","Identifiant public : ")),el("code",p.public_id));content.append(c);}
   if(p.suspended)content.append(el("p",t("Social access suspended.","Accès social suspendu.")));
   const fields={};for(const [k,label] of [["enabled",t("Enable social features","Activer les fonctions sociales")],["discoverable",t("Allow exact search (public profile required)","Autoriser la recherche exacte (profil public requis)")],["presence_enabled",t("Share presence with friends","Partager la présence avec mes amis")],["activity_enabled",t("Allow explicit activity posts","Autoriser les publications volontaires")],["notify_requests",t("Friend request notifications","Notifications des demandes d’amis")],["notify_shares",t("Game sharing notifications","Notifications de partage")]])fields[k]=check(content,label,p[k]);
   const opts=[["private",t("Private","Privé")],["friends",t("Friends","Amis")],["public","Public"]],scopes={};
   for(const [k,label] of [["profile_scope",t("Biography visibility","Visibilité de la biographie")],["favorites_scope",t("Favorites visibility","Visibilité des favoris")],["recent_scope",t("Recent games visibility","Visibilité des jeux récents")],["friends_scope",t("Mutual friends visibility","Visibilité des amis communs")]])scopes[k]=select(content,label,opts,p[k]);
   content.append(el("p",t("Public sharing also requires public profile permission in Account settings. Existing contacts can see your username, display name and avatar; other fields are restricted separately.","Le partage public exige aussi l’autorisation de profil public dans les paramètres du compte. Les contacts voient votre pseudonyme, nom affiché et avatar ; les autres champs sont restreints séparément.")));
   content.append(btn(t("Save social settings","Enregistrer les paramètres sociaux"),async()=>{if(p.enabled&&!fields.enabled.checked&&!confirm(t("Disable and remove relationships?","Désactiver et supprimer les relations ?")))return;const body={};for(const [k,v] of Object.entries(fields))body[k]=v.checked;for(const [k,v] of Object.entries(scopes))body[k]=v.value;await route("/preferences","PUT",body);if(!body.enabled||!body.presence_enabled)stopPresence();await open("settings");}));
   const presence=el("section");presence.append(el("h3",t("Presence","Présence")));content.append(presence);
   const choice=select(presence,t("Status","Statut"),["invisible","online","away","busy","playing"].map(v=>[v,presenceLabel(v)]),"invisible"),game=select(presence,t("Declared game","Jeu déclaré"),games,games[0]?.[0]||"");
   presence.append(el("p",t("Expires after five minutes; refreshes every two minutes only in a visible portal after choosing a status. Invisible disables presence on every device. Not verified gameplay.","Expire après cinq minutes ; renouvelée toutes les deux minutes uniquement dans le portail visible après choix du statut. Invisible désactive la présence sur tous les appareils. Jeu non vérifié.")),btn(t("Apply presence","Appliquer la présence"),async()=>{stopPresence();const body={status:choice.value,...(choice.value==="playing"?{game_id:game.value}:{})};await route("/presence","PUT",body);if(body.status==="invisible"){await open("settings");return;}heartbeat=setInterval(async()=>{if(!panel.isConnected){stopPresence();return;}if(document.visibilityState==="visible")try{await route("/presence","PUT",body);}catch{stopPresence();}},120000);msg(t("Presence updated.","Présence actualisée."));}));
   const blocks=el("section");blocks.append(el("h3",t("Blocked accounts","Comptes bloqués")));content.append(blocks);
   await paged("/blocks",(r,parent)=>{const line=el("div");line.className="social-row";line.append(el("code",r.public_id),btn(t("Unblock","Débloquer"),async()=>{await route("/blocks","DELETE",{target:r.public_id});await open(tab);}));parent.append(line);},blocks);
  }else if(tab==="find"){
   heading("Find friends","Rechercher des amis");const search=field(content,t("Exact username or public identifier","Pseudonyme exact ou identifiant public"),searchText);search.maxLength=32;const results=el("div");
   const find=async()=>{searchText=search.value.trim();results.replaceChildren();await paged("/search?q="+encodeURIComponent(searchText),(r,parent)=>actions(r,person(r,parent)),results);};
   content.append(btn(t("Search","Rechercher"),find),results);if(searchText)await find();
  }else if(tab==="friends"||tab==="requests"){
   heading(tab==="friends"?"Friends":"Friend requests",tab==="friends"?"Amis":"Demandes d’amis");
   const filter=tab==="friends"?field(content,t("Filter loaded contacts","Filtrer les contacts chargés")):null;
   if(filter){const order=select(content,t("Sort","Tri"),[["username",t("Username","Pseudonyme")],["display",t("Display name","Nom affiché")]],sort);order.onchange=()=>{sort=order.value;open(tab);};}
   for(const kind of tab==="friends"?["friends"]:["incoming","outgoing"]){
    const group=el("div");content.append(group);if(tab==="requests")group.append(el("h3",kind==="incoming"?t("Received","Reçues"):t("Sent","Envoyées")));
    await paged("/friends?kind="+kind+"&sort="+sort,(r,parent)=>{const box=person(r,parent);actions(r,box);if(kind==="friends"){
     const game=select(box,t("Game","Jeu"),games,games[0]?.[0]||"");
     for(const [k,label] of [["recommendation",t("Recommend","Recommander")],["invitation",t("Invite to play","Inviter à jouer")]])box.append(btn(label,async()=>{await route("/shares","POST",{target:r.public_id,game_id:game.value,kind:k});msg(t("Sent.","Envoyé."));}));
    }if(filter)box.hidden=!box.textContent.toLowerCase().includes(filter.value.toLowerCase());},group);
   }
   if(filter)filter.oninput=()=>{for(const row of content.querySelectorAll(".social-row"))row.hidden=!row.textContent.toLowerCase().includes(filter.value.toLowerCase());};
  }else if(tab==="profile"){
   heading("Friend profile","Profil communautaire");const r=await route("/profile?id="+encodeURIComponent(profileId));if(token!==generation)return;
   const box=person(r);if(r.biography!==undefined)box.append(el("p",r.biography));for(const [k,label] of [["favorites",t("Favorites","Favoris")],["recent",t("Recent games","Jeux récents")],["originals",t("Favorite Originals","Originaux favoris")]])if(r[k]){box.append(el("h3",label));for(const g of r[k])box.append(gameLink(g.id));}
   if(r.presence?.game_id)box.append(gameLink(r.presence.game_id),el("p",t("Declared start: ","Début déclaré : ")+time(r.presence.started_at)));
   const reason=select(box,t("Report reason","Motif de signalement"),reasonOptions(),"spam");
   box.append(btn(t("Report profile","Signaler le profil"),async()=>{await route("/reports","POST",{target:r.public_id,reason:reason.value});msg(t("Report submitted.","Signalement transmis."));}),btn(t("Block","Bloquer"),()=>block(r.public_id)));
  }else if(tab==="activity"){
   heading("Activity","Activité");content.append(el("p",t("Voluntary game discoveries only. Not verified scores or play statistics.","Découvertes volontaires uniquement. Pas de scores ou statistiques vérifiés.")));
   const game=select(content,t("Share a discovery","Partager une découverte"),games,games[0]?.[0]||"");
   content.append(btn(t("Publish discovery","Publier la découverte"),async()=>{await route("/activity","POST",{game_id:game.value});await open(tab);}));
   for(const own of [false,true]){const group=el("div");group.append(el("h3",own?t("My posts","Mes publications"):t("Friends’ discoveries","Découvertes des amis")));content.append(group);
    await paged("/activity?own="+(own?"1":"0"),(r,parent)=>{const box=person(r,parent);box.append(gameLink(r.game_id),el("p",time(r.created_at)));if(own)box.append(btn(t("Delete","Supprimer"),async()=>{await route("/activity","DELETE",{id:r.id});await open(tab);}));},group);
   }
   content.append(btn(t("Delete all my activity","Supprimer toute mon activité"),async()=>{if(confirm(t("Delete all shared activity?","Supprimer toute l’activité partagée ?"))){await route("/activity","DELETE",{});await open(tab);}}));
  }else if(tab==="notifications"){
   heading("Notifications","Notifications");
   const types={request:t("Friend request","Demande d’ami"),accepted:t("Request accepted","Demande acceptée"),recommendation:t("Game recommendation","Recommandation"),invitation:t("Game invitation","Invitation")};
   await paged("/notifications",(r,parent)=>{const box=person(r,parent);box.append(el("p",types[r.kind]),el("p",time(r.created_at)+(r.read_at?t(" / read"," / lue"):"")));if(r.game_id)box.append(gameLink(r.game_id));if(r.kind==="request")box.append(btn(t("Review requests","Voir les demandes"),()=>open("requests")));if(!r.read_at)box.append(btn(t("Mark read","Marquer comme lue"),async()=>{await route("/notifications","PUT",{id:r.id});await open(tab);}));box.append(btn(t("Delete","Supprimer"),async()=>{await route("/notifications","DELETE",{id:r.id});await open(tab);}));});
  }else if(tab==="shares"){
   heading("Recommendations and invitations","Recommandations et invitations");
   for(const sent of [false,true]){const group=el("div");group.append(el("h3",sent?t("Sent","Envoyées"):t("Received","Reçues")));content.append(group);
    await paged("/shares?sent="+(sent?"1":"0"),(r,parent)=>{const box=person(r,parent);box.append(el("p",r.kind==="invitation"?t("Invitation to play (not multiplayer)","Invitation à jouer (pas multijoueur)"):t("Recommendation","Recommandation")),gameLink(r.game_id),el("p",t("Expires: ","Expire : ")+time(r.expires_at)),btn(sent?t("Revoke","Révoquer"):t("Dismiss","Ignorer"),async()=>{await route("/shares","DELETE",{id:r.id});await open(tab);}));
     if(!sent){const reason=select(box,t("Reason","Motif"),reasonOptions(),"spam");box.append(btn(t("Report","Signaler"),async()=>{await route("/reports","POST",{share_id:r.id,reason:reason.value});msg(t("Report submitted.","Signalement transmis."));}));}
    },group);
   }
  }
  if(token===generation)msg("");
  }catch(e){if(token===generation)report(e);}
 }
 for(const [name,label] of [["settings",t("Social settings","Paramètres sociaux")],["find",t("Find friends","Rechercher")],["friends",t("Friends list","Liste d’amis")],["requests",t("Friend requests","Demandes")],["activity",t("Activity","Activité")],["notifications","Notifications"],["shares",t("Game sharing","Partage de jeux")]]){const b=btn(label,()=>open(name));b.dataset.tab=name;nav.append(b);}
 nav.append(btn(t("Refresh","Actualiser"),()=>open(tab)));open("settings");
}
