import pathlib
import unittest

from s3cd.storage_lens import import_storage_lens_csv

HEADER = "metric_name,bucket_name,storage_class,aws_region,metric_value,unit\n"
ROOT = pathlib.Path(__file__).resolve().parent.parent


class StorageLensImportTests(unittest.TestCase):
    def test_valid_import_records_provenance(self):
        data = (HEADER + "StorageBytes,b1,STANDARD,us-east-1,100,BYTES\n").encode()
        r = import_storage_lens_csv(data, "x.csv")
        self.assertEqual(r.status, "success")
        self.assertEqual(len(r.sha256), 64)
        self.assertEqual(r.provenance()["accepted_rows"], 1)
        self.assertEqual(r.rows[0].value, 100.0)

    def test_missing_required_column_is_invalid(self):
        r = import_storage_lens_csv(b"metric_name,bucket_name\nStorageBytes,b1\n", "x.csv")
        self.assertEqual(r.status, "invalid")
        self.assertIn("metric_value", r.errors[0])

    def test_malformed_and_negative_rows_are_rejected_with_line_numbers(self):
        data = (HEADER + "StorageBytes,b1,STANDARD,us-east-1,abc,BYTES\n"
                "StorageBytes,b2,STANDARD,us-east-1,-5,BYTES\n"
                "StorageBytes,b3,STANDARD,us-east-1,7,BYTES\n").encode()
        r = import_storage_lens_csv(data, "x.csv")
        self.assertEqual(r.status, "partial")
        self.assertEqual([(x["line"], x["reason"]) for x in r.rejected],
                         [(2, "non-numeric metric value"), (3, "negative or non-finite metric value")])

    def test_unit_mismatch_is_rejected_not_scaled(self):
        data = (HEADER + "StorageBytes,b1,STANDARD,us-east-1,5,GB\n").encode()
        r = import_storage_lens_csv(data, "x.csv")
        self.assertEqual(r.status, "invalid")
        self.assertIn("unit mismatch", r.rejected[0]["reason"])

    def test_duplicate_rows_are_rejected(self):
        data = (HEADER + "StorageBytes,b1,STANDARD,us-east-1,1,BYTES\n"
                "StorageBytes,b1,STANDARD,us-east-1,1,BYTES\n").encode()
        r = import_storage_lens_csv(data, "x.csv")
        self.assertEqual(r.status, "partial")
        self.assertEqual(len(r.rows), 1)
        self.assertIn("duplicate", r.rejected[0]["reason"])

    def test_oversized_file_is_invalid(self):
        r = import_storage_lens_csv((HEADER * 50).encode(), "x.csv", max_bytes=100)
        self.assertEqual(r.status, "invalid")
        self.assertIn("limit", r.errors[0])

    def test_header_only_is_empty(self):
        r = import_storage_lens_csv(HEADER.encode(), "x.csv")
        self.assertEqual(r.status, "empty")

    def test_non_utf8_is_invalid(self):
        r = import_storage_lens_csv(b"\xff\xfe\x00bad", "x.csv")
        self.assertEqual(r.status, "invalid")

    def test_bundled_sample_imports_without_credentials(self):
        data = (ROOT / "examples" / "storage_lens_sample.csv").read_bytes()
        r = import_storage_lens_csv(data, "storage_lens_sample.csv")
        self.assertEqual(r.status, "success")
        self.assertEqual(len(r.rows), 6)


if __name__ == "__main__":
    unittest.main()
