# Incident response

Monitor aggregated availability, catalog sync failures, download errors, API latency/error rates, migration failures, quota usage and CI failures. Start with GitHub Actions status and provider dashboards, not player tracking. Record baseline first; use proposed thresholds: repeated failed health checks, sustained 5xx above 2% over 10 minutes with meaningful sample volume, and 80% quota. Avoid storing personal identifiers, SWF filenames from private libraries or session contents.

1. Identify component, affected versions, onset, evidence and impact. Assign an incident ID and owner.
2. Contain: disable optional API or downloads, revoke exposed secrets, preserve evidence privately. Avoid destructive actions on user profiles.
3. Fix and test on isolated data, review diff and security regression. Coordinate disclosure if applicable.
4. Restore approved previous build or corrected build, verify catalog version monotonicity, compatibility and data integrity; restore DB only after reviewing data-loss window.
5. Document cause, chronology, actions, customer impact, follow-up and owner. Publish a minimal non-sensitive advisory when appropriate.

Do not expose vulnerabilities or credentials in public issues. No continuous monitoring or response SLA is claimed.
