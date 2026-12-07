#!/usr/bin/env python3
"""
BURN-1 Systems — Master Catalog Sync (v11 Single Source of Truth)
Parses artifacts/slm-master-database-v11.yaml (52 canonical SKUs) and exports
data/master_product_catalog.json with full engineering guardrails and legacy SKU aliases.
"""

import json
import yaml
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
YAML_PATH = BASE_DIR / "artifacts" / "slm-master-database-v11.yaml"
OUT_CATALOG_PATH = BASE_DIR / "data" / "master_product_catalog.json"

SECTION_META = {
    "core_retail": ("1. Core Platform & Evidence Engine", "core"),
    "protocol_plus": ("2. Industry Protocol PLUS Add-Ons", "addon"),
    "times2_division": ("3. The Divisional Flavors (TIMES2)", "flavor"),
    "acid_division": ("3. The Divisional Flavors (ACID)", "flavor"),
    "freezerburn_division": ("3. The Divisional Flavors (FREEZER)", "flavor"),
    "sizzlean_division": ("3. The Divisional Flavors (SIZZLEAN)", "flavor"),
    "wholesale_and_broker": ("4. MSP & Broker Wholesale Volume", "wholesale"),
    "auxiliary_brainstorms": ("5. Auxiliary & Rapid Defense", "utility"),
}

LEGACY_SKU_ALIASES = {
    "B1-CORE-00": "B1-COR-01",
    "B1-CORE-01": "B1-COR-02",
    "B1-CORE-02": "B1-COR-03",
    "B1-CORE-03": "B1-COR-04",
    "B1-CORE-04": "B1-COR-05",
    "B1-CORE-05": "B1-COR-06",
    "B1-ADDON-BASE": "B1-ADDON-00",
    "B1-WHOLESALE-I": "B1-WHS-03",
    "B1-WHOLESALE-II": "B1-WHS-04",
    "B1-WHOLESALE-III": "B1-WHS-05",
    "B1-WHOLESALE-IV": "B1-WHS-06",
    "B1-WHL-01": "B1-WHS-04",
    "B1-ACD-03": "B1-ACD-03B",
    "B1-UTIL-01": "B1-AUX-02",
    "B1-UTIL-02": "B1-AUX-03",
    "B1-UTIL-03": "B1-AUX-01",
    "B1-UTIL-06": "B1-TM2-05",
    "B1-UTIL-07": "B1-TM2-06",
    "pkg-binder-750": "B1-COR-06",
    "pkg-single-999": "B1-COR-03",
    "pkg-multi-2499": "B1-COR-04",
    "pkg-ent-4999": "B1-COR-05",
    "core_verified_binder_1000": "B1-COR-03",
    "one_time_evidence_report": "B1-COR-02",
    "free_surface_preview": "B1-COR-01",
}


def sync_catalog() -> list:
    if not YAML_PATH.exists():
        raise FileNotFoundError(f"v11 master database not found: {YAML_PATH}")

    with open(YAML_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    master = data.get("master_catalog_skus", {})
    catalog = []
    seen_skus = set()
    seen_templates = {}

    reverse_aliases = {}
    for old_sku, new_sku in LEGACY_SKU_ALIASES.items():
        reverse_aliases.setdefault(new_sku, []).append(old_sku)

    for group_key, items in master.items():
        section_label, category = SECTION_META.get(group_key, (group_key, "other"))
        for item in items:
            sku = item["sku"]
            if sku in seen_skus:
                raise ValueError(f"Duplicate SKU detected in v11 YAML: {sku}")
            seen_skus.add(sku)

            tpath = item["template_path"]
            if tpath in seen_templates:
                raise ValueError(
                    f"Duplicate template_path {tpath} for {sku} and {seen_templates[tpath]}"
                )
            seen_templates[tpath] = sku

            frameworks = item.get("frameworks", [])
            entry = {
                "sku": sku,
                "legacy_aliases": reverse_aliases.get(sku, []),
                "section": section_label,
                "group": group_key,
                "name": item["name"],
                "category": category,
                "division": item["division"],
                "price": float(item["price"]),
                "cadence": item["cadence"],
                "frameworks": frameworks,
                "citations": " • ".join(frameworks),
                "template_path": tpath,
                "expected_pages": int(item["expected_pages"]),
                "seal_type": item["seal_type"],
                "ui_bar_hook": item["ui_bar_hook"],
                "gate_required_fields": item.get("gate_required_fields", []),
                "status": "Official / v11 Locked",
            }
            catalog.append(entry)

    OUT_CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_CATALOG_PATH, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2)

    return catalog


if __name__ == "__main__":
    items = sync_catalog()
    print(f"Synced {len(items)} canonical SKUs to {OUT_CATALOG_PATH}")
