"""
Refreshes coverage snapshot metrics after each ingestion run.
Calculates contact rates by org_level for the last 6 months.
"""
from datetime import date, timedelta


async def refresh_coverage(conn, snapshot_date: date):
    cutoff_6m = snapshot_date - timedelta(days=180)

    # Get distinct org levels
    levels = await conn.fetch("SELECT DISTINCT org_level FROM stakeholders WHERE is_active = true")

    for row in levels:
        level = row["org_level"]

        total = await conn.fetchval(
            "SELECT COUNT(*) FROM stakeholders WHERE org_level = $1 AND is_active = true", level
        )

        contacted = await conn.fetchval("""
            SELECT COUNT(DISTINCT s.id)
            FROM stakeholders s
            JOIN interactions i ON i.stakeholder_id = s.id
            WHERE s.org_level = $1
              AND s.is_active = true
              AND i.occurred_at >= $2
        """, level, cutoff_6m)

        pct = round((contacted / total * 100), 1) if total > 0 else 0.0

        await conn.execute("""
            INSERT INTO coverage_snapshots
                (period, org_level, total_stakeholders, contacted_count, pct_covered)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT DO NOTHING
        """, snapshot_date, level, total, contacted, pct)
