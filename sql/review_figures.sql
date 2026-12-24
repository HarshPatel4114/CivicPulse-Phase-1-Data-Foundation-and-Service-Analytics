-- CivicPulse Review Figures (Reconciling Raw Warehouse vs. Accepted Dashboard Dataset)
-- Database: DuckDB (civicpulse.duckdb) & Parquet (data/dashboard_tickets.parquet)

-- ============================================================================
-- 1. Raw Ingested Figures (fact_tickets — all 12 monthly CSVs)
-- ============================================================================
SELECT
    'raw_fact_tickets' AS dataset,
    COUNT(*) AS total_tickets,
    COUNT(*) FILTER (WHERE LOWER(state) IN ('closed', 'resolved')) AS closed_or_resolved,
    ROUND(
        AVG(DATE_DIFF('day', created_date, closed_date))
        FILTER (
            WHERE LOWER(state) IN ('closed', 'resolved')
              AND closed_date >= created_date
        ),
        2
    ) AS avg_resolution_days_valid,
    COUNT(*) FILTER (
        WHERE LOWER(state) IN ('closed', 'resolved')
          AND closed_date < created_date
    ) AS invalid_negative_date_rows
FROM fact_tickets;

-- ============================================================================
-- 2. Accepted Dashboard Figures (data/dashboard_tickets.parquet)
-- ============================================================================
SELECT
    'accepted_dashboard_parquet' AS dataset,
    COUNT(*) AS total_tickets,
    COUNT(*) FILTER (WHERE UPPER(state) IN ('CLOSED', 'RESOLVED')) AS closed_or_resolved,
    COUNT(*) FILTER (WHERE UPPER(state) = 'OPEN') AS open_backlog,
    COUNT(*) FILTER (WHERE UPPER(state) = 'AWAITING CUSTOMER') AS awaiting_customer,
    ROUND(
        MEDIAN(resolution_hours)
        FILTER (
            WHERE UPPER(state) IN ('CLOSED', 'RESOLVED')
              AND resolution_hours >= 0
        ),
        1
    ) AS median_close_hours,
    ROUND(
        QUANTILE_CONT(resolution_hours, 0.90)
        FILTER (
            WHERE UPPER(state) IN ('CLOSED', 'RESOLVED')
              AND resolution_hours >= 0
        ),
        1
    ) AS p90_close_hours
FROM read_parquet('data/dashboard_tickets.parquet');
