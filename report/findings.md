# CivicPulse Phase 1: Findings Report for Tarang Broadband

**Prepared for:** Anoop Menon, Head of Customer Experience, Tarang Broadband Private Limited  
**Prepared by:** Srushti Masal  
**Date:** December 2026  
**Data Sources:** `civicpulse.duckdb` (`fact_tickets`), `data/dashboard_tickets.parquet`, `sql/review_figures.sql`, and `Docs/review_figures.md`  

## Executive Summary

Across 12 months of Tarang Broadband support tickets (`TB_tickets_Nov25_Oct26.zip`), 33,931 tickets were ingested into `fact_tickets` and 32,230 accepted tickets appear in `data/dashboard_tickets.parquet`, with most closed tickets resolved quickly (13.0-hour median close time, 78.7% closed within target) while 1,635 remain open and 1,560 await customer reply. We cannot yet verify an exact area-level SLA or first-time fix rate from the warehouse alone because raw resolution times contain date-quality errors (282.35 average days across 8,836 valid closed rows after excluding 327 inverted-date rows) and the client's `TB_report_formats` PDF provides layout templates rather than a single prose question.

## Key Findings & Supporting Charts

*(Add up to 6 charts under `report/` and link them as `![Description](file.png)`.)*

| Metric | Raw Ingested (`fact_tickets`) | Accepted Dashboard (`data/dashboard_tickets.parquet`) | Traceability / Source |
| --- | ---: | ---: | --- |
| Total Tickets | 33,931 | 32,230 | `Docs/review_figures.md`, `sql/review_figures.sql` |
| Closed / Resolved | 30,589 | 29,035 | `LOWER(state) IN ('closed', 'resolved')` |
| Open Backlog | — | 1,635 | `data/dashboard_tickets.parquet` |
| Awaiting Customer | — | 1,560 | `data/dashboard_tickets.parquet` |
| Avg Resolution (days) | 282.35 (`282.3463`) | — | `fact_tickets` (8,836 valid closed rows) |
| Median Close Time (h) | — | 13.0 | `data/dashboard_tickets.parquet` |
| 90th Percentile Close (h) | — | 72.8 | `data/dashboard_tickets.parquet` |
| Closed Within Target | — | 78.7% | `data/dashboard_tickets.parquet` |

### Alignment with Tarang Broadband Report Formats

* **Weekly Ticket Position layout:** Area, Brought fwd, Created, Resolved, Pending, Beyond time, Remarks (note area-wide outages in remarks)[cite: 7].
* **Monthly Service Report layout:** Area, Tickets, % within time, Repeat tickets, Repeat rate %, FTR % (excluding installation and billing tickets)[cite: 8].
* **Template note:** Sample figures in `TB_report_formats (1).pdf` (such as Kakkanad and Edappally) are format examples only; populate final operational tables from saved `sql/` queries[cite: 7, 8].

## Data Quality & Scope Caveats

* **Inverted dates:** 327 rows have `closed_date < created_date` and are excluded from `avg_resolution_days` so they do not pull the average negative.
* **Sample coverage:** Only 8,836 of 30,589 closed/resolved rows in `fact_tickets` qualify for the 282.35-day average.
* **Warehouse vs. dashboard gap:** 1,701 rows differ between `fact_tickets` (33,931) and `data/dashboard_tickets.parquet` (32,230).
* **Timer & scope rules:** Confirm with Anoop Menon whether SLA timers stop at `RESOLVED` or `CLOSED`, and add `sql/` filters for installation/billing exclusions and area-wide outages before publishing monthly FTR/repeat metrics[cite: 7, 8].

## Recommendations

1. **Quarantine invalid timestamps in the loader:** Block or flag rows where `closed_date < created_date` (327 rows) before writing to `fact_tickets`.
2. **Use the dashboard export for SLA tracking:** Report `13.0 h` median, `72.8 h` p90, and `78.7%` within target from `data/dashboard_tickets.parquet` until raw dates are reconciled.
3. **Add SQL views for weekly/monthly templates:** Save queries under `sql/` for area-level backlog, repeat tickets, and installation/billing exclusions to match the client layouts[cite: 7, 8].