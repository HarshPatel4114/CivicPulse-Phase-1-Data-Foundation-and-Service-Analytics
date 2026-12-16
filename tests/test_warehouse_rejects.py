import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.warehouse.build_warehouse import build_warehouse


def test_empty_created_timestamp_is_preserved_and_rejected(tmp_path):
    input_dir = tmp_path / "csv_files"
    input_dir.mkdir()
    monthly_file = input_dir / "TB_tickets_2025_11.csv"
    monthly_file.write_text(
        "TICKET_ID,CREATED,CLOSED,ISSUE,AREA,STATE,VIA,CUST_NAME,PHONE,CUST_ID,PLAN\n"
        "TB_TEST_001,,,NO INTERNET,TEST AREA,OPEN,APP,Test Resident,0000000000,C_TEST,HOME\n",
        encoding="utf-8",
    )
    (input_dir / "TB_tickets_targets.csv").write_text(
        "ISSUE,HOME_HRS,BUSINESS_HRS\nNO INTERNET,24,4\n",
        encoding="utf-8",
    )
    database_path = tmp_path / "test_warehouse.duckdb"

    build_warehouse(input_dir, database_path)

    with duckdb.connect(str(database_path), read_only=True) as connection:
        tables = {row[0] for row in connection.execute("SHOW TABLES").fetchall()}
        assert "ticket_rejects" in tables

        raw_count = connection.execute("SELECT COUNT(*) FROM raw_tickets").fetchone()[0]
        loaded_count = connection.execute("SELECT COUNT(*) FROM fact_tickets").fetchone()[0]
        rejected_count = connection.execute(
            "SELECT COUNT(DISTINCT record_id) FROM ticket_rejects"
        ).fetchone()[0]
        reject = connection.execute(
            "SELECT reason_code, source_file FROM ticket_rejects"
        ).fetchone()

    assert reject == ("MISSING_CREATED_AT", "TB_tickets_2025_11.csv")
    assert raw_count == 1
    assert loaded_count == 0
    assert rejected_count == 1
    assert raw_count == loaded_count + rejected_count
