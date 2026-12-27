"""Credential-free CLI demo: python3 -m s3cd --lens FILE [--lifecycle BUCKET=FILE ...] [--rate CLASS=USD ...]"""

from __future__ import annotations

import argparse
import json
import sys

from .analysis import analyze
from .lifecycle import parse_lifecycle
from .storage_lens import import_storage_lens_csv


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="s3cd", description="Advisory S3 storage analysis from imported files.")
    parser.add_argument("--lens", required=True, help="Storage Lens CSV export (storage-lens-csv/v1)")
    parser.add_argument("--lifecycle", action="append", default=[], metavar="BUCKET=FILE", help="lifecycle JSON per bucket")
    parser.add_argument("--rate", action="append", default=[], metavar="CLASS=USD", help="USD per GiB-month; use * for default")
    args = parser.parse_args(argv)

    with open(args.lens, "rb") as fh:
        imported = import_storage_lens_csv(fh.read(), source_name=args.lens.split("/")[-1])
    if imported.status in ("invalid", "empty"):
        print(json.dumps({"import": imported.provenance(), "errors": imported.errors}, indent=2))
        return 2

    lifecycle = {}
    for item in args.lifecycle:
        bucket, _, path = item.partition("=")
        with open(path, "rb") as fh:
            lifecycle[bucket] = parse_lifecycle(fh.read(), source_name=path.split("/")[-1])

    rates = None
    if args.rate:
        rates = {}
        for item in args.rate:
            storage_class, _, usd = item.partition("=")
            rates[storage_class.upper()] = float(usd)

    result = analyze(imported.rows, lifecycle or None, rates, rate_source="cli-supplied")
    out = {"import": imported.provenance(), "rejected": imported.rejected, "analysis": result.to_dict()}
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
