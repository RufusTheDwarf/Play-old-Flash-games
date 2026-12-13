# Phase 14 // Technical handoff

## Branch integration

Base: phase-13-user-accounts, exact commit 1a44e178e2df337b186c0f3d622f4c385d6f48c6 (PR #12). It depends on phase-12-web-edition cdcb7918a18fdc8581563a2d72732e097d3d773d (PR #11), based on main 797aef92326566840686358e929d3ce76af64cbf. Earlier PRs remain independent drafts. The stable launcher and canonical catalog are unchanged. Do not merge this stacked branch to main before the parents.

1. Validate and integrate the independent desktop/catalog work in dependency order after reconciling overlapping files: #3 Local Independence, #4 Save System, #5 experimental Universal Save States only if accepted as experimental, #6 i18n, #7 Linux and #8 Performance after resolving shared launcher changes. #9 Rust is an independent prototype, #10 Originals is unpublished. Do not treat unapproved games or save states as available.
2. Review #11 Web Edition independently, including security isolation, published catalog assets and browser regressions. With maintainer authorization squash-and-merge, then verify the resulting commit is Verified.
3. Transplant only phase 13 changes relative to cdcb7918 onto the integrated base, review and fix OTP, run account and web tests, retarget #12. Squash only after authorization and verify signature.
4. Transplant only phase 14 changes relative to 1a44e17 onto the integrated account base. Preserve the lockfile or regenerate under reviewed dependency changes. Retarget the phase 14 PR and resolve all shared files. Do not replay parent commits after squash merges.
5. Independently review migrations, authorization, cleanup, abuse, privacy and real browser tests. No deployment or merge without explicit authorization; inspect the signature of the resulting squash commit.

## Implementation

Reuse Better Auth 1.7.30, Wrangler 4.171.1, TypeScript 5.9.3 and exact CI-generated lockfile from phase 13. Node 22, no additional runtime libraries. Original code GPL-3.0-or-later, Better Auth MIT; retain dependency notices and inspect licenses/advisories before release. The Worker dispatches /api/v1/social after session, exact-origin and body checks. src/social.ts owns validation and D1 queries; public/social.js renders the existing account portal. No player runtime or authentication replacement. Use D1 primary; do not enable stale replica reads for authorization.

Migration 0003 creates social preferences, normalized pair graph, blocks, pair/share cooldowns, presence, activity, shares, notifications, reports, moderation events, views and integrity triggers. D1 triggers update graph side effects atomically. Existing migrations 0001 and 0002 remain unchanged. Never run DDL against production without backup/restore plan. Draft migration was iterated before release; use a fresh disposable local DB if testing an intermediate commit. After release append migrations, never rewrite applied ones. See SOCIAL_API.md and SOCIAL_PRIVACY.md for contract, retention and permissions. Export extends existing phase 13 endpoint. The local SQLite tests use the actual SQL and transpiled service logic with a D1-shaped adapter; they do not create an authentication bypass.

Presence is coarse, self-declared and friend-only with a five-minute TTL; no sockets. An invisible request disables presence at server, so a stale heartbeat cannot override it. Client stops automatic refresh when hidden, detached or on error. There is no background cache/queue. A failed service never disables player features. Game links in local mode target the independent Web Edition at 127.0.0.1:8080. Production requires SOCIAL_PLAYER_ORIGIN as an exact approved HTTPS origin distinct from APP_ORIGIN; no user-supplied redirects. SOCIAL_PRODUCTION_APPROVED=yes is a second explicit gate on community API. Never set either production approval flag until security review and maintainer authorization.

## Desktop and future messaging

No Windows, Linux or Rust launcher mutation. Native integration depends on phase 13 system-browser authentication, PKCE and secure OS credential storage. Start with external browser links and the optional versioned API; do not copy cookies or tokens into settings.json. A future authenticated native client may send opt-in heartbeat for a canonical game (bounded, no private file name) and clear on exit. Offline failures must be ignored by playback and not queue stale presence. No native bearer endpoint yet.

No direct messaging. A future system needs separate message storage and retention, abuse reporting, participant ACLs, deletion and moderation strategy. End-to-end encryption changes content moderation and key recovery; do not promise it without a threat model. Avoid public/voice chat, arbitrary attachments and SWF exchange.

## Infrastructure estimate

Official Cloudflare documentation consulted: Workers pricing and limits, D1 pricing and binding/batch API, Durable Objects pricing. Workers Free 100,000 requests/day, 10 ms CPU/request; D1 Free 5 million rows read/day and 100,000 written/day. Limits are enforced; indexed writes and scanned rows count. Workers Paid starts USD 5/month with 10 million requests and 30 million CPU ms included, plus $0.30/million requests and $0.02/million CPU ms above; D1 includes 25 billion reads and 50 million writes/month, additional $0.001/million reads and $1/million writes. Storage, email provider and other service costs are separate. Confirm actual tariffs and account limits before enabling.

Estimate per monthly active user: 120 manual social API requests plus 60 opted-in presence heartbeats (two minutes per refresh, two hours/month). Assume 20 D1 rows read and 6 written/request including counter/index overhead, 10 ms mean CPU. These are planning assumptions, not measured results.

| MAU | Requests/month | Reads/month | Writes/month | CPU ms/month |
|---:|---:|---:|---:|---:|
| 100 | 18,000 | 360,000 | 108,000 | 180,000 |
| 1,000 | 180,000 | 3,600,000 | 1,080,000 | 1,800,000 |
| 10,000 | 1,800,000 | 36,000,000 | 10,800,000 | 18,000,000 |

At 10,000 MAU the average 360,000 writes/day alone exceeds D1 Free. Paid base could cover the modeled usage if other account/player traffic, storage and CPU stay within included quotas. Rate-limit counters add writes even on reads; query plans, actual D1 meta.rows_read and meta.rows_written, peak traffic and retention must be measured. Activity/notification queries may scan more rows than returned. Do not publish a latency or throughput benchmark from SQLite fixture tests. No DO or WebSocket costs because neither is used. For future realtime, compare DO hibernation, request and duration pricing; do not introduce it until justified. Use spending limits and monitoring. No resource created.

Official: https://developers.cloudflare.com/workers/platform/pricing/ ; https://developers.cloudflare.com/workers/platform/limits/ ; https://developers.cloudflare.com/d1/platform/pricing/ ; https://developers.cloudflare.com/d1/worker-api/d1-database/ ; https://developers.cloudflare.com/d1/observability/find-expensive-queries/ ; https://developers.cloudflare.com/durable-objects/platform/pricing/ .

## Test status and release gates

Phase 13 base: CI 49163558560 failed OTP inbox retrieval (404), while TypeScript, bundling and local migrations passed. Phase 12 regression CI 49163563244 passed Chromium, Firefox and WebKit. Phase 14 CI 49164990911 passed npm ci, npm audit, TypeScript, dry-run bundle, JS syntax, both local migration calls and direct service tests at 285d626. The subsequent changes must be validated again. Do not infer authenticated end-to-end success from the direct fixture tests. Actual browser screenshots are artifacts only if the browser job reaches those steps. No captures from a mockup.

Before deployment: fix inherited local OTP delivery, confirm genuine login/revocation/CSRF, verify all tests against actual D1 and real browser, measure load and query costs, validate expiration/cleanup under cron, verify raw cookies over HTTPS and separate origins, add production abuse protections, audit dependency and operator privileges, assess race conditions and notification/privacy revocation, review expanded account export including received items and notifications, and approve the legal notice. No claimed verified game scores, automatic rich presence from a SWF, full friend-list publication, private messaging or native OAuth integration. No release, merge or remote resources.


## Isolated authenticated fixture verification

The signed-fixture-integration job creates a disposable local D1 database, a random ephemeral secret and six library-issued sessions via Better Auth testUtils in tests/fixture-sessions.mjs. It then starts the normal Worker with those local records, calls its actual HTTP middleware and runs Playwright using signed cookies. The test helper has no public route and is not imported by production. No real credentials, fixture session files or database are uploaded; only actual screenshot PNGs. The separate OTP regression remains mandatory and red until corrected. This isolates the phase 14 application validation from the phase 13 delivery bug. See https://better-auth.com/docs/plugins/test-utils and https://developers.cloudflare.com/workers/wrangler/api/ .


Validation evidence: [run 49165115937](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49165115937) passed seven direct service tests and Chromium, Firefox and WebKit regressions. [Run 49165744113](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49165744113) passed signed-fixture HTTP integration and the complete Playwright social flow; its social typecheck failed on the newly expanded export, fixed by commit 3dbb4ac. Firefox also hit a GitHub API 403 while downloading upstream Ruffle. [Run 49165925254](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49165925254) passed the social job after that correction (locked install, dependency audit, TypeScript, bundle, syntax, migrations twice and direct suite). The independent OTP job remains a release gate.

The successful browser gallery is linked from FRIENDS_SYSTEM.md. The final fixture and OTP jobs must be checked on the current head; documentation-only commits can retrigger CI. No global green claim.
