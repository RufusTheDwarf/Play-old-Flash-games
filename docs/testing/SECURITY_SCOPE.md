# Security testing scope

Read the [security policy](../../SECURITY.md) first.

In scope: public Flash Archive source review at an exact commit; your own local installation, disposable VM, synthetic local library, save fixtures and dependency review. Areas of interest include download and update trust, digest verification, file/path validation, temporary files, save backup/restore, runtime process boundaries and privacy. Test standard-user behavior and use non-destructive regression fixtures. Keep samples private when they contain exploit material.

Out of scope: GitHub or other providers' infrastructure, upstream Ruffle services, real users, production accounts, third-party services, denial-of-service, social engineering, credential collection, unauthorized content or data access. Upstream-only findings should follow that project's disclosure policy. Do not test future online features on deployed services without separate written authorization.

Stop if unexpected access to another person's data, remote infrastructure or uncontrolled execution occurs. Preserve minimal redacted evidence and report privately. Do not collect more data to prove impact.

Report through [private vulnerability reporting](https://github.com/RufusTheDwarf/Play-old-Flash-games/security/advisories/new). This is a voluntary vulnerability disclosure program, not a paid bounty. No permission to breach third-party terms or laws is implied.
