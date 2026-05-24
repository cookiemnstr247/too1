-- Enhancement 003: password authentication
ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash TEXT;
ALTER TABLE users ADD COLUMN IF NOT EXISTS must_change_password BOOLEAN DEFAULT true;

-- Enhancement 014: API tokens
CREATE TABLE IF NOT EXISTS api_tokens (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id),
    token       TEXT UNIQUE NOT NULL,
    created_at  TIMESTAMPTZ DEFAULT now(),
    expires_at  TIMESTAMPTZ,
    is_active   BOOLEAN DEFAULT true
);

-- Enhancement 015: stakeholder inactive status
ALTER TABLE stakeholders ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'active';

-- Enhancement 029: sensitivity and access lists
ALTER TABLE stakeholder_notes ADD COLUMN IF NOT EXISTS is_sensitive BOOLEAN DEFAULT false;
ALTER TABLE interactions ADD COLUMN IF NOT EXISTS is_sensitive BOOLEAN DEFAULT false;

CREATE TABLE IF NOT EXISTS note_access (
    id              SERIAL PRIMARY KEY,
    note_id         INTEGER NOT NULL,
    note_type       TEXT NOT NULL, -- 'general' or 'interaction'
    granted_to      INTEGER REFERENCES users(id),
    granted_by      INTEGER REFERENCES users(id),
    granted_at      TIMESTAMPTZ DEFAULT now()
);

-- Enhancement 010: can_see_sensitive flag
ALTER TABLE users ADD COLUMN IF NOT EXISTS can_see_sensitive BOOLEAN DEFAULT false;

CREATE INDEX IF NOT EXISTS idx_note_access_note ON note_access(note_id, note_type);
CREATE INDEX IF NOT EXISTS idx_note_access_user ON note_access(granted_to);
CREATE INDEX IF NOT EXISTS idx_api_tokens_token ON api_tokens(token);
