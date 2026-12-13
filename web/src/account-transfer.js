// SPDX-License-Identifier: GPL-3.0-or-later
// This module deliberately never sends a request to the authenticated account origin.
// Change this URL only when a separately reviewed account origin is configured.
const ACCOUNT_ORIGIN="http://127.0.0.1:8787";
export function accountTransfer(state,games,t,changed){
 const section=document.createElement("section"), h=document.createElement("h2");h.textContent=t("Optional account","Compte facultatif");section.append(h);
 const description=document.createElement("p");description.textContent=t("The account portal runs on a separate origin. Transfer your library explicitly using a JSON file. No personal SWF or native save is included.","Le portail de comptes utilise une origine séparée. Transférez votre bibliothèque explicitement avec un fichier JSON. Aucun SWF personnel ni sauvegarde native n’est inclus.");section.append(description);
 const a=document.createElement("a");a.textContent=t("Open account portal","Ouvrir le portail de comptes");a.href=ACCOUNT_ORIGIN;a.target="_blank";a.rel="noopener noreferrer";if(["127.0.0.1","localhost"].includes(location.hostname))section.append(a);
 const ids=new Set(games.map(g=>g.id)), clean=(list,max)=>Array.isArray(list)?[...new Set(list.filter(id=>typeof id==="string"&&ids.has(id)))].slice(0,max):[];
 const label=document.createElement("label"),history=document.createElement("input");history.type="checkbox";label.append(history,document.createTextNode(t(" Include recent games"," Inclure les jeux récents")));section.append(label);
 const status=document.createElement("p");status.setAttribute("role","status");
 const btn=(text,fn)=>{const b=document.createElement("button");b.type="button";b.textContent=text;b.onclick=fn;return b;};
 section.append(btn(t("Export local library","Exporter la bibliothèque locale"),()=>{
  if(!games.length){status.textContent=t("Catalog unavailable.","Catalogue indisponible.");return;}
  const data={version:1,favorites:clean(state.favorites,5000),recent:history.checked?clean(state.recent,50):[],language:state.language,theme:state.theme,quality:state.quality};
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));const link=document.createElement("a");link.href=url;link.download="flash-archive-library.json";link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 }));
 const input=document.createElement("input");input.type="file";input.accept=".json,application/json";input.setAttribute("aria-label",t("Library JSON","Bibliothèque JSON"));section.append(input);
 section.append(btn(t("Import remote library","Importer la bibliothèque distante"),async()=>{
  try{
   const f=input.files[0];if(!games.length||!f||f.size>65536)throw Error();
   const x=JSON.parse(await f.text());if(x.version!==1||!Array.isArray(x.favorites)||!Array.isArray(x.recent))throw Error();
   if(!confirm(t("Merge favorites and optionally recent games into local storage? Local settings remain unchanged.","Fusionner les favoris et éventuellement les jeux récents dans le stockage local ? Les paramètres locaux restent inchangés.")))return;
   state.favorites=[...new Set([...state.favorites,...clean(x.favorites,5000)])].slice(0,5000);
   if(history.checked)state.recent=[...new Set([...state.recent,...clean(x.recent,50)])].slice(0,50);
   changed();
  }catch{status.textContent=t("Invalid or unavailable library file.","Fichier de bibliothèque invalide ou indisponible.");}
 }),status);return section;
}
