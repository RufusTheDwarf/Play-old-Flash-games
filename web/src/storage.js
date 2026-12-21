// SPDX-License-Identifier: GPL-3.0-or-later
const key="flasharchive.web.v1";
const defaults=()=>({language:"en",theme:"dark",favorites:[],recent:[],quality:"high"});
export function load(){try{const x=JSON.parse(localStorage.getItem(key));if(!x)return defaults();return {language:x.language==="fr"?"fr":"en",theme:x.theme==="light"?"light":"dark",quality:["low","medium","high"].includes(x.quality)?x.quality:"high",favorites:Array.isArray(x.favorites)?x.favorites.filter(v=>typeof v==="string").slice(0,5000):[],recent:Array.isArray(x.recent)?x.recent.filter(v=>typeof v==="string").slice(0,50):[]};}catch{return defaults();}}
export function save(state){try{localStorage.setItem(key,JSON.stringify(state));return true;}catch{return false;}}
export function clear(){try{localStorage.removeItem(key);return true;}catch{return false;}}
