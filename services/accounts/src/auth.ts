// SPDX-License-Identifier: GPL-3.0-or-later
import { betterAuth } from "better-auth";
import { emailOTP } from "better-auth/plugins";

export interface Bindings {
 DB: D1Database;
 ASSETS: Fetcher;
 APP_ORIGIN: string;
 APP_MODE: string;
 BETTER_AUTH_SECRET?: string;
 RESEND_API_KEY?: string;
 MAIL_FROM?: string;
 PRODUCTION_APPROVED?: string;
 SOCIAL_PRODUCTION_APPROVED?: string;
 SOCIAL_PLAYER_ORIGIN?: string;
}

export function configured(env: Bindings) {
 const secret = env.BETTER_AUTH_SECRET;
 if (!secret || secret.length < 32) return false;
 if (env.APP_MODE === "local") return env.APP_ORIGIN === "http://127.0.0.1:8787";
 try {
  const origin = new URL(env.APP_ORIGIN);
  return env.APP_MODE === "production" && env.PRODUCTION_APPROVED === "yes" &&
   origin.protocol === "https:" && origin.origin === env.APP_ORIGIN &&
   !!env.RESEND_API_KEY && !!env.MAIL_FROM;
 } catch { return false; }
}

async function deliver(env: Bindings, email: string, otp: string) {
 const text = "Flash Archive sign-in code / Code de connexion: " + otp +
  "\nExpires in 5 minutes / Expire dans 5 minutes. Never share this code.";
 const local = env.APP_MODE === "local";
 if (local && !email.endsWith(".test")) throw new Error("Use a fictional .test address");
 const response = await fetch(local ? "http://127.0.0.1:8026/mail" : "https://api.resend.com/emails", {
  method: "POST",
  redirect: "error",
  headers: {"Content-Type":"application/json", ...(local ? {} : {Authorization:"Bearer "+env.RESEND_API_KEY})},
  body: JSON.stringify(local ? {email, text} : {from:env.MAIL_FROM,to:[email],subject:"Flash Archive / Sign in",text}),
  signal: AbortSignal.timeout(8000)
 });
 if (!response.ok) throw new Error("Email delivery unavailable");
}

export function makeAuth(env: Bindings, ctx: ExecutionContext) {
 return betterAuth({
  database: env.DB,
  secret: env.BETTER_AUTH_SECRET!,
  baseURL: env.APP_ORIGIN,
  basePath: "/api/auth",
  trustedOrigins: [env.APP_ORIGIN],
  emailAndPassword: {enabled:false},
  session: {expiresIn:604800, disableSessionRefresh:true, freshAge:300, cookieCache:{enabled:false}},
  user: {deleteUser:{enabled:true}},
  advanced: {backgroundTasks:{handler:(promise)=>ctx.waitUntil(promise)}, useSecureCookies:env.APP_MODE !== "local", defaultCookieAttributes:{httpOnly:true,sameSite:"strict"}, ipAddress:{disableIpTracking:true}},
  rateLimit:{enabled:false}, // Durable application limits are applied before dispatch.
  logger:{disabled:true},
  telemetry:{enabled:false},
  plugins:[emailOTP({
   otpLength:8, expiresIn:300, allowedAttempts:3, storeOTP:"encrypted",
   async sendVerificationOTP({email,otp,type}) {
    if (type !== "sign-in") throw new Error("Unsupported verification");
    await deliver(env,email,otp);
   }
  })]
 });
}
