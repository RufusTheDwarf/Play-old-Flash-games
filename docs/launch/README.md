<div align="center">
<img src="header.svg" width="100%" alt="Flash Archive, Phase 16: Public Launch and Community Development"/>
<br>

# Phase 16 // Public Launch & Community Development

![Status: planning](https://img.shields.io/badge/STATUS-NO_GO-8D1010?style=flat-square)
[![License](https://img.shields.io/badge/LICENSE-GPL_3.0_or_later-FFB703?style=flat-square)](../../LICENSE)

</div>

## 01 / Purpose

Flash Archive preserves the history of Flash games, makes compatible games accessible without Adobe Flash Player and supports the creation of new games using historical technologies. The launcher is independent open source software. Ruffle provides the emulation technology; its contributors deserve credit. Preservation does not confer redistribution rights.

## 02 / Editions

| Name | Scope | Launch status |
| --- | --- | --- |
| Flash Archive | Project identity | Public repository |
| Desktop Edition | Local library and Ruffle playback | Integration pending |
| Web Edition | Browser discovery and playback | Not integrated |
| Flash Archive Originals | Original games | Two historical catalog entries; later work pending |
| Flash Archive Catalog | Reviewed metadata and authorized downloads | Historical 0.1.1; final audit pending |
| Flash Archive Community | Contributions, optional social features | Documentation prepared; accounts and friends blocked |
| Flash Archive Labs | Rust and universal save research | Experimental only |

No legal entity, partnership or team membership is implied. Developer: RufusTheDwarf. Publisher metadata: Onlyrutsuu.

## 03 / Launch sequence

```mermaid
flowchart LR
    A[Phase 15 integration] --> B[Scope acceptance]
    B --> C[Rights and security audit]
    C --> D[Build and signing]
    D --> E[Maintainer approval]
    E --> F[Authorized publication]
```

Read the [launch plan](LAUNCH_PLAN.md), [release checklist](RELEASE_CHECKLIST.md), [signing policy](SIGNING.md) and [release notes draft](RELEASE_NOTES.md). Nothing here authorizes a release.

## 04 / Documentation

| Reader | Start here |
| --- | --- |
| Players | [Getting started](../guides/GETTING_STARTED.md), [troubleshooting](../guides/TROUBLESHOOTING.md) |
| Contributors | [Contributing](../../CONTRIBUTING.md), [catalog](../guides/CATALOG_CONTRIBUTION.md), [compatibility](../guides/COMPATIBILITY_TESTING.md) |
| Maintainers | [Governance](GOVERNANCE.md), [operations](CLOUDFLARE.md), [incidents](INCIDENT_RESPONSE.md), [maintenance](MAINTENANCE.md), [preservation](PRESERVATION.md) |
| Community | [Community](COMMUNITY.md), [conduct](../../CODE_OF_CONDUCT.md), [creator permissions](CREATOR_PERMISSIONS.md) |
| Communication | [Channel drafts](COMMUNICATION.md), [media kit](MEDIA_KIT.md), [video](VIDEO_SCRIPT.md) |
| Future work | [Labs and roadmap](ROADMAP.md) |
| Codex | [Handoff](CODEX_HANDOFF.md) |

## 05 / Historical screenshots

<img src="../screenshots/launcher.png" width="85%" alt="Historical Desktop Edition launcher screenshot"/>

This is a repository screenshot from earlier work, not evidence of final integrated acceptance. Replace or supplement it with real captures from the exact release candidate only after testing.

## 06 / Current decision

NO-GO for a new public launcher release. See the [phase 15 handoff](../PHASE_15_HANDOFF.md) and the launch checklist for missing evidence. Preserve the historical archive and review unverified rights before distributing any sources or assets.

<div align="center">
<img src="../art/footer.svg" width="100%" alt="Flash Archive footer"/>
<br>
Developed by RufusTheDwarf / Onlyrutsuu. Thanks to original Flash creators, Ruffle contributors and preservation communities.
</div>
