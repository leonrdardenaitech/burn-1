#!/usr/bin/env python3
"""
BURN-1 Systems — Private Local CSV & 6-Tab Master Excel Workbook Exporter (v11)
Reads artifacts/slm-master-database-v11.yaml and vault/vault_ops_v11.db.
Writes ONLY to private local directories outside the public git repo:
  - ObsidianVault/BURN1_Master_Vault/Ops_Tracking/
  - Downloads/BURN1_v11_Ops_CSVs/ & Downloads/BURN1_v11_Master_Ops_Workbook.xlsx (on desktop Windows)
"""

import csv
import datetime
import sqlite3
import yaml
from pathlib import Path
from typing import Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
YAML_PATH = BASE_DIR / "artifacts" / "slm-master-database-v11.yaml"
DEFAULT_DB_PATH = BASE_DIR / "vault" / "vault_ops_v11.db"


def _private_output_dirs() -> List[Path]:
    dirs = [Path.home() / "ObsidianVault" / "BURN1_Master_Vault" / "Ops_Tracking"]
    dl_dir = Path.home() / "Downloads"
    if dl_dir.exists():
        dirs.append(dl_dir)
    return dirs


def _write_csv(path: Path, headers: List[str], rows: List[List]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)


def _fetch_ops_tables(db_path: Path) -> Dict[str, List[dict]]:
    tables = {
        "customers": [],
        "orders": [],
        "sha_seals_registry": [],
        "quarterly_rescan_schedule": [],
    }
    if not db_path.exists():
        return tables
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        for t in tables:
            try:
                rows = conn.execute(f"SELECT * FROM {t}").fetchall()
                tables[t] = [dict(r) for r in rows]
            except Exception:
                tables[t] = []
    finally:
        conn.close()
    return tables


def export_private_ops_tracking(db_path: Optional[Path] = None) -> Dict[str, str]:
    with open(YAML_PATH, "r", encoding="utf-8") as f:
        v11 = yaml.safe_load(f)

    master = v11.get("master_catalog_skus", {})
    ops = _fetch_ops_tables(db_path or DEFAULT_DB_PATH)

    core_items = master.get("core_retail", [])
    plus_items = master.get("protocol_plus", [])
    div_items = (
        master.get("times2_division", [])
        + master.get("acid_division", [])
        + master.get("freezerburn_division", [])
        + master.get("sizzlean_division", [])
        + master.get("auxiliary_brainstorms", [])
    )
    whs_items = master.get("wholesale_and_broker", [])

    # Build 8 CSV datasets
    core_headers = ["SKU", "Name", "Price ($)", "Cadence", "Frameworks", "Template Path", "Expected Pages", "Seal Type", "UI Bar Hook", "Gate Required Fields"]
    core_rows = [
        [
            x["sku"], x["name"], float(x["price"]), x["cadence"],
            " | ".join(x.get("frameworks", [])), x["template_path"],
            int(x["expected_pages"]), x["seal_type"], x["ui_bar_hook"],
            ", ".join(x.get("gate_required_fields", [])),
        ]
        for x in core_items
    ]

    plus_headers = ["SKU", "Name", "Add-On Price ($)", "Cadence", "Statutory Frameworks", "Template Path", "Expected Pages", "Specialty Seal", "UI Bar Hook", "Gate Required Fields"]
    plus_rows = [
        [
            x["sku"], x["name"], float(x["price"]), x["cadence"],
            " | ".join(x.get("frameworks", [])), x["template_path"],
            int(x["expected_pages"]), x["seal_type"], x["ui_bar_hook"],
            ", ".join(x.get("gate_required_fields", [])),
        ]
        for x in plus_items
    ]

    div_headers = ["Division", "SKU", "Name", "Price ($)", "Cadence", "Standards / Frameworks", "Template Path", "Expected Pages", "Seal Type", "UI Bar Hook", "Gate Required Fields"]
    div_rows = [
        [
            x["division"], x["sku"], x["name"], float(x["price"]), x["cadence"],
            " | ".join(x.get("frameworks", [])), x["template_path"],
            int(x["expected_pages"]), x["seal_type"], x["ui_bar_hook"],
            ", ".join(x.get("gate_required_fields", [])),
        ]
        for x in div_items
    ]

    cust_headers = ["client_id", "company_name", "domain", "primary_sector", "risk_officer_email", "phone", "vault_subdomain", "account_status", "created_at"]
    cust_rows = [[r.get(c, "") for c in cust_headers] for r in ops["customers"]]

    ord_headers = ["order_id", "client_id", "sku", "retail_price", "billing_cadence", "template_path", "expected_pages", "actual_pages", "order_status", "created_at"]
    ord_rows = [[r.get(c, "") for c in ord_headers] for r in ops["orders"]]

    seal_headers = ["seal_number", "order_id", "target_domain", "sha256_hash", "seal_type", "issuer_authority", "verification_identifier", "tamper_status", "issued_timestamp_utc"]
    seal_rows = [[r.get(c, "") for c in seal_headers] for r in ops["sha_seals_registry"]]

    rescan_headers = ["schedule_id", "client_id", "target_domain", "total_scans_allocated", "scans_completed", "scans_remaining", "last_scan_date", "next_rescan_date", "cadence_days", "lifecycle_state"]
    rescan_rows = [[r.get(c, "") for c in rescan_headers] for r in ops["quarterly_rescan_schedule"]]

    msrp_map = {
        "B1-WHS-01": 59.0,
        "B1-WHS-02": 199.0,
        "B1-WHS-03": 499.0,
        "B1-WHS-04": 5000.0,
        "B1-WHS-05": 15000.0,
        "B1-WHS-06": 1250.0,
    }
    whs_headers = ["SKU", "Name", "Wholesale Price ($)", "Resale MSRP Benchmark ($)", "Gross Margin %", "Cadence", "Scope & Rights", "Template Path", "Expected Pages", "Gate Required Fields"]
    whs_rows = []
    for idx, x in enumerate(whs_items, start=2):
        w_price = float(x["price"])
        msrp = msrp_map.get(x["sku"], w_price * 2.0)
        margin_pct = ((msrp - w_price) / msrp) if msrp > 0 else 0.0
        whs_rows.append([
            x["sku"], x["name"], w_price, msrp, round(margin_pct, 4), x["cadence"],
            " | ".join(x.get("frameworks", [])), x["template_path"],
            int(x["expected_pages"]), ", ".join(x.get("gate_required_fields", [])),
        ])

    csv_datasets = {
        "01_Core_Retail.csv": (core_headers, core_rows),
        "02_Protocol_PLUS.csv": (plus_headers, plus_rows),
        "03_Divisions_Catalog.csv": (div_headers, div_rows),
        "04_Customers_Accounts.csv": (cust_headers, cust_rows),
        "05_Orders_Ledger.csv": (ord_headers, ord_rows),
        "06_SHA_Seals_Registry.csv": (seal_headers, seal_rows),
        "07_Quarterly_Rescan_Schedule.csv": (rescan_headers, rescan_rows),
        "08_Wholesale_Partners.csv": (whs_headers, whs_rows),
    }

    written_targets = {}
    for root_dir in _private_output_dirs():
        csv_dir = root_dir / "BURN1_v11_Ops_CSVs" if root_dir.name == "Downloads" else root_dir / "CSVs"
        for fname, (hdrs, rows) in csv_datasets.items():
            _write_csv(csv_dir / fname, hdrs, rows)
        written_targets[f"csv_dir_{root_dir.name}"] = str(csv_dir)

        xlsx_path = root_dir / "BURN1_v11_Master_Ops_Workbook.xlsx"
        try:
            _build_master_xlsx(
                xlsx_path=xlsx_path,
                v11=v11,
                core_headers=core_headers, core_rows=core_rows,
                plus_headers=plus_headers, plus_rows=plus_rows,
                div_headers=div_headers, div_rows=div_rows,
                cust_headers=cust_headers, cust_rows=cust_rows,
                ord_headers=ord_headers, ord_rows=ord_rows,
                seal_headers=seal_headers, seal_rows=seal_rows,
                rescan_headers=rescan_headers, rescan_rows=rescan_rows,
                whs_headers=whs_headers, whs_rows=whs_rows,
            )
            written_targets[f"xlsx_{root_dir.name}"] = str(xlsx_path)
        except ImportError:
            pass

    return written_targets


def _style_header_row(ws, row_idx: int, col_count: int, fill_hex: str = "240E35"):
    from openpyxl.styles import Font, PatternFill, Alignment
    fill = PatternFill("solid", fgColor=fill_hex)
    font = Font(color="FFFFFF", bold=True, size=10)
    for c in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(vertical="center", wrap_text=True)


def _auto_fit(ws):
    for col in ws.columns:
        max_len = 10
        col_letter = col[0].column_letter
        for cell in col:
            val = str(cell.value or "")
            if val.startswith("="):
                continue
            max_len = max(max_len, min(len(val) + 3, 48))
        ws.column_dimensions[col_letter].width = max_len


def _build_master_xlsx(xlsx_path: Path, **ctx) -> None:
    import openpyxl
    from openpyxl.styles import Font, PatternFill

    wb = openpyxl.Workbook()

    # TAB 1: TOC & Overview
    ws1 = wb.active
    ws1.title = "TOC & Overview"
    ws1["A1"] = "BURN-1 SYSTEMS — MASTER v11 OPERATIONS WORKBOOK (PRIVATE TRACKING)"
    ws1["A1"].font = Font(size=14, bold=True, color="240E35")
    ws1["A2"] = f"Synced from artifacts/slm-master-database-v11.yaml & vault_ops_v11.db | Generated: {datetime.datetime.now(datetime.timezone.utc).isoformat()[:19]}Z"
    ws1["A4"] = "Tab Jump Index"
    ws1["B4"] = "Description"
    ws1["C4"] = "Live Count"
    _style_header_row(ws1, 4, 3, "240E35")

    toc_entries = [
        ("Core Retail", "Direct retail ladder (B1-COR-01..06)", len(ctx["core_rows"])),
        ("Protocol PLUS", "Industry translation layers (B1-ADDON-00..MULTI)", len(ctx["plus_rows"])),
        ("Divisions Catalog", "Times2, Acid, FreezerBurn, Sizzlean, Auxiliary SKUs", len(ctx["div_rows"])),
        ("Customer Ops & SHA Registry", "Live Customers, Orders, SHA-256 Seals & 90-Day Rescans", len(ctx["seal_rows"])),
        ("Wholesale Partners", "MSP Wholesale Bonds, Tranches & Margin Formulas", len(ctx["whs_rows"])),
    ]
    for i, (sheet_name, desc, cnt) in enumerate(toc_entries, start=5):
        c1 = ws1.cell(row=i, column=1, value=sheet_name)
        c1.hyperlink = f"#'{sheet_name}'!A1"
        c1.font = Font(color="0563C1", underline="single", bold=True)
        ws1.cell(row=i, column=2, value=desc)
        ws1.cell(row=i, column=3, value=cnt)

    ws1["A12"] = "Enforced Engineering Guardrails"
    ws1["A12"].font = Font(bold=True, size=11, color="240E35")
    guards = [
        ("Two-Plane Architecture", "Plane 1 Automated Outside-In Telemetry + Plane 2 Client Questionnaire Attestations"),
        ("NON_CONV_INCOMPLETE Gate", "Blocks sealing/PDF if mandatory gate_required_fields are unattested"),
        ("Pre-Flight Page-Count Gate", "Validates actual_pages == expected_pages before marking APPROVED_SEALED"),
        ("Total Canonical SKUs", str(len(ctx["core_rows"]) + len(ctx["plus_rows"]) + len(ctx["div_rows"]) + len(ctx["whs_rows"]))),
    ]
    for idx, (k, v) in enumerate(guards, start=13):
        ws1.cell(row=idx, column=1, value=k).font = Font(bold=True)
        ws1.cell(row=idx, column=2, value=v)
    _auto_fit(ws1)

    # TAB 2: Core Retail
    ws2 = wb.create_sheet("Core Retail")
    ws2.append(ctx["core_headers"])
    _style_header_row(ws2, 1, len(ctx["core_headers"]), "3B1259")
    for r in ctx["core_rows"]:
        ws2.append(r)
    total_row = ws2.max_row + 1
    ws2.cell(row=total_row, column=1, value="TOTAL LADDER").font = Font(bold=True)
    ws2.cell(row=total_row, column=3, value=f"=SUM(C2:C{total_row-1})").font = Font(bold=True)
    for row_cells in ws2.iter_rows(min_row=2, max_row=total_row, min_col=3, max_col=3):
        row_cells[0].number_format = "$#,##0.00"
    _auto_fit(ws2)

    # TAB 3: Protocol PLUS
    ws3 = wb.create_sheet("Protocol PLUS")
    ws3.append(ctx["plus_headers"])
    _style_header_row(ws3, 1, len(ctx["plus_headers"]), "1E1B4B")
    for r in ctx["plus_rows"]:
        ws3.append(r)
    for row_cells in ws3.iter_rows(min_row=2, max_row=ws3.max_row, min_col=3, max_col=3):
        row_cells[0].number_format = "$#,##0.00"
    _auto_fit(ws3)

    # TAB 4: Divisions Catalog
    ws4 = wb.create_sheet("Divisions Catalog")
    ws4.append(ctx["div_headers"])
    _style_header_row(ws4, 1, len(ctx["div_headers"]), "0F172A")
    for r in ctx["div_rows"]:
        ws4.append(r)
    for row_cells in ws4.iter_rows(min_row=2, max_row=ws4.max_row, min_col=4, max_col=4):
        row_cells[0].number_format = "$#,##0.00"
    _auto_fit(ws4)

    # TAB 5: Customer Ops & SHA Registry
    ws5 = wb.create_sheet("Customer Ops & SHA Registry")
    ws5.append(["SECTION A: ACTIVE CLIENT VAULTS & ACCOUNTS (customers table)"])
    ws5.cell(row=1, column=1).font = Font(bold=True, size=11, color="240E35")
    ws5.append(ctx["cust_headers"])
    _style_header_row(ws5, ws5.max_row, len(ctx["cust_headers"]), "14452F")
    for r in ctx["cust_rows"] or [["No customer rows recorded yet"]]:
        ws5.append(r)

    ws5.append([])
    ws5.append(["SECTION B: CRYPTOGRAPHIC SHA-256 SEAL REGISTRY & ORDERS"])
    ws5.cell(row=ws5.max_row, column=1).font = Font(bold=True, size=11, color="240E35")
    ws5.append(ctx["seal_headers"])
    _style_header_row(ws5, ws5.max_row, len(ctx["seal_headers"]), "3B1259")
    for r in ctx["seal_rows"] or [["No sealed orders recorded yet"]]:
        ws5.append(r)

    ws5.append([])
    ws5.append(["SECTION C: 90-DAY AUTOMATED RESCAN LIFECYCLE SCHEDULE"])
    ws5.cell(row=ws5.max_row, column=1).font = Font(bold=True, size=11, color="240E35")
    ws5.append(ctx["rescan_headers"])
    _style_header_row(ws5, ws5.max_row, len(ctx["rescan_headers"]), "0F172A")
    for r in ctx["rescan_rows"] or [["No active rescan schedules yet"]]:
        ws5.append(r)
    _auto_fit(ws5)

    # TAB 6: Wholesale Partners
    ws6 = wb.create_sheet("Wholesale Partners")
    ws6.append(ctx["whs_headers"])
    _style_header_row(ws6, 1, len(ctx["whs_headers"]), "14452F")
    for idx, r in enumerate(ctx["whs_rows"], start=2):
        row_copy = list(r)
        row_copy[4] = f"=IF(D{idx}>0,(D{idx}-C{idx})/D{idx},0)"
        ws6.append(row_copy)
    for row_idx in range(2, ws6.max_row + 1):
        ws6.cell(row=row_idx, column=3).number_format = "$#,##0.00"
        ws6.cell(row=row_idx, column=4).number_format = "$#,##0.00"
        ws6.cell(row=row_idx, column=5).number_format = "0.0%"
    _auto_fit(ws6)

    xlsx_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(xlsx_path))


if __name__ == "__main__":
    out = export_private_ops_tracking()
    print("PRIVATE_OPS_EXPORT_COMPLETE:", out)
