-- Table: fact_tickets
-- Description: Holds individual service ticket records linked to the category dimension.
-- Grain: One row per unique ticket (TICKET_ID).

CREATE OR REPLACE TABLE fact_tickets AS
SELECT
    t.TICKET_ID AS ticket_id,
    d.category_id,
    TRY_CAST(t.CREATED AS DATE) AS created_date,
    TRY_CAST(t.CLOSED AS DATE) AS closed_date,
    t.AREA AS area,
    t.STATE AS state,
    t.VIA AS via,
    t.CUST_ID AS cust_id,
    t.PLAN AS plan,
    t.SOURCE_FILE AS source_file
FROM raw_tickets t
LEFT JOIN dim_category d
    ON t.ISSUE = d.category_name;