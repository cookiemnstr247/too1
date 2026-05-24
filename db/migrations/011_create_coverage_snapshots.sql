CREATE TABLE IF NOT EXISTS coverage_snapshots (
    id                  SERIAL PRIMARY KEY,
    period              DATE NOT NULL,
    org_level           INTEGER NOT NULL,
    total_stakeholders  INTEGER,
    contacted_count     INTEGER,
    pct_covered         NUMERIC(5,2),
    auditor_id          INTEGER REFERENCES users(id),
    created_at          TIMESTAMPTZ DEFAULT now(),
    UNIQUE (period, org_level, auditor_id)
);
