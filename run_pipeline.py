import csv
import io
import re
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import duckdb

ZIP_PATH = Path("data/TB_tickets_Nov25_Oct26.zip")
DB_PATH = Path("civicpulse.db")
DUCKDB_PATH = Path("civicpulse.duckdb")
SQL_DIR = Path("sql")

MONTHLY_FILE_PATTERN = re.compile(r"^TB_tickets_\d{4}_\d{2}\.csv$")


def list_monthly_files(zip_path: Path = ZIP_PATH) -> list[str]:
    """Returns the sorted list of 12 monthly ticket CSV filenames inside the zip."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        monthly_files = sorted(
            f
            for f in zf.namelist()
            if not f.endswith("/")
            and not f.startswith("__MACOSX")
            and MONTHLY_FILE_PATTERN.match(Path(f).name)
        )
    return monthly_files


def init_tables(conn: sqlite3.Connection) -> None:
    """Creates the tickets table (keyed on TICKET_ID) and run_log table."""
    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                TICKET_ID TEXT PRIMARY KEY,
                CREATED TEXT,
                CLOSED TEXT,
                ISSUE TEXT,
                AREA TEXT,
                STATE TEXT,
                VIA TEXT,
                CUST_NAME TEXT,
                PHONE TEXT,
                CUST_ID TEXT,
                PLAN TEXT,
                SOURCE_FILE TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS run_log (
                file_name TEXT PRIMARY KEY,
                month_tag TEXT UNIQUE,
                rows_read INTEGER NOT NULL,
                rows_loaded INTEGER NOT NULL,
                loaded_at TEXT NOT NULL
            )
            """
        )


def load_monthly_files(
    conn: sqlite3.Connection,
    zip_path: Path = ZIP_PATH,
    file_names: list[str] | None = None,
) -> dict[str, int]:
    """
    Loads the specified monthly CSV files (or all 12 if None) in the given order
    with no duplicate TICKET_ID rows and one entry per month in run_log.
    """
    init_tables(conn)
    target_files = file_names if file_names is not None else list_monthly_files(zip_path)

    with zipfile.ZipFile(zip_path, "r") as zf:
        for file_name in target_files:
            with zf.open(file_name) as raw_file:
                text_stream = io.TextIOWrapper(
                    raw_file, encoding="utf-8", errors="replace"
                )
                reader = csv.reader(text_stream)
                next(reader, None)  # Skip header row
                rows = [
                    tuple(row[:11]) + (file_name,)
                    for row in reader
                    if row and row[0].strip()
                ]

            before_count = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
            with conn:
                conn.executemany(
                    """
                    INSERT OR IGNORE INTO tickets (
                        TICKET_ID, CREATED, CLOSED, ISSUE, AREA, STATE,
                        VIA, CUST_NAME, PHONE, CUST_ID, PLAN, SOURCE_FILE
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    rows,
                )
                after_count = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
                rows_inserted = after_count - before_count
                month_tag = Path(file_name).stem.replace("TB_tickets_", "")

                conn.execute(
                    """
                    INSERT OR REPLACE INTO run_log (
                        file_name, month_tag, rows_read, rows_loaded, loaded_at
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        file_name,
                        month_tag,
                        len(rows),
                        rows_inserted,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )

    total_tickets = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    total_logged = conn.execute("SELECT COUNT(*) FROM run_log").fetchone()[0]
    return {"total_tickets": total_tickets, "months_logged": total_logged}


<<<<<<< HEAD
def main() -> None:
    # The one-command project pipeline loads the earliest monthly CSV into DuckDB.
    from src.loader.load_monthly import main as load_one_month

    load_one_month()
=======
def build_models(
    sqlite_path: Path = DB_PATH,
    duckdb_path: Path = DUCKDB_PATH,
    sql_dir: Path = SQL_DIR,
) -> None:
    """Copies tickets from SQLite into DuckDB and executes SQL files in dependency order."""
    sql_files = [
        "dim_category.sql",
        "fact_tickets.sql",
        "daily_tickets.sql",
    ]

    with duckdb.connect(str(duckdb_path)) as con:
        con.execute("INSTALL sqlite; LOAD sqlite;")
        con.execute(f"ATTACH '{sqlite_path.as_posix()}' AS sqlite_db (TYPE SQLITE);")
        con.execute(
            "CREATE OR REPLACE TABLE raw_tickets AS SELECT * FROM sqlite_db.tickets;"
        )
        con.execute("DETACH sqlite_db;")

        for filename in sql_files:
            file_path = sql_dir / filename
            query = file_path.read_text(encoding="utf-8")
            con.execute(query)
            print(f"Executed {file_path}")


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    try:
        with conn:
            summary = load_monthly_files(conn)
            print(
                f"CivicPulse pipeline complete: {summary['total_tickets']} tickets loaded "
                f"across {summary['months_logged']} months."
            )
    finally:
        conn.close()
    build_models()
>>>>>>> 7cb46fa (Add documented SQL models and DuckDB build step)


if __name__ == "__main__":
    main()