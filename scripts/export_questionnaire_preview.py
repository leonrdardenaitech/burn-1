#!/usr/bin/env python3
"""
BURN-1 Systems — Downloads Pre-Filled Questionnaire Exporter (v11)
Writes BOTH:
  1. Downloads/BURN1_v11_PreFilled_Questionnaire_Preview.html (Standalone interactive 52-SKU HTML)
  2. Downloads/BURN1_v11_PreFilled_Questionnaire_Sheet.pdf (Print-locked 2-page PDF)
Also keeps an optional Obsidian Vault backup copy outside the public git repo.
"""

import json
import sys
from pathlib import Path
import pymupdf

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from burn1_deliverable_engine import _render_html_to_pdf, count_pdf_pages

CATALOG_PATH = BASE_DIR / "data" / "master_product_catalog.json"
RECEIPT_PATH = BASE_DIR / "vault" / "anergi" / "RECEIPT-anergi-io.json"


def build_standalone_interactive_html(catalog: list, sample_scan: dict) -> str:
    cat_json = json.dumps(catalog)
    scan_json = json.dumps(sample_scan)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>BURN-1 Systems — v11 Pre-Filled Questionnaire (Offline Standalone Preview)</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; padding: 24px; background: #0b0714; color: #f8fafc;
      font-family: 'Segoe UI', system-ui, sans-serif; line-height: 1.45;
    }}
    .wrap {{ max-width: 1060px; margin: 0 auto; }}
    .banner {{
      background: linear-gradient(135deg, #240E35, #3B1259); border: 2px solid #9333EA;
      border-radius: 14px; padding: 20px 24px; margin-bottom: 18px;
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
    }}
    .kicker {{ font-family: monospace; font-size: 11px; color: #E9D8FD; letter-spacing: 0.1em; text-transform: uppercase; }}
    h1 {{ margin: 4px 0; font-size: 24px; font-weight: 900; }}
    .panel {{ background: #ffffff; color: #1e1b2e; border-radius: 14px; padding: 20px 24px; margin-bottom: 16px; border: 2px solid #3B1259; }}
    .grid-4 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px; margin-top: 10px; }}
    .tele-card {{ background: #0f172a; color: #e2e8f0; padding: 10px 12px; border-radius: 8px; border: 1px solid #334155; font-family: monospace; font-size: 11px; }}
    .tele-lbl {{ font-size: 9.5px; color: #94a3b8; text-transform: uppercase; }}
    .tele-val {{ font-weight: 800; margin-top: 3px; }}
    label {{ display: block; font-size: 11px; font-weight: 800; font-family: monospace; text-transform: uppercase; color: #240E35; margin-bottom: 4px; }}
    select, input {{
      width: 100%; padding: 9px 11px; border: 1.5px solid #cbd5e1; border-radius: 8px;
      font-family: monospace; font-size: 12px; background: #ffffff; color: #0f172a;
    }}
    .badge {{
      display: inline-block; padding: 5px 11px; border-radius: 7px; font-family: monospace; font-size: 11px; font-weight: 800;
    }}
    .btn {{
      padding: 10px 16px; border-radius: 8px; border: none; background: #240E35; color: #ffffff;
      font-family: monospace; font-weight: 800; font-size: 12px; cursor: pointer;
    }}
    .btn:hover {{ background: #581c87; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="banner">
      <div>
        <div class="kicker">BURN-1 SYSTEMS // TWO-PLANE PRE-FILLED QUESTIONNAIRE (v11 — 52 SKUs)</div>
        <h1>Interactive Client Intake &amp; Attestation Preview</h1>
        <div style="font-size:13px;color:#DDD6FE;">Plane 1: Automated Agentless Perimeter Telemetry &bull; Plane 2: Mandatory Client Attestation Gate (NON_CONV_INCOMPLETE)</div>
      </div>
      <span id="top-gate-pill" class="badge" style="background:#fef3c7;color:#92400e;">NON_CONV_INCOMPLETE</span>
    </div>

    <div class="panel">
      <div class="grid-4">
        <div>
          <label for="sku-select">1. Select Product SKU (All 52 v11 Products)</label>
          <select id="sku-select"></select>
        </div>
        <div>
          <label for="preview-domain">2. Client Domain Scope</label>
          <input id="preview-domain" type="text" value="anergi.io" />
        </div>
        <div>
          <label for="preview-org">3. Organization Legal Name</label>
          <input id="preview-org" type="text" value="Anergi Cybersecurity &amp; IT Infrastructure" />
        </div>
        <div>
          <label for="preview-email">4. Risk Officer Email</label>
          <input id="preview-email" type="email" value="leonrdarden@gmail.com" />
        </div>
      </div>

      <div style="margin-top:14px;padding-top:12px;border-top:1px solid #e2e8f0;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;">
        <div id="sku-meta-line" style="font-family:monospace;font-size:12px;color:#4C1D95;font-weight:700;"></div>
        <div style="display:flex;gap:8px;">
          <button type="button" class="btn" onclick="fillSampleResponses()">Auto-Fill Sample Attestations</button>
          <button type="button" class="btn" style="background:#0f172a;" onclick="downloadPayloadJson()">Download Intake JSON</button>
        </div>
      </div>

      <h3 style="margin:16px 0 6px 0;font-size:13px;text-transform:uppercase;color:#240E35;">Plane 1: Observed Outside-In Telemetry (Pre-Filled from Edge Scan)</h3>
      <div class="grid-4" id="plane1-grid"></div>

      <h3 style="margin:18px 0 6px 0;font-size:13px;text-transform:uppercase;color:#240E35;">Plane 2: Required SKU Gate Attestation Questions (Lock Until Attested)</h3>
      <div class="grid-4" id="plane2-grid"></div>
    </div>
  </div>

  <script>
    const CATALOG = {cat_json};
    const SAMPLE_SCAN = {scan_json};
    const state = {{
      domain: 'anergi.io',
      company_name: 'Anergi Cybersecurity & IT Infrastructure',
      risk_officer_email: 'leonrdarden@gmail.com',
      contact_email: 'leonrdarden@gmail.com'
    }};

    const skuSelect = document.getElementById('sku-select');
    CATALOG.forEach((item) => {{
      const opt = document.createElement('option');
      opt.value = item.sku;
      opt.textContent = `${{item.sku}} — ${{item.name}} ($${{item.price}} • ${{item.expected_pages}}p)`;
      if (item.sku === 'B1-COR-03') opt.selected = true;
      skuSelect.appendChild(opt);
    }});

    function renderPlane1() {{
      const dom = document.getElementById('preview-domain').value.trim() || 'anergi.io';
      document.getElementById('plane1-grid').innerHTML = `
        <div class="tele-card"><div class="tele-lbl">TARGET / EDGE ROUTING</div><div class="tele-val" style="color:#38bdf8;">${{dom}} (${{SAMPLE_SCAN.edge}})</div></div>
        <div class="tele-card"><div class="tele-lbl">MAIL / IDP AUTO-DETECT</div><div class="tele-val" style="color:#a78bfa;">${{SAMPLE_SCAN.mail}}</div></div>
        <div class="tele-card"><div class="tele-lbl">TLS / HSTS / PORTS</div><div class="tele-val" style="color:#34d399;">${{SAMPLE_SCAN.tls}} &bull; HSTS=${{SAMPLE_SCAN.hsts}} &bull; 3389/445 CLOSED</div></div>
        <div class="tele-card"><div class="tele-lbl">SPF / DMARC / SCORE</div><div class="tele-val" style="color:#fbbf24;">SPF=${{SAMPLE_SCAN.spf}} &bull; DMARC=${{SAMPLE_SCAN.dmarc}} &bull; ${{SAMPLE_SCAN.score}}/100</div></div>
      `;
    }}

    function renderPlane2() {{
      state.domain = document.getElementById('preview-domain').value.trim();
      state.company_name = document.getElementById('preview-org').value.trim();
      state.risk_officer_email = document.getElementById('preview-email').value.trim();
      state.contact_email = state.risk_officer_email;

      const entry = CATALOG.find(x => x.sku === skuSelect.value) || CATALOG[0];
      document.getElementById('sku-meta-line').textContent =
        `${{entry.section}} | Template: ${{entry.template_path}} | Expected Pages: ${{entry.expected_pages}} | Hook: ${{entry.ui_bar_hook}}`;

      const req = entry.gate_required_fields || [];
      const grid = document.getElementById('plane2-grid');
      grid.innerHTML = req.map((k) => {{
        const val = state[k] !== undefined ? String(state[k]) : '';
        return `
          <div>
            <label>${{k.replace(/_/g, ' ')}} *</label>
            <input type="${{k.includes('date') ? 'date' : k.includes('pct') ? 'number' : 'text'}}" data-k="${{k}}" value="${{val.replace(/"/g, '&quot;')}}" placeholder="Required before sealing..." />
          </div>`;
      }}).join('');

      grid.querySelectorAll('[data-k]').forEach((el) => {{
        el.addEventListener('input', (e) => {{
          state[e.target.getAttribute('data-k')] = e.target.value;
          updateGateBadge(req);
        }});
      }});
      updateGateBadge(req);
    }}

    function updateGateBadge(req) {{
      const missing = req.filter(k => !state[k] || !String(state[k]).trim());
      const badge = document.getElementById('top-gate-pill');
      if (missing.length === 0) {{
        badge.textContent = 'GATE READY (APPROVED FOR SEAL)';
        badge.style.background = '#dcfce7';
        badge.style.color = '#166534';
      }} else {{
        badge.textContent = `NON_CONV_INCOMPLETE (${{missing.length}} missing)`;
        badge.style.background = '#fef3c7';
        badge.style.color = '#92400e';
      }}
    }}

    function fillSampleResponses() {{
      const entry = CATALOG.find(x => x.sku === skuSelect.value) || CATALOG[0];
      const defaults = {{
        primary_sector: 'IT and Infrastructure',
        mfa_coverage_pct: '100',
        edr_coverage_pct: '100',
        immutable_backup_policy: 'Immutable Offsite Object Lock + 90-Day Restore Drill Verified',
        ttx_date: '2026-10-15',
        baa_registry_pct: '100',
        mfa_attestation: 'FIDO2 + Conditional Access Active',
        backup_attestation: 'WORM Immutable Storage Verified'
      }};
      (entry.gate_required_fields || []).forEach(k => {{
        if (!state[k] || !String(state[k]).trim()) {{
          state[k] = defaults[k] || `verified_${{k}}`;
        }}
      }});
      renderPlane2();
    }}

    function downloadPayloadJson() {{
      const entry = CATALOG.find(x => x.sku === skuSelect.value) || CATALOG[0];
      const blob = new Blob([JSON.stringify({{ sku: entry.sku, domain: state.domain, attestation: state }}, null, 2)], {{ type: 'application/json' }});
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `BURN1_Questionnaire_${{entry.sku}}_${{state.domain || 'client'}}.json`;
      a.click();
    }}

    skuSelect.addEventListener('change', renderPlane2);
    ['preview-domain','preview-org','preview-email'].forEach(id => document.getElementById(id).addEventListener('input', () => {{ renderPlane1(); renderPlane2(); }}));
    renderPlane1();
    renderPlane2();
  </script>
</body>
</html>
"""


def build_printable_2p_pdf_html() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>BURN-1 Systems — v11 Pre-Filled Preparation &amp; Attestation Questionnaire</title>
  <style>
    @page { size: letter; margin: 0; }
    * { box-sizing: border-box; }
    html, body { margin: 0; padding: 0; font-family: 'Segoe UI', Arial, sans-serif; color: #1e1b2e; background: #fff; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    .pdf-page { width: 8.5in; height: 11in; overflow: hidden; page-break-after: always; break-after: page; display: flex; flex-direction: column; }
    .pdf-page:last-child { page-break-after: auto; break-after: auto; }
    .hdr { background: #240E35; color: #fff; padding: 0.25in 0.45in; border-bottom: 3px solid #C084FC; display: flex; justify-content: space-between; align-items: center; }
    .body { padding: 0.24in 0.45in; flex: 1; overflow: hidden; }
    .ftr { margin-top: auto; height: 0.36in; background: #F7F3FB; border-top: 1px solid #D8B4FE; padding: 0 0.45in; display: flex; justify-content: space-between; align-items: center; font-size: 7.5pt; color: #4C1D95; }
    .sec { background: #240E35; color: #fff; padding: 5px 10px; font-size: 9pt; font-weight: 800; text-transform: uppercase; border-left: 4px solid #C084FC; margin: 8px 0; }
    .box { background: #F7F3FB; border: 1px solid #D8B4FE; border-left: 4px solid #3B1259; padding: 8px 11px; font-size: 8.3pt; line-height: 1.4; margin-bottom: 8px; }
    table { width: 100%; border-collapse: collapse; font-size: 8.2pt; margin-bottom: 8px; }
    th { background: #240E35; color: #fff; padding: 5px 7px; text-align: left; font-size: 7.6pt; text-transform: uppercase; }
    td { padding: 6px 7px; border: 1px solid #E2D9F3; vertical-align: top; }
    .mono { font-family: Consolas, monospace; font-size: 7.8pt; }
  </style>
</head>
<body>
  <section class="pdf-page">
    <div class="hdr">
      <div>
        <div style="font-size:8pt;letter-spacing:0.12em;color:#E9D8FD;font-weight:700;">BURN-1 SYSTEMS // TWO-PLANE INTAKE PREPARATION SHEET (v11)</div>
        <div style="font-size:17pt;font-weight:900;margin-top:2px;">PRE-FILLED QUESTIONNAIRE &amp; PLANE 1 TELEMETRY</div>
      </div>
      <div style="font-family:monospace;font-size:8.5pt;text-align:right;">NON_CONV_INCOMPLETE GATE<br/>52 CANONICAL SKUs</div>
    </div>
    <div class="body">
      <div class="box">
        <strong>How BURN-1 Pre-Filling Works:</strong> Do not manually fill firewall, SSL, or DNS configuration trivia. Plane 1 automatically runs non-intrusive Agentless Perimeter Telemetry on your domain first to pre-populate DNS, MX/IdP, TLS, HSTS, and WAN port posture. Plane 2 asks ONLY for internal evidence outside-in probes cannot observe.
      </div>
      <div class="sec">Plane 1: Automatically Observed Outside-In Telemetry (Zero Client Effort)</div>
      <table>
        <thead><tr><th style="width:28%;">Telemetry Vector</th><th style="width:42%;">Auto-Collected Evidence</th><th style="width:30%;">Pre-Fill Effect</th></tr></thead>
        <tbody>
          <tr><td><strong>Mail &amp; IdP Detection</strong></td><td>MX / TXT DNS inspection (M365, Google Workspace, Titan Email, Proofpoint)</td><td>Pre-populates Identity/Mail context</td></tr>
          <tr><td><strong>Email Spoof Controls</strong></td><td>SPF TXT record, DKIM selectors, DMARC policy (<span class="mono">p=reject/quarantine</span>)</td><td>Flags missing DMARC to POA&amp;M</td></tr>
          <tr><td><strong>TLS &amp; Edge Headers</strong></td><td>TLS 1.2/1.3 cipher, CA expiry countdown, HSTS, CSP, X-Frame-Options</td><td>Locks Network/Edge 15% weight</td></tr>
          <tr><td><strong>Critical WAN Ports</strong></td><td>Non-intrusive reachability probe (22, 443, 3389 RDP, 445 SMB, 502, 20000)</td><td>Enforces Remediation Reject if open</td></tr>
        </tbody>
      </table>
      <div class="sec">Core Flagship &amp; Common SKU Gate Requirements Summary</div>
      <table>
        <thead><tr><th>SKU</th><th>Product Name</th><th>Mandatory Plane 2 Fields</th><th>Pages</th></tr></thead>
        <tbody>
          <tr><td class="mono"><strong>B1-COR-03</strong></td><td>Core Evidence Binder</td><td class="mono">domain, company_name, primary_sector, mfa_coverage_pct, edr_coverage_pct, immutable_backup_policy, ttx_date, baa_registry_pct</td><td>8p</td></tr>
          <tr><td class="mono"><strong>B1-TM2-02</strong></td><td>AI E&amp;O Shift Report</td><td class="mono">ai_system_name, model_base_architecture, training_data_provenance, human_oversight_policy, hallucination_filter_active</td><td>7p</td></tr>
          <tr><td class="mono"><strong>B1-ACD-02</strong></td><td>Acid Test Dossier</td><td class="mono">facility_name, facility_domain, hazmat_attestation, safety_manager_email</td><td>2p</td></tr>
          <tr><td class="mono"><strong>B1-FRZ-02</strong></td><td>FreezerBurn Snapshot</td><td class="mono">clinic_domain, portal_url, practice_manager_email, baa_attestation</td><td>2p</td></tr>
          <tr><td class="mono"><strong>B1-SIZ-08</strong></td><td>Sizzlean Field Dossier</td><td class="mono">property_address, parcel_apn, client_photo_bundle, satellite_map_verification, street_view_verification, county_tax_verified</td><td>6p</td></tr>
        </tbody>
      </table>
    </div>
    <div class="ftr"><span>© 2026 Leon R. Darden • BURN-1 Systems (burn-1.com)</span><span>Page 1 of 2</span></div>
  </section>

  <section class="pdf-page">
    <div class="hdr">
      <div>
        <div style="font-size:8pt;letter-spacing:0.12em;color:#E9D8FD;font-weight:700;">BURN-1 SYSTEMS // PLANE 2 CLIENT ATTESTATION WORKSHEET</div>
        <div style="font-size:17pt;font-weight:900;margin-top:2px;">CORE &amp; DIVISION OPERATIONAL ATTESTATION FORM</div>
      </div>
      <div style="font-family:monospace;font-size:8.5pt;text-align:right;">GATE: burn1.evidence.v1<br/>TERMS: burn-1.com/terms.html</div>
    </div>
    <div class="body">
      <div class="sec">1. Applicant Organization &amp; Target Scope</div>
      <table>
        <tbody>
          <tr><th style="width:32%;">Legal Organization Name *</th><td>_____________________________________________________</td></tr>
          <tr><th>Primary Domain &amp; Sector *</th><td>Domain: _______________________ Sector: ____________________</td></tr>
          <tr><th>Authorized Risk Officer Email *</th><td>_____________________________________________________</td></tr>
        </tbody>
      </table>
      <div class="sec">2. Flagship Core Evidence Binder (B1-COR-03) Required Internal Controls</div>
      <table>
        <thead><tr><th style="width:34%;">Control Question</th><th style="width:26%;">Gate Key</th><th style="width:40%;">Client Attested Response (0 Credit if Blank)</th></tr></thead>
        <tbody>
          <tr><td>Workforce &amp; Admin MFA Coverage %</td><td class="mono">mfa_coverage_pct</td><td>[  ] 100% Enforced  [  ] ____%  (IdP: ___________________)</td></tr>
          <tr><td>Endpoint EDR / MDR Deployment %</td><td class="mono">edr_coverage_pct</td><td>[  ] >=95% Active   [  ] ____%  (Vendor: _________________)</td></tr>
          <tr><td>Immutable / Offline Backup Policy</td><td class="mono">immutable_backup_policy</td><td>WORM / Air-Gap Method: _________________________________</td></tr>
          <tr><td>Most Recent Tabletop Exercise Date</td><td class="mono">ttx_date</td><td>YYYY-MM-DD: ___________________ (Unattested = POA&amp;M)</td></tr>
          <tr><td>Vendor / BAA Registry Coverage %</td><td class="mono">baa_registry_pct</td><td>[  ] 100% on File   [  ] ____%  (# Vendors: _____________)</td></tr>
        </tbody>
      </table>
      <div class="sec">3. BIND Doctrine &amp; Authorized Sign-Off</div>
      <div class="box">
        After payment, we bind — gathering defensible evidence, cited against federal and international public sources, following the underwriter checklist. Delivered within standard business turnaround up to 5 business days. Unanswered internal controls render as <strong>UNATTESTED</strong>.<br/><br/>
        <strong>Officer Signature / Title:</strong> ____________________________________ &nbsp;&nbsp; <strong>Date (UTC):</strong> _______________
      </div>
    </div>
    <div class="ftr"><span>© 2026 Leon R. Darden • BURN-1 Systems (burn-1.com)</span><span>Page 2 of 2</span></div>
  </section>
</body>
</html>
"""


def main():
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    sample_scan = {
        "edge": "Vercel Edge (216.198.79.1)",
        "mail": "Titan Email (Hostinger)",
        "tls": "TLSv1.3",
        "hsts": "ON",
        "spf": "Present",
        "dmarc": "missing",
        "score": 80,
    }
    html_interactive = build_standalone_interactive_html(catalog, sample_scan)
    pdf_html = build_printable_2p_pdf_html()

    targets = [
        Path.home() / "Downloads",
        Path.home() / "ObsidianVault" / "BURN1_Master_Vault" / "Ops_Tracking",
    ]
    outputs = {}
    for folder in targets:
        folder.mkdir(parents=True, exist_ok=True)
        html_out = folder / "BURN1_v11_PreFilled_Questionnaire_Preview.html"
        pdf_out = folder / "BURN1_v11_PreFilled_Questionnaire_Sheet.pdf"
        html_out.write_text(html_interactive, encoding="utf-8")
        _render_html_to_pdf(pdf_html, pdf_out)
        pages = count_pdf_pages(pdf_out)
        assert pages == 2, f"Questionnaire sheet expected 2 pages, got {pages}"
        outputs[str(folder)] = {"html": str(html_out), "pdf": str(pdf_out), "pages": pages}

    # Export preview PNGs to conversation scratch for visual inspection
    scratch_dir = Path(r"C:\Users\Leonr\.gemini\antigravity-cli\brain\145f7b21-ed77-4523-b266-5734104b9859\scratch\questionnaire_pages")
    scratch_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(str(Path.home() / "Downloads" / "BURN1_v11_PreFilled_Questionnaire_Sheet.pdf"))
    for i in range(len(doc)):
        doc[i].get_pixmap(dpi=130).save(str(scratch_dir / f"q_page_{i+1}.png"))
    doc.close()
    print("QUESTIONNAIRE_EXPORT_OK:", json.dumps(outputs, indent=2))


if __name__ == "__main__":
    main()
