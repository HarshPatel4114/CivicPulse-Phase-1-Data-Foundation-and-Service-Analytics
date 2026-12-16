"""Open the monthly-load and full-warehouse DuckDB UIs side by side."""

from __future__ import annotations

import time
import webbrowser
from pathlib import Path

import duckdb


PROJECT_ROOT = Path(__file__).resolve().parent
DATABASES = [
    ("Monthly load", PROJECT_ROOT / "data" / "civicpulse.duckdb", 4213),
    ("Full warehouse", PROJECT_ROOT / "data" / "civicpulse_warehouse.duckdb", 4214),
]


def main() -> None:
    missing = [str(path) for _, path, _ in DATABASES if not path.is_file()]
    if missing:
        missing_paths = "\n".join(f"  - {path}" for path in missing)
        raise FileNotFoundError(
            "Create both project databases before opening their UIs:\n" + missing_paths
        )

    connections: list[duckdb.DuckDBPyConnection] = []
    urls: list[str] = []
    try:
        for label, database_path, port in DATABASES:
            try:
                connection = duckdb.connect(str(database_path))
            except duckdb.Error as exc:
                raise RuntimeError(
                    f"Could not open {database_path}. Close any existing process "
                    "using this DuckDB file, then try again."
                ) from exc
            connections.append(connection)
            connection.execute(f"SET ui_local_port = {port}")
            connection.execute("CALL start_ui_server()")
            url = f"http://localhost:{port}"
            urls.append(url)
            print(f"{label}: {database_path}")
            print(f"  UI: {url}")

        for url in urls:
            webbrowser.open_new_tab(url)

        print("\nDuckDB UIs are running. Keep this terminal open.")
        print("Press Ctrl+C here to stop both UI servers.")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping DuckDB UI servers...")
    finally:
        for connection in reversed(connections):
            try:
                connection.execute("CALL stop_ui_server()")
            except duckdb.Error:
                pass
            connection.close()


if __name__ == "__main__":
    main()
