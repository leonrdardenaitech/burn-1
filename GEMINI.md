# BURN-1 Systems (`burn-1.com`) — Master Canonical Architecture Registry (v11)

**ALWAYS READ THIS FILE BEFORE EDITING TEMPLATES, SEALS, DELIVERABLES, OR CHECKOUT FLOWS.**
Never guess file locations, SKU prices, page counts, or template paths. All 52 products run deterministically on the v11 two-plane architecture defined below.

> **Brand Rule:** NEVER use "Fried Brains" branding on `burn-1.com`. Always use **BURN-1 Systems (`burn-1.com`)**.

---

## 1. Canonical File Registry (Zero Guessing)

| Component | Exact Path | Role |
| :--- | :--- | :--- |
| **v11 Master YAML** | `artifacts/slm-master-database-v11.yaml` | Single source of truth (52 SKUs, page budgets, template paths, gate fields, SQLite schema, 90-day lifecycle). |
| **Synced Web Catalog** | `data/master_product_catalog.json` | Generated from YAML by `scripts/sync_catalog_from_v11.py` (52 SKUs + legacy SKU aliases). |
| **Reference Sample (Core 8p)** | `templates/reference_samples/sample_evidence_binder_display_sealed.pdf` | Approved visual benchmark for `core_binder_8p.html` (`#240E35` deep plum theme, 8 pages). |
| **Reference Sample (Times2 7p)** | `templates/reference_samples/sampletimes2display_sealed.pdf` | Approved visual benchmark for `times2_receipt_7p.html` (circular score gauge + 5-pillar cards, 7 pages). |
| **Print-Locked Templates (52)** | `templates/deliverables/*.html` | 52 physical HTML print templates locked with `.pdf-page { width: 8.5in; height: 11in; overflow: hidden; }`. |
| **Master Seal Artworks** | `assets/seals/documentSeal.jpg` (1200×896) & `assets/seals/onlineseal.jpg` (2000×1493) | Source intaglio document seal & gold/amber online dashboard seal. |
| **Seal Stamping Engine** | `burn1_seal_engine.py` | Renders tangent-rotated curved SHA-256 micro-codeband seals cleanly with no clipping or `CERT:CERT-` doubling. |
| **Perimeter Scanner** | `burn1_perimeter_scanner.py` | Real non-intrusive outside-in DNS/SPF/DMARC/TLS/HSTS/ports + provider auto-detection (Plane 1). |
| **v11 SQLite Ops Ledger** | `burn1_ops_db.py` -> `vault/vault_ops_v11.db` | 4-table ledger: `customers`, `orders`, `sha_seals_registry` (`#B1-SEAL-0001+`), `quarterly_rescan_schedule`. |
| **Deliverable Compiler** | `burn1_deliverable_engine.py` | Single pipeline enforcing `NON_CONV_INCOMPLETE`, dual seals, Chromium PDF build, Pre-Flight Page-Count Gate, card/vault output, SMTP email. |
| **Lifecycle Cron / Sync** | `daily_sync.py` | Checks `quarterly_rescan_schedule` (Day 0 / 90 / 180 / 270 / 360) and queues deltas. |
| **Intake & Fulfillment API** | `server_intake_api.py` & `worker.py` | Exposes `/api/scan/preview`, `/api/catalog/v11`, `/api/intake`, `/api/divisions/intake`, `/api/deliverable/compile`. |
| **Pre-Fill Questionnaire JS** | `js/burn1-prefill-questionnaire.js` | Shared Plane-1 telemetry + Plane-2 required attestation form used in `intake.html` and `cinematic-onboarding.html`. |
| **Private CSV / Excel Exporter** | `scripts/export_private_ops_tracking.py` | Writes 8 private CSVs + 6-tab Master Workbook to `ObsidianVault\BURN1_Master_Vault\Ops_Tracking\` and `Downloads` (excluded from public repo). |
| **Customer Vault Storage** | `vault/{client_slug}/` & `cards/{client_slug}.html` | Sealed PDFs, v3 seals, JSON receipts, and verified directory cards indexed by `directory.html`. |

---

## 2. Two-Plane Architecture & Strict Engineering Gates

1. **Plane 1 — Observed External Telemetry (`burn1_perimeter_scanner.py`)**:
   - Executes passive DNS/MX/SPF/DMARC/DKIM/CAA, live HTTPS/TLS/HSTS/CSP inspection, critical WAN port probes (`22`, `3389`, `445`, `502`, `20000`), and opportunistic public certificate metadata.
   - Auto-detects mail/cloud providers (Microsoft 365, Google Workspace, Cloudflare, etc.) to pre-populate questionnaire hints.
2. **Plane 2 — Attested Internal Controls (`gate_required_fields`)**:
   - **Intake Completeness Gate (`NON_CONV_INCOMPLETE`)**: Every SKU requires its `gate_required_fields` from `slm-master-database-v11.yaml`. Missing fields lock PDF compilation & sealing and return exact `missing_fields` — NEVER fabricate `PASS` for unattested internal controls.
3. **Pre-Flight Page-Count Gate (`PageCountGateError`)**:
   - Every PDF is counted (`pdfinfo` or PyMuPDF `fitz`) against its SKU `expected_pages` (`1, 2, 3, 4, 5, 6, 7, 8, or 12`).
   - Compilation FAILS and deletes output if `actual_pages != expected_pages`. No order is marked `APPROVED_SEALED` or emailed unless `actual_pages == expected_pages`.

---

## 3. All 52 Canonical SKUs & Page Budgets (`slm-master-database-v11.yaml`)

- **Core Retail (6 SKUs)**: `B1-COR-01` ($0, `core_preview_1p.html`, 1p), `B1-COR-02` ($500, `core_report_7p.html`, 7p), `B1-COR-03` ($1,000, `core_binder_8p.html`, 8p Flagship), `B1-COR-04` ($2,500, `portfolio5_binder_8p.html`, 8p), `B1-COR-05` ($5,000, `portfolio15_binder_8p.html`, 8p), `B1-COR-06` ($750/$500 net, `academy_cert_1p.html`, 1p).
- **Protocol PLUS Overlays (8 SKUs)**: `B1-ADDON-00` (+$250, `plus_single_overlay.html`, 2p), `B1-ADDON-01B` Healthcare (+$500, `plus_healthcare_01b.html`, 2p), `B1-ADDON-02B` Finance (+$500, `plus_finance_02b.html`, 2p), `B1-ADDON-03B` Retail (+$500, `plus_retail_03b.html`, 2p), `B1-ADDON-04B` Defense (+$750, `plus_defense_04b.html`, 3p), `B1-ADDON-05` Legal/Escrow (+$500, `plus_legal_escrow_05.html`, 2p), `B1-ADDON-06` Manufacturing OT (+$750, `plus_manufacturing_06.html`, 3p), `B1-ADDON-MULTI` (+$1,000, `plus_multiprotocol_stack.html`, 4p).
- **Times2 Division (6 SKUs)**: `B1-TM2-01` ($99, `times2_vendor_receipt_1p.html`, 1p), `B1-TM2-02` ($150, `times2_receipt_7p.html`, 7p Flagship), `B1-TM2-03` ($99/mo, `times2_clearance_ledger_2p.html`, 2p), `B1-TM2-04` ($499/yr, `times2_annual_folio_12p.html`, 12p), `B1-TM2-05` ($149, `times2_script_clearance_2p.html`, 2p), `B1-TM2-06` ($199, `times2_pixel_pack_3p.html`, 3p).
- **Acid Division (7 SKUs)**: `B1-ACD-01` ($50, `acid_quickscan_1p.html`, 1p), `B1-ACD-02` ($99, `acid_dossier_2p.html`, 2p Flagship), `B1-ACD-03A` ($49, `acid_pane_sds_1p.html`, 1p), `B1-ACD-03B` ($99, `acid_pane_scada_2p.html`, 2p), `B1-ACD-03C` ($150, `acid_pane_awia_2p.html`, 2p), `B1-ACD-04` ($249/mo, `acid_drift_watch_2p.html`, 2p), `B1-ACD-05` ($500/yr, `acid_annual_binder_8p.html`, 8p).
- **FreezerBurn Division (4 SKUs)**: `B1-FRZ-01` ($50, `freezer_scorecard_1p.html`, 1p), `B1-FRZ-02` ($99, `freezer_snapshot_2p.html`, 2p Flagship), `B1-FRZ-03` ($249/mo, `freezer_drift_ledger_2p.html`, 2p), `B1-FRZ-04` ($1,000, `freezer_quarterly_binder_8p.html`, 8p).
- **Sizzlean Division (11 SKUs)**: `B1-SIZ-01` ($12, `sizzlean_bill_of_sale_1p.html`, 1p), `B1-SIZ-02` ($15, `sizzlean_assignment_addendum_2p.html`, 2p), `B1-SIZ-03` ($19, `sizzlean_move_in_out_slip_2p.html`, 2p), `B1-SIZ-04` ($29, `sizzlean_mao_deal_sheet_1p.html`, 1p), `B1-SIZ-05` ($39, `sizzlean_seller_finance_term_sheet_2p.html`, 2p), `B1-SIZ-06` ($49, `sizzlean_cap_rate_sizer_2p.html`, 2p), `B1-SIZ-07` ($79, `sizzlean_photo_binder_4p.html`, 4p), `B1-SIZ-08` ($99, `sizzlean_due_diligence_dossier_6p.html`, 6p Flagship w/ Pause Desk Audit), `B1-SIZ-09` ($149, `sizzlean_land_folio_8p.html`, 8p), `B1-SIZ-PRO` ($49/mo, `sizzlean_pro_monthly_pack.html`, 6p), `B1-SIZ-WL` ($199/mo, `sizzlean_whitelabel_portal.html`, 6p).
- **Wholesale & Partners (6 SKUs)**: `B1-WHS-01` ($29/mo, `partner_delta_solo_1p.html`, 1p), `B1-WHS-02` ($99/mo, `partner_delta_book_3p.html`, 3p), `B1-WHS-03` ($249/mo, `partner_delta_multitenant_5p.html`, 5p), `B1-WHS-04` ($2,500/yr, `partner_portfolio5_folio_8p.html`, 8p), `B1-WHS-05` ($5,000/yr, `partner_portfolio15_folio_8p.html`, 8p), `B1-WHS-06` ($500/mo, `partner_leaderpack_dashboard_4p.html`, 4p).
- **Auxiliary (4 SKUs)**: `B1-AUX-01` ($150, `aux_ofac_screen_1p.html`, 1p), `B1-AUX-02` ($250/mo + $750 act., `aux_incident_freeze_4p.html`, 4p), `B1-AUX-03` ($750, `aux_renewal_snapshot_4p.html`, 4p), `B1-AUX-04` ($1,500, `aux_ma_diligence_8p.html`, 8p).

---

## 4. Infrastructure, Governance Terminology & Operational Rules

- **Production Droplet (`129.212.176.154`)**: Nginx proxies `/` -> `:8000` (`burn1.service` / Ghost Browser + `/audit`), `/api/` -> `:5000` (`server_intake_api.py`), `/webhook/` & `/api/v1/` -> `:8001` (`bee_webhook_server.py`).
- **Prohibited Public Copy**: NEVER print `OSINT`, `Open Source`, `OSINT Probe`, `OSINT FastLane`, `Human Verified`, `Fried Brains`, or direct carrier discount % promises (use **Underwriting Alignment / Evidence Readiness**).
- **Approved Terminology**: `Agentless Perimeter Telemetry`, `Outside-In Exposure Audit`, `Federal Threat Intelligence & Global Certificate Ledgers`, `Algorithmic Cryptographic SHA-256 Seal`, `Delivered within standard business turnaround up to 5 business days`.
- **BIND Doctrine**: After payment, we bind — gathering defensible evidence, cited against federal and international public sources, following the underwriter checklist. The scan is the binder, the gathering tool. It does not diagnose or summarise the report.
- **Mandatory Commercial Footer**: Copyright `© 2026 Leon R. Darden • BURN-1 Systems (burn-1.com). All rights reserved.`, legal disclaimer + `terms.html`, `https://tools.burn-1.com#helpdesk`, and collapsible sitemap.
- **Cloudflare 1-Year Static Media Cache (`vercel.json`)**: After `git push`, wait >=45s before fetching new image URLs and bust caches with `?v=<record_id>`.
- **Cloudflare R2 Media Rule (Mandatory)**: ALL new media assets (images, slides, videos, audio, web-facing media) MUST be uploaded to Cloudflare R2 bucket `burn1-media` (`https://media.burn-1.com/...`) via `scripts/upload_to_r2.py` and referenced via absolute `https://media.burn-1.com/...` URLs. Never commit new media binaries to Git or Vercel/Firebase hosting payloads; add local staging media directories to `.vercelignore` and `.gitignore`.

---

## 5. Golden Rule — Orchestrator Mode & Local Agent Swarm (Token Preservation)

- **Orchestrator Role (Elephant)**: The primary coding model runs in **Orchestrator Mode** — responsible only for architecture decisions, governance enforcement, final verification, and deployment sign-off.
- **Delegate Routine Work to Local Agents / SLMs (Goldfish)**: To preserve cloud tokens, offload repetitive scans, file sweeps, log parsing, CSS/copy verification, and draft generation to the local stack whenever available:
  - **Hermes** (`C:\Users\Leonr\AppData\Local\hermes\hermes-agent\venv\Scripts\hermes.exe`) — operations foreman & automated verification worker
  - **OpenCode** (`C:\Users\Leonr\AppData\Roaming\npm\opencode.ps1`) & **FreeLLM / Local SLM Pool** (`http://localhost:8080/v1`, **Ollama**) — rapid disposable code/text checks
  - **Mausbot Workers**, **Colab MCP**, and **Agent OS** — parallel verification & specialized batch tasks
- Keep Goldfish scratch state isolated from `GEMINI.md` and production ledgers per the Elephant-Goldfish Model.
