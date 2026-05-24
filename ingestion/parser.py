from __future__ import annotations
"""
Parses a Workday CSV file and returns structured records with org levels computed.
Enhancement 017: Column validation before processing.
"""
import csv
import os
import re
from datetime import date

REQUIRED_COLUMNS = {
    "full_name", "email", "department", "team", "org_area", "emp_id", "manager_emp_id"
}


def validate_columns(filepath: str) -> str | None:
    """
    Enhancement 017: Validate that all required columns are present.
    Returns an error message if validation fails, None if all good.
    """
    with open(filepath, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        actual_columns = set(reader.fieldnames or [])

    missing = REQUIRED_COLUMNS - actual_columns
    if missing:
        return f"Missing required columns: {', '.join(sorted(missing))}. Found: {', '.join(sorted(actual_columns))}"
    return None


def parse_file(filepath: str):
    filename = os.path.basename(filepath)
    match = re.search(r"(\d{4}-\d{2}-\d{2})", filename)
    if not match:
        raise ValueError(f"Cannot parse date from filename: {filename}")
    snapshot_date = date.fromisoformat(match.group(1))

    with open(filepath, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        raw = list(reader)

    manager_map = {
        r["emp_id"].strip(): r["manager_emp_id"].strip()
        for r in raw
    }

    def compute_level(emp_id, visited=None):
        if visited is None:
            visited = set()
        if emp_id in visited:
            return -1
        visited.add(emp_id)
        mgr = manager_map.get(emp_id, "")
        if not mgr:
            return 0
        return 1 + compute_level(mgr, visited)

    records = []
    for r in raw:
        emp_id = r["emp_id"].strip()
        records.append({
            "emp_id":          emp_id,
            "full_name":       r["full_name"].strip(),
            "email":           r["email"].strip().lower(),
            "department":      r["department"].strip(),
            "team":            r["team"].strip(),
            "org_area":        r["org_area"].strip(),
            "manager_emp_id":  r["manager_emp_id"].strip() or None,
            "org_level":       compute_level(emp_id),
        })

    return records, snapshot_date
