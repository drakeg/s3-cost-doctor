# S3 Cost Doctor

<!-- madmallard-badges:start -->
[![standards](https://github.com/drakeg/s3-cost-doctor/actions/workflows/standards.yml/badge.svg)](https://github.com/drakeg/s3-cost-doctor/actions/workflows/standards.yml) [![License](https://img.shields.io/github/license/drakeg/s3-cost-doctor)](https://github.com/drakeg/s3-cost-doctor/blob/HEAD/LICENSE) [![Issues](https://img.shields.io/github/issues/drakeg/s3-cost-doctor)](https://github.com/drakeg/s3-cost-doctor/issues) [![Pull requests](https://img.shields.io/github/issues-pr/drakeg/s3-cost-doctor)](https://github.com/drakeg/s3-cost-doctor/pulls)
<!-- madmallard-badges:end -->

Open-source, advisory AWS S3 storage cost analysis for small businesses and managed service providers. It reads files you export yourself and never needs AWS credentials for the demo. It does not create AWS resources, change lifecycle rules, enable paid Storage Lens, or delete objects.

**Status:** analysis engine and import validation implemented (Sprint 1–2 core). The web application (Sprint 0 accounts, roles, branding), dashboard/reports (Sprint 3) and optional Boto3 collector (Sprint 4) are **not yet built**. See [SPRINTS.md](SPRINTS.md) and [BACKLOG.md](BACKLOG.md).

## Requirements

- Python 3.13 (standard library only; no third-party packages for the engine yet)

## Test command

```sh
python3 -m unittest discover -s tests -t . -v
```

## Credential-free demo

```sh
python3 -m s3cd \
  --lens examples/storage_lens_sample.csv \
  --lifecycle demo-media=examples/lifecycle_demo_media.json \
  --lifecycle demo-backups=examples/lifecycle_demo_backups.json \
  --rate STANDARD=0.023 --rate GLACIER=0.004 --rate STANDARD_IA=0.0125
```

The output is JSON with import provenance (SHA-256, row counts, rejected rows), findings, and a deduplicated summary. Sample files are synthetic.

## Measured versus estimated

- Measured: bytes from accepted Storage Lens rows.
- Estimated: USD per month, only when you supply a rate per storage class. Without a rate the USD value is `null` and a caveat is shown. Missing inputs are never treated as zero.
- Overlap: totals count each (bucket, metric, storage class) once across findings.

See [docs/checks.md](docs/checks.md) for check definitions, thresholds and AWS documentation links.

## License

MIT. See [LICENSE](LICENSE). Mad Mallard Solutions credit appears in the web footer only (not yet implemented).
