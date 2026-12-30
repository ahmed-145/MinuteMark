"""Recompute grading metrics offline from the saved human and AI scores."""

import csv
from decimal import Decimal
from pathlib import Path

REPORT = Path(__file__).resolve().parents[1] / "backend" / "accuracy_audit_report.csv"


def main():
    with REPORT.open(encoding="utf-8", newline="") as report:
        errors = [
            abs(Decimal(row["Human Score"]) - Decimal(row["AI Score"]))
            for row in csv.DictReader(report)
        ]
    if not errors or not all(error.is_finite() for error in errors):
        raise SystemExit("Expected graded answers with finite scores.")

    count = len(errors)
    matches = errors.count(0)
    print(f"Graded answers: {count}")
    print(f"Exact match: {matches / count:.2%} ({matches}/{count})")
    print(f"Mean absolute error: {sum(errors) / count:.2f} marks")
    print("Cannot reproduce bilingual accuracy or inference latency from this CSV.")


if __name__ == "__main__":
    main()
