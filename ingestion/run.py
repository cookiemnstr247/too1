"""
Entry point for Workday ingestion.
Usage: python -m ingestion.run data/workday_2025-05-01.csv
"""
import sys
import asyncio
import asyncpg
import os
from dotenv import load_dotenv

load_dotenv()

from ingestion.parser import parse_file, validate_columns
from ingestion.classify import split_auditors_and_stakeholders
from ingestion.loader import (upsert_users, upsert_stakeholders,
                               mark_inactive_stakeholders,
                               apply_key_contact_tags, seed_user_passwords)
from ingestion.hierarchy import compute_reporting_lines
from ingestion.diff import compute_org_changes
from ingestion.notifications import generate_tasks_from_changes
from ingestion.coverage import refresh_coverage


async def run(filepath: str):
    db_url = os.getenv("DATABASE_URL")
    conn = await asyncpg.connect(db_url)

    try:
        print(f"\nIngesting: {filepath}")

        # 1. Validate columns
        validation_error = validate_columns(filepath)
        if validation_error:
            print(f"  ERROR: {validation_error}")
            return

        # 2. Parse file
        records, snapshot_date = parse_file(filepath)
        print(f"  Parsed {len(records)} records for {snapshot_date}")

        # 3. Idempotency check
        existing = await conn.fetchval(
            "SELECT id FROM org_snapshots WHERE snapshot_date = $1", snapshot_date
        )
        if existing:
            print(f"  Snapshot for {snapshot_date} already loaded. Skipping.")
            return

        # 4. Create snapshot record
        snapshot_id = await conn.fetchval("""
            INSERT INTO org_snapshots (snapshot_date, filename, total_records)
            VALUES ($1, $2, $3) RETURNING id
        """, snapshot_date, os.path.basename(filepath), len(records))
        print(f"  Created snapshot id={snapshot_id}")

        # 5. Write raw snapshot records
        await conn.executemany("""
            INSERT INTO org_snapshot_records
                (snapshot_id, emp_id, full_name, email, department, team,
                 org_area, org_level, manager_emp_id)
            VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
        """, [
            (snapshot_id, r["emp_id"], r["full_name"], r["email"],
             r["department"], r["team"], r["org_area"],
             r["org_level"], r["manager_emp_id"])
            for r in records
        ])

        # 6. Split auditors and stakeholders
        auditors, stakeholders = split_auditors_and_stakeholders(records)
        print(f"  Auditors: {len(auditors)}  |  Stakeholders: {len(stakeholders)}")

        # 7. Upsert users and stakeholders
        await upsert_users(conn, auditors)
        await upsert_stakeholders(conn, stakeholders)

        # 8. Enhancement 015: mark anyone not in this file as inactive
        all_emp_ids = [r["emp_id"] for r in records]
        await mark_inactive_stakeholders(conn, all_emp_ids)

        # 9. Enhancement 007: auto-apply Key Contact tags
        await apply_key_contact_tags(conn)

        # 10. Enhancement 003: seed passwords for new users
        await seed_user_passwords(conn)

        # 11. Reporting lines
        await compute_reporting_lines(conn, records, snapshot_id, snapshot_date)

        # 12. Diff
        changes = await compute_org_changes(conn, snapshot_id, snapshot_date)
        print(f"  Org changes detected: {len(changes)}")

        # 13. Tasks from changes
        await generate_tasks_from_changes(conn, changes, snapshot_id)

        # 14. Coverage refresh
        await refresh_coverage(conn, snapshot_date)

        print(f"\nIngestion complete for {snapshot_date}.\n")

    finally:
        await conn.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m ingestion.run <path_to_workday_file.csv>")
        sys.exit(1)
    asyncio.run(run(sys.argv[1]))
