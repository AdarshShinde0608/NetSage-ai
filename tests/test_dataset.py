"""
Dataset Verification Tests — NetSage AI (Section 12 & 16)
Validates that cases.csv contains all required 13 fields and minimum 30 cases across 10 categories.
"""
import os
import csv
import pytest

REQUIRED_FIELDS = [
    "case_id",
    "category",
    "symptom",
    "topology",
    "device",
    "show_command",
    "show_output",
    "expected_fault",
    "osi_layer",
    "concept",
    "severity",
    "expected_fix",
    "verification_command"
]

EXPECTED_CATEGORIES = [
    "IP",
    "Gateway",
    "Interface",
    "VLAN",
    "Routing",
    "DHCP",
    "DNS",
    "ACL",
    "NAT",
    "Wireless"
]


def test_cases_csv_structure_and_coverage():
    csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "cases.csv")
    assert os.path.exists(csv_path), "cases.csv must exist in data directory"

    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        for req in REQUIRED_FIELDS:
            assert req in headers, f"Missing required column in dataset: {req}"

        rows = list(reader)
        assert len(rows) >= 30, f"Expected at least 30 cases, found {len(rows)}"

        categories_found = set(r["category"].strip() for r in rows)
        for expected_cat in EXPECTED_CATEGORIES:
            assert any(
                expected_cat.lower() in c.lower() for c in categories_found
            ), f"Category {expected_cat} must be represented in cases dataset"

        for row in rows:
            assert row["case_id"], "Every case must have a case_id"
            assert row["symptom"], f"Case {row['case_id']} missing symptom"
            assert row["topology"], f"Case {row['case_id']} missing topology"
            assert row["show_output"], f"Case {row['case_id']} missing show_output"
            assert row["expected_fault"], f"Case {row['case_id']} missing expected_fault"
            assert row["expected_fix"], f"Case {row['case_id']} missing expected_fix"
            assert row["verification_command"], f"Case {row['case_id']} missing verification_command"
