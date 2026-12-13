// SPDX-License-Identifier: GPL-3.0-or-later
import { renderSocial } from "./social.js";
const main=document.querySelector("main"),status=document.querySelector("#status"),lang=document.querySelector("#language");
let fr=false, account=null,busy=false, socialOpen=false;
const t=(a,b)=>fr?b:a;
const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
const msg=x=>{status.textContent=x;};
async function api(path,method="GET",body){
 const res=await fetch("/api/v1"+path,{method,credentials:"same-origin",cache:"no-store",redirect:"error",headers:method==="GET"?{}:{"Content-Type":"application/json","X-Archive-Request":"1"},...(body===undefined?{}:{body:JSON.stringify(body)})});
 const data=await res.json();if(!res.ok)throw Error(data.error||"request_failed");return data;
}
function button(label,fn,primary=false){const b=el("button",label);b.type="button";if(primary)b.className="primary";b.onclick=async()=>{if(busy)return;busy=true;b.disabled=true;msg("");try{await fn();}catch(e){msg(t("Request failed: ","Échec : ")+e.message);}finally{busy=false;b.disabled=false;}};return b;}
function section(title){const s=el("section");s.append(el("h2",title));main.append(s);return s;}
function field(parent,label,type,value=""){const l=el("label",label),i=el("input");i.type=type;i.value=value;l.append(i);parent.append(l);return i;}
function select(parent,label,values,value){const l=el("label",label),s=el("select");for(const [key,label] of values){const o=el("option",label);o.value=key;s.append(o);}s.value=value;l.append(s);parent.append(l);return s;}
async function refresh(){try{account=await api("/account");}catch(e){if(e.message!=="unauthenticated")throw e;account=null;}render();}
function download(data,name){const href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));const a=el("a");a.href=href;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(href),1000);}
function render(){
 main.replaceChildren();document.documentElement.lang=fr?"fr":"en";lang.textContent=fr?"English":"Français";
 if(!account){
  main.append(el("h1",t("Sign in / Create account","Connexion / Créer un compte")),el("p",t("Playing does not require an account. A verified email creates an account on first sign-in. No password, advertising or trackers.","Aucun compte n’est nécessaire pour jouer. Un email vérifié crée le compte à la première connexion. Aucun mot de passe, publicité ou traceur.")));
  const s=section(t("Email access / Recovery","Accès par email / Récupération")),email=field(s,"Email","email"),otp=field(s,t("Eight-digit code","Code à huit chiffres"),"text");otp.inputMode="numeric";otp.autocomplete="one-time-code";otp.maxLength=8;
  s.append(button(t("Send code","Envoyer le code"),async()=>{await api("/auth/request","POST",{email:email.value});msg(t("Check your inbox. Code expires in five minutes.","Consultez votre boîte mail. Le code expire dans cinq minutes."));}),button(t("Verify and sign in","Vérifier et se connecter"),async()=>{await api("/auth/verify","POST",{email:email.value,otp:otp.value});await refresh();},true));return;
 }
 main.append(el("h1",t("My account","Mon compte")),el("p",account.email),button(t("Sign out","Déconnexion"),async()=>{await api("/auth/logout","POST",{});socialOpen=false;await refresh();}),button(socialOpen?t("Account settings","Paramètres du compte"):t("Friends","Amis"),()=>{socialOpen=!socialOpen;render();}));
 if(socialOpen){renderSocial(main,api,t,account);return;}
 const s=section(t("Profile and privacy","Profil et confidentialité")),p=account.profile||{};
 const username=field(s,t("Username (a-z, 0-9, _)","Pseudonyme (a-z, 0-9, _)"),"text",p.username||"");username.maxLength=24;
 const display=field(s,t("Display name","Nom affiché"),"text",p.display_name||"");display.maxLength=60;
 const bio=field(s,t("Short biography","Biographie courte"),"text",p.biography||"");bio.maxLength=280;
 const avatar=select(s,"Avatar",[["orange","Orange"],["blue",t("Blue","Bleu")],["violet","Violet"]],p.avatar||"orange");
 const visibility=select(s,t("Public profile permission (also requires social opt-in)","Autorisation de profil public (option sociale aussi requise)"),[["private",t("Private","Privé")],["public","Public"]],p.visibility||"private");
 s.append(button(t("Save profile","Enregistrer le profil"),async()=>{await api("/account/profile","PUT",{username:username.value,display_name:display.value,biography:bio.value,avatar:avatar.value,visibility:visibility.value});await refresh();},true));
 const l=section(t("My library / Preferences","Ma bibliothèque / Préférences")),snapshot=account.library, data=structuredClone(snapshot.data);
 const favorites=new Set(data.favorites),checks=[];
 for(const g of account.games){const label=el("label"),c=el("input");c.type="checkbox";c.checked=favorites.has(g.id);label.append(c,document.createTextNode(" "+g.title));l.append(label);checks.push([g.id,c]);}
 const language=select(l,t("Preferred language","Langue préférée"),[["en","English"],["fr","Français"]],data.language);
 const theme=select(l,t("Theme","Thème"),[["dark",t("Dark","Sombre")],["light",t("Light","Clair")]],data.theme);
 const quality=select(l,t("Quality","Qualité"),[["low",t("Low","Basse")],["medium",t("Medium","Moyenne")],["high",t("High","Haute")]],data.quality);
 const hist=field(l,t("Store imported recent games (optional)","Conserver les jeux récents importés (facultatif)"),"checkbox");hist.checked=data.historyEnabled;
 const recent=el("p",t("Imported recent games: ","Jeux récents importés : ")+data.recent.join(", "));l.append(recent,el("p",t("Recent games are user-reported, not verified play counts or game progress.","Les jeux récents sont déclarés, pas des compteurs ni une progression vérifiés.")));
 function current(){return {favorites:checks.filter(([,c])=>c.checked).map(([id])=>id),language:language.value,theme:theme.value,quality:quality.value,historyEnabled:hist.checked,recent:hist.checked?data.recent:[]};}
 l.append(button(t("Save synchronized library","Enregistrer la bibliothèque synchronisée"),async()=>{await api("/library","PUT",{revision:snapshot.revision,data:current()});await refresh();},true),button(t("Reload server version","Recharger la version distante"),refresh));
 const file=field(l,t("Import local library JSON","Importer la bibliothèque locale JSON"),"file");file.accept=".json,application/json";
 l.append(button(t("Preview local import","Prévisualiser l’import local"),async()=>{const f=file.files[0];if(!f||f.size>65536)throw Error("invalid_file");const x=JSON.parse(await f.text());if(x.version!==1||!Array.isArray(x.favorites)||!Array.isArray(x.recent))throw Error("invalid_file");for(const [id,c] of checks)c.checked=x.favorites.includes(id);for(const [k,control] of [["language",language],["theme",theme],["quality",quality]])if([...control.options].some(o=>o.value===x[k]))control.value=x[k];data.recent=x.recent.filter(id=>account.games.some(g=>g.id===id)).slice(0,50);recent.textContent=t("Imported recent games: ","Jeux récents importés : ")+data.recent.join(", ");msg(t("Preview only. Save to upload selected data.","Aperçu uniquement. Enregistrez pour envoyer les données choisies."));}),button(t("Download library JSON","Télécharger la bibliothèque JSON"),()=>download({version:1,...snapshot.data},"flash-archive-library.json")));
 const security=section(t("Security / Sessions","Sécurité / Sessions"));security.append(button(t("List sessions","Lister les sessions"),async()=>{const r=await api("/account/sessions");const list=el("div");for(const row of r.sessions){const line=el("p",row.createdAt+" / "+row.expiresAt+(row.id===r.current?t(" (current)"," (actuelle)"):""));if(row.id!==r.current)line.append(button(t("Revoke","Révoquer"),async()=>{await api("/account/sessions","DELETE",{id:row.id});line.remove();}));list.append(line);}security.querySelector(".sessions")?.remove();list.className="sessions";security.append(list);}),button(t("Sign out other devices","Déconnecter les autres appareils"),async()=>{await api("/account/sessions","DELETE",{other:true});msg(t("Other sessions revoked.","Autres sessions révoquées."));}));
 const d=section(t("Data management","Gestion des données"));d.append(button(t("Export my data","Exporter mes données"),async()=>download(await api("/account/export"),"flash-archive-account.json")));
 const confirmation=field(d,t("Type DELETE to permanently delete your account (sign in again if needed)","Saisissez DELETE pour supprimer définitivement le compte (reconnectez-vous si nécessaire)"),"text");
 d.append(button(t("Delete account","Supprimer le compte"),async()=>{if(confirmation.value!=="DELETE")throw Error("confirmation_required");await api("/account/delete","POST",{confirm:confirmation.value});await refresh();}));
}
lang.onclick=()=>{fr=!fr;render();};refresh().catch(e=>msg(e.message));
