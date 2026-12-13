<div align="center">

<img src="art/friends-header.svg" alt="Flash Archive / Phase 14 Friends System" width="100%"/>

# Phase 14 // Friends System

[![License](https://img.shields.io/badge/License-GPL--3.0--or--later-orange)](../LICENSE)
[![Storage](https://img.shields.io/badge/Database-Cloudflare%20D1-333333)](https://developers.cloudflare.com/d1/)
[![CI](https://img.shields.io/github/actions/workflow/status/RufusTheDwarf/Play-old-Flash-games/friends-system.yml?branch=phase-14-friends-system&label=Local%20validation)](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/workflows/friends-system.yml)

</div>

## 01 // Purpose

Flash Archive remains a game preservation project. An account is optional, and its social features are disabled until the account owner enables them. The Friends System adds a way to discover existing players, exchange game recommendations and invitations, and voluntarily share activity without turning the archive into a public social network.

The portal lives on the isolated account origin introduced in phase 13. It is not embedded in the player. Games, personal SWFs and Desktop Edition do not depend on the community service.

## 02 // Features

| Area | Implementation |
|---|---|
| Discovery | Exact username or opaque public identifier; opt-in directory, no email lookup |
| Relationships | Incoming/outgoing requests, explicit acceptance, decline, cancellation, removal |
| Blocking | Removes existing relationships and shares, prevents discovery and future interactions in both directions |
| Profiles | Independently scoped biography, favorites, recent games, favorite Originals and mutual friends |
| Presence | Optional declared online, away, busy and playing; invisible disables sharing across devices |
| Game sharing | Recommendations and revocable invitations for approved catalog games only |
| Activity | Explicit discoveries, no retrospective publication, deletion and expiration |
| Notifications | Request, acceptance, recommendation and invitation; read, delete, category settings |
| Moderation | Structured reports, local operator suspension and audit events |
| Interface | English and French, responsive controls and manual refresh |

Social settings are private by default. Existing contacts see minimal identity fields needed for a relationship. Public discovery requires both the existing account public-profile permission and the social opt-in. A contact list never exposes strangers through someone else's profile; only mutual contacts can be shown.

Playing is a self-declared status, not proof of a running game. No messages, comments, unapproved files, multiplayer sessions or inferred scores are provided.

## 03 // Architecture

```mermaid
flowchart LR
  W[Web / Ruffle origin] -->|Explicit link or JSON| P[Account origin]
  D[Desktop Edition] -. Browser system / future .-> P
  P --> A[Existing Better Auth session]
  A --> S[Worker social routes]
  S --> Q[(D1 primary)]
  Q --> T[Constraints and triggers]
  Q --> C[Scheduled cleanup]
```

```mermaid
stateDiagram-v2
  [*] --> None
  None --> Pending: Request
  Pending --> Friends: Receiver accepts
  Pending --> None: Cancel / decline / expire
  Friends --> None: Either removes
  None --> Blocked: Block
  Pending --> Blocked: Block
  Friends --> Blocked: Block
  Blocked --> None: Unblock
```

Crossed requests retain the first pending request. They never implicitly grant permission. Acceptance is explicit. One sorted pair represents a mutual relationship; a block takes priority.

```mermaid
erDiagram
  USER ||--o| SOCIAL_PREFERENCES : configures
  USER ||--o{ SOCIAL_RELATIONS : participates
  USER ||--o{ SOCIAL_BLOCKS : owns
  USER ||--o| SOCIAL_PRESENCE : declares
  USER ||--o{ SOCIAL_ACTIVITY : publishes
  USER ||--o{ SOCIAL_SHARES : sends_receives
  USER ||--o{ SOCIAL_NOTIFICATIONS : receives
  USER ||--o{ SOCIAL_REPORTS : submits
  SOCIAL_SHARES ||--o{ SOCIAL_NOTIFICATIONS : creates
  USER ||--o{ SOCIAL_MODERATION_EVENTS : target
  USER ||--o{ SOCIAL_COOLDOWNS : pair
  USER ||--o{ SOCIAL_SHARE_COOLDOWNS : pair
```

## 04 // Local development

Node 22, npm, Python 3.12 for Playwright. Use a disposable local database. The phase 13 lockfile is retained; there are no new npm dependencies.

```sh
git switch phase-14-friends-system
cd services/accounts
npm ci
npm run migrate
npm run check
npm run build
node --test tests/social.test.mjs
```

Create a local secret in the ignored .dev.vars file, following [the account README](../services/accounts/README.md). Start the fictional inbox and Worker in separate terminals with `npm run mail` and `npm run dev`. Open http://127.0.0.1:8787. Use .test email addresses only.

Once signed in, set a username and display name. Choose Friends, enable social features, and configure privacy. For two test users to discover each other, enable exact search and public biography scope and set public profile permission in Account settings. Send a request from one browser context and accept from the other. Recommendations and invitations appear in Game sharing and, if enabled, Notifications.

To test the actual HTTP and browser flows after local OTP works:

```sh
node --test tests/api.test.mjs
node tests/social-http.mjs
python tests/browser.py
python tests/social-browser.py
```

Use Python Playwright 1.65.3 and Chromium as in CI. The worker API is not reachable from the Ruffle origin.

## 05 // Files

```text
services/accounts/
  migrations/
    0003_social.sql
  src/
    social.ts
    index.ts
    auth.ts
  public/
    social.js
    app.js
    style.css
  tests/
    social.test.mjs
    social-http.mjs
    social-browser.py
  package-lock.json
docs/
  FRIENDS_SYSTEM.md
  SOCIAL_API.md
  SOCIAL_PRIVACY.md
  SOCIAL_HANDOFF.md
  art/friends-header.svg
.github/workflows/friends-system.yml
```

## 06 // Validation

The [first social workflow](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49164990911) passed locked dependency installation, dependency audit, TypeScript, dry-run build, frontend syntax, both local D1 migration runs and the direct social service test suite. That suite exercises a SQLite-backed D1-shaped adapter with fictional actors; it is not a substitute for actual authenticated Worker or browser tests. See the latest branch run before relying on the result.

The inherited phase 13 OTP inbox retrieval failure is a release blocker. A separate signed-fixture job uses Better Auth's documented test utilities with a disposable local D1 database. It can exercise the unmodified production Worker authentication middleware and real Chromium UI without claiming that OTP delivery works. The fixture generator is never bundled into the Worker or exposed as a route. The separate authenticated job is deliberately not marked optional. Browser capture files are produced by actual Playwright sessions only when authentication succeeds. No fabricated screenshots are included. See [workflow runs and captures](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/workflows/friends-system.yml).



Validation evidence: [run 49165115937](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49165115937) passed seven direct service tests and Chromium, Firefox and WebKit regressions. [Run 49165744113](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49165744113) passed signed-fixture HTTP integration and the complete Playwright social flow; its social typecheck failed on the newly expanded export, fixed by commit 3dbb4ac. Firefox also hit a GitHub API 403 while downloading upstream Ruffle. [Run 49165925254](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49165925254) passed the social job after that correction (locked install, dependency audit, TypeScript, bundle, syntax, migrations twice and direct suite). The independent OTP job remains a release gate.

## Browser captures

Actual Chromium screenshots from the successful signed-fixture integration at f1d0244, with fictitious accounts only. [Download the six-image gallery](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49165744113/artifacts/16697018608) (GitHub Actions artifact, expires March 13, 2027). Re-run the workflow to regenerate after expiration.

| Screen | File |
|---|---|
| Social settings | friends-settings.png |
| Find friends | friends-search.png |
| Incoming request | friends-request.png |
| Friends and game sharing | friends-list.png |
| Notifications | friends-notifications.png |
| French mobile view | friends-fr-mobile.png |

These captures verify the running application with signed fixture sessions, not the inherited OTP delivery path.

## 07 // Security and cost

All social routes reuse the session and CSRF middleware. D1 uses bound queries, sorted pairs, foreign keys, guarded writes and live authorization. No WebSocket or Durable Object is needed. Presence expires after five minutes; a visible portal may send one heartbeat every two minutes, after explicit activation. No background notifications or emails are sent.

See [API contract](SOCIAL_API.md), [privacy and moderation](SOCIAL_PRIVACY.md) and [handoff, estimated costs and integration order](SOCIAL_HANDOFF.md). Do not enable the service in production until the release gates are met.

## Credits

Flash Archive contributors, independent Flash developers, Ruffle and Better Auth maintainers. The project is GPL-3.0-or-later; external dependencies retain their own licenses.

<div align="center"><sub>Developed by RufusTheDwarf / Published by Onlyrutsuu</sub></div>
