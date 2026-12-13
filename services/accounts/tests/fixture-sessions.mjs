// SPDX-License-Identifier: GPL-3.0-or-later
// Privileged fixture generator for disposable local CI only. Not imported by the Worker.
import { betterAuth } from "better-auth";
import { testUtils } from "better-auth/plugins";
import { getPlatformProxy } from "wrangler";
import { readFileSync,realpathSync,writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join,sep } from "node:path";
import assert from "node:assert/strict";
const config=JSON.parse(readFileSync("wrangler.jsonc","utf8"));
const root=realpathSync(process.env.SOCIAL_FIXTURE_DIR||"");
const secret=process.env.SOCIAL_FIXTURE_SECRET;
assert.ok(root.startsWith(join(realpathSync(tmpdir()),"flash-social-fixture-"))&&root!==realpathSync(tmpdir()));
assert.equal(config.vars.APP_MODE,"local");
assert.equal(config.vars.APP_ORIGIN,"http://127.0.0.1:8787");
assert.equal(config.d1_databases.length,1);
assert.equal(config.d1_databases[0].database_id,"00000000-0000-0000-0000-000000000000");
assert.equal(config.d1_databases[0].remote,undefined);
assert.ok(secret&&secret.length>=32);
const platform=await getPlatformProxy({configPath:"wrangler.jsonc",remoteBindings:false,persist:{path:join(root,"database","v3")}});
try{
 const auth=betterAuth({
  database:platform.env.DB,secret,baseURL:config.vars.APP_ORIGIN,basePath:"/api/auth",trustedOrigins:[config.vars.APP_ORIGIN],
  emailAndPassword:{enabled:false},session:{expiresIn:604800,disableSessionRefresh:true,freshAge:300,cookieCache:{enabled:false}},
  advanced:{useSecureCookies:false,defaultCookieAttributes:{httpOnly:true,sameSite:"strict"},ipAddress:{disableIpTracking:true}},
  rateLimit:{enabled:false},logger:{disabled:true},telemetry:{enabled:false},plugins:[testUtils()]
 });
 const helpers=(await auth.$context).test;
 const fixtures={};
 for(const name of ["social_a","social_b","social_c","browser_a","browser_b","browser_c"]){
  const user=await helpers.saveUser(helpers.createUser({email:name+"@example.test",name,emailVerified:true}));
  const login=await helpers.login({userId:user.id});
  assert.equal((await auth.api.getSession({headers:login.headers})).user.id,user.id);
  fixtures[name]={cookie:login.headers.get("cookie"),cookies:login.cookies};
  assert.ok(fixtures[name].cookie);
 }
 writeFileSync(join(root,"sessions.json"),JSON.stringify(fixtures),{mode:0o600,flag:"wx"});
 console.log("Created six signed, fictional sessions in the disposable local database.");
}finally{await platform.dispose();}
