CREATE TABLE IF NOT EXISTS tasks (
    id              SERIAL PRIMARY KEY,
    assigned_to     INTEGER REFERENCES users(id),
    stakeholder_id  INTEGER REFERENCES stakeholders(id),
    source_type     TEXT, -- 'org_change', 'coverage_gap', 'manual'
    source_id       INTEGER,
    description     TEXT NOT NULL,
    due_date        DATE,
    status          TEXT DEFAULT 'open', -- 'open', 'done', 'dismissed'
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS notifications (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER REFERENCES users(id),
    type            TEXT NOT NULL,
    message         TEXT NOT NULL,
    reference_id    INTEGER,
    read_at         TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT now()
);
