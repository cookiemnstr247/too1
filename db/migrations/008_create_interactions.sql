CREATE TABLE IF NOT EXISTS interactions (
    id                  SERIAL PRIMARY KEY,
    stakeholder_id      INTEGER REFERENCES stakeholders(id),
    logged_by           INTEGER REFERENCES users(id),
    interaction_type    TEXT NOT NULL, -- 'meeting', 'call', 'email', 'informal'
    notes               TEXT,
    occurred_at         DATE NOT NULL,
    created_at          TIMESTAMPTZ DEFAULT now(),
    updated_at          TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS interaction_attendees (
    id                  SERIAL PRIMARY KEY,
    interaction_id      INTEGER REFERENCES interactions(id) ON DELETE CASCADE,
    stakeholder_id      INTEGER REFERENCES stakeholders(id),
    auditor_id          INTEGER REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS stakeholder_notes (
    id              SERIAL PRIMARY KEY,
    stakeholder_id  INTEGER REFERENCES stakeholders(id),
    author_id       INTEGER REFERENCES users(id),
    note_text       TEXT NOT NULL,
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);
