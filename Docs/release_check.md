# Release Check — PII Audit & One-Command Pipeline Rebuild

**Date:** 2026-12-31  
**Checked by:** Srushti Masal  

## 1. Personal Data (PII) Check
- **Fields searched:** Names, phone numbers, mobile numbers, emails, addresses, `customer_id`, `account_no`, `pan`, `aadhaar`.
- **Search result:** Only non-personal column names matched (`issue_name`, `state_name`, `channel_name` in `src/warehouse/build_warehouse.py`).
- **Dashboard dataset (`data/dashboard_tickets.parquet`):** Only non-PII columns present (`created_date`, `category`, `area`, `state`, `resolution_hours`, `sla_target_hours`).
- **Conclusion:** No personal data appears outside the raw input archive (`data/TB_tickets_Nov25_Oct26.zip`).

## 2. One-Command Rebuild Check
- **Databases removed:** `civicpulse.db`, `civicpulse.duckdb`
- **Command executed:** `python run_pipeline.py`
- **Result:** Rebuilt all tables (`dim_category`, `fact_tickets`, `daily_tickets`) without errors.
- **Verified row count (`fact_tickets`):** `33,931` rows.