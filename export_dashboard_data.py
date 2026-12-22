"""Export the fields used by the dashboard from the local warehouse."""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent
DEFAULT_DATABASE = ROOT / "data" / "civicpulse_warehouse.duckdb"
DEFAULT_OUTPUT = ROOT / "data" / "dashboard_tickets.parquet"


def export_dashboard_data(database: Path, output: Path) -> None:
    """Write a dashboard snapshot without ticket IDs or customer fields."""
    database = Path(database).resolve()
    output = Path(output).resolve()
    if not database.is_file():
        raise FileNotFoundError(f"Warehouse not found: {database}")
    if output.suffix.lower() != ".parquet" or output == database:
        raise ValueError("Output must be a separate .parquet file")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary_dir:
        snapshot = Path(temporary_dir) / "tickets.parquet"
        with duckdb.connect(str(database), read_only=True) as connection:
            connection.execute(
                """
                COPY (
                    SELECT CAST(f.created_at AS DATE) AS created_date,
                           COALESCE(NULLIF(i.issue_name, ''), 'Uncategorized') AS category,
                           COALESCE(a.area_name, 'Unknown area') AS area,
                           COALESCE(s.state_name, 'UNKNOWN') AS state,
                           f.resolution_hours,
                           f.sla_target_hours
                    FROM fact_tickets f
                    LEFT JOIN dim_issue i USING (issue_key)
                    LEFT JOIN dim_area a USING (area_key)
                    LEFT JOIN dim_state s USING (state_key)
                    ORDER BY created_date, category, area
                ) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)
                """,
                [str(snapshot)],
            )
        snapshot.replace(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    export_dashboard_data(args.database, args.output)
    print(f"Dashboard snapshot written to {args.output}")


if __name__ == "__main__":
    main()
