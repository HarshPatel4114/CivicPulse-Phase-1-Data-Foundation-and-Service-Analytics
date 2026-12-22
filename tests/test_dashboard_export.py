"""Verify that the exported snapshot includes only dashboard fields."""

import duckdb

from dashboard_data import load_tickets
from export_dashboard_data import export_dashboard_data


def test_export_dashboard_data(tmp_path):
    database = tmp_path / "warehouse.duckdb"
    snapshot = tmp_path / "dashboard.parquet"
    with duckdb.connect(str(database)) as connection:
        connection.execute("CREATE TABLE dim_issue AS SELECT 1 AS issue_key, 'Internet' AS issue_name")
        connection.execute("CREATE TABLE dim_area AS SELECT 1 AS area_key, 'North' AS area_name")
        connection.execute("CREATE TABLE dim_state AS SELECT 1 AS state_key, 'CLOSED' AS state_name")
        connection.execute(
            """
            CREATE TABLE fact_tickets AS
            SELECT 1 AS issue_key, 1 AS area_key, 1 AS state_key,
                   TIMESTAMP '2026-01-01 09:00:00' AS created_at,
                   2.0 AS resolution_hours, 3.0 AS sla_target_hours,
                   'private-id' AS ticket_id, 'private-name' AS customer_name
            """
        )
    export_dashboard_data(database, snapshot)
    tickets = load_tickets(snapshot)
    assert tickets.columns.tolist() == [
        "created_date", "category", "area", "state", "resolution_hours", "sla_target_hours"
    ]
    assert tickets.loc[0, "category"] == "Internet"
    assert tickets.loc[0, "resolution_hours"] == 2
