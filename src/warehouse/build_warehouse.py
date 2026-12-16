"""Build the CivicPulse ticket warehouse from the monthly CSV exports."""

from __future__ import annotations

import argparse
import re
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT_DIR = PROJECT_ROOT / "csv_files"
DEFAULT_DATABASE = PROJECT_ROOT / "data" / "civicpulse_warehouse.duckdb"
MONTHLY_PATTERN = re.compile(r"^TB_tickets_\d{4}_\d{2}\.csv$")

SOURCE_COLUMNS = [
    "TICKET_ID",
    "CREATED",
    "CLOSED",
    "ISSUE",
    "AREA",
    "STATE",
    "VIA",
    "CUST_NAME",
    "PHONE",
    "CUST_ID",
    "PLAN",
]

REJECT_DESCRIPTIONS = {
    "MISSING_TICKET_ID": "Ticket ID is blank.",
    "MISSING_CREATED_AT": "Ticket creation timestamp is blank.",
    "INVALID_CREATED_AT": "Ticket creation timestamp could not be parsed.",
    "INVALID_CLOSED_AT": "Nonblank completion timestamp could not be parsed.",
    "CLOSED_BEFORE_CREATED": "Completion timestamp is earlier than creation.",
    "MISSING_AREA": "Area is blank, so the ticket cannot be assigned to an area dimension.",
    "DUPLICATE_TICKET_ID": "Ticket ID repeats an earlier source row; the later occurrence is excluded from the fact table.",
}


def parse_source_datetime(values: pd.Series) -> pd.Series:
    """Parse the source's supported day-first and ISO timestamp formats."""
    parsed = pd.Series(pd.NaT, index=values.index, dtype="datetime64[ns]")
    formats = [
        "%d-%m-%Y %H:%M",
        "%d-%m-%Y %H:%M:%S",
        "%d-%m-%Y %I:%M %p",
        "%d/%m/%y %I:%M %p",
        "%d/%m/%y %H:%M",
        "%d/%m/%y %H:%M:%S",
        "%d/%m/%Y %I:%M %p",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y %H:%M:%S",
        "%d-%m-%y %I:%M %p",
    ]
    nonblank = values.ne("")
    for timestamp_format in formats:
        mask = parsed.isna() & nonblank
        if not mask.any():
            break
        parsed.loc[mask] = pd.to_datetime(
            values.loc[mask], format=timestamp_format, errors="coerce"
        )

    mask = parsed.isna() & nonblank
    if mask.any():
        parsed.loc[mask] = pd.to_datetime(
            values.loc[mask], format="ISO8601", errors="coerce"
        )
    return parsed


def normalized(values: pd.Series) -> pd.Series:
    return values.astype("string").str.strip().str.upper()


def make_dimension(values: pd.Series, key_name: str, value_name: str) -> tuple[pd.DataFrame, dict[str, int]]:
    names = sorted(value for value in values.dropna().unique().tolist() if value)
    mapping = {name: index for index, name in enumerate(names, start=1)}
    dimension = pd.DataFrame(
        [{key_name: key, value_name: name} for name, key in mapping.items()],
        columns=[key_name, value_name],
    )
    return dimension, mapping


def build_frames(input_dir: Path, loaded_at: datetime) -> dict[str, pd.DataFrame]:
    monthly_files = sorted(
        path
        for path in input_dir.iterdir()
        if path.is_file() and MONTHLY_PATTERN.match(path.name)
    )
    if not monthly_files:
        raise FileNotFoundError(f"No monthly ticket CSV files found in {input_dir}")

    raw_parts = []
    for path in monthly_files:
        frame = pd.read_csv(path, dtype="string", keep_default_na=False)
        if frame.columns.tolist() != SOURCE_COLUMNS:
            raise ValueError(
                f"Unexpected columns in {path.name}: {frame.columns.tolist()}"
            )
        frame["source_file"] = path.name
        raw_parts.append(frame)

    raw = pd.concat(raw_parts, ignore_index=True)
    raw.insert(0, "record_id", range(1, len(raw) + 1))
    raw["loaded_at"] = loaded_at

    created_at = parse_source_datetime(raw["CREATED"])
    closed_at = parse_source_datetime(raw["CLOSED"])
    ticket_id_norm = normalized(raw["TICKET_ID"])
    area_norm = normalized(raw["AREA"])
    issue_norm = normalized(raw["ISSUE"])
    state_norm = normalized(raw["STATE"])
    channel_norm = normalized(raw["VIA"])
    plan_norm = normalized(raw["PLAN"])

    duplicate_ticket = ticket_id_norm.duplicated(keep="first") & ticket_id_norm.ne("")
    fatal_conditions = {
        "MISSING_TICKET_ID": ticket_id_norm.eq(""),
        "MISSING_CREATED_AT": raw["CREATED"].eq(""),
        "INVALID_CREATED_AT": raw["CREATED"].ne("") & created_at.isna(),
        "INVALID_CLOSED_AT": raw["CLOSED"].ne("") & closed_at.isna(),
        "CLOSED_BEFORE_CREATED": closed_at.notna() & created_at.notna() & closed_at.lt(created_at),
        "MISSING_AREA": area_norm.eq(""),
        "DUPLICATE_TICKET_ID": duplicate_ticket,
    }

    reject_records = []
    for reason_code, condition in fatal_conditions.items():
        for row_index in raw.index[condition]:
            row = raw.loc[row_index]
            reject_records.append(
                {
                    "reject_id": len(reject_records) + 1,
                    "record_id": int(row["record_id"]),
                    "ticket_id": row["TICKET_ID"],
                    "reason_code": reason_code,
                    "reason_description": REJECT_DESCRIPTIONS[reason_code],
                    "source_file": row["source_file"],
                    "detected_at": loaded_at,
                }
            )

    fatal_rows = pd.Series(False, index=raw.index)
    for condition in fatal_conditions.values():
        fatal_rows |= condition
    accepted = raw.loc[~fatal_rows].copy()
    accepted["created_at"] = created_at.loc[accepted.index]
    accepted["closed_at"] = closed_at.loc[accepted.index]
    accepted["area_name"] = area_norm.loc[accepted.index]
    accepted["issue_name"] = issue_norm.loc[accepted.index]
    accepted["state_name"] = state_norm.loc[accepted.index]
    accepted["channel_name"] = channel_norm.loc[accepted.index]
    accepted["plan_name"] = plan_norm.loc[accepted.index]
    accepted["plan_class"] = pd.Series(index=accepted.index, dtype="string")
    accepted.loc[accepted["plan_name"].str.startswith("HOME", na=False), "plan_class"] = "HOME"
    accepted.loc[accepted["plan_name"].isin(["BIZ", "BUSINESS"]), "plan_class"] = "BUSINESS"
    accepted.loc[accepted["plan_name"].eq(""), "plan_class"] = pd.NA

    area_dim, area_keys = make_dimension(accepted["area_name"], "area_key", "area_name")
    issue_dim, issue_keys = make_dimension(accepted["issue_name"], "issue_key", "issue_name")
    state_dim, state_keys = make_dimension(accepted["state_name"], "state_key", "state_name")
    channel_dim, channel_keys = make_dimension(accepted["channel_name"], "channel_key", "channel_name")

    plan_rows = []
    plan_keys: dict[str, int] = {}
    for plan_name in sorted(name for name in accepted["plan_name"].unique().tolist() if name):
        plan_class = (
            "HOME" if plan_name.startswith("HOME")
            else "BUSINESS" if plan_name in {"BIZ", "BUSINESS"}
            else None
        )
        plan_key = len(plan_rows) + 1
        plan_keys[plan_name] = plan_key
        plan_rows.append({"plan_key": plan_key, "plan_name": plan_name, "plan_class": plan_class})
    plan_dim = pd.DataFrame(plan_rows, columns=["plan_key", "plan_name", "plan_class"])

    targets = pd.read_csv(
        input_dir / "TB_tickets_targets.csv", dtype="string", keep_default_na=False
    )
    if targets.columns.tolist() != ["ISSUE", "HOME_HRS", "BUSINESS_HRS"]:
        raise ValueError(f"Unexpected target columns: {targets.columns.tolist()}")
    targets = targets.rename(
        columns={"ISSUE": "issue_name", "HOME_HRS": "home_hours", "BUSINESS_HRS": "business_hours"}
    )
    targets["issue_name"] = normalized(targets["issue_name"])
    targets["home_hours"] = pd.to_numeric(targets["home_hours"], errors="raise").astype("int64")
    targets["business_hours"] = pd.to_numeric(targets["business_hours"], errors="raise").astype("int64")

    target_lookup = {
        (row.issue_name, "HOME"): int(row.home_hours)
        for row in targets.itertuples(index=False)
    }
    target_lookup.update(
        {
            (row.issue_name, "BUSINESS"): int(row.business_hours)
            for row in targets.itertuples(index=False)
        }
    )
    accepted["sla_target_hours"] = [
        target_lookup.get((issue, plan_class))
        for issue, plan_class in zip(accepted["issue_name"], accepted["plan_class"])
    ]
    resolution_hours = (accepted["closed_at"] - accepted["created_at"]).dt.total_seconds() / 3600
    accepted["resolution_hours"] = resolution_hours
    accepted["sla_breached"] = [
        None if pd.isna(duration) or pd.isna(target) else bool(duration > target)
        for duration, target in zip(accepted["resolution_hours"], accepted["sla_target_hours"])
    ]

    all_dates: set[date] = set()
    for value in accepted["created_at"].dropna():
        all_dates.add(value.date())
    for value in accepted["closed_at"].dropna():
        all_dates.add(value.date())
    date_rows = []
    date_keys = {}
    for value in sorted(all_dates):
        date_key = int(value.strftime("%Y%m%d"))
        date_keys[value] = date_key
        date_rows.append(
            {
                "date_key": date_key,
                "full_date": value,
                "day": value.day,
                "month": value.month,
                "quarter": (value.month - 1) // 3 + 1,
                "year": value.year,
            }
        )
    date_dim = pd.DataFrame(
        date_rows, columns=["date_key", "full_date", "day", "month", "quarter", "year"]
    )

    fact = pd.DataFrame(
        {
            "record_id": accepted["record_id"].astype("int64"),
            "ticket_id": accepted["TICKET_ID"],
            "created_date_key": accepted["created_at"].map(lambda value: date_keys[value.date()]),
            "closed_date_key": accepted["closed_at"].map(
                lambda value: date_keys[value.date()] if pd.notna(value) else None
            ),
            "area_key": accepted["area_name"].map(area_keys),
            "issue_key": accepted["issue_name"].map(issue_keys),
            "state_key": accepted["state_name"].map(state_keys),
            "channel_key": accepted["channel_name"].map(channel_keys),
            "plan_key": accepted["plan_name"].map(plan_keys),
            "created_at": accepted["created_at"],
            "closed_at": accepted["closed_at"],
            "resolution_hours": accepted["resolution_hours"],
            "sla_target_hours": accepted["sla_target_hours"],
            "sla_breached": accepted["sla_breached"],
        }
    )

    if fact["record_id"].duplicated().any():
        raise RuntimeError("fact_tickets record_id must be unique")

    daily = fact.assign(
        _state=fact["state_key"].map(state_dim.set_index("state_key")["state_name"]),
        _without_target=fact["sla_target_hours"].isna(),
        _breached=fact["sla_breached"].fillna(False),
    )
    daily = (
        daily.groupby(["created_date_key", "area_key"], as_index=False)
        .agg(
            total_tickets=("record_id", "count"),
            closed_tickets=("_state", lambda values: int(values.isin(["CLOSED", "RESOLVED"]).sum())),
            open_tickets=("_state", lambda values: int(values.eq("OPEN").sum())),
            awaiting_customer_tickets=("_state", lambda values: int(values.eq("AWAITING CUSTOMER").sum())),
            sla_breaches=("_breached", lambda values: int(values.sum())),
            tickets_without_sla_target=("_without_target", lambda values: int(values.sum())),
        )
        .rename(columns={"created_date_key": "date_key"})
    )

    return {
        "raw_tickets": raw,
        "ticket_rejects": pd.DataFrame(
            reject_records,
            columns=["reject_id", "record_id", "ticket_id", "reason_code", "reason_description", "source_file", "detected_at"],
        ),
        "dim_area": area_dim,
        "dim_issue": issue_dim,
        "dim_state": state_dim,
        "dim_channel": channel_dim,
        "dim_plan": plan_dim,
        "dim_date": date_dim,
        "issue_sla_targets": targets,
        "fact_tickets": fact,
        "daily_area_summary": daily,
    }


def build_warehouse(input_dir: Path = DEFAULT_INPUT_DIR, database_path: Path = DEFAULT_DATABASE) -> dict[str, int | str]:
    input_dir = Path(input_dir)
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    started_at = datetime.now(timezone.utc).replace(tzinfo=None)
    run_id = str(uuid.uuid4())
    frames = build_frames(input_dir, started_at)
    completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    raw_count = len(frames["raw_tickets"])
    accepted_count = len(frames["fact_tickets"])
    raw_record_ids = set(frames["raw_tickets"]["record_id"].tolist())
    accepted_record_ids = set(frames["fact_tickets"]["record_id"].tolist())
    rejects = frames["ticket_rejects"]
    rejected_record_ids = set(rejects["record_id"].tolist())
    if accepted_record_ids & rejected_record_ids:
        raise RuntimeError("A source row cannot be both accepted and rejected")
    if accepted_record_ids | rejected_record_ids != raw_record_ids:
        raise RuntimeError("Every raw source row must be accepted or rejected")
    if not rejects.empty and (
        rejects["reason_code"].eq("").any() or rejects["source_file"].eq("").any()
    ):
        raise RuntimeError("Every rejected row must have a reason code and source file")
    rejected_count = len(rejected_record_ids)
    if raw_count != accepted_count + rejected_count:
        raise RuntimeError("Raw, accepted, and rejected row counts do not reconcile")
    source_files = ",".join(sorted(frames["raw_tickets"]["source_file"].unique().tolist()))

    connection = duckdb.connect(str(database_path))
    registered = []
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS run_log (
                run_id VARCHAR PRIMARY KEY,
                started_at TIMESTAMP NOT NULL,
                completed_at TIMESTAMP NOT NULL,
                run_status VARCHAR NOT NULL,
                total_records BIGINT NOT NULL,
                accepted_records BIGINT NOT NULL,
                rejected_records BIGINT NOT NULL,
                error_message VARCHAR,
                source_files VARCHAR NOT NULL,
                CHECK (total_records = accepted_records + rejected_records)
            )
            """
        )
        connection.execute("BEGIN TRANSACTION")
        for table_name, frame in frames.items():
            view_name = f"incoming_{table_name}"
            connection.register(view_name, frame)
            registered.append(view_name)
            connection.execute(
                f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM {view_name}"
            )
        connection.execute(
            """
            INSERT INTO run_log VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                run_id,
                started_at,
                completed_at,
                "SUCCESS",
                raw_count,
                accepted_count,
                rejected_count,
                None,
                source_files,
            ],
        )
        connection.execute("COMMIT")
    except Exception:
        connection.execute("ROLLBACK")
        raise
    finally:
        for view_name in registered:
            connection.unregister(view_name)
        connection.close()

    result = {
        "run_id": run_id,
        "database": str(database_path),
        "total_records": raw_count,
        "accepted_records": accepted_count,
        "rejected_records": rejected_count,
    }
    print(f"Warehouse built: {database_path}")
    print(f"Run ID: {run_id}")
    print(f"Rows read: {raw_count}")
    print(f"Accepted into fact_tickets: {accepted_count}")
    print(f"Rejected from fact_tickets: {rejected_count}")
    print(f"Rows reconcile: {raw_count == accepted_count + rejected_count}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Build CivicPulse DuckDB warehouse tables.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    args = parser.parse_args()
    build_warehouse(args.input_dir, args.database)


if __name__ == "__main__":
    main()
