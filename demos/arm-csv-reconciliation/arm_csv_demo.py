"""ARM free demo: offline CSV reconciliation. Python 3.9+, no dependencies.
Run: python arm_csv_demo.py --self-test
Print fixture: python arm_csv_demo.py --sample
Run fixture via stdin: python arm_csv_demo.py --sample | python arm_csv_demo.py
Read another CSV: python arm_csv_demo.py < input.csv
Columns: transaction_id,amount_cents. First valid ID wins; repeated IDs
and malformed rows are reported separately. Exit 0 = clean, 1 = issues,
2 = unreadable CSV or wrong headers. Synthetic only, not a live checkout.
Copyright (c) 2026 Eellos LLC. SPDX-License-Identifier: 0BSD
Permission to use, copy, modify, and/or distribute this software for any
purpose with or without fee is hereby granted.
THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
"""
import argparse
import csv
import io
import json
import re
import sys

SAMPLE = """transaction_id,amount_cents
demo-01,1500
demo-02,650
demo-01,1500
demo-03,
"""
EXPECTED = {
    "accepted_count": 2,
    "total_cents": 2150,
    "issues": [
        {"row": 4, "code": "duplicate_id", "transaction_id": "demo-01"},
        {"row": 5, "code": "invalid_amount_cents", "transaction_id": "demo-03"},
    ],
}


def reconcile(stream):
    rows = csv.DictReader(stream, strict=True)
    if rows.fieldnames != ["transaction_id", "amount_cents"]:
        raise ValueError("expected transaction_id,amount_cents headers")
    seen, issues, total = set(), [], 0
    for row in rows:
        line = rows.line_num
        key = (row["transaction_id"] or "").strip()
        amount = (row["amount_cents"] or "").strip()
        if None in row:
            code = "extra_columns"
        elif not key:
            code = "missing_id"
        elif key in seen:
            code = "duplicate_id"
        elif not re.fullmatch(r"[0-9]{1,12}", amount):
            code = "invalid_amount_cents"
        else:
            seen.add(key)
            total += int(amount)
            continue
        issues.append({"row": line, "code": code, "transaction_id": key})
    return {"accepted_count": len(seen), "total_cents": total, "issues": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--sample", action="store_true")
    options.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.sample:
        print(SAMPLE, end="")
        return 0
    if args.self_test:
        result = reconcile(io.StringIO(SAMPLE))
        print(json.dumps(result, indent=2))
        passed = result == EXPECTED
        print("SELF-TEST PASS" if passed else "SELF-TEST FAIL")
        return 0 if passed else 1
    try:
        result = reconcile(sys.stdin)
    except (csv.Error, ValueError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return int(bool(result["issues"]))


if __name__ == "__main__":
    sys.exit(main())
