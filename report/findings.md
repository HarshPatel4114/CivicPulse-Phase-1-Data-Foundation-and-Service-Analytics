# CivicPulse Service Analytics — Findings Report

**Client:** Anoop Menon, Head of Customer Experience, Tarang Broadband Private Limited  
**Prepared by:** Srushti Masal  
**Period covered:** 2025-11-01 to 2026-10-31  
**Data source:** `data/dashboard_tickets.parquet` (32,230 accepted tickets) and `sql/review_figures.sql` (33,931 raw tickets)

## Executive Answer
[Write 2–4 plain-English sentences directly answering the client's question here. Include the headline numbers—e.g., 32,230 accepted tickets, 13.0 h median close time, 72.8 h 90th percentile, 1,635 open backlog, and 78.7% closed within target.]

## Key Findings & Charts
*(Include up to 6 charts max. For each chart, embed the image or link it, write a 1–2 sentence takeaway, and cite the exact query/dashboard view.)*

1. **Ticket Volume & Top Categories** — Top drivers are NO INTERNET (7,118), SLOW SPEED (5,686), and FREQUENT DISCONNECTION (4,507). *(Source: Streamlit dashboard `localhost:8501` — Categories ranked by volume)*
2. **[Chart 2 title]** — *(Source: `sql/...` or dashboard)*
3. **[Chart 3 title]** — *(Source: `sql/...` or dashboard)*
*(Keep total charts ≤ 6.)*

## Data Quality & Traceability
- **Dashboard dataset (`data/dashboard_tickets.parquet`):** 32,230 accepted tickets (`27,051` CLOSED, `1,984` RESOLVED, `1,635` OPEN, `1,560` AWAITING CUSTOMER).
- **Raw warehouse (`fact_tickets`):** 33,931 ingested tickets (`sql/review_figures.sql`); 1,701 rows filtered out during warehouse/export processing.
- **Invalid-date note:** 327 closed/resolved rows in `fact_tickets` have `closed_date < created_date` and are excluded from average resolution calculations.

## Recommendations (Max 3)
1. **[Recommendation 1 — Action + target category/metric]**
2. **[Recommendation 2 — Action + target category/metric]**
3. **[Recommendation 3 — Action + target category/metric]**