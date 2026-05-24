from fastapi import APIRouter, Depends, HTTPException
from api.db import get_db
from typing import Optional

router = APIRouter()


@router.get("/")
async def list_stakeholders(
    search: str = "",
    org_level: int = None,
    department: str = "",
    page: int = 1,
    page_size: int = 50,
    db=Depends(get_db)
):
    if search and len(search) < 5:
        return {"stakeholders": [], "total": 0, "page": page, "last_refresh": None}

    last_refresh = await db.fetchval("""
        SELECT MAX(snapshot_date) FROM org_snapshots WHERE status = 'complete'
    """)

    base_query = """
        FROM stakeholders s
        LEFT JOIN assignments a ON a.stakeholder_id = s.id AND a.is_active = true
        LEFT JOIN users u ON u.id = a.auditor_id
        LEFT JOIN interactions i ON i.stakeholder_id = s.id
        WHERE s.is_active = true AND s.status = 'active'
    """
    params = []

    if search:
        params.append(f"%{search}%")
        base_query += f" AND (s.full_name ILIKE ${len(params)} OR s.email ILIKE ${len(params)})"
    if org_level is not None:
        params.append(org_level)
        base_query += f" AND s.org_level = ${len(params)}"
    if department:
        params.append(department)
        base_query += f" AND s.department = ${len(params)}"

    count_params = list(params)
    total = await db.fetchval(
        f"SELECT COUNT(DISTINCT s.id) {base_query}", *count_params
    )

    offset = (page - 1) * page_size
    params.append(page_size)
    params.append(offset)

    rows = await db.fetch(f"""
        SELECT s.id, s.emp_id, s.full_name, s.email, s.department, s.team,
               s.org_area, s.org_level, s.manager_emp_id, s.status,
               u.full_name AS assigned_auditor,
               MAX(i.occurred_at) AS last_contact
        {base_query}
        GROUP BY s.id, u.full_name
        ORDER BY s.org_level, s.full_name
        LIMIT ${len(params)-1} OFFSET ${len(params)}
    """, *params)

    return {
        "stakeholders": [dict(r) for r in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "last_refresh": str(last_refresh) if last_refresh else None
    }


@router.get("/export")
async def export_stakeholders(db=Depends(get_db)):
    rows = await db.fetch("""
        SELECT s.full_name, s.email, s.department, s.team, s.org_level,
               u.full_name AS assigned_auditor,
               MAX(i.occurred_at) AS last_contact,
               STRING_AGG(DISTINCT t.label, ', ') AS tags
        FROM stakeholders s
        LEFT JOIN assignments a ON a.stakeholder_id = s.id AND a.is_active = true
        LEFT JOIN users u ON u.id = a.auditor_id
        LEFT JOIN interactions i ON i.stakeholder_id = s.id
        LEFT JOIN stakeholder_tags st ON st.stakeholder_id = s.id
        LEFT JOIN tags t ON t.id = st.tag_id
        WHERE s.is_active = true AND s.status = 'active'
        GROUP BY s.id, u.full_name
        ORDER BY s.org_level, s.full_name
    """)
    return [dict(r) for r in rows]


@router.get("/my/{auditor_id}")
async def my_stakeholders(auditor_id: int, db=Depends(get_db)):
    last_refresh = await db.fetchval("""
        SELECT MAX(snapshot_date) FROM org_snapshots WHERE status = 'complete'
    """)
    rows = await db.fetch("""
        SELECT s.id, s.full_name, s.email, s.department, s.team, s.org_level,
               MAX(i.occurred_at) AS last_contact
        FROM stakeholders s
        JOIN assignments a ON a.stakeholder_id = s.id AND a.is_active = true
        LEFT JOIN interactions i ON i.stakeholder_id = s.id
        WHERE a.auditor_id = $1 AND s.is_active = true AND s.status = 'active'
        GROUP BY s.id
        ORDER BY last_contact ASC NULLS FIRST
    """, auditor_id)
    return {
        "stakeholders": [dict(r) for r in rows],
        "last_refresh": str(last_refresh) if last_refresh else None
    }


@router.get("/{stakeholder_id}/profile")
async def get_profile(stakeholder_id: int, requesting_user_id: int = None, db=Depends(get_db)):
    s = await db.fetchrow("""
        SELECT s.id, s.emp_id, s.full_name, s.email, s.department, s.team,
               s.org_area, s.org_level, s.manager_emp_id, s.is_active, s.status,
               m.full_name AS manager_name,
               u.full_name AS assigned_auditor, u.id AS auditor_id,
               a.assigned_at
        FROM stakeholders s
        LEFT JOIN stakeholders m ON m.emp_id = s.manager_emp_id
        LEFT JOIN assignments a ON a.stakeholder_id = s.id AND a.is_active = true
        LEFT JOIN users u ON u.id = a.auditor_id
        WHERE s.id = $1
    """, stakeholder_id)

    if not s:
        raise HTTPException(status_code=404, detail="Stakeholder not found")

    tags = await db.fetch("""
        SELECT t.id, t.label FROM tags t
        JOIN stakeholder_tags st ON st.tag_id = t.id
        WHERE st.stakeholder_id = $1
        ORDER BY t.label
    """, stakeholder_id)

    # Enhancement 006: include interactions where person is an attendee
    interactions = await db.fetch("""
        SELECT DISTINCT i.id, i.interaction_type, i.notes, i.occurred_at,
               u.full_name AS logged_by, i.sentiment, i.is_sensitive,
               i.topics_discussed, i.commitments, i.risk_signals
        FROM interactions i
        JOIN users u ON u.id = i.logged_by
        WHERE i.stakeholder_id = $1
           OR EXISTS (
               SELECT 1 FROM interaction_attendees ia
               WHERE ia.interaction_id = i.id AND ia.stakeholder_id = $1
           )
        ORDER BY i.occurred_at DESC LIMIT 10
    """, stakeholder_id)

    # Enhancement 029: filter sensitive based on requesting user
    can_see_sensitive = False
    if requesting_user_id:
        requester = await db.fetchrow("""
            SELECT is_admin, can_see_sensitive FROM users WHERE id = $1
        """, requesting_user_id)
        if requester:
            can_see_sensitive = requester["can_see_sensitive"] or requester["is_admin"]

    # Filter sensitive interactions
    filtered_interactions = []
    for ix in interactions:
        if ix["is_sensitive"] and not can_see_sensitive:
            if requesting_user_id:
                has_access = await db.fetchval("""
                    SELECT 1 FROM note_access
                    WHERE note_id = $1 AND note_type = 'interaction' AND granted_to = $2
                """, ix["id"], requesting_user_id)
                # Also check if they're the author
                is_author = await db.fetchval("""
                    SELECT 1 FROM interactions WHERE id = $1 AND logged_by = $2
                """, ix["id"], requesting_user_id)
                if not has_access and not is_author:
                    continue
            else:
                continue
        filtered_interactions.append(dict(ix))

    # Notes with sensitivity filter
    notes_raw = await db.fetch("""
        SELECT n.id, n.note_text, n.created_at, n.updated_at,
               u.full_name AS author, n.author_id, n.is_sensitive
        FROM stakeholder_notes n
        JOIN users u ON u.id = n.author_id
        WHERE n.stakeholder_id = $1
        ORDER BY n.created_at DESC
    """, stakeholder_id)

    filtered_notes = []
    for n in notes_raw:
        if n["is_sensitive"] and not can_see_sensitive:
            if requesting_user_id:
                has_access = await db.fetchval("""
                    SELECT 1 FROM note_access
                    WHERE note_id = $1 AND note_type = 'general' AND granted_to = $2
                """, n["id"], requesting_user_id)
                is_author = n["author_id"] == requesting_user_id
                if not has_access and not is_author:
                    continue
            else:
                continue
        filtered_notes.append(dict(n))

    return {
        **dict(s),
        "tags": [dict(t) for t in tags],
        "interactions": filtered_interactions,
        "notes": filtered_notes,
    }
