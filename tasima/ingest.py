"""Download the monthly İBB CSVs one at a time, aggregate them with DuckDB, keep only the aggregates.

Each raw month is 1-1.8 GB (one row per hour x line x card type x transfer type).
The raw file is deleted as soon as its aggregates are written, so the project
only keeps a few MB of parquet files.

Source: İBB Açık Veri Portalı, "Hourly Public Transport Data Set" (İBB Açık Veri Lisansı).
"""

from __future__ import annotations

import logging
import tempfile
import time
from pathlib import Path

import duckdb
import requests

log = logging.getLogger(__name__)

DATASET_API = "https://data.ibb.gov.tr/api/3/action/package_show?id=hourly-public-transport-data-set"
MONTHS = ["202303", "202304", "202305", "202306"]  # June: see README (server time-outs)
USER_AGENT = "istanbul-toplu-tasima/0.1 (educational data analysis)"

# Normalised raw view. Hours come as '00'..'23'; card type has a few rare technical
# values (inspection, unused group) that are grouped as DIGER.
RAW_VIEW = """
CREATE OR REPLACE VIEW raw AS
SELECT
    CAST(transition_date AS DATE)                         AS date,
    CAST(transition_hour AS INTEGER)                      AS hour,
    CASE road_type WHEN 'OTOYOL' THEN 'Karayolu' WHEN 'RAYLI' THEN 'Raylı sistem' ELSE 'Deniz' END AS mode,
    trim(line)                                            AS line,
    trim(CAST(line_name AS VARCHAR))                      AS line_name,
    transfer_type = 'Aktarma'                             AS is_transfer,
    CASE WHEN product_kind IN ('TAM', 'INDIRIMLI1', 'INDIRIMLI2', 'UCRETSIZ', 'PERSONEL') THEN product_kind ELSE 'DIGER' END AS card,
    CAST(number_of_passage AS BIGINT)                     AS passages,
    CAST(number_of_passenger AS BIGINT)                   AS passengers
FROM read_csv(?, header = true, all_varchar = true)
"""

AGGREGATES = {
    # date x hour x mode x card x transfer: the main cube for time and card-type analyses
    "hourly": """
        SELECT date, hour, mode, card, is_transfer, sum(passages) AS passages, sum(passengers) AS passengers
        FROM raw GROUP BY ALL""",
    # daily totals per line
    "line_daily": """
        SELECT date, mode, line, line_name, sum(passages) AS passages
        FROM raw GROUP BY ALL""",
    # hourly profile per line, split by weekday / weekend, summed over the month
    "line_hourly": """
        SELECT date_trunc('month', date) AS month, mode, line, line_name, hour,
               isodow(date) >= 6 AS is_weekend, sum(passages) AS passages, count(DISTINCT date) AS days
        FROM raw GROUP BY ALL""",
}
# Note: the raw "town" column is the district a line is registered to, not where people
# board (e.g. most of metrobus line 34 is booked under Bakırköy), so it is not used.


def month_urls() -> dict[str, str]:
    resp = requests.get(DATASET_API, headers={"User-Agent": USER_AGENT}, timeout=60)
    resp.raise_for_status()
    urls = {}
    for r in resp.json()["result"]["resources"]:
        url = r["url"]
        stem = url.rsplit("_", 1)[-1].removesuffix(".csv")
        urls[stem] = url
    return urls


def download(url: str, dest: Path, retries: int = 3) -> Path:
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, stream=True, headers={"User-Agent": USER_AGENT}, timeout=120) as r:
                r.raise_for_status()
                total = int(r.headers.get("Content-Length", 0))
                done = 0
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8 << 20):
                        f.write(chunk)
                        done += len(chunk)
                if total and done != total:
                    raise IOError(f"incomplete download: {done} of {total} bytes")
            return dest
        except (requests.RequestException, IOError) as exc:
            log.warning("download failed (%s), attempt %d/%d", exc, attempt, retries)
            time.sleep(10 * attempt)
    raise RuntimeError(f"could not download {url}")


def aggregate_month(csv_path: Path, out_dir: Path, month: str) -> dict[str, int]:
    con = duckdb.connect()
    con.execute(RAW_VIEW.replace("?", f"'{csv_path.as_posix()}'"))
    counts = {"raw_rows": con.execute("SELECT count(*) FROM raw").fetchone()[0]}
    for name, sql in AGGREGATES.items():
        target = out_dir / "parts" / f"{name}_{month}.parquet"
        target.parent.mkdir(parents=True, exist_ok=True)
        con.execute(f"COPY ({sql}) TO '{target.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
        counts[name] = con.execute(f"SELECT count(*) FROM '{target.as_posix()}'").fetchone()[0]
    con.close()
    return counts


def combine(out_dir: Path) -> None:
    """Merge the per-month parts into one parquet file per aggregate."""
    con = duckdb.connect()
    for name in AGGREGATES:
        parts = (out_dir / "parts").as_posix() + f"/{name}_*.parquet"
        con.execute(f"COPY (SELECT * FROM read_parquet('{parts}') ORDER BY ALL) TO '{(out_dir / f'{name}.parquet').as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
    con.close()


def run(out_dir: Path, months: list[str] = MONTHS, tmp_dir: Path | None = None) -> None:
    urls = month_urls()
    tmp_dir = Path(tmp_dir or tempfile.gettempdir())
    for m in months:
        if all((out_dir / "parts" / f"{n}_{m}.parquet").exists() for n in AGGREGATES):
            log.info("%s already aggregated, skipping", m)
            continue
        csv = tmp_dir / f"hourly_transportation_{m}.csv"
        t0 = time.monotonic()
        log.info("%s: downloading", m)
        download(urls[m], csv)
        log.info("%s: %.1f GB in %.0f s, aggregating", m, csv.stat().st_size / 1e9, time.monotonic() - t0)
        counts = aggregate_month(csv, out_dir, m)
        csv.unlink()
        log.info("%s: %s", m, counts)
    combine(out_dir)
