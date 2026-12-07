#!/usr/bin/env python3
"""
BURN-1 Systems — Canonical Deliverable Compiler Engine (v11 Two-Plane Architecture)
Module: burn1_deliverable_engine.py

Pipeline per order:
  1. Resolve SKU via artifacts/slm-master-database-v11.yaml (+ legacy aliases)
  2. Enforce Intake Completeness Gate (NON_CONV_INCOMPLETE)
  3. Execute Plane 1 Agentless Perimeter Telemetry (burn1_perimeter_scanner)
  4. Compute transparent 6-domain scorecard (burn1.evidence.v1) & real POA&M gaps
  5. Allocate seal counter (#B1-SEAL-0001+) and mint SHA-256 digest
  6. Render tangent-curved Code-Band document + online seals (burn1_seal_engine)
  7. Render print-locked Jinja2 HTML template & compile PDF via Playwright Chromium
  8. Enforce Pre-Flight Page-Count Gate (actual_pages == expected_pages)
  9. Persist vault receipt JSON, 4-table vault_ops_v11.db records, directory card HTML,
     and optionally dispatch email via .env SMTP credentials.
"""

import base64
import datetime
import glob
import json
import os
import re
import smtplib
import subprocess
import sys
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any, Dict, List, Optional

import jinja2
import pymupdf
import yaml
from playwright.sync_api import sync_playwright

from burn1_ops_db import (
    create_order,
    init_or_advance_rescan_schedule,
    issue_next_seal_number,
    record_page_gate,
    register_sha_seal,
    upsert_customer,
)
from burn1_perimeter_scanner import compute_scorecard_v1, scan_domain
from burn1_seal_engine import generate_sha256_hash, render_codeband_seal
from scripts.sync_catalog_from_v11 import LEGACY_SKU_ALIASES

BASE_DIR = Path(__file__).resolve().parent
YAML_PATH = BASE_DIR / "artifacts" / "slm-master-database-v11.yaml"
VAULT_DIR = BASE_DIR / "vault"
CARDS_DIR = BASE_DIR / "cards"


class PageCountGateError(RuntimeError):
    """Raised when compiled PDF page count violates v11 expected_pages budget."""


def load_v11_sku_index() -> Dict[str, dict]:
    with open(YAML_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    master = data.get("master_catalog_skus", {})
    index: Dict[str, dict] = {}
    for group_key, items in master.items():
        for item in items:
            entry = dict(item)
            entry["group"] = group_key
            index[item["sku"]] = entry
    return index


def resolve_sku(raw_sku: str, index: Optional[Dict[str, dict]] = None) -> dict:
    idx = index or load_v11_sku_index()
    clean = (raw_sku or "B1-COR-03").strip()
    if clean in idx:
        return idx[clean]
    for k in idx:
        if k.upper() == clean.upper():
            return idx[k]
    canonical = LEGACY_SKU_ALIASES.get(clean, clean)
    if canonical not in idx:
        raise ValueError(f"Unknown SKU '{raw_sku}' (resolved '{canonical}') not present in v11 YAML")
    return idx[canonical]


def validate_intake_gate(sku_entry: dict, attestation_payload: Dict[str, Any]) -> Dict[str, Any]:
    """Enforces NON_CONV_INCOMPLETE intake gate per v11 gate_required_fields."""
    required = sku_entry.get("gate_required_fields", []) or []
    att = attestation_payload or {}
    missing = []
    for key in required:
        val = att.get(key)
        if val is None or (isinstance(val, str) and not val.strip()) or (isinstance(val, (list, dict)) and len(val) == 0):
            missing.append(key)

    if missing:
        return {
            "passed": False,
            "status": "NON_CONV_INCOMPLETE",
            "missing_fields": missing,
            "required_fields": required,
        }
    return {
        "passed": True,
        "status": "GATE_SATISFIED",
        "missing_fields": [],
        "required_fields": required,
    }


def _find_chromium_executable() -> Optional[str]:
    if sys.platform != "win32":
        return None
    local_pw = os.path.join(os.environ.get("LOCALAPPDATA", ""), "ms-playwright")
    cands = sorted(
        glob.glob(os.path.join(local_pw, "chromium_headless_shell-*", "chrome-headless-shell-win64", "chrome-headless-shell.exe"))
        + glob.glob(os.path.join(local_pw, "chromium-*", "chrome-win64", "chrome.exe")),
        reverse=True,
    )
    return cands[0] if cands else None


def count_pdf_pages(pdf_path: Path) -> int:
    """Count PDF pages using pdfinfo if on PATH, else PyMuPDF (pymupdf)."""
    try:
        proc = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True, timeout=5)
        if proc.returncode == 0:
            m = re.search(r"Pages:\s+(\d+)", proc.stdout)
            if m:
                return int(m.group(1))
    except Exception:
        pass
    doc = pymupdf.open(str(pdf_path))
    n = len(doc)
    doc.close()
    return n


def _to_data_uri(img_path: Path, mime: str = "image/jpeg") -> str:
    if not img_path or not img_path.exists():
        return ""
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _build_poam_from_findings(scan_data: dict, attestation: dict) -> List[dict]:
    items = []
    dns_mail = scan_data.get("dns_mail", {})
    tls_http = scan_data.get("tls_http", {})
    ports = scan_data.get("ports", {})

    if ports.get("critical_exposed"):
        items.append({
            "id": "POA-01",
            "priority": "CRITICAL",
            "badge_class": "pill-fail",
            "finding": f"Exposed WAN administrative ports detected: {ports['critical_exposed']}",
            "action": "Restrict ports behind ZTNA / VPN firewall rules immediately.",
            "window": "Day 0–7",
        })
    if dns_mail.get("dmarc_policy") not in ("p=reject", "p=quarantine"):
        items.append({
            "id": "POA-02",
            "priority": "HIGH",
            "badge_class": "pill-warn",
            "finding": f"DMARC policy on _dmarc.{scan_data.get('domain')} is {dns_mail.get('dmarc_policy', 'missing')}.",
            "action": "Publish TXT _dmarc record with v=DMARC1; p=quarantine; (escalating to p=reject).",
            "window": "Day 0–14",
        })
    if not tls_http.get("csp_present"):
        items.append({
            "id": "POA-03",
            "priority": "MEDIUM",
            "badge_class": "pill-warn",
            "finding": "Content-Security-Policy HTTP response header not detected on primary apex edge.",
            "action": "Deploy baseline Content-Security-Policy & X-Content-Type-Options: nosniff headers.",
            "window": "Day 15–30",
        })
    if not tls_http.get("hsts_present"):
        items.append({
            "id": "POA-04",
            "priority": "HIGH",
            "badge_class": "pill-warn",
            "finding": "Strict-Transport-Security (HSTS) header missing from HTTPS edge response.",
            "action": "Enable max-age=31536000; includeSubDomains at edge proxy.",
            "window": "Day 0–14",
        })

    # Always fill up to 4 structured milestones so POA&M grid stays crisp and uniform
    defaults = [
        {
            "id": "POA-05",
            "priority": "STANDARD",
            "badge_class": "pill-obs",
            "finding": "Quarterly Agentless Perimeter Telemetry verification scheduled (90-day cadence).",
            "action": "Maintain automated Q1–Q4 delta log & certificate expiry monitoring.",
            "window": "Day 90 / Q1",
        },
        {
            "id": "POA-06",
            "priority": "STANDARD",
            "badge_class": "pill-att",
            "finding": "Annual Incident Response Tabletop Exercise (TTX) evidence refresh.",
            "action": "Re-verify executive callback, SEC 4-day & immutable restore logs prior to renewal.",
            "window": "Day 180 / Q2",
        },
        {
            "id": "POA-07",
            "priority": "STANDARD",
            "badge_class": "pill-att",
            "finding": "DKIM selector rotation & SPF ~all tightening review.",
            "action": "Audit active mail senders and transition ~all toward strict enforcement.",
            "window": "Day 30–60",
        },
    ]
    for d in defaults:
        if len(items) < 4:
            items.append(d)
    return items[:4]


def _render_html_to_pdf(html_text: str, out_pdf_path: Path) -> None:
    out_pdf_path.parent.mkdir(parents=True, exist_ok=True)
    exe = _find_chromium_executable()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=exe)
        try:
            page = browser.new_page()
            page.set_content(html_text, wait_until="load")
            page.pdf(
                path=str(out_pdf_path),
                format="Letter",
                print_background=True,
                margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
            )
        finally:
            browser.close()


def _load_dotenv_file(env_path: Path) -> Dict[str, str]:
    creds: Dict[str, str] = {}
    if not env_path.exists():
        return creds
    for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        creds[k.strip()] = v.strip().strip('"').strip("'")
    return creds


def send_deliverable_email(
    recipient_email: str,
    domain: str,
    sku_entry: dict,
    pdf_path: Path,
    receipt_data: dict,
) -> tuple:
    env_vars = _load_dotenv_file(BASE_DIR / ".env")
    smtp_host = os.environ.get("SMTP_HOST") or env_vars.get("SMTP_HOST", "smtp.ionos.com")
    smtp_port = int(os.environ.get("SMTP_PORT") or env_vars.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER") or env_vars.get("SMTP_USER", "")
    smtp_pass = os.environ.get("SMTP_PASSWORD") or env_vars.get("SMTP_PASSWORD", "")
    from_email = os.environ.get("FROM_EMAIL") or env_vars.get("FROM_EMAIL") or smtp_user or "support@burn-1.com"

    if not smtp_user or not smtp_pass:
        return False, "SMTP_CREDENTIALS_MISSING"

    msg = MIMEMultipart()
    msg["From"] = f"BURN-1 Systems <{from_email}>"
    msg["To"] = recipient_email
    msg["Subject"] = (
        f"[BURN-1 SEALED] {sku_entry['name']} ({sku_entry['sku']}) — {domain} ({receipt_data['cert_id']})"
    )

    body_text = (
        f"BURN-1 Systems — Official Cryptographic Deliverable Dispatch\n\n"
        f"Domain: {domain}\n"
        f"Product SKU: {sku_entry['sku']} — {sku_entry['name']} ({receipt_data['actual_pages']} Pages Verified)\n"
        f"Seal Counter: {receipt_data['seal_number']}\n"
        f"Verification ID: {receipt_data['cert_id']}\n"
        f"SHA-256 Digest: {receipt_data['sha256_seal']}\n"
        f"Directory Card: {receipt_data['deliverables']['directory_card_url']}\n"
        f"PDF Vault URL: {receipt_data['deliverables']['sealed_binder_pdf_url']}\n\n"
        f"Delivered within standard business turnaround up to 5 business days.\n"
        f"Terms: https://www.burn-1.com/terms.html | Help Desk: https://tools.burn-1.com#helpdesk\n"
    )
    msg.attach(MIMEText(body_text, "plain", "utf-8"))

    with open(pdf_path, "rb") as fp:
        part = MIMEBase("application", "pdf")
        part.set_payload(fp.read())
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f'attachment; filename="{pdf_path.name}"')
    msg.attach(part)

    with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)

    return True, f"EMAIL_SENT_TO_{recipient_email}"


def update_client_directory_card(
    client_slug: str,
    domain: str,
    company_name: str,
    sector: str,
    sku_entry: dict,
    receipt_data: dict,
    online_seal_rel_url: str,
    pdf_rel_url: str,
    html_rel_url: str,
    receipt_rel_url: str,
) -> Path:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    card_path = CARDS_DIR / f"{client_slug}.html"
    score = receipt_data.get("overall_score", 0)
    grade = receipt_data.get("grade", "A")
    html = f"""<!DOCTYPE html>
<html lang="en" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{company_name} ({domain}) // Burn-1 Verified Directory Card &amp; Sealed Binder</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&family=Share+Tech+Mono&family=Space+Grotesk:wght@400;600;700&display=swap" rel="stylesheet" />
  <style>
    body {{ background: #05030a; color: #f8fafc; font-family: 'Space Grotesk', sans-serif; }}
    .font-cyber {{ font-family: 'Orbitron', sans-serif; }}
    .font-mono-tech {{ font-family: 'Share Tech Mono', monospace; }}
  </style>
</head>
<body class="min-h-screen flex items-center justify-center p-6">
  <main class="max-w-3xl w-full rounded-2xl border-2 border-amber-500/70 bg-slate-950/95 p-8 shadow-[0_0_45px_rgba(245,158,11,0.22)]">
    <div class="flex flex-wrap items-center justify-between gap-4 border-b border-amber-500/30 pb-5 mb-6">
      <div>
        <p class="text-xs uppercase tracking-widest text-amber-400 font-mono-tech">BURN-1 VERIFIED DIRECTORY CARD // SEALED VAULT</p>
        <h1 class="text-3xl font-cyber font-black text-white mt-1">{company_name}</h1>
        <p class="text-sm text-slate-400 font-mono-tech">{domain} &bull; {client_slug}.burn-1.com &bull; {receipt_data['cert_id']} &bull; {receipt_data['seal_number']}</p>
      </div>
      <span class="px-3.5 py-1.5 rounded-full text-xs font-bold bg-emerald-950 text-emerald-300 border border-emerald-500/60 font-mono-tech">
        APPROVED_SEALED
      </span>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-12 gap-5 mb-6 items-center">
      <div class="md:col-span-5 rounded-xl bg-black/80 border border-amber-500/50 p-3 flex flex-col items-center text-center">
        <img src="{online_seal_rel_url}" alt="{domain} SHA-256 Verified Code-Band Digital Seal" class="w-full max-w-[240px] rounded-lg border border-amber-400/50 shadow-[0_0_24px_rgba(245,158,11,0.25)]" />
        <p class="text-[11px] text-amber-300 font-mono-tech mt-2 uppercase tracking-wider">Stamped Online Code-Band Seal ({receipt_data['seal_number']})</p>
      </div>

      <div class="md:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
        <div class="rounded-lg bg-slate-900/80 border border-slate-800 p-3.5">
          <p class="text-xs text-slate-400 uppercase font-mono-tech">Industry Sector</p>
          <p class="text-white font-semibold mt-1">{sector}</p>
        </div>
        <div class="rounded-lg bg-slate-900/80 border border-slate-800 p-3.5">
          <p class="text-xs text-slate-400 uppercase font-mono-tech">Canonical SKU &amp; Pages</p>
          <p class="text-white font-semibold mt-1">{sku_entry['sku']} ({receipt_data['actual_pages']}p Verified)</p>
        </div>
        <div class="rounded-lg bg-slate-900/80 border border-slate-800 p-3.5">
          <p class="text-xs text-slate-400 uppercase font-mono-tech">Record ID</p>
          <p class="text-amber-300 font-mono-tech mt-1">{receipt_data['record_id']}</p>
        </div>
        <div class="rounded-lg bg-slate-900/80 border border-slate-800 p-3.5">
          <p class="text-xs text-slate-400 uppercase font-mono-tech">Sealed Timestamp (UTC)</p>
          <p class="text-slate-200 font-mono-tech mt-1">{receipt_data['timestamp_utc'][:19]}Z</p>
        </div>
      </div>
    </div>

    <div class="rounded-lg bg-amber-950/20 border border-amber-500/40 p-4 mb-6">
      <p class="text-xs text-amber-400 uppercase font-mono-tech mb-1">SHA-256 Cryptographic Seal (Code-Band Verified)</p>
      <p class="text-xs sm:text-sm text-amber-200 font-mono-tech break-all">{receipt_data['sha256_seal']}</p>
    </div>

    <section class="rounded-xl bg-slate-900/80 border border-cyan-500/40 p-5 mb-6">
      <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div>
          <p class="text-xs uppercase tracking-widest text-cyan-400 font-mono-tech">Client Evidence Binder Vault</p>
          <h2 class="text-lg font-bold text-white">{company_name} — {sku_entry['name']}</h2>
        </div>
        <span class="px-2.5 py-1 rounded bg-cyan-950 text-cyan-300 border border-cyan-500/40 font-mono-tech text-[11px]">GRADE {grade} ({score}%) &bull; {receipt_data['actual_pages']} PAGES</span>
      </div>
      <div class="flex flex-wrap items-center gap-3">
        <a href="{pdf_rel_url}" target="_blank" rel="noopener" class="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs uppercase tracking-wider transition-colors">
          Download Sealed Binder ({receipt_data['actual_pages']}p PDF)
        </a>
        <a href="{html_rel_url}" target="_blank" rel="noopener" class="px-4 py-2 rounded-lg border border-cyan-400/60 text-cyan-300 hover:bg-cyan-500/10 font-mono-tech text-xs uppercase tracking-wider transition-colors">
          Open Binder HTML
        </a>
        <a href="{receipt_rel_url}" target="_blank" rel="noopener" class="px-4 py-2 rounded-lg border border-slate-600 text-slate-300 hover:border-amber-400 hover:text-amber-300 font-mono-tech text-xs uppercase tracking-wider transition-colors">
          Completion Receipt (JSON)
        </a>
      </div>
    </section>

    <div class="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-slate-800">
      <div class="flex flex-wrap items-center gap-3">
        <a href="/signup?return_to=cards/{client_slug}.html" class="px-4 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs uppercase tracking-wider transition-colors">
          Client Sign In
        </a>
        <a href="https://sites.google.com/view/sample-burn-1-com/home" target="_blank" rel="noopener" class="px-4 py-2 rounded-lg border border-amber-500/50 text-amber-300 hover:bg-amber-500/10 font-mono-tech text-xs uppercase tracking-wider transition-colors">
          View Demo Samples
        </a>
      </div>
      <a href="/directory.html" class="text-xs text-slate-400 hover:text-amber-300 font-mono-tech underline">Back to Directory</a>
    </div>
  </main>

  <script src="/js/burn1_cosmo_sso_bridge.js"></script>
  <script src="/js/universal-bot-controller.js"></script>
</body>
</html>
"""
    card_path.write_text(html, encoding="utf-8")
    return card_path


def compile_deliverable(
    sku: str,
    domain: str,
    customer_info: Dict[str, Any],
    attestation_payload: Dict[str, Any],
    plus_skus: Optional[List[str]] = None,
    scan_data: Optional[Dict[str, Any]] = None,
    output_dir: Optional[Path] = None,
    pdf_filename: Optional[str] = None,
    seal_version_tag: str = "v3",
    update_card: bool = True,
    send_email: bool = False,
    test_mode: bool = False,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    sku_index = load_v11_sku_index()
    sku_entry = resolve_sku(sku, sku_index)

    clean_dom = (domain or "").strip().lower()
    if not clean_dom:
        return {"status": "ERROR", "lifecycle_state": "ERROR", "message": "Target domain is required."}

    # Populate helper convenience mappings for gate check
    att = dict(attestation_payload or {})
    if not att.get("domain"):
        att["domain"] = clean_dom
    if not att.get("company_name") and customer_info.get("company_name"):
        att["company_name"] = customer_info["company_name"]
    if not att.get("primary_sector") and customer_info.get("primary_sector"):
        att["primary_sector"] = customer_info["primary_sector"]
    if not att.get("contact_email") and customer_info.get("risk_officer_email"):
        att["contact_email"] = customer_info["risk_officer_email"]
    if not att.get("risk_officer_email") and customer_info.get("risk_officer_email"):
        att["risk_officer_email"] = customer_info["risk_officer_email"]

    # 1. Enforce NON_CONV_INCOMPLETE intake gate BEFORE touching scans/seals/PDFs
    gate = validate_intake_gate(sku_entry, att)
    if not gate["passed"]:
        return {
            "status": "NON_CONV_INCOMPLETE",
            "lifecycle_state": "NON_CONV_INCOMPLETE",
            "sku": sku_entry["sku"],
            "missing_fields": gate["missing_fields"],
            "required_fields": gate["required_fields"],
            "message": f"Compilation locked: missing mandatory attestation fields: {', '.join(gate['missing_fields'])}",
        }

    # 2. Run Plane 1 scan if not injected
    live_scan = scan_data or scan_domain(clean_dom)
    scorecard = compute_scorecard_v1(live_scan, att)
    poam_items = _build_poam_from_findings(live_scan, att)

    # 3. Record customer & pending order in v11 SQLite ledger
    slug = re.sub(r"[^a-z0-9\-]", "-", clean_dom.split(".")[0]) or "client"
    dom_dashed = clean_dom.replace(".", "-")
    company_name = customer_info.get("company_name") or slug.upper()
    primary_sector = customer_info.get("primary_sector") or "Enterprise Technology"
    contact_email = customer_info.get("risk_officer_email") or customer_info.get("contact_email") or "support@burn-1.com"
    framework = customer_info.get("framework") or " • ".join(sku_entry.get("frameworks", []))

    timestamp_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    record_id = f"REQ-{os.urandom(4).hex()}"
    order_id = f"ORD-{slug.upper()}-{record_id}"
    cert_id = f"CERT-{slug.upper()}-{record_id}"
    vault_subdomain = f"{slug}.burn-1.com"

    client_id = upsert_customer(
        domain=clean_dom,
        company_name=company_name,
        primary_sector=primary_sector,
        risk_officer_email=contact_email,
        phone=customer_info.get("phone", ""),
        vault_subdomain=vault_subdomain,
        db_path=db_path,
    )
    create_order(
        order_id=order_id,
        client_id=client_id,
        sku=sku_entry["sku"],
        retail_price=sku_entry["price"],
        billing_cadence=sku_entry["cadence"],
        template_path=sku_entry["template_path"],
        expected_pages=sku_entry["expected_pages"],
        order_status="COMPILING",
        db_path=db_path,
    )

    # 4. Mint SHA-256 hash & stamp dual seals
    seal_number = issue_next_seal_number(db_path=db_path)
    sha256_seal = generate_sha256_hash(clean_dom, timestamp_utc, extra=f"{sku_entry['sku']}:{seal_number}")

    target_dir = Path(output_dir) if output_dir else (VAULT_DIR / slug)
    target_dir.mkdir(parents=True, exist_ok=True)

    doc_seal_filename = f"{dom_dashed}-document-seal-{seal_version_tag}.jpg"
    onl_seal_filename = f"{dom_dashed}-online-seal-{seal_version_tag}.jpg"
    doc_seal_path = target_dir / doc_seal_filename
    onl_seal_path = target_dir / onl_seal_filename

    render_codeband_seal(
        sha256_seal,
        clean_dom,
        cert_id=cert_id,
        seal_type="document",
        output_path=str(doc_seal_path),
        seal_number=seal_number,
    )
    render_codeband_seal(
        sha256_seal,
        clean_dom,
        cert_id=cert_id,
        seal_type="online",
        output_path=str(onl_seal_path),
        seal_number=seal_number,
    )

    # 5. Lifecycle Rescan schedule (preview before render)
    rescan = init_or_advance_rescan_schedule(client_id, clean_dom, db_path=db_path)

    plus_names = []
    for ps in plus_skus or []:
        try:
            plus_names.append(f"{resolve_sku(ps, sku_index)['name']} ({ps})")
        except Exception:
            plus_names.append(ps)

    # 6. Render Jinja2 HTML template
    loader = jinja2.FileSystemLoader(str(BASE_DIR))
    env = jinja2.Environment(loader=loader, autoescape=jinja2.select_autoescape(["html", "xml"]))
    template = env.get_template(sku_entry["template_path"])

    logo_path = BASE_DIR / "burn1logopurplesilver.jpg"
    rendered_html = template.render(
        sku=sku_entry["sku"],
        cadence=sku_entry["cadence"],
        domain=clean_dom,
        client_slug=slug,
        company_name=company_name,
        sector=primary_sector,
        framework=framework,
        contact_email=contact_email,
        order_id=order_id,
        record_id=record_id,
        cert_id=cert_id,
        seal_number=seal_number,
        sha256_seal=sha256_seal,
        vault_subdomain=vault_subdomain,
        timestamp_utc=timestamp_utc,
        lifecycle_state="APPROVED_SEALED",
        scan=live_scan,
        scorecard=scorecard,
        attestation=att,
        poam_items=poam_items,
        rescan=rescan,
        plus_summary=", ".join(plus_names) if plus_names else "",
        gate_required_fields=sku_entry.get("gate_required_fields", []),
        document_seal_data_uri=_to_data_uri(doc_seal_path, "image/jpeg"),
        brand_logo_data_uri=_to_data_uri(logo_path, "image/jpeg"),
    )

    # Save rendered HTML alongside PDF
    out_pdf_name = pdf_filename or f"EBINDER-{dom_dashed}-{sku_entry['sku']}-SEALED.pdf"
    out_pdf_path = target_dir / out_pdf_name
    out_html_path = out_pdf_path.with_suffix(".html")
    out_html_path.write_text(rendered_html, encoding="utf-8")

    # 7. Compile HTML -> PDF via Playwright Chromium & enforce Pre-Flight Page-Count Gate
    _render_html_to_pdf(rendered_html, out_pdf_path)
    actual_pages = count_pdf_pages(out_pdf_path)
    expected_pages = int(sku_entry["expected_pages"])

    if actual_pages != expected_pages:
        if out_pdf_path.exists():
            out_pdf_path.unlink()
        record_page_gate(order_id, actual_pages, "PAGE_GATE_FAILED", db_path=db_path)
        raise PageCountGateError(
            f"Pre-Flight Page-Count Gate FAILED for {sku_entry['sku']}: got {actual_pages} pages, expected {expected_pages}"
        )

    record_page_gate(order_id, actual_pages, "APPROVED_SEALED", db_path=db_path)
    register_sha_seal(
        seal_number=seal_number,
        order_id=order_id,
        target_domain=clean_dom,
        sha256_hash=sha256_seal,
        seal_type=sku_entry["seal_type"],
        verification_identifier=cert_id,
        tamper_status="VERIFIED",
        db_path=db_path,
    )

    # Relative web URLs when written under vault/{slug}
    rel_prefix = f"/vault/{slug}"
    pdf_url = f"https://www.burn-1.com{rel_prefix}/{out_pdf_path.name}"
    html_url = f"https://www.burn-1.com{rel_prefix}/{out_html_path.name}"
    onl_seal_url = f"https://www.burn-1.com{rel_prefix}/{onl_seal_filename}?v={record_id}"
    doc_seal_url = f"https://www.burn-1.com{rel_prefix}/{doc_seal_filename}?v={record_id}"

    receipt_data = {
        "event": "burn1.deliverable.completed",
        "architecture_version": "v11.0",
        "payment_status": "PAID_VERIFIED",
        "lifecycle_state": "APPROVED_SEALED",
        "order_id": order_id,
        "record_id": record_id,
        "cert_id": cert_id,
        "seal_number": seal_number,
        "sku": sku_entry["sku"],
        "expected_pages": expected_pages,
        "actual_pages": actual_pages,
        "page_gate_status": "PASS",
        "company_name": company_name,
        "client_domain": clean_dom,
        "industry": primary_sector,
        "tier_selected": sku_entry["sku"],
        "framework": framework,
        "overall_score": scorecard["overall_score"],
        "grade": scorecard["grade"],
        "observed_perimeter_score": live_scan["observed_perimeter_score"],
        "recipient_email": os.environ.get("BURN1_TEST_EMAIL", "leonrdarden@gmail.com") if test_mode else contact_email,
        "timestamp_utc": timestamp_utc,
        "sha256_seal": sha256_seal,
        "rescan_schedule": rescan,
        "deliverables": {
            "directory_card_url": f"https://www.burn-1.com/cards/{slug}.html",
            "vault_subdomain": f"https://{vault_subdomain}",
            "sealed_binder_pdf_url": pdf_url,
            "sealed_binder_html_url": html_url,
            "online_digital_seal_url": onl_seal_url,
            "document_digital_seal_url": doc_seal_url,
        },
        "webhook_endpoint": "http://129.212.176.154/api/deliverable/compile",
    }

    receipt_filename = f"RECEIPT-{dom_dashed}.json"
    receipt_path = target_dir / receipt_filename
    receipt_path.write_text(json.dumps(receipt_data, indent=2), encoding="utf-8")

    card_path = None
    if update_card and target_dir == (VAULT_DIR / slug):
        card_path = update_client_directory_card(
            client_slug=slug,
            domain=clean_dom,
            company_name=company_name,
            sector=primary_sector,
            sku_entry=sku_entry,
            receipt_data=receipt_data,
            online_seal_rel_url=f"{rel_prefix}/{onl_seal_filename}?v={record_id}",
            pdf_rel_url=f"{rel_prefix}/{out_pdf_path.name}",
            html_rel_url=f"{rel_prefix}/{out_html_path.name}",
            receipt_rel_url=f"{rel_prefix}/{receipt_filename}",
        )

    email_sent = False
    email_status = "NOT_REQUESTED"
    if send_email:
        target_email = os.environ.get("BURN1_TEST_EMAIL", "leonrdarden@gmail.com") if test_mode else contact_email
        email_sent, email_status = send_deliverable_email(
            recipient_email=target_email,
            domain=clean_dom,
            sku_entry=sku_entry,
            pdf_path=out_pdf_path,
            receipt_data=receipt_data,
        )

    # Non-blocking private CSV & 6-Tab Excel Ops Tracking refresh (outside public git repo)
    try:
        from scripts.export_private_ops_tracking import export_private_ops_tracking
        export_private_ops_tracking(db_path=db_path)
    except Exception:
        pass

    return {
        "status": "SUCCESS",
        "lifecycle_state": "APPROVED_SEALED",
        "sku": sku_entry["sku"],
        "order_id": order_id,
        "record_id": record_id,
        "cert_id": cert_id,
        "seal_number": seal_number,
        "sha256_seal": sha256_seal,
        "expected_pages": expected_pages,
        "actual_pages": actual_pages,
        "pdf_path": str(out_pdf_path),
        "html_path": str(out_html_path),
        "receipt_path": str(receipt_path),
        "card_path": str(card_path) if card_path else None,
        "document_seal_path": str(doc_seal_path),
        "online_seal_path": str(onl_seal_path),
        "overall_score": scorecard["overall_score"],
        "grade": scorecard["grade"],
        "email_sent": email_sent,
        "email_status": email_status,
        "receipt": receipt_data,
    }
