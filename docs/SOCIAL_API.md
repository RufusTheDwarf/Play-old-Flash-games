# Social API // v1

All paths begin with /api/v1/social. The existing Better Auth cookie session must be valid and email verified. Writes require exact account Origin, X-Archive-Request: 1 and application/json, with the existing 64 KiB body cap. No bearer tokens, CORS, user-supplied owner IDs or generic authentication endpoints. No cache. IDs returned to other users are random 128-bit public IDs, not session or internal IDs.

List responses use {items, next}; offset defaults to 0, maximum 500, page size 20, next is null at the end. Exact discovery yields at most one ordinary username or public ID match. Sort is a fixed allowlist; no arbitrary SQL. Lists are re-evaluated on every request, so concurrent changes may shift offset pagination. Refresh after changes.

| Method / path | Inputs | Access and effect |
|---|---|---|
| GET /preferences | none | Own settings, public ID, suspension flag and configured player origin |
| PUT /preferences | all six boolean flags and four scopes below | Own settings; enabling requires an account profile; disabling removes graph, shares, posts and presence |
| GET /search | q, offset | Exact normalized handle or 32 lower-case hex public ID; opted-in public profiles only; blocks both ways |
| GET /friends | kind=friends/incoming/outgoing, sort=username/display, offset | Own active relations; recent allowed presence only on friends |
| GET /profile | id | Existing contact or discoverable public target, no block; conditional field projection |
| POST /requests | target | Public discoverable target; no self; idempotent while existing pending/friends |
| PUT /requests | target, action=accept/decline/cancel/remove | Receiver accepts/declines, sender cancels, either friend removes; guarded pair |
| GET /blocks | offset | Own blocked public identifiers, no profile details |
| POST /blocks | target | Own block, removes pair atomically; intentionally no existence oracle for guessed IDs |
| DELETE /blocks | target | Own block only; does not restore relation |
| PUT /presence | status, game_id only for playing | Own explicit presence; invisible disables flag and clears all device heartbeats until opt-in again |
| GET /activity | own=0/1, offset | Own posts or current friends' discoveries published after friendship began; permission live |
| POST /activity | game_id | Own voluntary discovery; enabled and canonical approved game required |
| DELETE /activity | id optional | Own post or all own posts |
| GET /shares | sent=0/1, offset | Own active sent/received shares; current friendship and catalog approval required |
| POST /shares | target, game_id, kind=recommendation/invitation | Current friend; canonical approved game only, notification if enabled |
| DELETE /shares | id | Recipient dismisses or sender revokes; notification cascades |
| GET /notifications | offset | Own authorized, nonexpired notification items |
| PUT /notifications | id | Mark own notification read |
| DELETE /notifications | id | Delete own notification |
| POST /reports | target or share_id, reason | Visible profile or own incoming authorized share; private structured report |

Preference booleans: enabled, discoverable, presence_enabled, activity_enabled, notify_requests, notify_shares. Scopes: profile_scope, favorites_scope, recent_scope, friends_scope are private/friends/public. Public additionally requires phase 13 profile visibility public. Mutual friends list never reveals new third-party identities. Recent games require phase 13 historyEnabled. Presence and activity are friends-only. No session data, email, private file name, raw IP, system path or detailed device data appears in peer responses.

Responses: 200 result or {ok:true}, 400 invalid input/page/action, 401 unauthenticated, 403 origin or social disabled, 404 unavailable (not distinguishing privacy, block, missing ID or invalid transition), 409 policy/cooldown/profile prerequisite, 429 rate limit, 503 unavailable. Delete and mark-read are idempotent, including another user's unknown ID; they never mutate that person's row. Unsupported routes return 404.

Limits: 10 searches/min/account, 60 other reads/min, 30 writes/min, inherited write quota; 30 friend/share POST attempts/day, 10 report attempts/day, 200 pending/friend edges/account, 500 blocks/account. Pair request cooldown 24h; same sender/recipient/kind/game share cooldown 24h even after dismissal. Discovery cap 20/day and same game at most once/hour. 500 active incoming shares and 500 retained notifications/account. Older notification rows may be pruned; pending requests and active shares remain separately accessible. Presence at most one unchanged write/min, expires in 5 min. Fixed windows permit boundary bursts. D1 quotas also apply. Before production verify global abuse limits and Turnstile from phase 13, query plans and distributed rate limits.

Notifications are generated inside SQL triggers, not separate best-effort writes. No generic endpoint for reading reports or changing suspension. The client does not establish authorization. All share links are constructed from the configured validated player origin and canonical game ID. They are game links, not session or invitation tokens. Deleting an invitation revokes the in-app record; it cannot revoke access to a public game or a copied public URL. No multiplayer claim.
