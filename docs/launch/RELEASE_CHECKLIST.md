# Release checklist

Status: NO-GO. No item is complete solely because documentation exists. For every checked item record commit, environment, date, evidence URL or local hash, reviewer and outcome. Use PASS, FAIL, BLOCKED or NOT TESTED. An excluded component needs an explicit scope decision and proof it cannot be enabled accidentally.

- [ ] Phase 15 validated at final commit.
- [ ] Release scope and version approved.
- [ ] Repeatable builds and independent clean build comparison (explain any nondeterminism).
- [ ] Actual packages inspected and tested; final SHA-256 verified.
- [ ] Signing policy approved and implemented; certificate and timestamp verified.
- [ ] Catalog schema, asset bytes, URLs, sizes and digests verified.
- [ ] Rights evidence for every distributed game, image, audio and source archive.
- [ ] Historical Bloons and other unverified assets reviewed; no unauthorized republication.
- [ ] Root README reflects actual scope; no unavailable downloads.
- [ ] Player documentation verified in English and French.
- [ ] Contributor build and test instructions verified.
- [ ] Private security reporting and rights contact tested.
- [ ] Issue forms, internal links, SVG and PR template validated.
- [ ] Actual release notes, known issues and support matrix reviewed.
- [ ] Media kit reviewed; authentic captures only.
- [ ] SBOM and third-party notices reconciled with final binaries.
- [ ] Windows standard-user tests, save recovery, upgrades and uninstall passed.
- [ ] Linux/Web acceptance passed if included.
- [ ] Accounts/friends disabled or fully validated.
- [ ] Staging, privacy, quotas and secrets verified if deployed.
- [ ] Backup restore and rollback exercised.
- [ ] Costs approved; no unapproved billing.
- [ ] Maintainer explicitly authorizes merge, tag/release, deployment and announcements separately.

## Evidence record
| Gate | State | Evidence | Reviewer |
| --- | --- | --- | --- |
| Phase 15 final acceptance | BLOCKED | [PR 14](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/14) | Pending |
| Windows signing | BLOCKED | No verified final signature | Pending |
| Cloudflare production | NOT TESTED | Not provisioned by this phase | Pending |
| Other gates | NOT TESTED | See phase 15 handoff | Pending |
