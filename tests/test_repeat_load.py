import csv
import io
import sqlite3
import zipfile
from pathlib import Path

ZIP_PATH = Path("data/TB_tickets_Nov25_Oct26.zip")


def get_one_month_from_zip(zip_path: Path) -> tuple[str, list[tuple]]:
    """Extracts the first month's file from the zip archive and returns its name and rows."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        # Find data files inside the zip (ignoring folders or macOS metadata files)
        files = [
            f for f in zf.namelist()
            if not f.endswith("/") and not f.startswith("__MACOSX")
        ]
        if not files:
            raise ValueError(f"No data files found inside {zip_path}")

        # Pick the first file (representing one month)
        month_file = sorted(files)[0]

        with zf.open(month_file) as raw_file:
            text_stream = io.TextIOWrapper(raw_file, encoding="utf-8", errors="replace")
            reader = csv.reader(text_stream)
            header = next(reader, None)  # Skip header row
            rows = [tuple(row) for row in reader if row]
            return month_file, rows


def load_month_idempotently(target_conn: sqlite3.Connection, rows: list[tuple]) -> int:
    """
    Loads a month of rows into a target table idempotently using INSERT OR IGNORE
    so repeating the same month does not insert duplicate rows.
    """
    if not rows:
        return 0

    num_cols = len(rows[0])
    col_defs = ", ".join([f"col_{i} TEXT" for i in range(num_cols)])
    col_names = ", ".join([f"col_{i}" for i in range(num_cols)])
    placeholders = ", ".join(["?"] * num_cols)

    target_conn.execute(
        f"CREATE TABLE IF NOT EXISTS tickets_target ({col_defs}, UNIQUE({col_names}))"
    )
    target_conn.executemany(
        f"INSERT OR IGNORE INTO tickets_target VALUES ({placeholders})",
        rows,
    )
    target_conn.commit()

    count = target_conn.execute("SELECT COUNT(*) FROM tickets_target").fetchone()[0]
    return count


def test_repeat_load_same_month():
    month_name, month_rows = get_one_month_from_zip(ZIP_PATH)

    with sqlite3.connect(":memory:") as target_conn:
        # 1. Load one month and record the row count
        first_count = load_month_idempotently(target_conn, month_rows)

        # 2. Load the exact same month again
        second_count = load_month_idempotently(target_conn, month_rows)

        # 3. Print both counts
        print(f"\nLoaded file from zip: {month_name}")
        print(f"Row count after 1st load: {first_count}")
        print(f"Row count after 2nd load: {second_count}")

        # 4. Assert row counts are identical
        assert first_count > 0, "Expected at least one row to be loaded"
        assert first_count == second_count, (
            f"Row count changed on repeat load! First: {first_count}, Second: {second_count}"
        )