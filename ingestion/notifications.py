"""
Generates tasks for auditors when org changes affect their assigned stakeholders.
"""


async def generate_tasks_from_changes(conn, changes: list, snapshot_id: int):
    if not changes:
        return

    for change in changes:
        snapshot_id_c, emp_id, change_type, field, old_val, new_val = change

        # Find if this person is an active stakeholder with an assigned auditor
        row = await conn.fetchrow("""
            SELECT s.id as stakeholder_id, a.auditor_id, s.full_name
            FROM stakeholders s
            JOIN assignments a ON a.stakeholder_id = s.id AND a.is_active = true
            WHERE s.emp_id = $1
        """, emp_id)

        if not row:
            continue

        descriptions = {
            "new_hire":       f"New hire detected: {new_val} — consider adding as stakeholder if relevant.",
            "departure":      f"Departure detected: {old_val} — review open items and reassign if needed.",
            "manager_change": f"{row['full_name']} has a new manager ({old_val} → {new_val}). Follow up as needed.",
            "dept_change":    f"{row['full_name']} moved departments ({old_val} → {new_val}). Assess impact.",
            "team_change":    f"{row['full_name']} changed teams ({old_val} → {new_val}).",
            "area_change":    f"{row['full_name']} moved org areas ({old_val} → {new_val}). Assess impact.",
        }

        description = descriptions.get(change_type, f"Org change ({change_type}) for {emp_id}.")

        await conn.execute("""
            INSERT INTO tasks (assigned_to, stakeholder_id, source_type, source_id, description)
            VALUES ($1, $2, 'org_change', $3, $4)
        """, row["auditor_id"], row["stakeholder_id"], snapshot_id_c, description)
