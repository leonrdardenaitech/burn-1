#!/usr/bin/env python3
"""
BURN-1 Systems — Master Operations & SHA-256 Registry SQLite Ledger (v11)
Module: burn1_ops_db.py
Implements the exact 4-table schema from artifacts/slm-master-database-v11.yaml:
  - customers
  - orders
  - sha_seals_registry (#B1-SEAL-0001+)
  - quarterly_rescan_schedule (Day 0 / 90 / 180 / 270 / 360)
"""

import datetime
import sqlite3
import uuid
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "vault" / "vault_ops_v11.db"


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = Path(db_path or DEFAULT_DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[Path] = None) -> Path:
    path = Path(db_path or DEFAULT_DB_PATH)
    with get_connection(path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS customers (
                client_id TEXT PRIMARY KEY,
                company_name TEXT NOT NULL,
                domain TEXT UNIQUE NOT NULL,
                primary_sector TEXT NOT NULL,
                risk_officer_email TEXT NOT NULL,
                phone TEXT,
                vault_subdomain TEXT NOT NULL,
                account_status TEXT DEFAULT 'ACTIVE',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                client_id TEXT REFERENCES customers(client_id),
                sku TEXT NOT NULL,
                retail_price REAL NOT NULL,
                billing_cadence TEXT NOT NULL,
                template_path TEXT NOT NULL,
                expected_pages INTEGER NOT NULL,
                actual_pages INTEGER,
                order_status TEXT DEFAULT 'ISSUED',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS sha_seals_registry (
                seal_number TEXT PRIMARY KEY,
                order_id TEXT REFERENCES orders(order_id),
                target_domain TEXT NOT NULL,
                sha256_hash TEXT NOT NULL,
                seal_type TEXT NOT NULL,
                issuer_authority TEXT DEFAULT 'BURN-1 Algorithmic Signer & Anergi.io',
                verification_identifier TEXT NOT NULL,
                tamper_status TEXT DEFAULT 'VERIFIED',
                issued_timestamp_utc TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS quarterly_rescan_schedule (
                schedule_id TEXT PRIMARY KEY,
                client_id TEXT REFERENCES customers(client_id),
                target_domain TEXT NOT NULL,
                total_scans_allocated INTEGER DEFAULT 4,
                scans_completed INTEGER DEFAULT 1,
                scans_remaining INTEGER DEFAULT 3,
                last_scan_date DATE,
                next_rescan_date DATE,
                cadence_days INTEGER DEFAULT 90,
                lifecycle_state TEXT DEFAULT 'ACTIVE_INTERVAL'
            );
            """
        )
    return path


def upsert_customer(
    domain: str,
    company_name: str,
    primary_sector: str,
    risk_officer_email: str,
    phone: str = "",
    vault_subdomain: str = "",
    db_path: Optional[Path] = None,
) -> str:
    init_db(db_path)
    clean_domain = domain.strip().lower()
    slug = clean_domain.split(".")[0] or "client"
    sub = vault_subdomain or f"{slug}.burn-1.com"

    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT client_id FROM customers WHERE domain = ?", (clean_domain,)
        ).fetchone()
        if row:
            client_id = row["client_id"]
            conn.execute(
                """
                UPDATE customers
                SET company_name = ?, primary_sector = ?, risk_officer_email = ?,
                    phone = COALESCE(NULLIF(?, ''), phone), vault_subdomain = ?
                WHERE client_id = ?
                """,
                (company_name, primary_sector, risk_officer_email, phone, sub, client_id),
            )
            return client_id

        client_id = f"CL-{uuid.uuid4().hex[:8].upper()}"
        conn.execute(
            """
            INSERT INTO customers (
                client_id, company_name, domain, primary_sector,
                risk_officer_email, phone, vault_subdomain
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (client_id, company_name, clean_domain, primary_sector, risk_officer_email, phone, sub),
        )
        return client_id


def create_order(
    order_id: str,
    client_id: str,
    sku: str,
    retail_price: float,
    billing_cadence: str,
    template_path: str,
    expected_pages: int,
    order_status: str = "PENDING",
    db_path: Optional[Path] = None,
) -> str:
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO orders (
                order_id, client_id, sku, retail_price, billing_cadence,
                template_path, expected_pages, actual_pages, order_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?)
            """,
            (order_id, client_id, sku, float(retail_price), billing_cadence, template_path, int(expected_pages), order_status),
        )
    return order_id


def record_page_gate(
    order_id: str,
    actual_pages: int,
    order_status: str,
    db_path: Optional[Path] = None,
) -> None:
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE orders SET actual_pages = ?, order_status = ? WHERE order_id = ?",
            (int(actual_pages), order_status, order_id),
        )


def issue_next_seal_number(db_path: Optional[Path] = None) -> str:
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT seal_number FROM sha_seals_registry").fetchall()
        max_num = 0
        for row in rows:
            val = (row["seal_number"] or "").replace("#B1-SEAL-", "").replace("B1-SEAL-", "")
            try:
                max_num = max(max_num, int(val))
            except ValueError:
                continue
        return f"#B1-SEAL-{max_num + 1:04d}"


def register_sha_seal(
    seal_number: str,
    order_id: str,
    target_domain: str,
    sha256_hash: str,
    seal_type: str,
    verification_identifier: str,
    tamper_status: str = "VERIFIED",
    db_path: Optional[Path] = None,
) -> str:
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO sha_seals_registry (
                seal_number, order_id, target_domain, sha256_hash,
                seal_type, verification_identifier, tamper_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                seal_number,
                order_id,
                target_domain.strip().lower(),
                sha256_hash,
                seal_type,
                verification_identifier,
                tamper_status,
            ),
        )
    return seal_number


def init_or_advance_rescan_schedule(
    client_id: str,
    target_domain: str,
    total_scans_allocated: int = 4,
    cadence_days: int = 90,
    db_path: Optional[Path] = None,
) -> dict:
    init_db(db_path)
    clean_domain = target_domain.strip().lower()
    today = datetime.date.today()
    next_date = today + datetime.timedelta(days=cadence_days)

    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM quarterly_rescan_schedule WHERE target_domain = ?",
            (clean_domain,),
        ).fetchone()
        if not row:
            schedule_id = f"RSCN-{uuid.uuid4().hex[:10].upper()}"
            remaining = max(0, total_scans_allocated - 1)
            conn.execute(
                """
                INSERT INTO quarterly_rescan_schedule (
                    schedule_id, client_id, target_domain, total_scans_allocated,
                    scans_completed, scans_remaining, last_scan_date,
                    next_rescan_date, cadence_days, lifecycle_state
                ) VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?, 'ACTIVE_INTERVAL')
                """,
                (
                    schedule_id,
                    client_id,
                    clean_domain,
                    total_scans_allocated,
                    remaining,
                    today.isoformat(),
                    next_date.isoformat(),
                    cadence_days,
                ),
            )
            return {
                "schedule_id": schedule_id,
                "scans_completed": 1,
                "scans_remaining": remaining,
                "last_scan_date": today.isoformat(),
                "next_rescan_date": next_date.isoformat(),
                "lifecycle_state": "ACTIVE_INTERVAL",
            }

        completed = int(row["scans_completed"]) + 1
        allocated = int(row["total_scans_allocated"])
        remaining = max(0, allocated - completed)
        state = "RENEWAL_NOTICE_30D" if remaining == 0 else "ACTIVE_INTERVAL"
        conn.execute(
            """
            UPDATE quarterly_rescan_schedule
            SET scans_completed = ?, scans_remaining = ?, last_scan_date = ?,
                next_rescan_date = ?, lifecycle_state = ?
            WHERE schedule_id = ?
            """,
            (
                completed,
                remaining,
                today.isoformat(),
                next_date.isoformat(),
                state,
                row["schedule_id"],
            ),
        )
        return {
            "schedule_id": row["schedule_id"],
            "scans_completed": completed,
            "scans_remaining": remaining,
            "last_scan_date": today.isoformat(),
            "next_rescan_date": next_date.isoformat(),
            "lifecycle_state": state,
        }


def get_due_rescans(as_of_date: Optional[str] = None, db_path: Optional[Path] = None) -> list:
    init_db(db_path)
    cutoff = as_of_date or datetime.date.today().isoformat()
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT q.*, c.company_name, c.risk_officer_email
            FROM quarterly_rescan_schedule q
            LEFT JOIN customers c ON q.client_id = c.client_id
            WHERE q.next_rescan_date <= ?
            """,
            (cutoff,),
        ).fetchall()
        return [dict(r) for r in rows]
