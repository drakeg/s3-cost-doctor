import json
import unittest

from s3cd.lifecycle import coverage, parse_lifecycle


def cfg(*rules):
    return json.dumps({"Rules": list(rules)}).encode()


class LifecycleParseTests(unittest.TestCase):
    def test_bucket_wide_mpu_rule_is_full_coverage(self):
        r = parse_lifecycle(cfg({"ID": "a", "Status": "Enabled", "Filter": {},
                                 "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 7}}))
        self.assertEqual(r.status, "success")
        self.assertEqual(coverage(r, "abort_incomplete_mpu"), "full")
        self.assertEqual(coverage(r, "noncurrent_version_expiration"), "none")

    def test_prefix_scoped_rule_is_partial(self):
        r = parse_lifecycle(cfg({"ID": "a", "Status": "Enabled", "Filter": {"Prefix": "tmp/"},
                                 "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 1}}))
        self.assertEqual(coverage(r, "abort_incomplete_mpu"), "partial")

    def test_disabled_rule_does_not_count(self):
        r = parse_lifecycle(cfg({"ID": "a", "Status": "Disabled", "Filter": {},
                                 "NoncurrentVersionExpiration": {"NoncurrentDays": 30}}))
        self.assertEqual(coverage(r, "noncurrent_version_expiration"), "none")

    def test_noncurrent_transition_counts_as_noncurrent_coverage(self):
        r = parse_lifecycle(cfg({"ID": "a", "Status": "Enabled", "Filter": {},
                                 "NoncurrentVersionTransitions": [{"NoncurrentDays": 30, "StorageClass": "GLACIER"}]}))
        self.assertEqual(coverage(r, "noncurrent_version_expiration"), "full")

    def test_invalid_json_is_invalid(self):
        r = parse_lifecycle(b"{not json")
        self.assertEqual(r.status, "invalid")
        self.assertEqual(coverage(r, "abort_incomplete_mpu"), "unknown")

    def test_missing_rules_list_is_invalid(self):
        r = parse_lifecycle(b'{"Rules": []}')
        self.assertEqual(r.status, "invalid")

    def test_bad_status_is_invalid(self):
        r = parse_lifecycle(cfg({"ID": "a", "Status": "On", "Filter": {}}))
        self.assertEqual(r.status, "invalid")
        self.assertIn("Status must be", r.errors[0])

    def test_oversized_input_is_invalid(self):
        r = parse_lifecycle(cfg({"ID": "a", "Status": "Enabled", "Filter": {}}), max_bytes=10)
        self.assertEqual(r.status, "invalid")

    def test_missing_input_is_unknown_not_none(self):
        self.assertEqual(coverage(None, "abort_incomplete_mpu"), "unknown")


if __name__ == "__main__":
    unittest.main()
