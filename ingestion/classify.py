"""
Splits Workday records into auditors (-> users table) and everyone else (-> stakeholders table).
The classifier rule: department matches the AUDIT_DEPARTMENT env var (default "Internal Audit").
"""
import os


def split_auditors_and_stakeholders(records: list[dict]):
    audit_dept = os.getenv("AUDIT_DEPARTMENT", "Internal Audit")
    auditors = [r for r in records if r["department"] == audit_dept]
    stakeholders = [r for r in records if r["department"] != audit_dept]
    return auditors, stakeholders
