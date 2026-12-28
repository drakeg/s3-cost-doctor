"""Advisory analysis engine: four checks with overlap-safe totals.

Measured values come from Storage Lens rows. Estimated USD values use only the
user-supplied per-storage-class rates (USD per GiB-month). Without a rate, no
estimate is produced and the omission is reported as a caveat.

Overlap rule: every finding lists the (bucket, metric, storage_class) keys it
relies on. Totals are computed over the union of keys, so the same bytes are never
counted twice, even when a gap finding and a savings finding cite the same bytes.
Recommendations remain advisory; nothing here changes AWS resources.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass, field

from .lifecycle import LifecycleResult, coverage
from .storage_lens import LensRow

MPU = "IncompleteMultipartUploadStorageBytes"
NONCURRENT = "NonCurrentVersionStorageBytes"
TOTAL = "StorageBytes"
GIB = 2**30
SEVERITY_RANK = {"high": 3, "medium": 2, "low": 1, "info": 0}

CHECK_DOCS = {
    "incomplete_mpu": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpu-abort-incomplete-mpu-lifecycle-config.html",
    "noncurrent_versions": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html",
    "lifecycle_coverage": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/intro-lifecycle-rules.html",
    "distribution": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-lens-metrics-glossary.html",
}

Key = tuple[str, str, str]  # (bucket, metric, storage_class)


@dataclass
class Finding:
    id: str
    check: str
    bucket: str
    severity: str
    title: str
    measured_bytes: int | None
    estimated_monthly_usd: float | None
    estimate_method: str | None
    confidence: str
    assumptions: list[str]
    evidence: list[str]
    recommendation: str
    doc_url: str
    addressable: bool
    source_keys: list[Key] = field(default_factory=list)


@dataclass
class AnalysisResult:
    status: str  # empty | partial | success
    findings: list[Finding]
    summary: dict
    caveats: list[str]

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "summary": self.summary,
            "caveats": self.caveats,
            "findings": [asdict(f) | {"source_keys": [list(k) for k in f.source_keys]} for f in self.findings],
        }


def _severity_for_bytes(total: int) -> str:
    if total >= 100 * GIB:
        return "high"
    if total >= 10 * GIB:
        return "medium"
    return "low"


def analyze(
    rows: list[LensRow],
    lifecycle_by_bucket: dict[str, LifecycleResult] | None = None,
    rates: dict[str, float] | None = None,
    rate_source: str = "user-supplied",
) -> AnalysisResult:
    """Run the four checks. rates maps storage class (or '*') to USD per GiB-month."""
    if not rows:
        return AnalysisResult("empty", [], {}, ["No accepted Storage Lens rows; no findings produced."])

    caveats: list[str] = []
    bytes_by_key: dict[Key, float] = defaultdict(float)
    for row in rows:
        bytes_by_key[(row.bucket, row.metric, row.storage_class)] += row.value
    buckets = sorted({r.bucket for r in rows})

    def rate_for(storage_class: str) -> float | None:
        if not rates:
            return None
        return rates.get(storage_class, rates.get("*"))

    def metric_total(bucket: str, metric: str) -> int:
        return int(sum(v for (b, m, _), v in bytes_by_key.items() if b == bucket and m == metric))

    def keys_for(bucket: str, metric: str) -> list[Key]:
        return sorted(k for k in bytes_by_key if k[0] == bucket and k[1] == metric and bytes_by_key[k] > 0)

    def usd_for_keys(keys: list[Key]) -> float | None:
        total = 0.0
        for key in keys:
            rate = rate_for(key[2])
            if rate is None:
                return None
            total += bytes_by_key[key] / GIB * rate
        return round(total, 2)

    if rates is None:
        caveats.append("No usage rates supplied: USD estimates are omitted, measured bytes are still reported.")

    findings: list[Finding] = []

    # Check 1 and 2: incomplete multipart uploads and noncurrent versions (bytes reclaimable).
    for check, metric, label, rec, doc_key in (
        (
            "incomplete_mpu",
            MPU,
            "Incomplete multipart upload storage",
            "Review and abort stale multipart uploads, preferably with a lifecycle rule that aborts them after a set number of days.",
            "incomplete_mpu",
        ),
        (
            "noncurrent_versions",
            NONCURRENT,
            "Noncurrent object-version storage",
            "Confirm old versions are not needed for recovery or compliance, then consider a noncurrent-version expiration rule.",
            "noncurrent_versions",
        ),
    ):
        for bucket in buckets:
            total = metric_total(bucket, metric)
            if total <= 0:
                continue
            keys = keys_for(bucket, metric)
            usd = usd_for_keys(keys)
            findings.append(
                Finding(
                    id=f"{check}:{bucket}",
                    check=check,
                    bucket=bucket,
                    severity=_severity_for_bytes(total),
                    title=f"{label} in {bucket}",
                    measured_bytes=total,
                    estimated_monthly_usd=usd,
                    estimate_method=(
                        f"measured bytes / {GIB} x {rate_source} rate per storage class, one month"
                        if usd is not None
                        else None
                    ),
                    confidence="high" if usd is not None else "medium",
                    assumptions=[
                        "Storage Lens bytes are treated as billable storage for one month.",
                        "Bytes are assumed deletable; this is advisory and must be confirmed by the owner.",
                    ],
                    evidence=[
                        f"{metric} rows for {bucket}, lines {[r.line for r in rows if r.bucket == bucket and r.metric == metric]}"
                    ],
                    recommendation=rec,
                    doc_url=CHECK_DOCS[doc_key],
                    addressable=True,
                    source_keys=keys,
                )
            )

    # Check 3: lifecycle presence and rule coverage.
    for bucket in buckets:
        mpu_total = metric_total(bucket, MPU)
        nc_total = metric_total(bucket, NONCURRENT)
        lc = None if lifecycle_by_bucket is None else lifecycle_by_bucket.get(bucket)
        base = dict(
            check="lifecycle_coverage",
            bucket=bucket,
            doc_url=CHECK_DOCS["lifecycle_coverage"],
            estimated_monthly_usd=None,
            estimate_method=None,
            assumptions=[
                "Lifecycle JSON is the configuration exported for this bucket; absence of an input is unknown, not proof that no policy exists.",
            ],
        )
        if lc is None:
            severity = "low" if (mpu_total or nc_total) else "info"
            findings.append(
                Finding(
                    id=f"lifecycle_coverage:{bucket}:missing",
                    severity=severity,
                    title=f"No lifecycle configuration supplied for {bucket}",
                    measured_bytes=None,
                    confidence="low",
                    evidence=["No lifecycle JSON supplied for this bucket."],
                    recommendation="Import the bucket's lifecycle configuration to confirm rule coverage.",
                    addressable=False,
                    source_keys=[],
                    **base,
                )
            )
            continue
        if lc.status != "success":
            findings.append(
                Finding(
                    id=f"lifecycle_coverage:{bucket}:invalid",
                    severity="low",
                    title=f"Lifecycle input for {bucket} could not be validated",
                    measured_bytes=None,
                    confidence="low",
                    evidence=[f"{lc.source_name} sha256 {lc.sha256}"] + lc.errors,
                    recommendation="Fix the lifecycle JSON and re-import it.",
                    addressable=False,
                    source_keys=[],
                    **base,
                )
            )
            continue
        for capability, metric, total, label, rec in (
            (
                "abort_incomplete_mpu",
                MPU,
                mpu_total,
                "aborts incomplete multipart uploads",
                "Add an AbortIncompleteMultipartUpload rule covering this bucket.",
            ),
            (
                "noncurrent_version_expiration",
                NONCURRENT,
                nc_total,
                "expires or transitions noncurrent versions",
                "Add a NoncurrentVersionExpiration or transition rule once retention needs are confirmed.",
            ),
        ):
            if total <= 0:
                continue
            cov = coverage(lc, capability)
            if cov in ("full",):
                continue
            severity = "low" if cov == "partial" else ("high" if total >= 10 * GIB else "medium")
            scope_note = "only prefix- or tag-scoped rules exist" if cov == "partial" else "no enabled rule covers the bucket"
            keys = keys_for(bucket, metric)
            findings.append(
                Finding(
                    id=f"lifecycle_coverage:{bucket}:{capability}",
                    severity=severity,
                    title=f"Lifecycle gap in {bucket}: no bucket-wide rule {label}",
                    measured_bytes=total,
                    confidence="medium",
                    evidence=[
                        f"{lc.source_name} sha256 {lc.sha256}; coverage={cov} ({scope_note})",
                        f"{metric} = {total} bytes (see the {metric} finding for bytes)",
                    ],
                    recommendation=rec,
                    addressable=True,
                    source_keys=keys,
                    **base,
                )
            )

    # Check 4: storage distribution (informational; not reclaimable, so not addressable).
    for bucket in buckets:
        total = metric_total(bucket, TOTAL)
        if total <= 0:
            continue
        keys = keys_for(bucket, TOTAL)
        by_class = {k[2]: bytes_by_key[k] for k in keys}
        top_class, top_bytes = max(by_class.items(), key=lambda kv: kv[1])
        share = top_bytes / total
        findings.append(
            Finding(
                id=f"distribution:{bucket}",
                check="distribution",
                bucket=bucket,
                severity="info",
                title=f"{bucket}: {round(share * 100)}% of measured bytes in {top_class}",
                measured_bytes=total,
                estimated_monthly_usd=usd_for_keys(keys),
                estimate_method=(
                    f"measured bytes / {GIB} x {rate_source} rate per storage class, one month"
                    if usd_for_keys(keys) is not None
                    else None
                ),
                confidence="high",
                assumptions=["Shows where current storage sits; it is not a savings claim."],
                evidence=[f"{TOTAL} by class: " + ", ".join(f"{c}={int(b)}" for c, b in sorted(by_class.items()))],
                recommendation="Use the distribution to decide which buckets or classes deserve review first.",
                doc_url=CHECK_DOCS["distribution"],
                addressable=False,
                source_keys=keys,
            )
        )

    # Overlap-safe totals over the union of addressable keys.
    addressable_keys: set[Key] = set()
    for f in findings:
        if f.addressable:
            addressable_keys.update(f.source_keys)
    addressable_bytes = int(sum(bytes_by_key[k] for k in addressable_keys))
    usd_total = usd_for_keys(sorted(addressable_keys)) if addressable_keys else 0.0
    if addressable_keys and usd_total is None:
        caveats.append("Some addressable storage classes have no rate; the USD total is omitted.")

    unknown_lc = [b for b in buckets if lifecycle_by_bucket is None or b not in lifecycle_by_bucket]
    if unknown_lc:
        caveats.append("No lifecycle input for: " + ", ".join(unknown_lc) + ". Their rule coverage is unknown.")
    if not any(r.metric == TOTAL for r in rows):
        caveats.append(f"No {TOTAL} rows: storage distribution is unavailable.")

    summary = {
        "buckets": len(buckets),
        "measured_total_bytes": int(sum(v for (_, m, _), v in bytes_by_key.items() if m == TOTAL)),
        "measured_mpu_bytes": metric_total_all(bytes_by_key, MPU),
        "measured_noncurrent_bytes": metric_total_all(bytes_by_key, NONCURRENT),
        "addressable_bytes_deduplicated": addressable_bytes,
        "estimated_monthly_usd_deduplicated": usd_total,
        "rate_source": rate_source if rates else None,
        "unit_assumption": "Storage Lens values are bytes (see storage-lens-csv/v1).",
    }
    findings.sort(key=lambda f: (-SEVERITY_RANK[f.severity], f.id))
    status = "partial" if caveats else "success"
    return AnalysisResult(status, findings, summary, caveats)


def metric_total_all(bytes_by_key: dict[Key, float], metric: str) -> int:
    return int(sum(v for (_, m, _), v in bytes_by_key.items() if m == metric))
