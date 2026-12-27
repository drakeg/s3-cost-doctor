# Agent guidance

S3 Cost Doctor is an advisory AWS S3 storage cost assessment tool. Agents working here must:

- Work on a task branch from `main`; never push directly to `main`; open PRs only after the owner's independent review gate is satisfied.
- Keep recommendations advisory. Never create AWS resources, modify lifecycle rules, enable paid Storage Lens, or delete objects.
- Never commit credentials, AWS keys, database URLs, session secrets, or customer data. Use `.env.example` for variable names only.
- Label measured quantities versus estimates; expose assumptions, confidence and evidence.
- Follow [SPRINTS.md](SPRINTS.md) acceptance criteria and record exact test commands and results.
- Use free/open-source dependencies with pinned versions and retained license notices. No paid services.
- Keep Mad Mallard Solutions attribution in the footer only, never in the customer-facing header.
