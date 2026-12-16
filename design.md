# CivicPulse Ticket Analytics Design

## Source files

The source folder contains twelve monthly CSV files named
`TB_tickets_YYYY_MM.csv` and one SLA target file named
`TB_tickets_targets.csv`.

Each monthly file has these original fields:

`TICKET_ID`, `CREATED`, `CLOSED`, `ISSUE`, `AREA`, `STATE`, `VIA`,
`CUST_NAME`, `PHONE`, `CUST_ID`, and `PLAN`.

The target file has `ISSUE`, `HOME_HRS`, and `BUSINESS_HRS`. It supplies
response-time targets by issue and plan class. It contains no penalty rates,
monthly penalty caps, or site-level targets, so this model does not calculate
penalty amounts.

## Warehouse tables

### `raw_tickets`

One row per source CSV row, preserving all eleven source values as text. Adds:

| Column | Meaning |
|---|---|
| `record_id` | Unique warehouse identifier for a source row; duplicate `TICKET_ID` values remain distinct. |
| `source_file` | Monthly CSV filename. |
| `loaded_at` | Timestamp the warehouse build loaded the row. |

Blank source fields remain blank strings in this table. This is the traceable,
unaltered source layer.

### `ticket_rejects`

One row for each source row and each fatal data-quality issue. Columns:
`reject_id`, `record_id`, `ticket_id`, `reason_code`, `reason_description`,
`source_file`, and `detected_at`. The source row remains in `raw_tickets`.

Fatal reasons used by the current build are `MISSING_TICKET_ID`,
`MISSING_CREATED_AT`, `INVALID_CREATED_AT`, `INVALID_CLOSED_AT`,
`CLOSED_BEFORE_CREATED`, `MISSING_AREA`, and `DUPLICATE_TICKET_ID`.
For duplicate IDs, the first source occurrence is retained for analysis and
later occurrences are rejected. A blank `CLOSED` is allowed for an open ticket.
Every reject entry has a nonblank `reason_code` and `source_file`. Since one
source row can have multiple issues, reject-entry count may exceed rejected
record count. Reconciliation uses distinct rejected `record_id` values:
`raw_tickets = fact_tickets + distinct rejected records`.

### `run_log`

One row for each complete warehouse build: `run_id`, `started_at`,
`completed_at`, `run_status`, `total_records`, `accepted_records`,
`rejected_records`, `error_message`, and `source_files`. Accepted and rejected
counts are distinct source rows; rejected rows have at least one fatal reason.

### Dimensions

| Table | Grain and fields |
|---|---|
| `dim_area` | One normalized area; `area_key`, `area_name`. |
| `dim_issue` | One normalized issue label; `issue_key`, `issue_name`. Normalization trims whitespace and folds case only; no synonym mapping is assumed. |
| `dim_state` | One normalized ticket state; `state_key`, `state_name`. |
| `dim_channel` | One normalized intake channel from `VIA`; `channel_key`, `channel_name`. |
| `dim_plan` | One source plan; `plan_key`, `plan_name`, `plan_class`. `HOME`, `HOME 100`, and `HOME 300` map to `HOME`; `BIZ` and `BUSINESS` map to `BUSINESS`; blank plans have no dimension key. |
| `dim_date` | One calendar day; `date_key` (`YYYYMMDD`), `full_date`, `day`, `month`, `quarter`, and `year`. Includes parsed creation and completion dates used by facts. |

### `issue_sla_targets`

Loads the target CSV as supplied: `issue_name`, `home_hours`, and
`business_hours`. Targets join to facts using normalized issue labels and plan
class. Source issue labels without an exact normalized target match have no SLA
target; synonyms are not inferred.

### `fact_tickets`

One accepted ticket source row, keyed by `record_id`. Includes `ticket_id`,
creation/completion date keys, area/issue/state/channel/plan keys, parsed
`created_at` and `closed_at`, `resolution_hours`, `sla_target_hours`, and
`sla_breached`. `sla_breached` is null when the ticket is not closed or has no
matching target. It is true when resolution time exceeds the target. This is a
response-time comparison only, not a financial penalty calculation.

### `daily_area_summary`

One row per creation date and area, grouped from `fact_tickets`. Contains
`date_key`, `area_key`, `total_tickets`, `closed_tickets`, `open_tickets`,
`awaiting_customer_tickets`, `sla_breaches`, and `tickets_without_sla_target`.
“Closed” includes `CLOSED` and `RESOLVED`; other states remain visible in the
fact table and are not silently grouped as closed.

## Parsing and preservation rules

`CREATED` and nonblank `CLOSED` values are parsed from the source's supported
day-first and ISO timestamp formats. Original strings are retained in
`raw_tickets`. Rows with an invalid completion timestamp or completion before
creation are rejected from the fact table and recorded in `ticket_rejects`.
Missing completion timestamps are expected for tickets that have not closed.

Raw duplicate ticket IDs are never deleted. Only later occurrences are
excluded from the analytical fact table and recorded as rejects. No customer
fields are copied into the fact table; customer details remain in the raw
source layer.
