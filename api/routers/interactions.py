from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, validator
from datetime import date, timedelta
from typing import Optional, List
from api.db import get_db

router = APIRouter()

INTERACTION_TYPES = ["meeting", "walkthrough", "other"]
SENTIMENT_OPTIONS = ["Productive", "Neutral", "Guarded", "Concerned"]


class InteractionCreate(BaseModel):
    stakeholder_id: int
    logged_by: int
    interaction_type: str
    notes: Optional[str] = None
    occurred_at: date
    attendee_stakeholder_ids: Optional[List[int]] = []
    attendee_auditor_ids: Optional[List[int]] = []
    sentiment: Optional[str] = None
    is_sensitive: Optional[bool] = False
    nominated_readers: Optional[List[int]] = []
    # Meeting fields
    topics_discussed: Optional[str] = None
    key_information: Optional[str] = None
    commitments: Optional[str] = None
    risk_signals: Optional[str] = None
    next_steps: Optional[str] = None
    # Walkthrough fields
    process_area: Optional[str] = None
    control_owner_confirmed: Optional[bool] = None
    documentation_reviewed: Optional[bool] = None
    gaps_noted: Optional[str] = None
    design_assessment: Optional[str] = None

    @validator("occurred_at")
    def validate_date(cls, v):
        min_date = date.today() - timedelta(days=730)
        max_date = date.today() + timedelta(days=30)
        if v < min_date:
            raise ValueError("Date cannot be more than 2 years in the past")
        if v > max_date:
            raise ValueError("Date cannot be more than 1 month in the future")
        return v


class NoteCreate(BaseModel):
    stakeholder_id: int
    author_id: int
    note_text: str
    is_sensitive: Optional[bool] = False
    nominated_readers: Optional[List[int]] = []


class NoteUpdate(BaseModel):
    note_text: str


class NoteAccessGrant(BaseModel):
    note_id: int
    note_type: str  # 'general' or 'interaction'
    granted_to: int
    granted_by: int


@router.get("/types")
async def get_interaction_types():
    return INTERACTION_TYPES


@router.get("/sentiment-options")
async def get_sentiment_options():
    return SENTIMENT_OPTIONS


@router.get("/check-duplicate")
async def check_duplicate(
    stakeholder_id: int, occurred_at: date,
    interaction_type: str, db=Depends(get_db)
):
    existing = await db.fetchrow("""
        SELECT id FROM interactions
        WHERE stakeholder_id = $1 AND occurred_at = $2 AND interaction_type = $3
    """, stakeholder_id, occurred_at, interaction_type)
    return {"duplicate": existing is not None}


@router.post("/")
async def log_interaction(payload: InteractionCreate, db=Depends(get_db)):
    if payload.interaction_type not in INTERACTION_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid type. Choose from: {INTERACTION_TYPES}")

    interaction_id = await db.fetchval("""
        INSERT INTO interactions (
            stakeholder_id, logged_by, interaction_type, notes, occurred_at,
            sentiment, is_sensitive, topics_discussed, key_information, commitments,
            risk_signals, next_steps, process_area, control_owner_confirmed,
            documentation_reviewed, gaps_noted, design_assessment
        )
        VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17)
        RETURNING id
    """, payload.stakeholder_id, payload.logged_by,
        payload.interaction_type, payload.notes, payload.occurred_at,
        payload.sentiment, payload.is_sensitive,
        payload.topics_discussed, payload.key_information,
        payload.commitments, payload.risk_signals, payload.next_steps,
        payload.process_area, payload.control_owner_confirmed,
        payload.documentation_reviewed, payload.gaps_noted, payload.design_assessment)

    # Attendees
    for sid in (payload.attendee_stakeholder_ids or []):
        await db.execute("""
            INSERT INTO interaction_attendees (interaction_id, stakeholder_id) VALUES ($1, $2)
        """, interaction_id, sid)
    for uid in (payload.attendee_auditor_ids or []):
        await db.execute("""
            INSERT INTO interaction_attendees (interaction_id, auditor_id) VALUES ($1, $2)
        """, interaction_id, uid)

    # Enhancement 029: sensitivity access list
    if payload.is_sensitive:
        # Author always has access
        await db.execute("""
            INSERT INTO note_access (note_id, note_type, granted_to, granted_by)
            VALUES ($1, 'interaction', $2, $2)
        """, interaction_id, payload.logged_by)
        # Nominated readers
        for reader_id in (payload.nominated_readers or []):
            await db.execute("""
                INSERT INTO note_access (note_id, note_type, granted_to, granted_by)
                VALUES ($1, 'interaction', $2, $3)
                ON CONFLICT DO NOTHING
            """, interaction_id, reader_id, payload.logged_by)

    # Enhancement 008: audit log
    await db.execute("""
        INSERT INTO audit_log (table_name, record_id, action, changed_by, new_value)
        VALUES ('interactions', $1, 'insert', $2, $3::jsonb)
    """, interaction_id, payload.logged_by,
        f'{{"stakeholder_id": {payload.stakeholder_id}, "type": "{payload.interaction_type}"}}')

    return {"id": interaction_id}


@router.delete("/{interaction_id}")
async def delete_interaction(interaction_id: int, deleted_by: int, db=Depends(get_db)):
    # Enhancement 008: log before delete
    await db.execute("""
        INSERT INTO audit_log (table_name, record_id, action, changed_by)
        VALUES ('interactions', $1, 'delete', $2)
    """, interaction_id, deleted_by)
    await db.execute("DELETE FROM interactions WHERE id = $1", interaction_id)
    return {"deleted": interaction_id}


@router.post("/notes")
async def add_note(payload: NoteCreate, db=Depends(get_db)):
    note_id = await db.fetchval("""
        INSERT INTO stakeholder_notes (stakeholder_id, author_id, note_text, is_sensitive)
        VALUES ($1, $2, $3, $4) RETURNING id
    """, payload.stakeholder_id, payload.author_id,
        payload.note_text, payload.is_sensitive)

    # Enhancement 029: sensitivity access
    if payload.is_sensitive:
        await db.execute("""
            INSERT INTO note_access (note_id, note_type, granted_to, granted_by)
            VALUES ($1, 'general', $2, $2)
        """, note_id, payload.author_id)
        for reader_id in (payload.nominated_readers or []):
            await db.execute("""
                INSERT INTO note_access (note_id, note_type, granted_to, granted_by)
                VALUES ($1, 'general', $2, $3) ON CONFLICT DO NOTHING
            """, note_id, reader_id, payload.author_id)

    # Enhancement 008: audit log
    await db.execute("""
        INSERT INTO audit_log (table_name, record_id, action, changed_by,
                               new_value)
        VALUES ('stakeholder_notes', $1, 'insert', $2, $3::jsonb)
    """, note_id, payload.author_id,
        f'{{"stakeholder_id": {payload.stakeholder_id}}}')

    return {"id": note_id}


@router.put("/notes/{note_id}")
async def update_note(note_id: int, payload: NoteUpdate,
                      updated_by: int = None, db=Depends(get_db)):
    old = await db.fetchrow("SELECT note_text FROM stakeholder_notes WHERE id = $1", note_id)
    await db.execute("""
        UPDATE stakeholder_notes SET note_text = $1, updated_at = now() WHERE id = $2
    """, payload.note_text, note_id)

    # Enhancement 008: audit log
    if updated_by and old:
        await db.execute("""
            INSERT INTO audit_log (table_name, record_id, action, changed_by,
                                   old_value, new_value)
            VALUES ('stakeholder_notes', $1, 'update', $2, $3::jsonb, $4::jsonb)
        """, note_id, updated_by,
            f'{{"note_text": "{old["note_text"][:100]}"}}',
            f'{{"note_text": "{payload.note_text[:100]}"}}')

    return {"updated": note_id}


@router.delete("/notes/{note_id}")
async def delete_note(note_id: int, deleted_by: int = None, db=Depends(get_db)):
    # Enhancement 008: audit log
    if deleted_by:
        await db.execute("""
            INSERT INTO audit_log (table_name, record_id, action, changed_by)
            VALUES ('stakeholder_notes', $1, 'delete', $2)
        """, note_id, deleted_by)
    await db.execute("DELETE FROM note_access WHERE note_id = $1 AND note_type = 'general'", note_id)
    await db.execute("DELETE FROM stakeholder_notes WHERE id = $1", note_id)
    return {"deleted": note_id}


@router.post("/notes/grant-access")
async def grant_note_access(payload: NoteAccessGrant, db=Depends(get_db)):
    await db.execute("""
        INSERT INTO note_access (note_id, note_type, granted_to, granted_by)
        VALUES ($1, $2, $3, $4) ON CONFLICT DO NOTHING
    """, payload.note_id, payload.note_type, payload.granted_to, payload.granted_by)
    return {"granted": True}


@router.delete("/notes/revoke-access/{note_id}/{user_id}")
async def revoke_note_access(note_id: int, user_id: int, note_type: str, db=Depends(get_db)):
    await db.execute("""
        DELETE FROM note_access WHERE note_id = $1 AND note_type = $2 AND granted_to = $3
    """, note_id, note_type, user_id)
    return {"revoked": True}
