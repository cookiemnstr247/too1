CREATE TABLE IF NOT EXISTS tags (
    id              SERIAL PRIMARY KEY,
    label           TEXT UNIQUE NOT NULL,
    created_by      INTEGER REFERENCES users(id),
    created_at      TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS stakeholder_tags (
    stakeholder_id  INTEGER REFERENCES stakeholders(id),
    tag_id          INTEGER REFERENCES tags(id),
    added_by        INTEGER REFERENCES users(id),
    added_at        TIMESTAMPTZ DEFAULT now(),
    PRIMARY KEY (stakeholder_id, tag_id)
);
