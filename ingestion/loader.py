from __future__ import annotations
"""
Upserts users and stakeholders.
Enhancement 007: Auto-applies Key Contact tag to L0-L2.
Enhancement 015: Marks departed stakeholders as inactive.
"""


async def upsert_users(conn, auditors: list[dict]):
    for a in auditors:
        await conn.execute("""
            INSERT INTO users (emp_id, full_name, email, department, team, org_area)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (emp_id) DO UPDATE SET
                full_name  = EXCLUDED.full_name,
                email      = EXCLUDED.email,
                department = EXCLUDED.department,
                team       = EXCLUDED.team,
                org_area   = EXCLUDED.org_area,
                updated_at = now()
        """, a["emp_id"], a["full_name"], a["email"],
             a["department"], a["team"], a["org_area"])


async def upsert_stakeholders(conn, stakeholders: list[dict]):
    for s in stakeholders:
        await conn.execute("""
            INSERT INTO stakeholders
                (emp_id, full_name, email, department, team, org_area,
                 org_level, manager_emp_id, status)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 'active')
            ON CONFLICT (emp_id) DO UPDATE SET
                full_name      = EXCLUDED.full_name,
                email          = EXCLUDED.email,
                department     = EXCLUDED.department,
                team           = EXCLUDED.team,
                org_area       = EXCLUDED.org_area,
                org_level      = EXCLUDED.org_level,
                manager_emp_id = EXCLUDED.manager_emp_id,
                status         = 'active',
                is_active      = true,
                updated_at     = now()
        """, s["emp_id"], s["full_name"], s["email"],
             s["department"], s["team"], s["org_area"],
             s["org_level"], s["manager_emp_id"])


async def mark_inactive_stakeholders(conn, current_emp_ids: list[str]):
    """
    Enhancement 015: Mark stakeholders not in the current snapshot as inactive.
    Profile and history are preserved — only status changes.
    """
    if not current_emp_ids:
        return

    result = await conn.execute("""
        UPDATE stakeholders
        SET status = 'inactive', is_active = false, updated_at = now()
        WHERE emp_id != ALL($1::text[])
          AND status = 'active'
          AND is_active = true
    """, current_emp_ids)

    # Extract count from result string e.g. "UPDATE 5"
    try:
        count = int(result.split()[-1])
        if count > 0:
            print(f"  Marked {count} stakeholders as inactive (not in current snapshot)")
    except Exception:
        pass


async def apply_key_contact_tags(conn):
    """Enhancement 007: Auto-apply Key Contact tag to all active L0-L2 stakeholders."""
    tag_id = await conn.fetchval("""
        INSERT INTO tags (label) VALUES ('Key Contact')
        ON CONFLICT (label) DO UPDATE SET label = EXCLUDED.label
        RETURNING id
    """)
    await conn.execute("""
        INSERT INTO stakeholder_tags (stakeholder_id, tag_id)
        SELECT s.id, $1
        FROM stakeholders s
        WHERE s.org_level <= 2
          AND s.is_active = true
          AND s.status = 'active'
          AND NOT EXISTS (
              SELECT 1 FROM stakeholder_tags st
              WHERE st.stakeholder_id = s.id AND st.tag_id = $1
          )
        ON CONFLICT DO NOTHING
    """, tag_id)


async def seed_user_passwords(conn):
    """Enhancement 003: seed initial passwords for users who don't have one."""
    import bcrypt
    users = await conn.fetch("SELECT id, emp_id FROM users WHERE password_hash IS NULL")
    for u in users:
        hashed = bcrypt.hashpw(u["emp_id"].encode(), bcrypt.gensalt()).decode()
        await conn.execute("""
            UPDATE users SET password_hash = $1, must_change_password = true WHERE id = $2
        """, hashed, u["id"])
    if users:
        print(f"  Passwords seeded for {len(users)} users (default: emp_id)")
