# Measure Definitions & Review Figures

**Status:** Draft for client confirmation  
**Source:** `civicpulse.duckdb` → `fact_tickets`  
**Reproducing Query:** `sql/review_figures.sql`

## Agreed Measure Definitions

| Measure | Definition | Formula / Rule | Recorded Figure |
|---|---|---|---|
| **Total Tickets** | Total tickets ingested across all 12 monthly CSVs. | `COUNT(*)` | `33,931` |
| **Closed / Resolved Tickets** | Tickets in a completed state (case-insensitive). | `LOWER(state) IN ('closed', 'resolved')` | `30,589` |
| **Average Resolution Days** | Mean calendar days from `created_date` to `closed_date` for valid closed rows (`closed_date >= created_date`). | `AVG(DATE_DIFF('day', created_date, closed_date))` | `<NEW_AVG>` |

## Data Quality Note

* **Excluded rows:** **327 rows** where `closed_date < created_date` are excluded from `avg_resolution_days` so they do not skew the average downward. (Without this filter, the average was `-1.28` days.)
* **Client confirmation needed:** Confirm whether these 327 rows should remain excluded in reporting or be corrected upstream in the pipeline.

## How to Reproduce

Run from the repository root:

```powershell
python -c "import duckdb; con = duckdb.connect('civicpulse.duckdb'); q = open('sql/review_figures.sql').read(); print(con.execute(q).fetchall())"