import pathlib
import unittest

from s3cd.analysis import GIB, MPU, NONCURRENT, TOTAL, analyze
from s3cd.lifecycle import parse_lifecycle
from s3cd.storage_lens import LensRow, import_storage_lens_csv

ROOT = pathlib.Path(__file__).resolve().parent.parent
RATES = {"STANDARD": 0.023, "*": 0.01}


def row(bucket, metric, value, cls="STANDARD", line=2):
    return LensRow(line, bucket, cls, "us-east-1", metric, float(value))


def bucket_wide_abort():
    return parse_lifecycle(b'{"Rules":[{"ID":"a","Status":"Enabled","Filter":{},'
                           b'"AbortIncompleteMultipartUpload":{"DaysAfterInitiation":7}}]}')


def by_check(result, check):
    return [f for f in result.findings if f.check == check]


class AnalysisTests(unittest.TestCase):
    def test_empty_input_produces_no_findings(self):
        r = analyze([])
        self.assertEqual(r.status, "empty")
        self.assertEqual(r.findings, [])

    def test_mpu_finding_is_measured_with_estimate_and_assumptions(self):
        rows = [row("b1", MPU, 10 * GIB)]
        r = analyze(rows, {"b1": bucket_wide_abort()}, RATES, rate_source="test")
        f = by_check(r, "incomplete_mpu")[0]
        self.assertEqual(f.measured_bytes, 10 * GIB)
        self.assertAlmostEqual(f.estimated_monthly_usd, 0.23)
        self.assertIn("test rate", f.estimate_method)
        self.assertTrue(f.assumptions)
        self.assertEqual(f.severity, "medium")
        self.assertTrue(f.doc_url.startswith("https://docs.aws.amazon.com/"))

    def test_mpu_without_rates_has_no_usd_and_caveat(self):
        r = analyze([row("b1", MPU, GIB)], {"b1": bucket_wide_abort()}, None)
        f = by_check(r, "incomplete_mpu")[0]
        self.assertIsNone(f.estimated_monthly_usd)
        self.assertEqual(r.status, "partial")
        self.assertTrue(any("No usage rates" in c for c in r.caveats))

    def test_noncurrent_finding_and_missing_rule(self):
        r = analyze([row("b1", NONCURRENT, 200 * GIB)], {"b1": bucket_wide_abort()}, RATES)
        nc = by_check(r, "noncurrent_versions")[0]
        self.assertEqual(nc.severity, "high")
        gap = [f for f in by_check(r, "lifecycle_coverage") if "noncurrent" in f.id]
        self.assertEqual(len(gap), 1)
        self.assertEqual(gap[0].severity, "high")

    def test_missing_lifecycle_input_is_reported_not_assumed_absent(self):
        r = analyze([row("b1", TOTAL, GIB)], None, RATES)
        gap = by_check(r, "lifecycle_coverage")
        self.assertEqual(len(gap), 1)
        self.assertEqual(gap[0].severity, "info")
        self.assertIn("unknown", gap[0].assumptions[0])

    def test_partial_prefix_rule_gives_low_severity_gap(self):
        partial = parse_lifecycle(b'{"Rules":[{"ID":"p","Status":"Enabled","Filter":{"Prefix":"x/"},'
                                  b'"AbortIncompleteMultipartUpload":{"DaysAfterInitiation":1}}]}')
        r = analyze([row("b1", MPU, GIB)], {"b1": partial}, RATES)
        gap = by_check(r, "lifecycle_coverage")
        self.assertEqual(gap[0].severity, "low")
        self.assertIn("coverage=partial", gap[0].evidence[0])

    def test_overlap_gap_and_savings_do_not_double_count(self):
        # Same MPU bytes produce a savings finding and a lifecycle gap finding.
        # Totals must count the bytes and the USD once.
        rows = [row("b1", MPU, 4 * GIB), row("b1", TOTAL, 20 * GIB)]
        lc = parse_lifecycle(b'{"Rules":[{"ID":"x","Status":"Enabled","Filter":{"Prefix":"q/"},'
                             b'"NoncurrentVersionExpiration":{"NoncurrentDays":5}}]}')
        r = analyze(rows, {"b1": lc}, RATES)
        mpu = by_check(r, "incomplete_mpu")[0]
        gap = [f for f in by_check(r, "lifecycle_coverage") if "abort" in f.id][0]
        self.assertEqual(mpu.source_keys, gap.source_keys)
        self.assertEqual(r.summary["addressable_bytes_deduplicated"], 4 * GIB)
        self.assertAlmostEqual(r.summary["estimated_monthly_usd_deduplicated"], 0.09)
        self.assertIsNone(gap.estimated_monthly_usd)

    def test_distribution_is_informational_and_not_addressable(self):
        rows = [row("b1", TOTAL, 90 * GIB, "STANDARD"), row("b1", TOTAL, 10 * GIB, "GLACIER")]
        r = analyze(rows, {"b1": bucket_wide_abort()}, {"*": 0.01})
        d = by_check(r, "distribution")[0]
        self.assertEqual(d.severity, "info")
        self.assertFalse(d.addressable)
        self.assertIn("90% of measured bytes in STANDARD", d.title)
        self.assertEqual(r.summary["addressable_bytes_deduplicated"], 0)

    def test_missing_rate_for_one_class_omits_total(self):
        rows = [row("b1", MPU, GIB, "GLACIER")]
        r = analyze(rows, {"b1": bucket_wide_abort()}, {"STANDARD": 0.023})
        self.assertIsNone(r.summary["estimated_monthly_usd_deduplicated"])
        self.assertTrue(any("no rate" in c for c in r.caveats))

    def test_sample_import_end_to_end(self):
        data = (ROOT / "examples" / "storage_lens_sample.csv").read_bytes()
        imp = import_storage_lens_csv(data, "sample.csv")
        lc = {
            "demo-media": parse_lifecycle((ROOT / "examples" / "lifecycle_demo_media.json").read_bytes()),
            "demo-backups": parse_lifecycle((ROOT / "examples" / "lifecycle_demo_backups.json").read_bytes()),
        }
        r = analyze(imp.rows, lc, {"STANDARD": 0.023, "GLACIER": 0.004, "STANDARD_IA": 0.0125})
        self.assertEqual(r.summary["measured_mpu_bytes"], 21474836480)
        self.assertEqual(r.summary["addressable_bytes_deduplicated"], 21474836480 + 53687091200)
        self.assertEqual(r.summary["estimated_monthly_usd_deduplicated"], 1.61)


if __name__ == "__main__":
    unittest.main()
