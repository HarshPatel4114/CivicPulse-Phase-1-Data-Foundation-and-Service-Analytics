# CivicPulse Phase 1: Findings Report for Tarang Broadband

| Report details | Information |
|---|---|
| **Prepared for** | Anoop Menon, Head of Customer Experience, Tarang Broadband Private Limited |
| **Prepared by** | Harsh P. Patel |
| **Date** | December 2026 |
| **Data sources** | `civicpulse.duckdb` (`fact_tickets`), `data/dashboard_tickets.parquet`, `sql/review_figures.sql`, and `Docs/review_figures.md` |

## Source files

| Source | Contents |
|---|---|
| `TB_tickets_YYYY_MM.csv` | Twelve monthly CSV files. Each contains `TICKET_ID`, `CREATED`, `CLOSED`, `ISSUE`, `AREA`, `STATE`, `VIA`, `CUST_NAME`, `PHONE`, `CUST_ID`, and `PLAN`. |
| `TB_tickets_targets.csv` | Contains `ISSUE`, `HOME_HRS`, and `BUSINESS_HRS`. Supplies response-time targets by issue and plan class. |

The target file contains no penalty rates, monthly penalty caps, or site-level targets. The model does not calculate penalty amounts.

## Warehouse tables

### `raw_tickets`

| Item | Description |
|---|---|
| Row grain | One row per source CSV row. All eleven source values are preserved as text. |
| `record_id` | Unique warehouse identifier for a source row. Duplicate `TICKET_ID` values remain distinct. |
| `source_file` | Monthly CSV filename. |
| `loaded_at` | Timestamp when the warehouse build loaded the row. |
| Blank fields | Remain blank strings. |
| Purpose | Preserves the unaltered source data for traceability. |

### `ticket_rejects`

| Item | Description |
|---|---|
| Row grain | One row per source row and fatal data-quality issue. The source row remains in `raw_tickets`. |
| Columns | `reject_id`, `record_id`, `ticket_id`, `reason_code`, `reason_description`, `source_file`, `detected_at` |
| Required values | Every reject entry has a nonblank `reason_code` and `source_file`. |
| Duplicate IDs | The first source occurrence is retained for analysis. Later occurrences are rejected. |
| Open tickets | A blank `CLOSED` value is allowed. |
| Reconciliation | One source row can have multiple issues, so reject-entry count may exceed rejected-record count. Count distinct rejected `record_id` values. |

The reconciliation is `raw_tickets = fact_tickets + distinct rejected records`.

| Fatal reason codes used by the current build |
|---|
| `MISSING_TICKET_ID` |
| `MISSING_CREATED_AT` |
| `INVALID_CREATED_AT` |
| `INVALID_CLOSED_AT` |
| `CLOSED_BEFORE_CREATED` |
| `MISSING_AREA` |
| `DUPLICATE_TICKET_ID` |

### `run_log`

| Item | Description |
|---|---|
| Row grain | One row per complete warehouse build. |
| Run details | `run_id`, `started_at`, `completed_at`, `run_status`, `error_message`, `source_files` |
| Record counts | `total_records`, `accepted_records`, `rejected_records` |
| Counting | Accepted and rejected counts are distinct source rows. Rejected rows have at least one fatal reason. |

### Dimensions

| Table | Grain and fields |
|---|---|
| `dim_area` | One normalized area. Fields are `area_key` and `area_name`. |
| `dim_issue` | One normalized issue label. Fields are `issue_key` and `issue_name`. Normalization trims whitespace and folds case only. No synonym mapping is assumed. |
| `dim_state` | One normalized ticket state. Fields are `state_key` and `state_name`. |
| `dim_channel` | One normalized intake channel from `VIA`. Fields are `channel_key` and `channel_name`. |
| `dim_plan` | One source plan. Fields are `plan_key`, `plan_name`, and `plan_class`. `HOME`, `HOME 100`, and `HOME 300` map to `HOME`. `BIZ` and `BUSINESS` map to `BUSINESS`. Blank plans have no dimension key. |
| `dim_date` | One calendar day. Fields are `date_key` (`YYYYMMDD`), `full_date`, `day`, `month`, `quarter`, and `year`. Includes parsed creation and completion dates used by facts. |

### `issue_sla_targets`

| Item | Description |
|---|---|
| Fields | `issue_name`, `home_hours`, and `business_hours`, loaded from the target CSV as supplied. |
| Matching | Targets join to facts using normalized issue labels and plan class. |
| Unmatched issues | Source issue labels without an exact normalized target match have no SLA target. Synonyms are not inferred. |

### `fact_tickets`

| Item | Description |
|---|---|
| Row grain | One accepted ticket source row, keyed by `record_id`. |
| Identifiers | `ticket_id`, creation/completion date keys, and area/issue/state/channel/plan keys. |
| Timestamps and measures | Parsed `created_at` and `closed_at`, `resolution_hours`, `sla_target_hours`, and `sla_breached`. |
| SLA breach | `sla_breached` is null when the ticket is not closed or has no matching target. It is true when resolution time exceeds the target. |
| Scope | Response-time comparison only. No financial penalty is calculated. |

### `daily_area_summary`

| Item | Description |
|---|---|
| Row grain | One row per creation date and area, grouped from `fact_tickets`. |
| Grouping fields | `date_key`, `area_key` |
| Measures | `total_tickets`, `closed_tickets`, `open_tickets`, `awaiting_customer_tickets`, `sla_breaches`, `tickets_without_sla_target` |
| Closed tickets | Includes `CLOSED` and `RESOLVED`. Other states remain visible in the fact table and are not silently grouped as closed. |

## Parsing and preservation rules

| Rule | Behavior |
|---|---|
| Timestamp parsing | `CREATED` and nonblank `CLOSED` values are parsed from supported day-first and ISO timestamp formats. Original strings remain in `raw_tickets`. |
| Invalid completion | Rows with an invalid completion timestamp or completion before creation are rejected from the fact table and recorded in `ticket_rejects`. |
| Missing completion | Expected for tickets that have not closed. |
| Duplicate IDs | Raw duplicate ticket IDs are never deleted. Only later occurrences are excluded from the analytical fact table and recorded as rejects. |
| Customer fields | No customer fields are copied into the fact table. Customer details remain in the raw source layer. |
