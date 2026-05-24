CREATE TABLE IF NOT EXISTS reporting_lines (
    id              SERIAL PRIMARY KEY,
    snapshot_id     INTEGER REFERENCES org_snapshots(id),
    manager_emp_id  TEXT NOT NULL,
    report_emp_id   TEXT NOT NULL,
    effective_date  DATE NOT NULL
);
