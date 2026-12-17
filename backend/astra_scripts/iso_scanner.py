"""
ISO 27001:2022 — Website / Application control assessment (Phase 1).

Runs externally observable technical checks against a URL and maps results to
relevant Annex A controls. This is a control-alignment assessment — not an
ISO certification of the website or organization.
"""
from __future__ import annotations

import datetime
import html
import logging
import re
import socket
import ssl
import sys
import os
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from .astra_utils import url_maker
    from .passive_checks import run_all_passive_web_checks
except (ImportError, ValueError):
    from astra_utils import url_maker
    from passive_checks import run_all_passive_web_checks

USER_AGENT = "PentestAI-ISO-Assessment/1.0 (+authorized assessment)"
TIMEOUT = 14

# Expected security headers for A.8.9 / A.8.26 style signals
REQUIRED_HEADERS = [
    "strict-transport-security",
    "content-security-policy",
    "x-content-type-options",
    "x-frame-options",
    "referrer-policy",
    "permissions-policy",
]


def _esc(v: Any) -> str:
    return html.escape(str(v if v is not None else "—"))


def _host_from_target(target: str) -> Tuple[str, int]:
    parsed = urlparse(target if "://" in target else f"https://{target}")
    host = parsed.hostname or ""
    port = parsed.port or (443 if (parsed.scheme or "https") == "https" else 80)
    return host, port


def _fetch(url: str) -> Tuple[Optional[requests.Response], Optional[str], bool]:
    """Return (response, error, tls_verify_ok)."""
    try:
        resp = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=TIMEOUT,
            allow_redirects=True,
            verify=True,
        )
        return resp, None, True
    except requests.exceptions.SSLError:
        try:
            resp = requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=TIMEOUT,
                allow_redirects=True,
                verify=False,
            )
            return resp, "TLS certificate verification failed", False
        except Exception as exc:  # noqa: BLE001
            return None, str(exc), False
    except Exception as exc:  # noqa: BLE001
        return None, str(exc), False


def _check_tls(host: str, port: int = 443) -> Dict[str, Any]:
    out: Dict[str, Any] = {
        "ok": False,
        "protocol": None,
        "cipher": None,
        "subject": None,
        "issuer": None,
        "not_after": None,
        "error": None,
    }
    if not host:
        out["error"] = "No hostname"
        return out
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=TIMEOUT) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                out["ok"] = True
                out["protocol"] = ssock.version()
                cipher = ssock.cipher()
                out["cipher"] = cipher[0] if cipher else None
                cert = ssock.getpeercert() or {}
                subj = dict(x[0] for x in cert.get("subject", ()) if x)
                iss = dict(x[0] for x in cert.get("issuer", ()) if x)
                out["subject"] = subj.get("commonName") or subj.get("organizationName")
                out["issuer"] = iss.get("commonName") or iss.get("organizationName")
                out["not_after"] = cert.get("notAfter")
    except Exception as exc:  # noqa: BLE001
        out["error"] = str(exc)
    return out


def _header_audit(resp: Optional[requests.Response]) -> Dict[str, Any]:
    present = []
    missing = []
    values: Dict[str, str] = {}
    if not resp:
        return {"present": present, "missing": list(REQUIRED_HEADERS), "values": values}
    lower = {k.lower(): v for k, v in resp.headers.items()}
    for h in REQUIRED_HEADERS:
        if h in lower and str(lower[h]).strip():
            present.append(h)
            values[h] = str(lower[h])[:180]
        else:
            missing.append(h)
    return {"present": present, "missing": missing, "values": values}


def _https_posture(target: str, resp: Optional[requests.Response]) -> Dict[str, Any]:
    parsed = urlparse(target)
    final = urlparse(resp.url) if resp is not None else parsed
    return {
        "started_https": (parsed.scheme or "").lower() == "https",
        "final_https": (final.scheme or "").lower() == "https",
        "final_url": resp.url if resp is not None else target,
        "redirect_count": len(resp.history) if resp is not None else 0,
    }


def _count_passive_findings(text: str) -> Tuple[int, int]:
    """Return (finding_lines, high_or_critical-ish)."""
    if not text:
        return 0, 0
    findings = 0
    high = 0
    for line in text.splitlines():
        if line.startswith("FINDING|"):
            findings += 1
            sev = line.split("|", 2)[1].lower() if "|" in line else ""
            if any(x in sev for x in ("high", "critical", "medium")):
                high += 1
        elif "FAIL|" in line or line.startswith("FAIL"):
            findings += 1
            high += 1
    return findings, high


def _build_controls(signals: Dict[str, Any]) -> List[Dict[str, str]]:
    """Map technical signals → ISO 27001:2022 Annex A controls."""
    tls = signals["tls"]
    headers = signals["headers"]
    https = signals["https"]
    tls_verify_ok = signals["tls_verify_ok"]
    passive_findings = signals["passive_findings"]
    passive_high = signals["passive_high"]
    cookie_text = signals.get("Cookie Security Audit", "") or ""
    cors_text = signals.get("CORS Misconfiguration Check", "") or ""
    path_text = signals.get("Sensitive Path Exposure", "") or ""

    cookie_ok = "FINDING|" not in cookie_text and "FAIL" not in cookie_text.upper()
    cors_ok = "FINDING|" not in cors_text and "FAIL" not in cors_text.upper()
    path_ok = "FINDING|" not in path_text

    controls: List[Dict[str, str]] = []

    def add(cid, title, status, evidence, remediation):
        controls.append(
            {
                "id": cid,
                "title": title,
                "status": status,
                "evidence": evidence,
                "remediation": remediation,
            }
        )

    # A.8.24 Cryptography
    if tls["ok"] and tls_verify_ok and https["final_https"]:
        proto = tls.get("protocol") or "TLS"
        weak = proto in ("TLSv1", "TLSv1.1", "SSLv3")
        add(
            "A.8.24",
            "Use of cryptography",
            "Partial" if weak else "Pass",
            f"TLS handshake OK ({proto}); cert CN={tls.get('subject') or '—'}; verify={'ok' if tls_verify_ok else 'failed'}.",
            "Disable TLS 1.0/1.1; prefer TLS 1.2+ with modern ciphers; renew certs before expiry."
            if weak
            else "Maintain TLS 1.2+ and monitor certificate expiry.",
        )
    elif https["final_https"] and not tls_verify_ok:
        add(
            "A.8.24",
            "Use of cryptography",
            "Gap",
            f"HTTPS reachable but certificate verification failed: {tls.get('error') or signals.get('fetch_error') or 'unknown'}.",
            "Fix certificate chain, hostname mismatch, or expired certificates.",
        )
    else:
        add(
            "A.8.24",
            "Use of cryptography",
            "Gap",
            tls.get("error") or signals.get("fetch_error") or "Could not establish verified HTTPS/TLS.",
            "Serve the site exclusively over HTTPS with a valid publicly trusted certificate.",
        )

    # A.8.20 Networks security (transit)
    if https["final_https"] and https["started_https"]:
        add(
            "A.8.20",
            "Networks security",
            "Pass",
            "Assessment used HTTPS end-to-end for the primary URL.",
            "Keep HTTP→HTTPS redirects and HSTS enabled.",
        )
    elif https["final_https"]:
        add(
            "A.8.20",
            "Networks security",
            "Partial",
            f"Final URL is HTTPS after {https['redirect_count']} redirect(s).",
            "Force HTTPS at the edge and set Strict-Transport-Security.",
        )
    else:
        add(
            "A.8.20",
            "Networks security",
            "Gap",
            "Site did not settle on HTTPS.",
            "Redirect all traffic to HTTPS and disable plaintext HTTP where possible.",
        )

    # A.8.9 Configuration management (headers)
    missing = headers["missing"]
    if not missing:
        add(
            "A.8.9",
            "Configuration management",
            "Pass",
            "All baseline security headers present: " + ", ".join(REQUIRED_HEADERS) + ".",
            "Keep headers under change control; regression-test on deploy.",
        )
    elif len(missing) <= 2:
        add(
            "A.8.9",
            "Configuration management",
            "Partial",
            f"Missing headers: {', '.join(missing)}. Present: {', '.join(headers['present']) or 'none'}.",
            "Add missing security headers via reverse proxy / app middleware.",
        )
    else:
        add(
            "A.8.9",
            "Configuration management",
            "Gap",
            f"Multiple security headers missing: {', '.join(missing)}.",
            "Implement HSTS, CSP, X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy.",
        )

    # A.8.26 Application security requirements
    app_issues = []
    if missing:
        app_issues.append(f"{len(missing)} header gap(s)")
    if not cookie_ok:
        app_issues.append("cookie security findings")
    if not cors_ok:
        app_issues.append("CORS findings")
    if app_issues:
        add(
            "A.8.26",
            "Application security requirements",
            "Gap" if (not cookie_ok or not cors_ok or len(missing) > 2) else "Partial",
            "; ".join(app_issues) + ".",
            "Define app security requirements covering headers, cookies (Secure/HttpOnly/SameSite), and CORS allowlists.",
        )
    else:
        add(
            "A.8.26",
            "Application security requirements",
            "Pass",
            "No material header/cookie/CORS gaps observed on the sampled response.",
            "Retain secure defaults in CI and staging checks.",
        )

    # A.8.25 Secure development life cycle (signal only)
    if passive_high > 0 or not path_ok:
        add(
            "A.8.25",
            "Secure development life cycle",
            "Gap",
            f"Passive checks reported {passive_findings} finding(s) ({passive_high} medium+ / path issues).",
            "Add SAST/DAST and secure-code review gates before release; fix exposed sensitive paths.",
        )
    elif passive_findings > 0:
        add(
            "A.8.25",
            "Secure development life cycle",
            "Partial",
            f"Passive checks reported {passive_findings} lower-severity finding(s).",
            "Triage findings and fold checks into the development pipeline.",
        )
    else:
        add(
            "A.8.25",
            "Secure development life cycle",
            "Pass",
            "No passive Phase-1 findings on the sampled surface.",
            "Continue periodic authorized assessments as part of SDLC.",
        )

    # A.8.8 Vulnerability management
    if passive_high > 0 or len(missing) > 3 or not tls_verify_ok:
        add(
            "A.8.8",
            "Management of technical vulnerabilities",
            "Gap",
            "Observable gaps suggest incomplete vuln/config hygiene on the public surface.",
            "Establish continuous scanning, patch SLAs, and ticketed remediation with owners.",
        )
    elif passive_findings or missing:
        add(
            "A.8.8",
            "Management of technical vulnerabilities",
            "Partial",
            "Some configuration/security findings remain on the external surface.",
            "Track findings to closure; re-test after changes.",
        )
    else:
        add(
            "A.8.8",
            "Management of technical vulnerabilities",
            "Pass",
            "No high-signal external gaps in this Phase-1 sample.",
            "Keep scheduled external assessments and dependency monitoring.",
        )

    # A.8.12 Data leakage prevention (sensitive paths)
    if not path_ok:
        add(
            "A.8.12",
            "Data leakage prevention",
            "Gap",
            "Sensitive path exposure indicators were observed.",
            "Remove or authenticate backup/admin/debug/API docs paths; monitor for data leaks.",
        )
    else:
        add(
            "A.8.12",
            "Data leakage prevention",
            "Pass",
            "No sensitive path hits in the Phase-1 probe set.",
            "Continue blocking common leak paths at the WAF/edge.",
        )

    # Organizational / not externally observable
    for cid, title, note in [
        (
            "A.5.1",
            "Policies for information security",
            "Requires documented ISMS policies — not verifiable from a public URL alone.",
        ),
        (
            "A.5.24",
            "Information security incident management planning",
            "Requires incident response plans and evidence — organizational review needed.",
        ),
        (
            "A.8.15",
            "Logging",
            "Access/security logs and retention cannot be confirmed from outside the system.",
        ),
        (
            "A.8.13",
            "Information backup",
            "Backup and restore evidence is internal; not observable via website probe.",
        ),
        (
            "A.5.34",
            "Privacy and protection of PII",
            "Privacy notices and processing records need organizational / legal evidence.",
        ),
    ]:
        add(cid, title, "Not Observable", note, "Collect policy/process evidence in an organizational assessment module.")

    return controls


def Iso_generate_report(scan_results: Dict[str, Any]) -> str:
    target = _esc(scan_results.get("Target"))
    scan_date = _esc(scan_results.get("Scan Date"))
    controls: List[Dict[str, str]] = scan_results.get("ISO Controls") or []
    counts = {"Pass": 0, "Partial": 0, "Gap": 0, "Not Observable": 0}
    for c in controls:
        counts[c.get("status", "Not Observable")] = counts.get(c.get("status"), 0) + 1

    scoreable = counts["Pass"] + counts["Partial"] + counts["Gap"]
    weighted = counts["Pass"] * 1.0 + counts["Partial"] * 0.5
    risk_score = int(round((weighted / scoreable) * 100)) if scoreable else 0

    if risk_score >= 80:
        posture, posture_color = "Strong external alignment", "#0b6e4f"
    elif risk_score >= 55:
        posture, posture_color = "Moderate gaps", "#b45309"
    else:
        posture, posture_color = "Material gaps", "#b91c1c"

    status_colors = {
        "Pass": "#047857",
        "Partial": "#b45309",
        "Gap": "#b91c1c",
        "Not Observable": "#64748b",
    }

    rows = ""
    for c in controls:
        st = c.get("status", "Not Observable")
        color = status_colors.get(st, "#64748b")
        rows += (
            "<tr>"
            f"<td style='padding:10px 12px;border:1px solid #e5e7eb;font-weight:700;'>{_esc(c.get('id'))}</td>"
            f"<td style='padding:10px 12px;border:1px solid #e5e7eb;'>{_esc(c.get('title'))}</td>"
            f"<td style='padding:10px 12px;border:1px solid #e5e7eb;color:{color};font-weight:700;'>{_esc(st)}</td>"
            f"<td style='padding:10px 12px;border:1px solid #e5e7eb;font-size:13px;'>{_esc(c.get('evidence'))}</td>"
            f"<td style='padding:10px 12px;border:1px solid #e5e7eb;font-size:13px;'>{_esc(c.get('remediation'))}</td>"
            "</tr>"
        )

    tech = scan_results.get("Technical Summary") or {}
    tech_rows = "".join(
        f"<tr><td style='padding:8px 12px;border:1px solid #e5e7eb;'>{_esc(k)}</td>"
        f"<td style='padding:8px 12px;border:1px solid #e5e7eb;'>{_esc(v)}</td></tr>"
        for k, v in tech.items()
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ISO 27001 Website Control Assessment</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 20px; background: #f4f6f5; color: #152018; }}
    .container {{ max-width: 1100px; margin: auto; background: #fff; padding: 28px; border-radius: 10px;
                  box-shadow: 0 0 14px rgba(0,0,0,0.08); }}
    h1 {{ font-size: 32px; margin: 0 0 6px; }}
    h2 {{ margin-top: 28px; border-bottom: 2px solid #e5e7eb; padding-bottom: 8px; }}
    .meta {{ color: #555; margin-bottom: 16px; }}
    .banner {{ padding: 14px 16px; border-radius: 8px; background: #fff7ed; border-left: 4px solid #c2410c; margin: 16px 0; }}
    .score {{ display: inline-block; padding: 10px 14px; border-radius: 8px; background: {posture_color}; color: #fff; font-weight: 700; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; margin-top: 10px; }}
    th {{ background: #1f2937; color: #fff; padding: 10px 12px; text-align: left; font-size: 13px; }}
    .footer {{ margin-top: 28px; padding: 12px; background: #1f2937; color: #fff; border-radius: 6px; text-align: center; font-size: 13px; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>ISO 27001:2022 Website Control Assessment</h1>
    <div class="meta">
      <p><strong>Scan Date:</strong> {scan_date}</p>
      <p><strong>Target:</strong> {target}</p>
      <p><strong>Standard:</strong> ISO/IEC 27001:2022 (Annex A control alignment)</p>
      <p><span class="score">Alignment score: {risk_score}/100 — {posture}</span></p>
    </div>

    <div class="banner">
      <strong>Important:</strong> This report assesses the public website against <em>relevant</em>
      ISO 27001:2022 controls using externally observable signals. It does <strong>not</strong>
      certify the website or organization as ISO 27001 compliant. Full certification requires an
      ISMS scope, risk assessment, and evidence for organizational controls.
    </div>

    <h2>Summary</h2>
    <table>
      <tr><th>Status</th><th>Count</th></tr>
      <tr><td>Pass</td><td>{counts['Pass']}</td></tr>
      <tr><td>Partial</td><td>{counts['Partial']}</td></tr>
      <tr><td>Gap</td><td>{counts['Gap']}</td></tr>
      <tr><td>Not Observable (needs org evidence)</td><td>{counts['Not Observable']}</td></tr>
    </table>

    <h2>Technical Summary</h2>
    <table>
      <tr><th>Signal</th><th>Result</th></tr>
      {tech_rows}
    </table>

    <h2>Annex A Control Mapping</h2>
    <table>
      <thead>
        <tr>
          <th>Control</th><th>Title</th><th>Status</th><th>Evidence</th><th>Remediation</th>
        </tr>
      </thead>
      <tbody>{rows}</tbody>
    </table>

    <h2>Severity Breakdown</h2>
    <table>
      <tr><th>Finding class</th><th>Count</th></tr>
      <tr><td>Control gaps</td><td>{counts['Gap']}</td></tr>
      <tr><td>Partial alignments</td><td>{counts['Partial']}</td></tr>
      <tr><td>Passed technical controls</td><td>{counts['Pass']}</td></tr>
      <tr><td>Critical / High CVE findings (this Phase-1 module)</td><td>0 (control assessment, not full VAPT)</td></tr>
    </table>

    <h2>Conclusion</h2>
    <p>
      Phase-1 assessment of {target} produced an external alignment score of <strong>{risk_score}/100</strong>
      ({posture.lower()}). Treat Gap/Partial rows as remediation backlog. Organizational controls marked
      Not Observable must be verified with policies, logging, backup, and incident-response evidence
      before claiming ISO 27001 readiness.
    </p>

    <div class="footer">Generated by <strong>PentestAI</strong> · ISO 27001 control assessment (not a certification)</div>
  </div>
</body>
</html>"""


def run_iso_scan(target="", ref="123", return_results=False, cancel_event=None):
    logging.info("Starting ISO 27001 website assessment (ref=%s) target=%s", ref, target)
    if not target:
        err = {"error": "Target URL is required for ISO assessment", "is_failed": True}
        html_doc = "<html><body><h1>ISO assessment failed: target required</h1></body></html>"
        return (err, html_doc) if return_results else err

    if cancel_event and cancel_event.is_set():
        return ({"error": "cancelled"}, "<p>Scan cancelled</p>")

    target = url_maker(target).strip()
    host, port = _host_from_target(target)

    resp, fetch_error, tls_verify_ok = _fetch(target)
    if cancel_event and cancel_event.is_set():
        return ({"error": "cancelled"}, "<p>Scan cancelled</p>")

    tls = _check_tls(host, 443 if port == 80 else port)
    headers = _header_audit(resp)
    https = _https_posture(target, resp)

    passive = run_all_passive_web_checks(target, cancel_event=cancel_event)
    passive_findings = 0
    passive_high = 0
    for text in passive.values():
        f, h = _count_passive_findings(text)
        passive_findings += f
        passive_high += h

    signals = {
        "tls": tls,
        "headers": headers,
        "https": https,
        "tls_verify_ok": tls_verify_ok,
        "fetch_error": fetch_error,
        "passive_findings": passive_findings,
        "passive_high": passive_high,
        **passive,
    }
    controls = _build_controls(signals)

    tech = {
        "Final URL": https.get("final_url"),
        "HTTPS end-to-end": "Yes" if https.get("started_https") and https.get("final_https") else "No / Partial",
        "TLS protocol": tls.get("protocol") or "—",
        "Certificate subject": tls.get("subject") or "—",
        "Certificate issuer": tls.get("issuer") or "—",
        "Cert not after": tls.get("not_after") or "—",
        "TLS verify": "OK" if tls_verify_ok else "Failed",
        "Security headers present": ", ".join(headers["present"]) or "None",
        "Security headers missing": ", ".join(headers["missing"]) or "None",
        "Passive findings": str(passive_findings),
        "HTTP status": str(resp.status_code) if resp is not None else (fetch_error or "unreachable"),
    }

    results = {
        "Target": target,
        "Scan Date": datetime.datetime.now().strftime("%d %B, %Y"),
        "Reference ID": str(ref),
        "Scan Type": "ISO",
        "ISO Controls": controls,
        "Technical Summary": tech,
        "Security Headers Check": "\n".join(
            [f"{h}: {headers['values'].get(h, '')}" for h in headers["present"]]
            + [f"{h}: MISSING" for h in headers["missing"]]
        ),
        "SSL / TLS Security Analysis": (
            f"Protocol={tls.get('protocol')} Cipher={tls.get('cipher')} "
            f"Subject={tls.get('subject')} Issuer={tls.get('issuer')} "
            f"NotAfter={tls.get('not_after')} Error={tls.get('error')}"
        ),
        **passive,
    }

    html_report = Iso_generate_report(results)
    if return_results:
        return results, html_report
    return results
