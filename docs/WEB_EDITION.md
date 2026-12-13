# Web Edition // Codex handoff

Base: main 797aef92326566840686358e929d3ce76af64cbf. PRs #3 through #10 are independent open drafts, not merged. PR #2 was closed unmerged. No earlier phase is imported here. The main catalog has schema 2 and two approved originals. Phase 11 contains six unpublished Haxe games and a non-public build record; do not use that record as a public manifest.

## Decisions

Static ES modules and Python build, no Node dependency or Worker. Canonical catalog schema and desktop validation reused. Build uses release tag and matching asset identity, restricted HTTPS redirects, SHA-256 and size checks; external distributions are descriptive only. Generated availability is a derived index, not a second catalog. No remote asset URL passed into Ruffle. The upstream Ruffle 0.8.0 web archive is selected by exact version and verified against the release API digest; pin the independently reviewed digest in source before production. Archive paths, expanded size and Pages asset sizes are bounded.

Browser URL fragments use canonical IDs. Safe text nodes render metadata; no raw HTML injection. CSP limits connections to the same origin, Ruffle disables script access and external URL navigation; internal mode blocks browser interaction APIs. The v0.8.0 source explicitly states that allowNetworking none is not implemented. Same-origin network requests may still occur; do not claim full network denial or absolute local-file privacy against a malicious movie. Only open trusted local SWFs until isolation has been validated. These protections are not a proof of isolation against emulator vulnerabilities. Before a public release, assess a dedicated isolated player origin, malicious SWFs, network requests, resource exhaustion and decompression. Review CSP with actual WASM and browser engines. Local file bytes are never uploaded by the app.

Local state is separated into storage.js with a versioned key, not a profile service. Future accounts and friends can use IDs without changing the catalog or requiring login. Ruffle's native saves are separate. No phase 13 code. Build dependencies match the non-GUI pins in launcher/requirements.txt.

## Acceptance and remaining work

Initial CI run 49160887810 failed before build: Python Playwright 1.51.1 does not exist in the available package index. Corrected to 1.65.3, which the CI index lists. Review subsequent run results.

Run root validation and launcher regression tests separately; run web/build.py and web/serve.py, install Playwright and run web/tests/smoke.py with BROWSER set to chromium/firefox/webkit. Inspect actual screenshot artifacts and errors, verify real controls and gameplay progression (the smoke checks load, not full completion). Test native saves and reset behavior, keyboard focus, local malicious inputs, checksum mismatch, strict network denial and mobile input. Verify Ruffle's precise save export APIs before implementing export. Consider optional bounded per-game offline cache and IndexedDB only after cache invalidation, runtime versioning and removal policy are designed. No PWA or offline promise in this initial implementation. Measure Lighthouse on a real Pages preview; do not invent measurements.

GitHub API asset inventory may be paginated for future large collections; current build fails closed when an asset is missing from the tag response. New external sources require explicit review and a bounded build adapter. No browser CORS workaround or proxy. Verify the upstream archive license texts in dist/ruffle and retain them. Publish corresponding project and game source with any actual deployment. Check the 25 MiB limit and review cache invalidation/removal of older deployments. See web/README.md for build steps. No merge, release or deployment authorized. Final integration only with approved squash-and-merge and verification of resulting commit signature.

Official references: https://github.com/ruffle-rs/ruffle/tree/v0.8.0 ; https://ruffle.rs/js-docs/master/ ; https://developers.cloudflare.com/pages/platform/limits/ ; https://developers.cloudflare.com/pages/configuration/headers/ .
