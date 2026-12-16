"""Load one monthly ticket CSV into DuckDB and record a reconciled run."""

from __future__ import annotations

import argparse
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT_DIR = PROJECT_ROOT / "csv_files"
DEFAULT_DATABASE = PROJECT_ROOT / "data" / "civicpulse.duckdb"
MONTHLY_FILE_PATTERN = re.compile(r"^TB_tickets_\d{4}_\d{2}\.csv$")


def first_monthly_file(input_dir: Path = DEFAULT_INPUT_DIR) -> Path:
    """Return the earliest monthly CSV in the input directory."""
    files = sorted(
        path
        for path in input_dir.iterdir()
        if path.is_file() and MONTHLY_FILE_PATTERN.match(path.name)
    )
    if not files:
        raise FileNotFoundError(f"No monthly ticket CSV files found in {input_dir}")
    return files[0]


def load_monthly_file(input_path: Path, database_path: Path) -> dict[str, int | str]:
    """Load all source rows from one CSV and append one reconciliation log row."""
    input_path = Path(input_path)
    database_path = Path(database_path)
    if not input_path.is_file():
        raise FileNotFoundError(f"Monthly CSV file not found: {input_path}")

    database_path.parent.mkdir(parents=True, exist_ok=True)

    # Read every source field as text so identifiers, phone numbers, and original
    # date strings are retained exactly as they appear in the CSV.
    dataframe = pd.read_csv(input_path, dtype="string", keep_default_na=False)
    rows_read = len(dataframe)
    rows_set_aside = 0
    rows_loaded = rows_read
    source_file = input_path.name
    run_id = str(uuid.uuid4())
    loaded_at = datetime.now(timezone.utc).replace(tzinfo=None)

    if rows_read != rows_loaded + rows_set_aside:
        raise RuntimeError("Input row counts do not reconcile")

    connection = duckdb.connect(str(database_path))
    try:
        connection.register("incoming_tickets", dataframe)
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS raw_tickets AS
            SELECT *,
                   CAST(NULL AS VARCHAR) AS source_file,
                   CAST(NULL AS TIMESTAMP) AS loaded_at
            FROM incoming_tickets
            WHERE FALSE
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS run_log (
                run_id VARCHAR PRIMARY KEY,
                source_file VARCHAR NOT NULL,
                loaded_at TIMESTAMP NOT NULL,
                rows_read BIGINT NOT NULL,
                rows_loaded BIGINT NOT NULL,
                rows_set_aside BIGINT NOT NULL,
                status VARCHAR NOT NULL,
                CHECK (rows_read = rows_loaded + rows_set_aside)
            )
            """
        )

        connection.execute("BEGIN TRANSACTION")
        # Re-running the same source replaces its raw rows, while each execution
        # remains visible as its own run_log entry.
        connection.execute(
            "DELETE FROM raw_tickets WHERE source_file = ?", [source_file]
        )
        connection.execute(
            """
            INSERT INTO raw_tickets
            SELECT *, ? AS source_file, ? AS loaded_at
            FROM incoming_tickets
            """,
            [source_file, loaded_at],
        )

        actual_loaded = connection.execute(
            "SELECT COUNT(*) FROM raw_tickets WHERE source_file = ?", [source_file]
        ).fetchone()[0]
        if actual_loaded != rows_loaded:
            raise RuntimeError(
                f"Loaded row count mismatch: expected {rows_loaded}, found {actual_loaded}"
            )

        connection.execute(
            """
            INSERT INTO run_log
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                run_id,
                source_file,
                loaded_at,
                rows_read,
                rows_loaded,
                rows_set_aside,
                "SUCCESS",
            ],
        )
        connection.execute("COMMIT")
    except Exception:
        connection.execute("ROLLBACK")
        raise
    finally:
        connection.unregister("incoming_tickets")
        connection.close()

    result = {
        "run_id": run_id,
        "source_file": source_file,
        "rows_read": rows_read,
        "rows_loaded": rows_loaded,
        "rows_set_aside": rows_set_aside,
        "database": str(database_path),
    }
    print(f"Loaded {source_file} into {database_path}")
    print(f"Rows read: {rows_read}")
    print(f"Rows loaded: {rows_loaded}")
    print(f"Rows set aside: {rows_set_aside}")
    print(f"Reconciles: {rows_read == rows_loaded + rows_set_aside}")
    print(f"Run ID: {run_id}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load one monthly ticket CSV into DuckDB."
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="Monthly CSV to load (defaults to the earliest file in csv_files/).",
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=DEFAULT_DATABASE,
        help=f"DuckDB database path (default: {DEFAULT_DATABASE}).",
    )
    args = parser.parse_args()

    input_path = args.input if args.input is not None else first_monthly_file()
    load_monthly_file(input_path, args.database)


if __name__ == "__main__":
    main()
