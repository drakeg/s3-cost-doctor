# Security

Report suspected vulnerabilities privately rather than in a public issue: use GitHub's private vulnerability reporting for this repository (Security tab, "Report a vulnerability"), or contact the repository owner @drakeg through a private GitHub message. Maintainers should enable private vulnerability reporting before the first release. Do not include AWS credentials, customer bucket data or database contents in reports.

The application must never store AWS secret keys in the database, log credentials, or ship default administrator credentials. The optional collector (Sprint 4) is read-only and disabled by default.
