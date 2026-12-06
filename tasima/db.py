"""DuckDB connection over the aggregated parquet files, and a runner for the .sql files in sql/."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import duckdb
import pandas as pd

from .days import day_table

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SQL_DIR = ROOT / "sql"
TABLES = ["hourly", "line_daily", "line_hourly", "weather"]


def connect(data_dir: Path = DATA) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    for t in TABLES:
        path = data_dir / f"{t}.parquet"
        if path.exists():
            con.execute(f"CREATE VIEW {t} AS SELECT * FROM read_parquet('{path.as_posix()}')")
    days = day_table()
    con.register("days_df", days)
    con.execute("CREATE TABLE days AS SELECT * FROM days_df")
    return con


@lru_cache(maxsize=None)
def sql_text(name: str) -> str:
    return (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")


def query(con: duckdb.DuckDBPyConnection, name: str, **params) -> pd.DataFrame:
    """Run sql/<name>.sql. Named parameters are written as $name in the SQL."""
    return con.execute(sql_text(name), params or None).fetchdf()
