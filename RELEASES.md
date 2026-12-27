# Releases and versioning

Semantic Versioning: MAJOR for incompatible changes (including database migrations that cannot be rolled back), MINOR for backward-compatible features, PATCH for fixes. Pre-1.0 releases use `v0.x.y`.

No release is created merely because a PR merged. A release requires: accepted and tested sprint acceptance criteria, green tests, no exposed secrets, verified README claims and licenses, migration/rollback notes, and operator backup/restore instructions.

## Unreleased

- Repository bootstrap: license, agent/contributing/security/sprint/backlog/release documentation.
- Analysis engine (task branch, not pushed): Storage Lens CSV and lifecycle JSON import with validation, four advisory checks with overlap-safe totals, credential-free CLI demo, 28 unit tests.

## Planned

- `v0.1.0`: Sprint 0 and Sprint 1 (secure foundation, imports, validation).
- `v0.2.0`: Sprint 2 and Sprint 3 (four checks, dashboard, reports).
- `v0.3.0`: Sprint 4 (optional read-only Boto3 collector, deployment verification).
