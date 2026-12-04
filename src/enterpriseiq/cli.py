"""Small PowerShell-friendly command-line interface."""

import argparse
import logging
from pathlib import Path
import sqlite3

from enterpriseiq.contracts import read_config
from enterpriseiq.pipeline import DataRejected, ingest, run
from enterpriseiq.sources import generate


def main() -> int:
    parser = argparse.ArgumentParser(description="EnterpriseIQ E1 — SYNTHETIC commercial data")
    parser.add_argument("command", choices=("run", "generate", "ingest"))
    parser.add_argument("--config", type=Path, default=Path("config/e1.toml"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/e1"))
    parser.add_argument("--source", type=Path, help="Required for ingest; folder containing the ten source CSVs")
    args = parser.parse_args()
    if args.command == "ingest" and args.source is None:
        parser.error("ingest requires --source PATH")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        config = read_config(args.config)
        if args.command == "generate":
            generate(args.output / "source", config)
            logging.info("Generated synthetic CSVs in %s", args.output / "source")
        elif args.command == "ingest":
            ingest(args.source, args.output, config)
        else:
            run(args.output, config)
    except (OSError, ValueError, TypeError, RuntimeError, sqlite3.Error) as exc:
        logging.error("%s", exc)
        return 2 if isinstance(exc, DataRejected) else 1
    return 0
