# Cloudflare operations / draft

No production resources created. Inspect the actual phase 12/13/14 Wrangler configuration after integration; the current base does not contain the integrated Web Edition. Historical phase 14 source at `5f488fb8c994a51cabc96ec0baa81d3f964d6241` was inspected. The following commands and names are from that draft, not an integrated production configuration. Recheck against the final merged tree.

| Environment | State | Data and access |
| --- | --- | --- |
| Local | Development | Disposable Wrangler/D1, fictional accounts and mail sink |
| Staging | Approval needed | Separate Pages/Worker/D1 bindings and credentials; test data only |
| Production | Blocked | Approved reviewed build, isolated secrets and least privilege |

Run locked dependency installation and documented build/test scripts from the actual component. Verify local migrations on empty and old-schema fixtures. Before staging, review routes, CSP, origin validation, session/OTP/CSRF, rate limits and anonymous access. Keep accounts and friends disabled until acceptance. Approve deployment separately; no live migrations or secrets in PRs. Record source SHA, deploy ID, build logs, environment and migration IDs. Use separate narrowly scoped credentials, secret storage, rotate and revoke old tokens; never log values or commit .dev.vars.

Backup: encrypted, restricted database export and provider recovery point before migration; verify restore to isolated staging, row counts and representative account operations with synthetic fixtures. Set retention and deletion policy before collecting real data. Rollback: disable affected routes/features, restore the last known-good static deployment/Worker version, ensure schema compatibility or forward-fix; restore data only with documented impact and approval. Never blindly revert a destructive migration. Preserve local/offline play.

## Cost model (USD, checked 2026-12-14)
Workers Free: 100k dynamic requests/day, 10 ms CPU per invocation. Paid: $5/month includes 10m requests and 30m CPU-ms, then $0.30/m requests and $0.02/m CPU-ms. Static asset requests are free under the documented conditions. D1 Free: 5m rows read/day, 100k written/day, 5 GB total and 10 DBs. Paid includes 25bn rows read, 50m writes and 5 GB; excess $0.001/m reads, $1/m writes and $0.75/GB-month; database count also billed beyond inclusion. See official pricing.

Assume 30 days, 20 dynamic requests/user/day, 5 ms CPU/request, 10 rows read and one written per request including index writes (illustrative, not measured), <=5 GB D1 storage, no email/R2/domain charges.

| Daily active users | Dynamic requests/month | Estimated Workers + D1 |
| --- | ---: | ---: |
| 100 | 60,000 | $0 if daily and CPU limits met |
| 1,000 | 600,000 | $0 if daily and CPU limits met |
| 10,000 | 6m | $5 paid plan (not authorized) |
| 100,000 | 60m | $35.40 (5 + 15 + 5.40 + 10) |

At 100k users, 60m writes exceed the 50m allowance by 10m. Daily peaks, indexing, abuse, email OTP, storage, domain, taxes, other services and existing account usage can change costs. R2 not required or enabled; Standard storage rate announced to rise from $0.015 to $0.0185/GB-month on 2027-01-01. Review actual usage before choosing any plan.

Set alerts at 50/80/95% of quotas, use per-invocation CPU limits and approved account spending controls if applicable; limits may affect all Workers. Free-only by default; do not enable paid plans or R2 without approval. Disable optional dynamic services before reaching quotas.

Sources: https://developers.cloudflare.com/workers/platform/pricing/ ; https://developers.cloudflare.com/d1/platform/pricing/ ; https://developers.cloudflare.com/r2/pricing/ ; https://developers.cloudflare.com/changelog/post/2026-12-08-r2-pricing-update/ .

## Concrete staging procedure (historical configuration, not executed)
Phase 12 is a static Python build with no Node or Worker required. From the integrated repository root, use Python 3.12 in a clean development environment:
```sh
python -m pip install -r web/requirements-build.txt
python web/build.py
python web/serve.py
```
Test localhost:8080 with real Chromium, Firefox and WebKit, using web/tests/smoke.py and the documented BROWSER variable. Inspect generated web/dist, its _headers/CSP and upstream notices; each asset must fit the Pages 25 MiB limit. Proposed Pages root is repository root, build command `python -m pip install -r web/requirements-build.txt && python web/build.py`, output web/dist, Python 3.12. No account services are required. Only after staging approval, create an isolated preview with no production domain, test anonymous play and rights removals; then approve production promotion. Review older deployments when removing assets.

Historical phase 14 has services/accounts/package-lock.json, Wrangler 4.171.1, Better Auth 1.7.30, TypeScript 5.9.3, local D1 binding DB, ASSETS binding and placeholder database UUID. APP_ORIGIN is http://127.0.0.1:8787, APP_MODE is local. Production routes are not configured. With Node 22 or a supported newer LTS, after reviewing the final lock:
```sh
cd services/accounts
npm ci
npm run migrate
npm run check
npm run build
npm test
```
The migrate command applies local migrations only; build uses Wrangler dry-run. Prepare an ignored .dev.vars file with a unique random BETTER_AUTH_SECRET. For local browser tests, run npm run mail and npm run dev in separate terminals, using fictional accounts only; verify actual OTP flow rather than bypassing failures. Keep the mail sink on loopback. Migrations 0001_auth.sql, 0002_library.sql and 0003_social.sql must pass both empty-database and upgrade tests.

Production account portal must be on a separate HTTPS origin from the SWF player; no shared cookies, CORS or authenticated postMessage bridge. This matters because Ruffle v0.8.0 does not fully implement allowNetworking none; same-origin requests remain possible. Before any approved deployment, configure actual staging/production database IDs, APP_ORIGIN, APP_MODE, verified MAIL_FROM, restricted BETTER_AUTH_SECRET and RESEND_API_KEY, and set PRODUCTION_APPROVED only after acceptance. Keep workers_dev and preview URLs disabled for production account routes. Audit privacy, email deliverability, rate limits and Turnstile or equivalent controls before enabling optional services. Never commit secrets or enable live billing automatically. Refer to [historical Web guide](https://github.com/RufusTheDwarf/Play-old-Flash-games/blob/5f488fb8c994a51cabc96ec0baa81d3f964d6241/web/README.md) and [accounts handoff](https://github.com/RufusTheDwarf/Play-old-Flash-games/blob/5f488fb8c994a51cabc96ec0baa81d3f964d6241/docs/ACCOUNTS_HANDOFF.md).
