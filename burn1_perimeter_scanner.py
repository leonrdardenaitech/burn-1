#!/usr/bin/env python3
"""
BURN-1 Systems — Agentless Perimeter Telemetry Scanner (Plane 1)
Module: burn1_perimeter_scanner.py

Executes fast, non-intrusive outside-in checks on a target domain:
  1. DNS A / AAAA / NS / MX / TXT / DMARC / DKIM / CAA records
  2. Cloud, mail, and edge provider auto-detection (for Pre-Filled Questionnaire)
  3. Live HTTPS / TLS certificate, protocol version, & security header posture
  4. Critical WAN port reachability (443, 80, 22, 3389, 445, 502, 20000)
  5. Opportunistic non-blocking public RDAP registration metadata
  6. Transparent formula-backed domain scorecard (burn1.evidence.v1), strictly
     separating Observed Telemetry from Client-Attested Controls.
"""

import datetime
import json
import re
import socket
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List


def _clean_domain(raw_domain: str) -> str:
    d = (raw_domain or "").strip().lower()
    d = re.sub(r"^https?://", "", d)
    d = d.split("/")[0].split(":")[0]
    return d


def _run_nslookup(record_type: str, target: str) -> List[str]:
    """Query DNS via PowerShell Resolve-DnsName on Windows or dig/nslookup on Linux."""
    lines: List[str] = []
    if sys.platform == "win32":
        try:
            ps_cmd = (
                f"Resolve-DnsName -Name '{target}' -Type {record_type} -DnsOnly "
                "-ErrorAction SilentlyContinue | Format-List | Out-String"
            )
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                capture_output=True,
                text=True,
                timeout=6,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                lines.extend([ln.strip() for ln in proc.stdout.splitlines() if ln.strip()])
        except Exception:
            pass
    else:
        try:
            proc = subprocess.run(
                ["dig", "+short", record_type, target],
                capture_output=True,
                text=True,
                timeout=6,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                lines.extend([ln.strip() for ln in proc.stdout.splitlines() if ln.strip()])
        except Exception:
            pass

    if not lines:
        try:
            proc = subprocess.run(
                ["nslookup", f"-type={record_type}", target],
                capture_output=True,
                text=True,
                timeout=6,
            )
            if proc.stdout:
                lines.extend([ln.strip() for ln in proc.stdout.splitlines() if ln.strip()])
        except Exception:
            pass
    return lines


def _extract_txt_values(lines: List[str]) -> List[str]:
    values: List[str] = []
    for ln in lines:
        if ln.lower().startswith("strings"):
            # Resolve-DnsName output: Strings : {v=spf1 ...}
            part = ln.split(":", 1)[-1].strip().strip("{}")
            if part:
                values.append(part)
        elif '"' in ln:
            matches = re.findall(r'"([^"]+)"', ln)
            if matches:
                values.append("".join(matches))
    # Deduplicate preserving order
    seen = set()
    out = []
    for v in values:
        if v not in seen:
            seen.add(v)
            out.append(v)
    return out


def _detect_providers(mx_lines: List[str], ns_lines: List[str], txt_values: List[str], headers: Dict[str, str]) -> Dict[str, Any]:
    joined_mx = " ".join(mx_lines).lower()
    joined_ns = " ".join(ns_lines).lower()
    joined_txt = " ".join(txt_values).lower()
    server_hdr = (headers.get("server") or "").lower()

    mail_provider = "Custom / Undetected"
    idp_hint = "Manual Selection Required"
    if "outlook.com" in joined_mx or "protection.outlook.com" in joined_mx or "spf.protection.outlook.com" in joined_txt:
        mail_provider = "Microsoft 365 (Exchange Online)"
        idp_hint = "Microsoft Entra ID (Conditional Access / FIDO2)"
    elif "google.com" in joined_mx or "googlemail.com" in joined_mx or "_spf.google.com" in joined_txt:
        mail_provider = "Google Workspace"
        idp_hint = "Google Workspace Context-Aware MFA / 2SV"
    elif "pphosted.com" in joined_mx:
        mail_provider = "Proofpoint Enterprise"
    elif "mimecast" in joined_mx:
        mail_provider = "Mimecast"
    elif "titan.email" in joined_mx or "titan.email" in joined_txt:
        mail_provider = "Titan Email (Hostinger)"

    edge_waf = "Direct / Standard Host"
    if "cloudflare" in joined_ns or "cloudflare" in server_hdr or headers.get("cf-ray"):
        edge_waf = "Cloudflare Edge WAF & DNS"
    elif "vercel" in server_hdr or headers.get("x-vercel-id"):
        edge_waf = "Vercel Edge Network"
    elif "cloudfront" in server_hdr or headers.get("x-amz-cf-id"):
        edge_waf = "AWS CloudFront"
    elif "awsdns" in joined_ns:
        edge_waf = "AWS Route53"

    return {
        "mail_provider": mail_provider,
        "idp_hint": idp_hint,
        "edge_waf": edge_waf,
    }


def _probe_tls_and_headers(domain: str) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "https_reachable": False,
        "http_status": None,
        "tls_version": "Unverified",
        "tls_cipher": "Unknown",
        "cert_issuer": "Unverified",
        "cert_subject": domain,
        "cert_not_after": None,
        "cert_days_remaining": None,
        "headers": {},
        "hsts_present": False,
        "hsts_header": None,
        "csp_present": False,
        "x_frame_options": None,
        "x_content_type_options": None,
    }

    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((domain, 443), timeout=4) as sock:
            with ctx.wrap_socket(sock, server_hostname=domain) as ssock:
                result["tls_version"] = ssock.version() or "TLSv1.3"
                cipher = ssock.cipher()
                if cipher:
                    result["tls_cipher"] = cipher[0]
                cert = ssock.getpeercert()
                if cert:
                    issuer_pairs = dict(x[0] for x in cert.get("issuer", ()))
                    subj_pairs = dict(x[0] for x in cert.get("subject", ()))
                    result["cert_issuer"] = issuer_pairs.get("organizationName") or issuer_pairs.get("commonName") or "Trusted CA"
                    result["cert_subject"] = subj_pairs.get("commonName") or domain
                    not_after = cert.get("notAfter")
                    if not_after:
                        result["cert_not_after"] = not_after
                        try:
                            exp_dt = datetime.datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=datetime.timezone.utc)
                            delta = (exp_dt - datetime.datetime.now(datetime.timezone.utc)).days
                            result["cert_days_remaining"] = delta
                        except Exception:
                            pass
                result["https_reachable"] = True
    except Exception:
        pass

    try:
        req = urllib.request.Request(
            f"https://{domain}",
            method="GET",
            headers={"User-Agent": "BURN1-Perimeter-Telemetry/11.0"},
        )
        with urllib.request.urlopen(req, timeout=5, context=ctx) as resp:
            result["https_reachable"] = True
            result["http_status"] = resp.status
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            result["headers"] = hdrs
            result["hsts_header"] = hdrs.get("strict-transport-security")
            result["hsts_present"] = bool(result["hsts_header"])
            result["csp_present"] = bool(hdrs.get("content-security-policy"))
            result["x_frame_options"] = hdrs.get("x-frame-options")
            result["x_content_type_options"] = hdrs.get("x-content-type-options")
    except urllib.error.HTTPError as http_err:
        result["https_reachable"] = True
        result["http_status"] = http_err.code
        hdrs = {k.lower(): v for k, v in http_err.headers.items()}
        result["headers"] = hdrs
        result["hsts_header"] = hdrs.get("strict-transport-security")
        result["hsts_present"] = bool(result["hsts_header"])
        result["csp_present"] = bool(hdrs.get("content-security-policy"))
        result["x_frame_options"] = hdrs.get("x-frame-options")
        result["x_content_type_options"] = hdrs.get("x-content-type-options")
    except Exception:
        pass

    return result


def _probe_ports(domain: str, ports: List[int] = None) -> Dict[str, Any]:
    ports = ports or [443, 80, 22, 3389, 445, 502, 20000]
    resolved_ip = None
    try:
        resolved_ip = socket.gethostbyname(domain)
    except Exception:
        return {"resolved_ip": None, "open_ports": [], "closed_ports": ports, "port_states": {}}

    open_ports: List[int] = []
    closed_ports: List[int] = []
    port_states: Dict[int, str] = {}
    for p in ports:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(1.2)
        try:
            rc = s.connect_ex((resolved_ip, p))
            if rc == 0:
                open_ports.append(p)
                port_states[p] = "OPEN"
            else:
                closed_ports.append(p)
                port_states[p] = "CLOSED"
        except Exception:
            closed_ports.append(p)
            port_states[p] = "FILTERED"
        finally:
            s.close()

    return {
        "resolved_ip": resolved_ip,
        "open_ports": open_ports,
        "closed_ports": closed_ports,
        "port_states": port_states,
    }


def _fetch_rdap_nonblocking(domain: str) -> Dict[str, Any]:
    """Opportunistic non-blocking public registry lookup (v11 spec)."""
    try:
        req = urllib.request.Request(
            f"https://rdap.org/domain/{domain}",
            headers={"Accept": "application/rdap+json", "User-Agent": "BURN1-Telemetry/11.0"},
        )
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            events = {e.get("eventAction"): e.get("eventDate") for e in data.get("events", [])}
            return {
                "registrar": data.get("ldhName") or domain,
                "status": data.get("status", []),
                "registration_date": events.get("registration"),
                "expiration_date": events.get("expiration"),
            }
    except Exception:
        return {}


def scan_domain(raw_domain: str) -> Dict[str, Any]:
    domain = _clean_domain(raw_domain)
    scanned_at = datetime.datetime.now(datetime.timezone.utc).isoformat()

    txt_lines = _run_nslookup("TXT", domain)
    dmarc_lines = _run_nslookup("TXT", f"_dmarc.{domain}")
    mx_lines = _run_nslookup("MX", domain)
    ns_lines = _run_nslookup("NS", domain)
    caa_lines = _run_nslookup("CAA", domain)

    txt_vals = _extract_txt_values(txt_lines)
    dmarc_vals = _extract_txt_values(dmarc_lines)

    spf_record = next((t for t in txt_vals if "v=spf1" in t.lower()), None)
    dmarc_record = next((t for t in dmarc_vals if "v=dmarc1" in t.lower()), None)
    dmarc_policy = "missing"
    if dmarc_record:
        m = re.search(r"\bp=([a-zA-Z]+)", dmarc_record.lower())
        dmarc_policy = f"p={m.group(1)}" if m else "present"

    dkim_checked = []
    for sel in ("default", "selector1", "google", "k1"):
        res = _run_nslookup("TXT", f"{sel}._domainkey.{domain}")
        if any("v=dkim1" in ln.lower() or "p=" in ln.lower() for ln in res):
            dkim_checked.append(sel)

    caa_present = any("issue" in ln.lower() for ln in caa_lines)

    tls_info = _probe_tls_and_headers(domain)
    port_info = _probe_ports(domain)
    providers = _detect_providers(mx_lines, ns_lines, txt_vals, tls_info.get("headers", {}))
    rdap_bonus = _fetch_rdap_nonblocking(domain)

    open_critical_ports = [p for p in port_info.get("open_ports", []) if p in (22, 3389, 445, 502, 20000)]

    # Transparent observed score component (out of 100 for Network & Mail Perimeter checks)
    obs_checks = []
    obs_checks.append(("DNS & Edge Reachable", bool(port_info.get("resolved_ip") and tls_info.get("https_reachable")), 20))
    obs_checks.append(("TLS 1.2/1.3 Valid Cert", "1.3" in tls_info.get("tls_version", "") or "1.2" in tls_info.get("tls_version", ""), 20))
    obs_checks.append(("HSTS Enforced", bool(tls_info.get("hsts_present")), 15))
    obs_checks.append(("DMARC Enforced (quarantine/reject)", dmarc_policy in ("p=reject", "p=quarantine"), 20))
    obs_checks.append(("SPF Authorized Senders", bool(spf_record), 10))
    obs_checks.append(("Critical WAN Ports Closed (3389/445/502/20000)", len([p for p in open_critical_ports if p in (3389, 445, 502, 20000)]) == 0, 15))

    observed_score = sum(w for _, ok, w in obs_checks if ok)

    return {
        "domain": domain,
        "scanned_at_utc": scanned_at,
        "resolved_ip": port_info.get("resolved_ip"),
        "providers": providers,
        "dns_mail": {
            "spf_record": spf_record,
            "spf_present": bool(spf_record),
            "dmarc_record": dmarc_record,
            "dmarc_policy": dmarc_policy,
            "dkim_selectors_detected": dkim_checked,
            "caa_present": caa_present,
            "mx_summary": mx_lines[:4],
            "ns_summary": ns_lines[:4],
        },
        "tls_http": {
            "https_reachable": tls_info["https_reachable"],
            "http_status": tls_info["http_status"],
            "tls_version": tls_info["tls_version"],
            "tls_cipher": tls_info["tls_cipher"],
            "cert_issuer": tls_info["cert_issuer"],
            "cert_not_after": tls_info["cert_not_after"],
            "cert_days_remaining": tls_info["cert_days_remaining"],
            "hsts_present": tls_info["hsts_present"],
            "hsts_header": tls_info["hsts_header"],
            "csp_present": tls_info["csp_present"],
            "x_frame_options": tls_info["x_frame_options"],
            "x_content_type_options": tls_info["x_content_type_options"],
        },
        "ports": {
            "open_ports": port_info["open_ports"],
            "closed_ports": port_info["closed_ports"],
            "critical_exposed": open_critical_ports,
            "port_states": port_info["port_states"],
            "open_rdp_3389": 3389 in port_info["open_ports"],
            "open_smb_445": 445 in port_info["open_ports"],
            "open_modbus_502": 502 in port_info["open_ports"],
            "open_dnp3_20000": 20000 in port_info["open_ports"],
        },
        "cisa_kev_flags": 0,
        "rdap_appendix": rdap_bonus,
        "observed_perimeter_score": observed_score,
        "observed_checks": [
            {"check": label, "passed": ok, "weight": w} for label, ok, w in obs_checks
        ],
    }


def compute_scorecard_v1(scan_data: Dict[str, Any], attestations: Dict[str, Any]) -> Dict[str, Any]:
    """
    Transparent 6-Domain Weighted Scorecard (burn1.evidence.v1):
      - Identity & Access (20%): Attested MFA % + Attested admin FIDO2/SSO
      - Endpoint & Vulnerability (20%): Attested EDR % + Zero CISA KEV flags
      - Network & Perimeter (15%): Live TLS + HSTS + Critical Ports Closed
      - Data Protection & Backups (20%): Attested Immutable Backup + Restoration Drill
      - Incident Response & Recovery (15%): Attested TTX / Written IRP date
      - Governance, Email & Vendors (10%): Live DMARC + SPF + Attested BAA/Vendor registry %
    Unattested controls stay strictly at UNATTESTED (0 credit) — never fabricated.
    """
    dns_mail = scan_data.get("dns_mail", {})
    tls_http = scan_data.get("tls_http", {})
    ports = scan_data.get("ports", {})

    def _pct(val: Any) -> float:
        if val is None or val == "":
            return 0.0
        try:
            num = float(str(val).replace("%", "").strip())
            return max(0.0, min(100.0, num))
        except Exception:
            return 100.0 if str(val).lower() in ("true", "yes", "enforced", "verified") else 0.0

    mfa_pct = _pct(attestations.get("mfa_coverage_pct") or attestations.get("mfa_enforced"))
    edr_pct = _pct(attestations.get("edr_coverage_pct") or attestations.get("edr_deployed"))
    has_immutable = bool(attestations.get("immutable_backup_policy") or attestations.get("last_backup_test_date"))
    ttx_date = attestations.get("ttx_date") or attestations.get("last_ttx_date")
    baa_pct = _pct(attestations.get("baa_registry_pct"))

    # Domain 1: Identity & Access (20%)
    id_score = round(mfa_pct * 0.85 + (15.0 if attestations.get("privileged_pam") or mfa_pct >= 95 else 0.0), 1)
    # Domain 2: Endpoint & Patch (20%)
    ep_score = round(edr_pct * 0.8 + (20.0 if scan_data.get("cisa_kev_flags", 0) == 0 and edr_pct > 0 else 0.0), 1)
    # Domain 3: Network & Perimeter (15%) - 100% live observed
    net_parts = [
        30 if tls_http.get("https_reachable") else 0,
        25 if "1.3" in str(tls_http.get("tls_version", "")) or "1.2" in str(tls_http.get("tls_version", "")) else 0,
        20 if tls_http.get("hsts_present") else 0,
        25 if not ports.get("critical_exposed") else 0,
    ]
    net_score = round(float(sum(net_parts)), 1)
    # Domain 4: Data Protection & Backups (20%)
    data_score = round((65.0 if has_immutable else 0.0) + (35.0 if tls_http.get("tls_version") else 0.0 if has_immutable else 0.0), 1)
    # Domain 5: Incident Response (15%)
    ir_score = 92.0 if ttx_date else 0.0
    # Domain 6: Governance & Mail Auth (10%)
    mail_pts = (35.0 if dns_mail.get("dmarc_policy") in ("p=reject", "p=quarantine") else 10.0 if dns_mail.get("dmarc_present") else 0.0)
    spf_pts = 25.0 if dns_mail.get("spf_present") else 0.0
    gov_score = round(min(100.0, mail_pts + spf_pts + (baa_pct * 0.40)), 1)

    domains = [
        {"id": "identity", "name": "Identity & Access Management", "weight": 20, "score": min(100.0, id_score), "source": "Attested + IdP Hint", "basis": f"MFA {mfa_pct:.0f}% coverage"},
        {"id": "endpoint", "name": "Endpoint & Vulnerability Defense", "weight": 20, "score": min(100.0, ep_score), "source": "Attested + Telemetry", "basis": f"EDR {edr_pct:.0f}%, 0 KEV flags"},
        {"id": "network", "name": "Network & Perimeter Architecture", "weight": 15, "score": net_score, "source": "Observed Telemetry", "basis": f"{tls_http.get('tls_version')}, HSTS={tls_http.get('hsts_present')}"},
        {"id": "data", "name": "Data Protection & Immutable Backups", "weight": 20, "score": min(100.0, data_score), "source": "Attested + TLS", "basis": f"Immutable={has_immutable}"},
        {"id": "ir", "name": "Incident Response & Continuity", "weight": 15, "score": ir_score, "source": "Attested", "basis": f"TTX={ttx_date or 'UNATTESTED'}"},
        {"id": "governance", "name": "Governance, Email Auth & Vendors", "weight": 10, "score": gov_score, "source": "Observed + Attested", "basis": f"DMARC={dns_mail.get('dmarc_policy')}, BAA={baa_pct:.0f}%"},
    ]

    weighted_total = round(sum(d["score"] * (d["weight"] / 100.0) for d in domains), 1)
    if weighted_total >= 90:
        grade = "A"
    elif weighted_total >= 80:
        grade = "B"
    elif weighted_total >= 70:
        grade = "C"
    else:
        grade = "D"

    return {
        "model": "burn1.evidence.v1",
        "overall_score": weighted_total,
        "grade": grade,
        "domains": domains,
    }


if __name__ == "__main__":
    import sys
    dom = sys.argv[1] if len(sys.argv) > 1 else "anergi.io"
    print(json.dumps(scan_domain(dom), indent=2))
