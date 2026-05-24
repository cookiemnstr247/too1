CREATE TABLE IF NOT EXISTS assignments (
    id              SERIAL PRIMARY KEY,
    stakeholder_id  INTEGER REFERENCES stakeholders(id),
    auditor_id      INTEGER REFERENCES users(id),
    assigned_at     TIMESTAMPTZ DEFAULT now(),
    ended_at        TIMESTAMPTZ,
    is_active       BOOLEAN DEFAULT true,
    assignment_reason TEXT
);
