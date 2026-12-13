<div align="center">
<img src="header.svg" alt="Flash Archive Web Edition" width="100%"/>

# Phase 12 // Web Edition

[![License](https://img.shields.io/badge/License-GPL--3.0--or--later-orange)](../LICENSE)
[![Ruffle](https://img.shields.io/badge/Ruffle-0.8.0-red)](https://github.com/ruffle-rs/ruffle/releases/tag/v0.8.0)
[![Hosting](https://img.shields.io/badge/Hosting-Cloudflare%20Pages-orange)](https://developers.cloudflare.com/pages/)

</div>

Play approved Flash Archive titles in a modern browser or open a personal SWF without uploading it. This edition does not depend on the desktop launcher. No accounts, advertising or tracking.

## 01 // Collection and architecture

```mermaid
flowchart LR
  C[Canonical catalog] --> B[Verified build]
  R[Stable release assets] --> B
  E[Pinned Ruffle Web] --> B
  B --> P[Static Pages site]
  P --> L[Browser player]
  F[Personal SWF] --> L
  L --> S[Browser storage]
```

The build reads catalog/games.json and the existing root validator. It verifies authorized, versioned GitHub assets against the release inventory, exact byte length and SHA-256. The browser checks movie bytes again before playback. No review queue or legacy archive SWFs are copied. Web availability describes a verified asset, not full gameplay compatibility. Phase 11 games are unpublished and not added to the public collection.

## 02 // Run locally

Python 3.12 and the existing catalog validator dependencies (pinned to the desktop versions), plus network access to GitHub are required for the build. From the repository root:

```sh
python -m pip install -r web/requirements-build.txt
python web/build.py
python web/serve.py
```

Open http://127.0.0.1:8080. The local server sends the same security policy as Pages. Do not open index.html via file://.

## 03 // Files

```text
web/
  build.py
  serve.py
  requirements-build.txt
  src/
    index.html
    style.css
    app.js
    model.js
    player.js
    storage.js
    _headers
    404.html
  tests/smoke.py
  dist/                 generated, ignored
```

## 04 // Cloudflare Pages

Use the repository root, build command `python -m pip install -r web/requirements-build.txt && python web/build.py`, output directory `web/dist`. Set PYTHON_VERSION to 3.12 if necessary. No account ID, secret, Worker or database is required. Routes use URL fragments, so direct game links work without rewrite rules. A 404 page handles unknown server paths. Each asset must fit the 25 MiB Pages limit. Ruffle is self-hosted with its upstream notices. The archive version, asset ID, byte count and SHA-256 are pinned. Do not deploy a draft branch without approval. Rebuild when approved catalog metadata changes; removal requires a new deployment and review of previous accessible deployments.

## 05 // Storage and compatibility

English and French navigation, local favorites, recent play history, theme and quality preferences. Ruffle controls native SharedObject storage; no cross-edition save export, universal snapshots, synchronization or automatic whole-library cache. Browser data can be cleared or evicted. Personal SWFs are read in memory only. The Ruffle 0.8.0 networking mode none is not implemented. Internal mode and CSP limit interactions and external network access, but same-origin requests are possible. Only open trusted local files. Network-dependent games may fail. Native Ruffle menu settings are separate from site preferences.

## 06 // Validation

The GitHub Actions workflow builds the site and runs real Ruffle smoke tests on Chromium, Firefox and WebKit. Captures are uploaded as workflow artifacts. The [successful run 49161026697](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49161026697) on commit e3d86776 passed Chromium, Firefox and WebKit, including canonical catalog validation, three model tests, real Ruffle playback loading, local SWF loading, favorites/history persistence, French navigation and responsive layout. Full gameplay and native SharedObject persistence have not been verified. The initial failures were corrected: unavailable Playwright pin and missing packaging dependency. Check the latest CI after further changes. No Lighthouse score has been measured.

### Browser captures

Actual browser screenshots (not mockups) from that run: [Chromium gallery](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49161026697/artifacts/16695352862), [Firefox gallery](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49161026697/artifacts/16695836388). The Chromium capture shows the Ruffle headless hardware acceleration warning. Artifacts have limited retention; new captures are produced on each run.

## 07 // Credits

Ruffle contributors, Flash Archive game creators and preservation communities. Original site code is GPL-3.0-or-later; upstream components and game assets keep their original licenses. See [third-party notices](../THIRD_PARTY_NOTICES.md).

<div align="center"><sub>Flash Archive / Developed by RufusTheDwarf / Published by Onlyrutsuu</sub></div>
