-- CivicPulse: Reproducing query for client review figures
-- Source table: fact_tickets
-- Note: Excludes 327 rows where closed_date < created_date from avg_resolution_days

SELECT
    COUNT(*) AS total_tickets,
    SUM(CASE WHEN LOWER(state) IN ('closed', 'resolved') THEN 1 ELSE 0 END) AS closed_tickets,
    ROUND(
        AVG(
            CASE
                WHEN closed_date IS NOT NULL AND closed_date >= created_date
                THEN DATE_DIFF('day', created_date, closed_date)
            END
        ),
        2
    ) AS avg_resolution_days
FROM fact_tickets;