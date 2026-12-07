/**
 * BURN-1 Systems — Smart Two-Plane Pre-Filled Questionnaire Engine (v11)
 * File: js/burn1-prefill-questionnaire.js
 *
 * Mounts inside any <div id="burn1-prefill-questionnaire-mount"></div> container on:
 *   - intake.html
 *   - cinematic-onboarding.html
 *
 * Behavior:
 *   1. Loads all 52 canonical SKUs from data/master_product_catalog.json
 *   2. Triggers Plane 1 Agentless Perimeter Telemetry (/api/scan/preview) on the target domain
 *   3. Pre-populates detected mail/IdP/WAF/DMARC/TLS context without modifying factual negatives
 *   4. Dynamically renders mandatory Plane 2 gate_required_fields for the active SKU
 *   5. Enforces NON_CONV_INCOMPLETE completeness lock until required controls are attested
 */
(function () {
  'use strict';

  const FIELD_LABELS = {
    domain: { label: 'Primary Target Domain', type: 'text', placeholder: 'yourcompany.com' },
    company_name: { label: 'Applicant Organization Legal Name', type: 'text', placeholder: 'Acme Corp LLC' },
    primary_sector: { label: 'Primary Operating Sector', type: 'text', placeholder: 'IT & Cloud / Healthcare / Manufacturing' },
    risk_officer_email: { label: 'Executive / Risk Officer Email', type: 'email', placeholder: 'ciso@yourcompany.com' },
    contact_email: { label: 'Authorized Delivery Email', type: 'email', placeholder: 'ciso@yourcompany.com' },
    mfa_coverage_pct: { label: 'Workforce MFA Coverage (%)', type: 'number', placeholder: '100', min: 0, max: 100 },
    edr_coverage_pct: { label: 'Endpoint EDR / MDR Coverage (%)', type: 'number', placeholder: '100', min: 0, max: 100 },
    immutable_backup_policy: { label: 'Immutable / Air-Gapped Backup Policy', type: 'text', placeholder: 'WORM / S3 Object Lock + 90-day drill tested' },
    ttx_date: { label: 'Most Recent Incident Tabletop Exercise Date', type: 'date', placeholder: '2026-10-15' },
    baa_registry_pct: { label: 'Executed Vendor / BAA Agreement Coverage (%)', type: 'number', placeholder: '100', min: 0, max: 100 },
    mfa_attestation: { label: 'MFA Enforcement Attestation Summary', type: 'text', placeholder: 'Hardware/FIDO2 or Conditional Access MFA enabled' },
    backup_attestation: { label: 'Backup Immutability & Restore Drill Log', type: 'text', placeholder: 'Immutable backups verified within last 90 days' },
  };

  let v11Catalog = [];
  let activeSku = 'B1-COR-03';
  let activeDomain = '';
  let lastScan = null;
  const attestationState = {};

  function resolveApiOrigin() {
    if (window.BURN1_API_ORIGIN) return window.BURN1_API_ORIGIN;
    if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
      return window.location.origin;
    }
    return 'https://www.burn-1.com';
  }

  async function loadCatalog() {
    const urls = ['/data/master_product_catalog.json', './data/master_product_catalog.json'];
    for (const u of urls) {
      try {
        const res = await fetch(u);
        if (res.ok) {
          v11Catalog = await res.json();
          return v11Catalog;
        }
      } catch (e) {}
    }
    return [];
  }

  function findSkuEntry(skuOrAlias) {
    const q = (skuOrAlias || 'B1-COR-03').trim();
    return (
      v11Catalog.find((x) => x.sku === q) ||
      v11Catalog.find((x) => Array.isArray(x.legacy_aliases) && x.legacy_aliases.includes(q)) ||
      v11Catalog.find((x) => x.sku === 'B1-COR-03') || {
        sku: 'B1-COR-03',
        name: 'Core Evidence Binder (Flagship)',
        expected_pages: 8,
        gate_required_fields: [
          'domain',
          'company_name',
          'primary_sector',
          'mfa_coverage_pct',
          'edr_coverage_pct',
          'immutable_backup_policy',
          'ttx_date',
          'baa_registry_pct',
        ],
      }
    );
  }

  function formatFieldLabel(key) {
    if (FIELD_LABELS[key]) return FIELD_LABELS[key];
    return {
      label: key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
      type: key.includes('date') ? 'date' : key.includes('pct') ? 'number' : 'text',
      placeholder: 'Enter verified attestation value',
    };
  }

  function computeMissingFields() {
    const entry = findSkuEntry(activeSku);
    const req = entry.gate_required_fields || [];
    const missing = [];
    for (const k of req) {
      const val = attestationState[k];
      if (val === undefined || val === null || String(val).trim() === '') {
        missing.push(k);
      }
    }
    return { entry, req, missing, complete: missing.length === 0 };
  }

  function syncExternalInputsIntoState() {
    const domEl =
      document.getElementById('direct-primary-domain') ||
      document.getElementById('form-domain') ||
      document.getElementById('msp-client-domain');
    const orgEl =
      document.getElementById('direct-entity-name') ||
      document.getElementById('form-company') ||
      document.getElementById('msp-client-entity');
    const secEl =
      document.getElementById('form-sector') ||
      document.getElementById('direct-framework-select') ||
      document.getElementById('step5-industry-select');
    const mailEl =
      document.getElementById('direct-contact-email') ||
      document.getElementById('form-email') ||
      document.getElementById('msp-operator-email');

    if (domEl && domEl.value.trim()) {
      activeDomain = domEl.value.trim().toLowerCase();
      attestationState.domain = activeDomain;
    }
    if (orgEl && orgEl.value.trim()) attestationState.company_name = orgEl.value.trim();
    if (secEl && secEl.value && secEl.value !== 'Select...') attestationState.primary_sector = secEl.value;
    if (mailEl && mailEl.value.trim()) {
      attestationState.risk_officer_email = mailEl.value.trim();
      attestationState.contact_email = mailEl.value.trim();
    }
  }

  function renderUI() {
    const mount = document.getElementById('burn1-prefill-questionnaire-mount');
    if (!mount) return;
    syncExternalInputsIntoState();
    const { entry, req, missing, complete } = computeMissingFields();

    const scanHtml = lastScan
      ? `
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px;margin-top:8px;font-family:monospace;font-size:11px;">
          <div style="background:#0f172a;color:#e2e8f0;padding:8px;border-radius:6px;border:1px solid #334155;">
            <div style="color:#94a3b8;font-size:9px;">MAIL / IDP HINT</div>
            <div style="font-weight:700;color:#38bdf8;">${lastScan.providers?.mail_provider || 'Detected'}</div>
          </div>
          <div style="background:#0f172a;color:#e2e8f0;padding:8px;border-radius:6px;border:1px solid #334155;">
            <div style="color:#94a3b8;font-size:9px;">EDGE / TLS / HSTS</div>
            <div style="font-weight:700;color:#34d399;">${lastScan.tls_http?.tls_version || 'TLS'} &bull; HSTS=${lastScan.tls_http?.hsts_present ? 'ON' : 'OFF'}</div>
          </div>
          <div style="background:#0f172a;color:#e2e8f0;padding:8px;border-radius:6px;border:1px solid #334155;">
            <div style="color:#94a3b8;font-size:9px;">SPF &bull; DMARC</div>
            <div style="font-weight:700;color:${lastScan.dns_mail?.dmarc_policy === 'missing' ? '#fbbf24' : '#34d399'};">SPF=${lastScan.dns_mail?.spf_present ? 'YES' : 'NO'} &bull; ${lastScan.dns_mail?.dmarc_policy || 'missing'}</div>
          </div>
          <div style="background:#0f172a;color:#e2e8f0;padding:8px;border-radius:6px;border:1px solid #334155;">
            <div style="color:#94a3b8;font-size:9px;">OBSERVED PERIMETER SCORE</div>
            <div style="font-weight:700;color:#a78bfa;">${lastScan.observed_perimeter_score ?? 0} / 100</div>
          </div>
        </div>`
      : `<div style="font-size:11px;font-family:monospace;color:#64748b;margin-top:6px;">Enter a target domain and click <strong>Auto-Fill Plane 1 Telemetry</strong> to probe DNS/TLS/MX and pre-populate context.</div>`;

    const fieldInputsHtml = req
      .map((k) => {
        const meta = formatFieldLabel(k);
        const val = attestationState[k] !== undefined ? String(attestationState[k]) : '';
        return `
          <div style="display:flex;flex-direction:column;gap:4px;">
            <label style="font-size:11px;font-weight:700;font-family:monospace;text-transform:uppercase;color:#1e293b;">
              ${meta.label} <span style="color:#b91c1c;">*</span>
            </label>
            <input
              type="${meta.type}"
              data-b1-gate-field="${k}"
              value="${val.replace(/"/g, '&quot;')}"
              placeholder="${meta.placeholder}"
              ${meta.min !== undefined ? `min="${meta.min}"` : ''}
              ${meta.max !== undefined ? `max="${meta.max}"` : ''}
              style="padding:8px 10px;border:1.5px solid ${val.trim() ? '#059669' : '#cbd5e1'};border-radius:8px;font-family:monospace;font-size:12px;background:#ffffff;color:#0f172a;"
            />
          </div>`;
      })
      .join('');

    mount.innerHTML = `
      <div style="border:2px solid #3b1259;border-radius:14px;padding:16px;background:#f8fafc;margin:12px 0;">
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;border-bottom:1px solid #cbd5e1;padding-bottom:10px;margin-bottom:10px;">
          <div>
            <div style="font-size:10px;font-family:monospace;font-weight:800;color:#6b21a8;letter-spacing:0.08em;text-transform:uppercase;">
              Two-Plane v11 Pre-Filled Questionnaire &amp; Completeness Gate
            </div>
            <div style="font-size:15px;font-weight:900;color:#240e35;">
              ${entry.sku} — ${entry.name} (${entry.expected_pages} Pages Locked)
            </div>
          </div>
          <div style="display:flex;align-items:center;gap:8px;">
            <button type="button" id="b1-prefill-scan-btn" style="padding:7px 12px;border-radius:8px;background:#240e35;color:#ffffff;font-family:monospace;font-size:11px;font-weight:700;cursor:pointer;border:none;">
              Auto-Fill Plane 1 Telemetry
            </button>
            <span id="b1-gate-status-badge" style="padding:5px 10px;border-radius:6px;font-family:monospace;font-size:11px;font-weight:800;background:${complete ? '#dcfce7' : '#fef3c7'};color:${complete ? '#166534' : '#92400e'};border:1px solid ${complete ? '#86efac' : '#fde68a'};">
              ${complete ? 'GATE READY (APPROVED FOR SEAL)' : `NON_CONV_INCOMPLETE (${missing.length} missing)`}
            </span>
          </div>
        </div>
        ${scanHtml}
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin-top:14px;">
          ${fieldInputsHtml}
        </div>
      </div>
    `;

    mount.querySelectorAll('[data-b1-gate-field]').forEach((inp) => {
      inp.addEventListener('input', (e) => {
        const key = e.target.getAttribute('data-b1-gate-field');
        attestationState[key] = e.target.value;
        e.target.style.borderColor = e.target.value.trim() ? '#059669' : '#cbd5e1';
        const status = computeMissingFields();
        const badge = document.getElementById('b1-gate-status-badge');
        if (badge) {
          badge.textContent = status.complete
            ? 'GATE READY (APPROVED FOR SEAL)'
            : `NON_CONV_INCOMPLETE (${status.missing.length} missing)`;
          badge.style.background = status.complete ? '#dcfce7' : '#fef3c7';
          badge.style.color = status.complete ? '#166534' : '#92400e';
          badge.style.borderColor = status.complete ? '#86efac' : '#fde68a';
        }
        window.dispatchEvent(new CustomEvent('burn1:gateUpdated', { detail: status }));
      });
    });

    const scanBtn = document.getElementById('b1-prefill-scan-btn');
    if (scanBtn) {
      scanBtn.onclick = async () => {
        syncExternalInputsIntoState();
        const target = attestationState.domain || activeDomain;
        if (!target) {
          alert('Enter a primary domain first to run Plane 1 Agentless Perimeter Telemetry.');
          return;
        }
        scanBtn.textContent = 'Scanning Perimeter...';
        scanBtn.disabled = true;
        try {
          const res = await fetch(`${resolveApiOrigin()}/api/scan/preview`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ domain: target }),
          });
          if (res.ok) {
            const payload = await res.json();
            if (payload && payload.scan) {
              lastScan = payload.scan;
            }
          }
        } catch (err) {
          console.warn('[B1-PREFILL] Scan preview error:', err);
        } finally {
          renderUI();
        }
      };
    }
  }

  window.Burn1PrefillQuestionnaire = {
    async init() {
      await loadCatalog();
      renderUI();
      ['direct-primary-domain', 'direct-entity-name', 'direct-contact-email', 'form-domain', 'form-company', 'form-email', 'form-sector'].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.addEventListener('change', renderUI);
      });
    },
    setSku(sku) {
      activeSku = sku || 'B1-COR-03';
      renderUI();
    },
    setScanResult(scan) {
      lastScan = scan;
      renderUI();
    },
    getAttestation() {
      syncExternalInputsIntoState();
      return { ...attestationState };
    },
    getGateStatus() {
      syncExternalInputsIntoState();
      return computeMissingFields();
    },
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => window.Burn1PrefillQuestionnaire.init());
  } else {
    window.Burn1PrefillQuestionnaire.init();
  }
})();
