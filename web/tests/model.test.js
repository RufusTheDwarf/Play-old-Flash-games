import test from "node:test";
import assert from "node:assert/strict";
import {validate,filter,checkSwf} from "../src/model.js";
const g={id:"example",title:"Example",creator:"Author",category:"Puzzle",year:2005,sha256:"a".repeat(64),size_bytes:8,rights:{status:"authorized",evidence:"Original work"}};
const catalog={schema_version:2,games:[g]};
test("approved canonical IDs and derived paths",()=>{
 assert.ok(validate(catalog,{example:{movie:"/assets/example/game.swf",images:[]}})[0].web);
 for(const movie of ["https://evil.invalid/a.swf","/assets/example/../game.swf","//evil.invalid/a.swf"])assert.equal(validate(catalog,{example:{movie,images:[]}})[0].web,null);
 assert.throws(()=>validate({...catalog,games:[g,g]},{}));
 assert.throws(()=>validate({...catalog,games:[{...g,rights:{status:"unverified"}}]},{}));
});
test("search and category",()=>{assert.equal(filter([g],"example","Puzzle").length,1);assert.equal(filter([g],"example","Other").length,0);assert.equal(filter([{...g,title:"Z"},g],"","","recent")[0].title,"Z");});
test("SWF signature and declared size",()=>{const data=new Uint8Array([70,87,83,8,8,0,0,0]);assert.equal(checkSwf(data),data);assert.throws(()=>checkSwf(new Uint8Array(8)));data[4]=9;assert.throws(()=>checkSwf(data));});
