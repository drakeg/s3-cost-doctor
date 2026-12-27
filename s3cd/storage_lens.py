"""S3 Storage Lens CSV import, column mapping v1 (standard library only).

Every accepted row is measured data from the customer's export. Rejected rows
are reported with line numbers and reasons; they are never silently treated as zero.
"""

from __future__ import annotations

import csv
import hashlib
import io
import math
from dataclasses import dataclass, field

MAPPING_NAME = "storage-lens-csv/v1"
DEFAULT_MAX_BYTES = 25 * 1024 * 1024

# Logical field -> CSV header. Verify headers against a real export before release;
# the bundled sample uses these headers and is synthetic.
COLUMNS_V1 = {
    "metric_name": "metric_name",
    "bucket_name": "bucket_name",
    "storage_class": "storage_class",
    "region": "aws_region",
    "value": "metric_value",
    "unit": "unit",  # optional; when present it must be BYTES
}
REQUIRED_FIELDS = ("metric_name", "bucket_name", "storage_class", "region", "value")


@dataclass(frozen=True)
class LensRow:
    line: int
    bucket: str
    storage_class: str
    region: str
    metric: str
    value: float  # bytes, measured


@dataclass
class ImportResult:
    source_name: str
    sha256: str
    size_bytes: int
    mapping: str
    status: str  # success | partial | empty | invalid
    data_rows: int = 0
    rows: list[LensRow] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def provenance(self) -> dict:
        return {
            "source_name": self.source_name,
            "sha256": self.sha256,
            "size_bytes": self.size_bytes,
            "mapping": self.mapping,
            "status": self.status,
            "data_rows": self.data_rows,
            "accepted_rows": len(self.rows),
            "rejected_rows": len(self.rejected),
        }


def _invalid(result: ImportResult, message: str) -> ImportResult:
    result.status = "invalid"
    result.errors.append(message)
    return result


def import_storage_lens_csv(
    data: bytes,
    source_name: str,
    mapping: dict[str, str] = COLUMNS_V1,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> ImportResult:
    sha = hashlib.sha256(data).hexdigest()
    result = ImportResult(source_name, sha, len(data), MAPPING_NAME, "invalid")

    if len(data) > max_bytes:
        return _invalid(result, f"file is {len(data)} bytes; limit is {max_bytes}")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return _invalid(result, "file is not valid UTF-8")

    reader = csv.DictReader(io.StringIO(text))
    headers = reader.fieldnames or []
    missing = [mapping[f] for f in REQUIRED_FIELDS if mapping[f] not in headers]
    if missing:
        return _invalid(result, "missing required columns: " + ", ".join(missing))

    unit_header = mapping.get("unit")
    has_unit = bool(unit_header) and unit_header in headers
    seen: set[tuple[str, str, str, str]] = set()

    for line_no, raw in enumerate(reader, start=2):
        result.data_rows += 1

        def reject(reason: str) -> None:
            result.rejected.append({"line": line_no, "reason": reason})

        bucket = (raw.get(mapping["bucket_name"]) or "").strip()
        storage_class = (raw.get(mapping["storage_class"]) or "").strip().upper()
        region = (raw.get(mapping["region"]) or "").strip()
        metric = (raw.get(mapping["metric_name"]) or "").strip()
        if not bucket or not storage_class or not metric:
            reject("missing bucket_name, storage_class or metric_name")
            continue
        if has_unit:
            unit = (raw.get(unit_header) or "").strip().upper()
            if unit != "BYTES":
                reject(f"unit mismatch: expected BYTES, got {unit or 'blank'}")
                continue
        raw_value = (raw.get(mapping["value"]) or "").strip()
        try:
            value = float(raw_value)
        except ValueError:
            reject("non-numeric metric value")
            continue
        if not math.isfinite(value) or value < 0:
            reject("negative or non-finite metric value")
            continue
        key = (bucket, storage_class, region, metric)
        if key in seen:
            reject("duplicate row for bucket, storage class, region and metric")
            continue
        seen.add(key)
        result.rows.append(LensRow(line_no, bucket, storage_class, region, metric, value))

    if result.data_rows == 0:
        result.status = "empty"
    elif not result.rows:
        result.status = "invalid"
        result.errors.append("no accepted rows")
    elif result.rejected:
        result.status = "partial"
    else:
        result.status = "success"
    return result
