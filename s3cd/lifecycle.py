"""S3 lifecycle configuration JSON import (AWS LifecycleConfiguration shape).

Only the fields needed by the MVP checks are interpreted. Other fields are ignored.
Reference: https://docs.aws.amazon.com/AmazonS3/latest/API/API_LifecycleConfiguration.html
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

DEFAULT_MAX_BYTES = 1024 * 1024
SCOPED_FILTER_KEYS = ("Tag", "And", "ObjectSizeGreaterThan", "ObjectSizeLessThan")


@dataclass
class LifecycleResult:
    source_name: str
    sha256: str
    status: str  # success | invalid
    rules: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _rule_scope(rule: dict) -> tuple[str, str]:
    """Return (scope, prefix). scope is 'bucket' only for whole-bucket rules."""
    filt = rule.get("Filter")
    if not isinstance(filt, dict):
        filt = {}
    prefix = filt.get("Prefix", rule.get("Prefix", ""))
    prefix = prefix if isinstance(prefix, str) else ""
    scoped = bool(prefix) or any(k in filt for k in SCOPED_FILTER_KEYS)
    return ("filtered" if scoped else "bucket"), prefix


def parse_lifecycle(
    data: bytes,
    source_name: str = "lifecycle.json",
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> LifecycleResult:
    sha = hashlib.sha256(data).hexdigest()
    result = LifecycleResult(source_name, sha, "invalid")
    if len(data) > max_bytes:
        result.errors.append(f"file is {len(data)} bytes; limit is {max_bytes}")
        return result
    try:
        doc = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        result.errors.append(f"not valid JSON: {exc}")
        return result

    rules_in = doc.get("Rules") if isinstance(doc, dict) else None
    if not isinstance(rules_in, list) or not rules_in:
        result.errors.append("expected a LifecycleConfiguration object with a non-empty Rules list")
        return result

    for index, rule in enumerate(rules_in):
        if not isinstance(rule, dict):
            result.errors.append(f"rule {index} is not an object")
            continue
        status = rule.get("Status")
        if status not in ("Enabled", "Disabled"):
            result.errors.append(f"rule {index}: Status must be Enabled or Disabled")
            continue
        rule_id = rule.get("ID")
        if not rule_id:
            result.warnings.append(f"rule {index} has no ID")
        scope, prefix = _rule_scope(rule)
        abort = rule.get("AbortIncompleteMultipartUpload")
        result.rules.append(
            {
                "id": rule_id or f"rule-{index}",
                "status": status,
                "scope": scope,
                "prefix": prefix,
                "abort_incomplete_mpu": isinstance(abort, dict)
                and "DaysAfterInitiation" in abort,
                "noncurrent_version_expiration": "NoncurrentVersionExpiration" in rule
                or "NoncurrentVersionTransitions" in rule,
            }
        )

    if not result.errors:
        result.status = "success"
    return result


def coverage(lifecycle: LifecycleResult | None, capability: str) -> str:
    """Return 'full', 'partial', 'none' or 'unknown' for a capability.

    capability: 'abort_incomplete_mpu' or 'noncurrent_version_expiration'.
    Only Enabled rules count. A whole-bucket rule gives 'full'; a rule limited to
    a prefix or tag gives 'partial'.
    """
    if lifecycle is None or lifecycle.status != "success":
        return "unknown"
    enabled = [r for r in lifecycle.rules if r["status"] == "Enabled" and r[capability]]
    if any(r["scope"] == "bucket" for r in enabled):
        return "full"
    if enabled:
        return "partial"
    return "none"
