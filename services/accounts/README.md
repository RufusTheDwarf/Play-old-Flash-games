<div align="center">
<img src="header.svg" width="100%" alt="Flash Archive / Phase 13"/>
 
# Phase 13 // User Accounts

[![License](https://img.shields.io/badge/License-GPL--3.0--or--later-orange)](../../LICENSE)
[![Better Auth](https://img.shields.io/badge/Better%20Auth-1.7.30-333333)](https://better-auth.com/)
[![Database](https://img.shields.io/badge/Database-D1-orange)](https://developers.cloudflare.com/d1/)
</div>

Accounts are optional. Play stays local and anonymous. This draft adds an isolated account portal with email codes, profiles, a server-side library, session management and data export/deletion. No SWF, native save or hidden telemetry is sent to the account service.

## Architecture

```mermaid
flowchart LR
 P[Web Edition / Ruffle] <-->|Explicit JSON file| A[Account portal]
 D[Desktop Edition] -. Future explicit transfer .-> A
 A --> W[Worker / same origin API]
 W --> B[(D1)]
 W --> M[Local fictional inbox or Resend]
```

The phase 12 player permits same-origin networking. The account portal must never share that origin. No CORS, no embedded portal, no shared cookies, no authenticated postMessage bridge.

```mermaid
sequenceDiagram
 participant B as Browser
 participant W as Worker
 participant M as Email
 B->>W: Request code
 W->>M: Eight-digit OTP
 M-->>B: Code
 B->>W: Verify code
 W-->>B: HttpOnly session cookie
 B->>W: Read or update own library
```

```mermaid
erDiagram
 USER ||--o{ SESSION : owns
 USER ||--o{ ACCOUNT : owns
 USER ||--o| PROFILES : owns
 USER ||--o| LIBRARIES : owns
 VERIFICATION {
   string id PK
   string identifier
   string value
 }
 RATE_WINDOWS {
   string key PK
   int window
   int hits
 }
```

## Run locally

Node 22 (or supported newer LTS), npm, Git and Python for browser checks. From the repository root:

```sh
cd services/accounts
npm install
npm run migrate
npm run check
npm run build
```

Generate a random 32-byte secret in the ignored .dev.vars file. On Linux/macOS: `printf 'BETTER_AUTH_SECRET=%s\n' "$(openssl rand -hex 32)" > .dev.vars`. On Windows use Node crypto to generate a value and write it locally. Do not commit the file.

Terminal 1: `npm run mail`. Terminal 2: `npm run dev`. Open http://127.0.0.1:8787. Use an address such as player@example.test, request a code, and retrieve it at http://127.0.0.1:8026/mail?email=player%40example.test. Only fictional addresses are allowed. The inbox is not an authentication bypass and must never be exposed beyond loopback.

Run `npm test` against a fresh local database. For real browser captures install Python Playwright and Chromium, then run `python tests/browser.py`. CI captures are artifacts, not mockups. No screenshot or passing result is claimed until the workflow actually completes.

## Files

```text
services/accounts/
  src/auth.ts        Better Auth and email transport
  src/index.ts       API, ownership, rate limits
  src/library.ts     validation and canonical game IDs
  migrations/        versioned SQL
  public/            isolated bilingual portal
  tests/             local mail, API and browser checks
  wrangler.jsonc     local-only bindings
web/src/account-transfer.js
docs/ACCOUNTS_HANDOFF.md
docs/AUTHENTICATION.md
docs/PRIVACY.md
```

## What is supported

Email OTP, account creation on verified email, sign-out and revocation, private profiles, unique ASCII handles, Unicode display names, built-in avatar colors, preferences, favorites, optional imported recent-game history, JSON export and account deletion with a fresh session. Library changes use optimistic concurrency. Web Edition settings exports/imports an explicit JSON file; both copies remain independent. No automatic player-to-account synchronization or native save upload.

Read [security](../../docs/AUTHENTICATION.md), [privacy](../../docs/PRIVACY.md) and [technical handoff](../../docs/ACCOUNTS_HANDOFF.md) before considering deployment. The latter includes API behavior, configuration, costs and release gates. This is a development draft.

## Credits

Better Auth (MIT), Cloudflare Workers and D1, Ruffle and the Flash Archive contributors. Original code GPL-3.0-or-later. Dependencies retain their own licenses. See [third-party notices](../../THIRD_PARTY_NOTICES.md).

<div align="center"><sub>Developed by RufusTheDwarf / Published by Onlyrutsuu</sub></div>
