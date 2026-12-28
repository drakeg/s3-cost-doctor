# Contributing

Open an issue describing the change, benefit, risk and acceptance criteria before large work. Work from the current `main` branch in a task branch.

## Workflow

1. Branch from `main` (`git switch -c <task-branch> origin/main`).
2. Use small commits, preferably Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
3. Add or update tests and documentation for behavior changes.
4. Run the test command documented in README (added in Sprint 0) and record the exact output in the PR.
5. Open a PR with linked issue, sprint, impact, test evidence, migration notes, rollback and security considerations.

## Definition of Ready

An item has an owner, user rationale, boundaries, dependencies, acceptance criteria and a scope that fits one sprint.

## Definition of Done

Acceptance criteria met; tests and security checks pass; docs updated; licenses and notices verified; no secrets committed; release impact recorded in [RELEASES.md](RELEASES.md); [SPRINTS.md](SPRINTS.md) and [BACKLOG.md](BACKLOG.md) updated.

## Portability and branding

Customers must be able to install independently with their own PostgreSQL (local, Neon or Supabase) and configuration. Mad Mallard Solutions credit appears in the footer and license notices only.
