import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from run_pipeline import ZIP_PATH, list_monthly_files, load_monthly_files


def test_first_two_months_and_all_twelve_in_run_log():
    monthly_files = list_monthly_files(ZIP_PATH)
    assert len(monthly_files) == 12, f"Expected 12 monthly files, got {len(monthly_files)}"

    with sqlite3.connect(":memory:") as conn:
        # 1. Start here check: load first 2 files and verify both appear in run_log
        load_monthly_files(conn, ZIP_PATH, monthly_files[:2])
        logged_two = conn.execute(
            "SELECT file_name FROM run_log ORDER BY file_name"
        ).fetchall()
        assert [r[0] for r in logged_two] == sorted(monthly_files[:2])

        # 2. Load all 12 files (including re-running the first 2 to confirm idempotency)
        load_monthly_files(conn, ZIP_PATH, monthly_files)

        logged_all = conn.execute(
            "SELECT file_name, COUNT(*) FROM run_log GROUP BY file_name"
        ).fetchall()
        assert len(logged_all) == 12, "Expected 12 distinct months in run_log"
        assert all(cnt == 1 for _, cnt in logged_all), "Each month must appear once in run_log"

        distinct_months_in_tickets = conn.execute(
            "SELECT COUNT(DISTINCT SOURCE_FILE) FROM tickets"
        ).fetchone()[0]
        assert distinct_months_in_tickets == 12


def test_forward_vs_reverse_order_and_zero_duplicates():
    monthly_files = list_monthly_files(ZIP_PATH)
    reverse_files = list(reversed(monthly_files))

    with sqlite3.connect(":memory:") as forward_conn, sqlite3.connect(":memory:") as reverse_conn:
        forward_summary = load_monthly_files(forward_conn, ZIP_PATH, monthly_files)
        reverse_summary = load_monthly_files(reverse_conn, ZIP_PATH, reverse_files)

        print(f"\nForward load total rows: {forward_summary['total_tickets']}")
        print(f"Reverse load total rows: {reverse_summary['total_tickets']}")

        # Done when #2: reverse order gives exact same final row count as forward order
        assert forward_summary["total_tickets"] > 0
        assert forward_summary["total_tickets"] == reverse_summary["total_tickets"]

        # Done when #3: duplicate check query on TICKET_ID returns zero rows
        dup_query = """
            SELECT TICKET_ID, COUNT(*)
            FROM tickets
            GROUP BY TICKET_ID
            HAVING COUNT(*) > 1
        """
        assert forward_conn.execute(dup_query).fetchall() == []
        assert reverse_conn.execute(dup_query).fetchall() == []