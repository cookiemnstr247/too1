"""
Computes and stores reporting lines from the parsed records.
One row per manager->report pair for this snapshot.
"""
from datetime import date


async def compute_reporting_lines(conn, records: list[dict], snapshot_id: int, snapshot_date: date):
    lines = [
        (snapshot_id, r["manager_emp_id"], r["emp_id"], snapshot_date)
        for r in records
        if r["manager_emp_id"]
    ]
    await conn.executemany("""
        INSERT INTO reporting_lines (snapshot_id, manager_emp_id, report_emp_id, effective_date)
        VALUES ($1, $2, $3, $4)
    """, lines)
