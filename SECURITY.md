# Security

Report suspected vulnerabilities privately to the maintainers rather than in a public issue. Do not include AWS credentials, customer bucket data or database contents in reports.

The application must never store AWS secret keys in the database, log credentials, or ship default administrator credentials. The optional collector (Sprint 4) is read-only and disabled by default.
