-- Table: daily_tickets
-- Description: Holds daily aggregated ticket counts by category.
-- Grain: One row per created date per category.

CREATE OR REPLACE TABLE daily_tickets AS
SELECT
    created_date,
    category_id,
    COUNT(*) AS total_tickets
FROM fact_tickets
GROUP BY
    created_date,
    category_id;