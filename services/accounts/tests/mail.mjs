// Local-only fictional inbox. Never expose this port or use real addresses.
import http from "node:http";
const messages=new Map();
http.createServer(async(req,res)=>{
 const url=new URL(req.url,"http://127.0.0.1:8026");
 if(req.method==="POST"&&url.pathname==="/mail"){
  let raw="";for await(const chunk of req){raw+=chunk;if(raw.length>4096){res.writeHead(413).end();return;}}
  try{const {email,text}=JSON.parse(raw);if(typeof email!=="string"||!email.endsWith(".test")||typeof text!=="string")throw Error();messages.set(email,{text,expires:Date.now()+300000});res.writeHead(204).end();}catch{res.writeHead(400).end();}
 }else if(req.method==="GET"&&url.pathname==="/mail"){
  const m=messages.get(url.searchParams.get("email"));if(!m||m.expires<Date.now()){res.writeHead(404).end();return;}
  res.writeHead(200,{"Content-Type":"text/plain","Cache-Control":"no-store"}).end(m.text);
 }else res.writeHead(404).end();
}).listen(8026,"127.0.0.1");
