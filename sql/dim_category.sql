-- Table: dim_category
-- Description: Holds unique ticket issue categories used for grouping and reporting.
-- Grain: One row per unique issue category.

CREATE OR REPLACE TABLE dim_category AS
SELECT
    ROW_NUMBER() OVER (ORDER BY ISSUE) AS category_id,
    ISSUE AS category_name
FROM (
    SELECT DISTINCT ISSUE
    FROM raw_tickets
    WHERE ISSUE IS NOT NULL
);