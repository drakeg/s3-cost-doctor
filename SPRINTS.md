# Sprint plan

## Sprint 0 — Repository foundation
Adopt central standards, validate badges and documents, establish CI. Acceptance: local audit and tests pass; PR checks pass before merge.

## Sprint 1 — Local S3 cost analysis MVP
Build a read-only CLI for customer-provided S3 inventory and billing exports. Validate inputs, explain cost drivers and produce actionable estimates with assumptions. Acceptance: synthetic fixtures, deterministic calculations, safe handling of malformed inputs, no AWS writes or credentials required, documented limitations.

## Sprint 2 — Pilot delivery
Package repeatable local execution and a customer-ready report. Verify installation and end-to-end sample workflow. Evaluate pricing and customer demand in parallel, without gating development.
