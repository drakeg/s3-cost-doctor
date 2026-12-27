# Checks, thresholds and sources

All findings are advisory. Severity is set by bytes only in this version.

| Check | Input | Measured | Severity rule | Official AWS documentation |
| --- | --- | --- | --- | --- |
| Incomplete multipart upload storage | Storage Lens `IncompleteMultipartUploadStorageBytes` | bytes per bucket and class | high ≥ 100 GiB, medium ≥ 10 GiB, low otherwise | [Lifecycle rule to abort incomplete multipart uploads](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpu-abort-incomplete-mpu-lifecycle-config.html) |
| Noncurrent object-version storage | Storage Lens `NonCurrentVersionStorageBytes` | bytes per bucket and class | same as above | [Versioning](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html) |
| Lifecycle presence and coverage | Lifecycle JSON per bucket (`LifecycleConfiguration`) | rule capability and scope | no bucket-wide rule for a capability with bytes present: high/medium; prefix/tag-only: low; no input: info or low | [Lifecycle rules](https://docs.aws.amazon.com/AmazonS3/latest/userguide/intro-lifecycle-rules.html), [LifecycleConfiguration API](https://docs.aws.amazon.com/AmazonS3/latest/API/API_LifecycleConfiguration.html) |
| Storage distribution | Storage Lens `StorageBytes` by class | bytes and share by class | informational | [Storage Lens metrics glossary](https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-lens-metrics-glossary.html) |

The URLs above were recorded from the AWS documentation index. They have not been re-fetched in a verification run; re-check them before each release.

## Overlap and double counting

- Each finding lists the `(bucket, metric, storage_class)` keys it relies on.
- Addressable totals use the union of those keys, so a lifecycle gap and the savings finding that cite the same bytes count once.
- Distribution findings are informational and never addressable.
- USD estimates attach to the savings finding, not to gap findings, so money is not counted twice.

## Estimates and assumptions

- 1 GiB = 2^30 bytes. Monthly cost = bytes ÷ 2^30 × user-supplied USD per GiB-month for the storage class (`*` is the default rate).
- Estimates omit request, retrieval, minimum-duration and transition charges.
- Lifecycle input is taken as the bucket's configuration at export time. Absence of input means unknown, not no policy.

## Input mapping

- Storage Lens CSV: `storage-lens-csv/v1`. Required columns are `metric_name`, `bucket_name`, `storage_class`, `aws_region`, `metric_value`. Optional `unit` must be `BYTES` when present. The header names are a v1 mapping to verify against a real export before release.
- Limits: 25 MB for CSV, 1 MB for lifecycle JSON.
