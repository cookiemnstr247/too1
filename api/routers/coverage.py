from fastapi import APIRouter, Depends
from api.db import get_db
from datetime import date, timedelta

router = APIRouter()


@router.get("/dashboard/{auditor_id}")
async def my_dashboard(auditor_id: int, db=Depends(get_db)):
    cutoff = date.today() - timedelta(days=180)

    total = await db.fetchval("""
        SELECT COUNT(*) FROM assignments WHERE auditor_id = $1 AND is_active = true
    """, auditor_id)

    contacted = await db.fetchval("""
        SELECT COUNT(DISTINCT a.stakeholder_id)
        FROM assignments a
        JOIN interactions i ON i.stakeholder_id = a.stakeholder_id
        WHERE a.auditor_id = $1 AND a.is_active = true AND i.occurred_at >= $2
    """, auditor_id, cutoff)

    # Bug 003 fix + Enhancement 001 + Enhancement 002
    # Overdue: L0-L2 Key Contact, had contact before but lapsed > 6 months
    # Uses GREATEST(assigned_at, last_contact) to account for assignment date
    overdue = await db.fetchval("""
        SELECT COUNT(*) FROM (
            SELECT s.id
            FROM stakeholders s
            JOIN assignments a ON a.stakeholder_id = s.id AND a.is_active = true
            JOIN stakeholder_tags st ON st.stakeholder_id = s.id
            JOIN tags t ON t.id = st.tag_id AND t.label = 'Key Contact'
            LEFT JOIN interactions i ON i.stakeholder_id = s.id
            WHERE a.auditor_id = $1
              AND s.org_level <= 2
            GROUP BY s.id, a.assigned_at
            HAVING MAX(i.occurred_at) IS NOT NULL
               AND MAX(i.occurred_at) < $2
        ) overdue_sub
    """, auditor_id, cutoff)

    # Never contacted: assigned > 6 months ago, no interaction ever
    never_contacted = await db.fetchval("""
        SELECT COUNT(*) FROM (
            SELECT s.id
            FROM stakeholders s
            JOIN assignments a ON a.stakeholder_id = s.id AND a.is_active = true
            JOIN stakeholder_tags st ON st.stakeholder_id = s.id
            JOIN tags t ON t.id = st.tag_id AND t.label = 'Key Contact'
            LEFT JOIN interactions i ON i.stakeholder_id = s.id
            WHERE a.auditor_id = $1
              AND s.org_level <= 2
              AND a.assigned_at < $2
            GROUP BY s.id
            HAVING MAX(i.occurred_at) IS NULL
        ) never_sub
    """, auditor_id, cutoff)

    # New assignments: assigned within last 6 months, no interaction yet
    new_assignments = await db.fetchval("""
        SELECT COUNT(*) FROM (
            SELECT s.id
            FROM stakeholders s
            JOIN assignments a ON a.stakeholder_id = s.id AND a.is_active = true
            JOIN stakeholder_tags st ON st.stakeholder_id = s.id
            JOIN tags t ON t.id = st.tag_id AND t.label = 'Key Contact'
            LEFT JOIN interactions i ON i.stakeholder_id = s.id
            WHERE a.auditor_id = $1
              AND s.org_level <= 2
              AND a.assigned_at >= $2
            GROUP BY s.id
            HAVING MAX(i.occurred_at) IS NULL
        ) new_sub
    """, auditor_id, cutoff)

    # Extended coverage: L3+ Key Contacts
    extended_total = await db.fetchval("""
        SELECT COUNT(DISTINCT s.id)
        FROM stakeholders s
        JOIN assignments a ON a.stakeholder_id = s.id AND a.is_active = true
        JOIN stakeholder_tags st ON st.stakeholder_id = s.id
        JOIN tags t ON t.id = st.tag_id AND t.label = 'Key Contact'
        WHERE a.auditor_id = $1 AND s.org_level > 2 AND s.is_active = true
    """, auditor_id)

    extended_contacted = await db.fetchval("""
        SELECT COUNT(DISTINCT s.id)
        FROM stakeholders s
        JOIN assignments a ON a.stakeholder_id = s.id AND a.is_active = true
        JOIN stakeholder_tags st ON st.stakeholder_id = s.id
        JOIN tags t ON t.id = st.tag_id AND t.label = 'Key Contact'
        JOIN interactions i ON i.stakeholder_id = s.id
        WHERE a.auditor_id = $1 AND s.org_level > 2
          AND s.is_active = true AND i.occurred_at >= $2
    """, auditor_id, cutoff)

    pct = round((contacted / total * 100), 1) if total else 0
    ext_pct = round((extended_contacted / extended_total * 100), 1) if extended_total else 0

    return {
        "total_assigned": total,
        "contacted_6m": contacted,
        "pct_contacted": pct,
        "overdue_count": overdue or 0,
        "never_contacted_count": never_contacted or 0,
        "new_assignments_count": new_assignments or 0,
        "extended_total": extended_total or 0,
        "extended_contacted": extended_contacted or 0,
        "extended_pct": ext_pct,
    }


@router.get("/departments")
async def department_coverage(db=Depends(get_db)):
    cutoff = date.today() - timedelta(days=180)

    # Enhancement 025: include last refresh date
    last_refresh = await db.fetchval("""
        SELECT MAX(snapshot_date) FROM org_snapshots WHERE status = 'complete'
    """)

    rows = await db.fetch("""
        SELECT s.department,
               COUNT(DISTINCT s.id) AS total,
               COUNT(DISTINCT i.stakeholder_id) AS contacted
        FROM stakeholders s
        LEFT JOIN interactions i ON i.stakeholder_id = s.id AND i.occurred_at >= $1
        WHERE s.is_active = true
        GROUP BY s.department
        ORDER BY s.department
    """, cutoff)

    return {
        "last_refresh": str(last_refresh) if last_refresh else None,
        "departments": [dict(r) for r in rows]
    }
