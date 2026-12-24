# Measure Definitions & Review Figures

**Status:** Draft for client confirmation  
**Client Stakeholder:** Anoop Menon, Head of Customer Experience, Tarang Broadband Private Limited  
**Prepared by:** Srushti Masal  
**Source:** `civicpulse.duckdb` → `fact_tickets` & `data/dashboard_tickets.parquet`  
**Reproducing Query:** `sql/review_figures.sql`

## Agreed Measure Definitions

| Measure | Definition | Formula / Rule | Recorded Figure |
| --- | --- | --- | --- |
| **Total Tickets** | Total tickets ingested across all 12 monthly CSVs (`TB_tickets_Nov25_Oct26.zip`). | `COUNT(*)` | `33,931` |
| **Closed / Resolved Tickets** | Tickets in a completed state (case-insensitive). | `LOWER(state) IN ('closed', 'resolved')` | `30,589` |
| **Average Resolution Days** | Mean calendar days from `created_date` to `closed_date` for valid closed rows (`closed_date >= created_date`). | `AVG(DATE_DIFF('day', created_date, closed_date))` | `282.35` |

## Reconciliation with Streamlit Dashboard

| Measure | Raw Ingested (`fact_tickets`) | Accepted Dashboard (`data/dashboard_tickets.parquet`) | Notes |
| --- | ---: | ---: | --- |
| **Total Tickets** | `33,931` | `32,230` | `1,701` rows filtered out in warehouse/export step |
| **Closed / Resolved** | `30,589` | `29,035` | `CLOSED` (`27,051`) + `RESOLVED` (`1,984`) |
| **Open Backlog** | — | `1,635` | Currently marked `OPEN` |
| **Awaiting Customer** | — | `1,560` | Currently marked `AWAITING CUSTOMER` |
| **Avg Resolution (days)** | `282.35` | — | Valid rows only (`closed_date >= created_date`) |
| **Median Close Time (h)** | — | `13.0` | Dashboard KPI (`resolution_hours`) |
| **90th Percentile Close (h)** | — | `72.8` | Dashboard KPI (`resolution_hours`) |
| **Closed Within Target** | — | `78.7%` | Excludes closures without a valid target/duration |

## Data Quality Note

- **Excluded rows:** **327 rows** where `closed_date < created_date` are excluded from `avg_resolution_days` so they do not skew the average downward. (Without this filter, the average was `-1.28` days.)
- **Client confirmation needed:** Confirm whether these 327 rows should remain excluded in reporting or be corrected upstream in the pipeline.

## How to Reproduce

Run from the repository root:

```powershell
python -c "import duckdb; con = duckdb.connect('civicpulse.duckdb'); q = open('sql/review_figures.sql').read(); print(con.execute(q).fetchall())"