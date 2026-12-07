#!/usr/bin/env python3
"""
BURN-1 Systems — Daily Rescan Lifecycle & Delta Queue Engine (v11)
Module: daily_sync.py
Manages quarterly 90-day rescans against vault/vault_ops_v11.db.
"""

import argparse
import json
from pathlib import Path
from burn1_ops_db import get_due_rescans, init_db


def run_daily_sync(dry_run: bool = True) -> dict:
    db_path = init_db()
    due = get_due_rescans(db_path=db_path)
    result = {
        "db_path": str(db_path),
        "dry_run": dry_run,
        "due_rescans_count": len(due),
        "due_domains": [item.get("target_domain") for item in due],
    }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="BURN-1 v11 Daily Rescan Sync")
    parser.add_argument("--execute", action="store_true", help="Run live due rescans instead of dry-run check")
    args = parser.parse_args()
    summary = run_daily_sync(dry_run=not args.execute)
    print(json.dumps(summary, indent=2))
