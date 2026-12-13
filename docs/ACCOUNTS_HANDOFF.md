# Phase 13 // Codex handoff

Branch phase-13-user-accounts starts at phase-12-web-edition cdcb7918a18fdc8581563a2d72732e097d3d773d (PR #11), itself based on main 797aef92326566840686358e929d3ce76af64cbf. PR #3 to #11 remain separate drafts. Target phase 12 until it is approved and integrated; after squash merge, rebase or reconstruct only the phase 13 diff onto main and retarget the PR. No phase 05, 06, 10 or 11 changes imported. No merge/release/deploy authorized.

## API contract

All routes under /api/v1. JSON, max 64 KiB, exact Origin and X-Archive-Request: 1 on mutations. Cookie session only. Error body {error:string}. Responses 400 invalid input, 401 no session or invalid code, 403 origin/freshness, 409 username/version conflict, 429 quota, 503 unavailable. No generic authentication routes exposed.

| Method / route | Body / response |
|---|---|
| POST /auth/request | email; generic success |
| POST /auth/verify | email, otp; cookie and ok |
| POST /auth/logout | {}; clear cookie |
| GET /account | own identity, profile, library and canonical titles |
| PUT /account/profile | username, display_name, biography, avatar, visibility |
| PUT /library | revision, data: favorites, language, theme, quality, historyEnabled, recent |
| GET /account/sessions | current ID, own active sessions only, no tokens |
| DELETE /account/sessions | id or other:true, scoped to own user |
| GET /account/export | versioned JSON identity, profile and library |
| POST /account/delete | confirm:DELETE, fresh session |

Library is a bounded per-user revisioned JSON aggregate, not a second catalog. IDs are checked against canonical catalog/games.json at build. No unbounded per-game history or arbitrary server files. Stale PUT returns conflict; retain local copy and explicitly reconcile. Repeating an acknowledged PUT with the old revision returns 409 without mutation. Transfer JSON has version:1, favorites, recent, language, theme, quality. Portal previews local import, user saves explicitly; Web imports merge favorites without deleting local preferences or data. No automatic background queue; native client can later persist nonsecret pending changes and compare revisions, retry with backoff, stop on 401 and never delete local data on server failure. Account switching must isolate queues.

History is an opt-in ordered list of user-reported recent catalog launches, not a trusted launch count, active duration, score or progress metric. Phase 12 records a recent ID after successful player load only. Build explicit original-game instrumentation and event UUID deduplication only after a safe isolated event channel is verified. No scores or durations inferred. Per-game settings and progress are not implemented.

## Native saves / Desktop

Phase 05 PR #4 is unmerged; its SharedObject migration/backup/restore needs separate audit. Phase 06 PR #5 is engine research, not operational universal snapshots. Phase 12 native storage is managed by Ruffle. Browser/desktop conventions and revision identity have not been demonstrated compatible. No R2 bucket, upload or restore endpoint. Future design must use canonical game ID plus SWF SHA-256, bounded opaque files, checksum, quota, explicit confirmation, versioning and conflict preservation; never overwrite newer local saves, accept path traversal or upload imported SWFs. Evaluate encryption and key recovery before implementation. Native sign-in should open system browser, use PKCE and safe redirect, store credentials in OS vault, keep Windows/Linux and Rust launcher functioning offline. No native integration is shipped.

## Infrastructure / cost

Better Auth 1.7.30 native D1, Wrangler 4.171.1, TypeScript 5.9.3. Local-only placeholder binding, no remote resources. Set unique secret locally; production would need a separate HTTPS account origin, approved D1 ID, secrets BETTER_AUTH_SECRET and RESEND_API_KEY, verified MAIL_FROM, APP_MODE production and PRODUCTION_APPROVED yes only after release gates. Do not use the player origin or local mail transport in production. Add Turnstile, edge rate limits, monitoring, email change policy, admin abuse controls before approving. Run migrations locally twice, npm check/build/test, browser test, audit dependency licenses/advisories and commit generated lockfile. No CI deployment.

As of 2026-12-13 Cloudflare free: 100k Worker requests/day, 10 ms CPU/invocation, D1 5m rows read/day, 100k rows written/day and 5 GB total. Paid starts USD 5/month, 10m requests and 30m CPU ms/month, D1 25bn read/50m written rows and 5 GB included; overage charges apply. Illustrative 30 requests/user/month and 10 ms mean CPU, 8 D1 reads and 3 writes/request: 100 users = 3k requests, 24k reads, 9k writes/month; 1k = 30k/240k/90k; 10k = 300k/2.4m/900k. Even if daily averages fit free, bursts, actual CPU and index writes may exceed it. At 10k users, 3 sign-ins/month would require 30k emails; provider pricing and deliverability separate, current global cap 500/day cannot sustain that load. No R2 costs until saves exist. Set spending alerts and review quotas. Sources: https://developers.cloudflare.com/workers/platform/pricing/ ; https://developers.cloudflare.com/d1/platform/pricing/ ; https://developers.cloudflare.com/turnstile/plans/ ; https://developers.cloudflare.com/r2/pricing/ .

## Acceptance

Draft only. Tests are prepared, not assumed passed. Check GitHub Actions for actual results and screenshot artifacts. Local execution from the authoring container was blocked by DNS/network; no lockfile generated there. CI installs pinned direct dependencies, captures a lock artifact and audits; commit and verify it before release. Additional tests required: real provider, parallel OTP reuse, expired session, actual secure cookies on HTTPS, rate exhaustion, account deletion residual verification, schema parity, offline conflict UX, full browser and desktop regression. Review privacy notice and legal details. Phase 14 may use stable IDs, unique handles and visibility but no friend functionality exists. Future approved integration uses squash-and-merge with verification of resulting commit signature.
