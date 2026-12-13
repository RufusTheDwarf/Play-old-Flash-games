// SPDX-License-Identifier: GPL-3.0-or-later
export const MAX = 25 * 1024 * 1024;
export const repo = "https://github.com/RufusTheDwarf/Play-old-Flash-games";
export function authorized(g) {
  return g?.rights?.status === "authorized" && typeof g.rights.evidence === "string" &&
    g.rights.evidence.trim() && /^[a-z0-9][a-z0-9_-]*$/.test(g.id) &&
    /^[a-f0-9]{64}$/.test(g.sha256) && Number.isSafeInteger(g.size_bytes) &&
    g.size_bytes > 0 && typeof g.title === "string" && typeof g.creator === "string";
}
export function validate(catalog, availability) {
  if (![1,2].includes(catalog.schema_version) || !Array.isArray(catalog.games)) throw Error("Invalid catalog");
  const ids = new Set();
  return catalog.games.filter(g => {
    if (!authorized(g) || ids.has(g.id)) throw Error("Invalid catalog entry");
    ids.add(g.id);
    return true;
  }).map(g => {
    const a = Object.hasOwn(availability,g.id) ? availability[g.id] : null;
    const prefix = "/assets/" + g.id + "/";
    return {...g, web: a && g.size_bytes <= MAX && a.movie === prefix + "game.swf" &&
      Array.isArray(a.images) && a.images.every((p,i)=>typeof p==="string" && p.startsWith(prefix) && /^image-\d+\.(png|jpg)$/.test(p.slice(prefix.length))) ? a : null};
  });
}
export function filter(games, query="", category="", sort="title") {
  return games.filter(g => (!category || g.category===category) &&
    [g.title,g.creator,g.category,g.description].join(" ").toLowerCase().includes(query.toLowerCase()))
    .sort((a,b)=>sort==="recent"?0:sort==="year"?(b.year||0)-(a.year||0)||a.title.localeCompare(b.title):a.title.localeCompare(b.title));
}
export function checkSwf(bytes) {
  if (bytes.length<8 || bytes.length>MAX || !["FWS","CWS","ZWS"].includes(String.fromCharCode(...bytes.subarray(0,3)))) throw Error("Invalid SWF");
  const length = new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength).getUint32(4,true);
  if(length<8 || length>128*1024*1024 || (bytes[0]===70 && length!==bytes.length)) throw Error("Invalid SWF size");
  if(bytes[0]===90 && (bytes.length<17 || new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength).getUint32(13,true)>64*1024*1024)) throw Error("Invalid LZMA dictionary");
  return bytes;
}
export async function sha256(bytes){return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),b=>b.toString(16).padStart(2,"0")).join("");}
export async function movie(game) {
  if (!game.web) throw Error("Not available");
  const response = await fetch(game.web.movie,{redirect:"error",credentials:"omit"});
  if (!response.ok || !response.body) throw Error("Download failed");
  const reader=response.body.getReader(); const bytes=new Uint8Array(game.size_bytes); let offset=0;
  try { while(true){const {done,value}=await reader.read();if(done)break;if(offset+value.length>bytes.length)throw Error("Size mismatch");bytes.set(value,offset);offset+=value.length;} }
  finally {await reader.cancel();}
  if(offset!==bytes.length) throw Error("Size mismatch");
  const digest=await sha256(bytes);
  if(digest!==game.sha256)throw Error("Checksum mismatch");
  return checkSwf(bytes);
}
