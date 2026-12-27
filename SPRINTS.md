# Sprint plan — S3 Cost Doctor MVP

**Vision:** A free, open-source, self-hostable tool that helps small businesses and MSPs find evidence-backed S3 storage cost issues, without touching AWS unless explicitly authorized.

Sprints run sequentially. Each sprint records goal, deliverables, acceptance and outcome. Recommendations are advisory only.

## Sprint 0 — Secure application foundation

**Goal:** Runnable web app with PostgreSQL, database-backed accounts, one-time browser owner setup, closed registration, roles, delegated administration and branding settings.

**Deliverables**
- Framework choice documented (Django or Flask) with the correct Vercel Python entry point and a supported Python version pinned.
- Migrations and `.env.example` (infrastructure variables only: database URL, secret key, allowed hosts).
- Browser owner setup shown automatically on an uninitialized install; no setup token; closes atomically.
- Login/logout, revocable sessions, password hashing via framework, no default credentials.
- Roles: Owner, Administrator, Analyst, Read-only; server-side enforcement; Owner can delegate administrative permissions.
- Admin GUI for users, roles, workspace settings and branding (name, logo, colors, contact, report branding) without redeploying.
- Multi-workspace isolation enforced on every query.
- Footer credit to Mad Mallard Solutions and applicable licenses; not in header.

**Acceptance**
- Tests cover: fresh setup, repeated and concurrent setup attempts (second attempt rejected), login/logout, session revocation, permission denial per role, cross-workspace access denial, settings persistence, restart and upgrade with existing data.
- Fresh PostgreSQL setup works from documented commands.

## Sprint 1 — Import-first data collection

**Goal:** Users import data without AWS credentials.

**Deliverables**
- Storage Lens CSV parser (metric/bucket/class/region fields) with versioned column mapping.
- Lifecycle configuration JSON parser (official AWS `LifecycleConfiguration` schema).
- Optional usage and pricing inputs with explicit units and source labels.
- Validation: empty, invalid, partial and success states; unavailable fields labeled, never silently zero.
- Import provenance (file name, hash, row count, rejected rows) stored per workspace.

**Acceptance**
- Credential-free demo imports sample Storage Lens and lifecycle files on a fresh database.
- Parser tests cover valid, malformed, missing-column, unit-mismatch and oversized inputs.

## Sprint 2 — Analysis engine and four checks

**Goal:** Evidence-backed findings with estimates kept separate from measurements.

**Deliverables**
- Incomplete multipart upload storage check.
- Noncurrent object-version storage check.
- Lifecycle policy presence and applicable rule coverage check.
- Storage distribution across buckets and storage classes.
- Each finding: severity, evidence (source row/field), recommendation (advisory), estimated impact with method, assumptions, confidence.
- Overlap handling so the same bytes are not counted by more than one finding.

**Acceptance**
- Unit tests for each check with fixtures, including an overlap fixture proving no double-counting.
- Every estimate states its assumptions; measured and estimated values are visibly distinct.
- Official AWS documentation links recorded for each check.

## Sprint 3 — Dashboard, reports and visualization

**Goal:** Customer-facing results.

**Deliverables**
- Dashboard with Plotly charts (storage by bucket/class, findings by severity).
- Branded HTML and downloadable report per workspace.
- Empty, partial and success states everywhere.

**Acceptance**
- Report tests verify workspace branding and absence of other workspaces' data.
- Desktop and mobile layout checked; charts have text alternatives.

## Sprint 4 — Optional read-only collector and deployment

**Goal:** Optional live collection and documented deployment.

**Deliverables**
- Boto3 read-only collector, disabled by default, using temporary credentials or an explicitly authorized read-only role. Only list/get/head calls (S3 has no describe API); no write permissions required or requested.
- Credentials never persisted or logged.
- Deployment docs for local PostgreSQL, Neon and Supabase; verified Vercel entry point.

**Acceptance**
- Tests show the collector is off by default and that it issues no mutating API calls (mocked client assertion).
- Deployment steps verified from a clean database; unverified platforms labeled untested.

## Out of scope for MVP

Automatic lifecycle changes, object deletion, AWS resource creation, paid Storage Lens enablement, multi-cloud support, billing integrations.
