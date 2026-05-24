"""
Compares the new snapshot against the previous one and writes org_changes rows.
Detects: new hires, departures, role changes, manager changes, department changes.
"""
from datetime import date


async def compute_org_changes(conn, snapshot_id: int, snapshot_date: date):
    # Get previous snapshot
    prev = await conn.fetchrow("""
        SELECT id FROM org_snapshots
        WHERE snapshot_date < $1
        ORDER BY snapshot_date DESC
        LIMIT 1
    """, snapshot_date)

    if not prev:
        # First ever snapshot — no diff possible
        return []

    prev_id = prev["id"]

    # Fetch both snapshots as dicts keyed by emp_id
    def to_dict(rows):
        return {r["emp_id"]: dict(r) for r in rows}

    prev_rows = to_dict(await conn.fetch(
        "SELECT * FROM org_snapshot_records WHERE snapshot_id = $1", prev_id
    ))
    curr_rows = to_dict(await conn.fetch(
        "SELECT * FROM org_snapshot_records WHERE snapshot_id = $1", snapshot_id
    ))

    changes = []

    # New hires
    for emp_id in curr_rows:
        if emp_id not in prev_rows:
            changes.append((snapshot_id, emp_id, "new_hire", None, None, curr_rows[emp_id]["full_name"]))

    # Departures
    for emp_id in prev_rows:
        if emp_id not in curr_rows:
            changes.append((snapshot_id, emp_id, "departure", None, prev_rows[emp_id]["full_name"], None))

    # Field-level changes for people in both snapshots
    tracked_fields = ["department", "team", "org_area", "manager_emp_id"]
    field_to_change_type = {
        "department":    "dept_change",
        "team":          "team_change",
        "org_area":      "area_change",
        "manager_emp_id":"manager_change",
    }

    for emp_id in curr_rows:
        if emp_id not in prev_rows:
            continue
        curr = curr_rows[emp_id]
        prev = prev_rows[emp_id]
        for field in tracked_fields:
            old_val = prev.get(field)
            new_val = curr.get(field)
            if old_val != new_val:
                changes.append((
                    snapshot_id, emp_id,
                    field_to_change_type[field],
                    field, str(old_val), str(new_val)
                ))

    if changes:
        await conn.executemany("""
            INSERT INTO org_changes
                (snapshot_id, emp_id, change_type, field_changed, old_value, new_value)
            VALUES ($1, $2, $3, $4, $5, $6)
        """, changes)

    return changes
