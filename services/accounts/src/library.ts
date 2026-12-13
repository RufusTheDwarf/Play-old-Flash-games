// SPDX-License-Identifier: GPL-3.0-or-later
import catalog from "../../../catalog/games.json";
export const games = catalog.games.map(({id,title})=>({id,title}));
const ids = new Set(games.map(g=>g.id));
export const initial = {favorites:[] as string[], language:"en", theme:"dark", quality:"high", historyEnabled:false, recent:[] as string[]};
export function record(value:unknown): Record<string,unknown> {
 if (!value || typeof value!=="object" || Array.isArray(value)) throw new TypeError("Invalid object");
 return value as Record<string,unknown>;
}
function list(value:unknown, max:number):string[] {
 if (!Array.isArray(value) || value.length>max || value.some(x=>typeof x!=="string" || !ids.has(x))) throw new TypeError("Invalid game list");
 return [...new Set(value)] as string[];
}
export function validateLibrary(value:unknown) {
 const v=record(value);
 if (!["en","fr"].includes(String(v.language)) || !["dark","light"].includes(String(v.theme)) ||
 !["low","medium","high"].includes(String(v.quality)) || typeof v.historyEnabled!=="boolean") throw new TypeError("Invalid preferences");
 return {favorites:list(v.favorites,5000), language:String(v.language),theme:String(v.theme),quality:String(v.quality),
 historyEnabled:v.historyEnabled,recent:v.historyEnabled?list(v.recent,50):[]};
}
export function validateProfile(value:unknown) {
 const v=record(value);
 if (typeof v.username!=="string" || !/^[a-z0-9_]{3,24}$/.test(v.username) ||
 /^(admin|administrator|support|flasharchive|onlyrutsuu|rufusthedwarf|system|moderator|root|staff|official)(_|$)/.test(v.username)) throw new TypeError("Invalid username");
 if (typeof v.display_name!=="string" || typeof v.biography!=="string" ||
 !v.display_name.trim() || v.display_name.length>60 || v.biography.length>280 ||
 /[\p{Cc}\p{Cf}]/u.test(v.display_name+v.biography) ||
 !["orange","blue","violet"].includes(String(v.avatar)) || !["private","public"].includes(String(v.visibility))) throw new TypeError("Invalid profile");
 return {username:v.username,display_name:v.display_name.trim().normalize("NFC"),biography:v.biography.normalize("NFC"),avatar:String(v.avatar),visibility:String(v.visibility)};
}
