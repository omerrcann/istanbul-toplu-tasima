"""Command line.

    python -m tasima ingest     # download + aggregate Mar-Jun 2023 into data/*.parquet
    python -m tasima weather    # hourly weather from Open-Meteo into data/weather.parquet
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="tasima")
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("ingest")
    i.add_argument("--out", default="data")
    i.add_argument("--tmp", default=None, help="folder for the temporary raw CSV (deleted after use)")
    sub.add_parser("weather").add_argument("--out", default="data")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    if args.cmd == "ingest":
        from .ingest import run

        run(Path(args.out), tmp_dir=Path(args.tmp) if args.tmp else None)
    else:
        from .weather import save_weather

        save_weather(Path(args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
