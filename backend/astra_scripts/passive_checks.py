"""
Passive / safe-active web checks for PentestAI.

These run as Python helpers (not shell tool slots) so they stay aligned across
Windows/Linux and do not depend on the legacy tool_status index.

Safety: single-request or low-rate probes only. No auth attacks, fuzzing, or DoS.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

DEFAULT_TIMEOUT = 12
USER_AGENT = "PentestAI-PassiveCheck/1.0 (+authorized assessment)"

SESSION_NAME_HINTS = (
    "session",
    "sess",
    "sid",
    "auth",
    "token",
    "jwt",
    "login",
    "csrf",
    "jsessionid",
    "phpsessid",
    "asp.net_sessionid",
    "connect.sid",
)


def _normalize_host(target: str) -> str:
    raw = (target or "").strip()
    if not raw:
        return ""
    if "://" not in raw:
        raw = "https://" + raw
    parsed = urlparse(raw)
    host = parsed.netloc or parsed.path
    return host.strip().rstrip("/")


def _candidate_urls(host: str) -> List[str]:
    host = _normalize_host(host)
    if not host:
        return []
    if host.startswith("http://") or host.startswith("https://"):
        return [host]
    return [f"https://{host}", f"http://{host}"]


def _http_get(
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    allow_redirects: bool = True,
    timeout: int = DEFAULT_TIMEOUT,
) -> Tuple[Optional[requests.Response], Optional[str]]:
    try:
        resp = requests.get(
            url,
            headers={"User-Agent": USER_AGENT, **(headers or {})},
            timeout=timeout,
            allow_redirects=allow_redirects,
            verify=True,
        )
        return resp, None
    except requests.exceptions.SSLError:
        try:
            resp = requests.get(
                url,
                headers={"User-Agent": USER_AGENT, **(headers or {})},
                timeout=timeout,
                allow_redirects=allow_redirects,
                verify=False,
            )
            return resp, "tls_verify_failed"
        except Exception as exc:  # noqa: BLE001
            return None, str(exc)
    except Exception as exc:  # noqa: BLE001
        return None, str(exc)


def _parse_set_cookie(header_value: str) -> Dict[str, Any]:
    """Parse one Set-Cookie header into name/attrs (best-effort, RFC6265-ish)."""
    parts = [p.strip() for p in header_value.split(";") if p.strip()]
    if not parts:
        return {}
    name_value = parts[0]
    if "=" in name_value:
        name, value = name_value.split("=", 1)
    else:
        name, value = name_value, ""
    attrs = {
        "name": name.strip(),
        "value_present": bool(value.strip()),
        "secure": False,
        "httponly": False,
        "samesite": None,
        "path": None,
        "domain": None,
        "max_age": None,
        "expires": None,
    }
    for part in parts[1:]:
        lower = part.lower()
        if lower == "secure":
            attrs["secure"] = True
        elif lower == "httponly":
            attrs["httponly"] = True
        elif lower.startswith("samesite="):
            attrs["samesite"] = part.split("=", 1)[1].strip()
        elif lower.startswith("path="):
            attrs["path"] = part.split("=", 1)[1].strip()
        elif lower.startswith("domain="):
            attrs["domain"] = part.split("=", 1)[1].strip()
        elif lower.startswith("max-age="):
            attrs["max_age"] = part.split("=", 1)[1].strip()
        elif lower.startswith("expires="):
            attrs["expires"] = part.split("=", 1)[1].strip()
    return attrs


def _is_session_like(name: str) -> bool:
    n = (name or "").lower()
    return any(h in n for h in SESSION_NAME_HINTS)


def _cookie_issues(cookie: Dict[str, Any], used_https: bool) -> List[Tuple[str, str]]:
    """Return list of (severity, message)."""
    issues: List[Tuple[str, str]] = []
    name = cookie.get("name") or ""
    session_like = _is_session_like(name)
    samesite = (cookie.get("samesite") or "").strip()
    samesite_l = samesite.lower()

    if used_https and not cookie.get("secure"):
        sev = "High" if session_like else "Medium"
        issues.append((sev, "Missing Secure attribute (cookie may be sent over HTTP)"))

    if not cookie.get("httponly"):
        sev = "High" if session_like else "Low"
        issues.append((sev, "Missing HttpOnly (readable by JavaScript / XSS risk)"))

    if not samesite:
        sev = "Medium" if session_like else "Low"
        issues.append((sev, "Missing SameSite (CSRF / cross-site send risk)"))
    elif samesite_l == "none" and not cookie.get("secure"):
        issues.append(("High", "SameSite=None without Secure (rejected by modern browsers / insecure)"))

    return issues


def run_cookie_security_check(target: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    """
    Passive cookie attribute audit against the target origin.

    Stores a line-oriented report consumed by format_cookie_security().
    """
    lines: List[str] = []
    host = _normalize_host(target)
    if not host:
        return "ERROR|No target host provided for cookie security check."

    resp = None
    err = None
    used_url = None
    tls_note = None
    for url in _candidate_urls(host):
        resp, err = _http_get(url, allow_redirects=True, timeout=timeout)
        if resp is not None:
            used_url = resp.url or url
            tls_note = err  # may be tls_verify_failed
            break

    if resp is None:
        return f"ERROR|Could not fetch target for cookie audit: {err or 'unknown error'}"

    used_https = str(used_url or "").lower().startswith("https://")
    # Collect Set-Cookie from final response (and note redirect chain count)
    set_cookies = resp.headers.get("Set-Cookie")
    # requests may collapse multiple Set-Cookie; use raw if available
    raw_list: List[str] = []
    try:
        raw_list = resp.raw.headers.getlist("Set-Cookie")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        raw_list = []
    if not raw_list and set_cookies:
        # Fallback: single header or comma-joined (imperfect for Expires)
        raw_list = [set_cookies] if "\n" not in set_cookies else set_cookies.split("\n")

    lines.append(f"META|url={used_url}|status={resp.status_code}|https={1 if used_https else 0}")
    if tls_note == "tls_verify_failed":
        lines.append("NOTE|TLS certificate verification failed; response still inspected.")

    if not raw_list:
        lines.append("INFO|No Set-Cookie headers on the initial application response.")
        lines.append("SUMMARY|cookies=0|issues=0|max_severity=Info")
        return "\n".join(lines)

    total_issues = 0
    max_rank = 0
    rank = {"Info": 0, "Low": 1, "Medium": 2, "High": 3, "Critical": 4}
    max_sev = "Info"

    for raw in raw_list:
        cookie = _parse_set_cookie(raw)
        if not cookie.get("name"):
            continue
        issues = _cookie_issues(cookie, used_https)
        issue_msgs = [m for _, m in issues]
        for sev, _ in issues:
            total_issues += 1
            if rank.get(sev, 0) > max_rank:
                max_rank = rank[sev]
                max_sev = sev
        lines.append(
            "COOKIE|"
            f"name={cookie['name']}|"
            f"secure={1 if cookie.get('secure') else 0}|"
            f"httponly={1 if cookie.get('httponly') else 0}|"
            f"samesite={cookie.get('samesite') or 'missing'}|"
            f"path={cookie.get('path') or ''}|"
            f"domain={cookie.get('domain') or ''}|"
            f"session_like={1 if _is_session_like(cookie['name']) else 0}|"
            f"issues={'; '.join(issue_msgs) if issue_msgs else 'None'}"
        )

    cookie_count = sum(1 for ln in lines if ln.startswith("COOKIE|"))
    lines.append(f"SUMMARY|cookies={cookie_count}|issues={total_issues}|max_severity={max_sev}")
    return "\n".join(lines)


def run_cors_misconfig_check(target: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    """
    Safe-active CORS probes using crafted Origin headers (few GETs only).

    Flags: reflected arbitrary Origin, Access-Control-Allow-Origin: *, and
    wildcard/reflected origin combined with Access-Control-Allow-Credentials: true.
    """
    host = _normalize_host(target)
    if not host:
        return "ERROR|No target host provided for CORS check."

    urls = _candidate_urls(host)
    if not urls:
        return "ERROR|Could not build target URL for CORS check."

    evil_origin = "https://evil.pentestai-cors-check.invalid"
    null_origin = "null"
    lines: List[str] = []
    max_rank = 0
    rank = {"Info": 0, "Low": 1, "Medium": 2, "High": 3, "Critical": 4}
    max_sev = "Info"
    issue_count = 0

    def _bump(sev: str) -> None:
        nonlocal max_rank, max_sev, issue_count
        issue_count += 1
        if rank.get(sev, 0) > max_rank:
            max_rank = rank[sev]
            max_sev = sev

    used_url = None
    base_resp = None
    err = None
    for url in urls:
        base_resp, err = _http_get(url, timeout=timeout)
        if base_resp is not None:
            used_url = base_resp.url or url
            break
    if base_resp is None:
        return f"ERROR|Could not fetch target for CORS audit: {err or 'unknown error'}"

    lines.append(f"META|url={used_url}|status={base_resp.status_code}")

    probes = [
        ("baseline", None),
        ("evil", evil_origin),
        ("null", null_origin),
    ]
    for label, origin in probes:
        headers = {"Origin": origin} if origin else None
        resp, perr = _http_get(used_url, headers=headers, timeout=timeout)
        if resp is None:
            lines.append(f"PROBE|{label}|error={perr}")
            continue
        acao = resp.headers.get("Access-Control-Allow-Origin", "")
        acac = resp.headers.get("Access-Control-Allow-Credentials", "")
        acam = resp.headers.get("Access-Control-Allow-Methods", "")
        acah = resp.headers.get("Access-Control-Allow-Headers", "")
        lines.append(
            f"PROBE|{label}|origin={origin or ''}|acao={acao}|acac={acac}|acam={acam}|acah={acah}|status={resp.status_code}"
        )

        acao_s = (acao or "").strip()
        acac_s = (acac or "").strip().lower()
        creds = acac_s == "true"

        if label == "evil" and origin and acao_s == origin:
            sev = "High" if creds else "Medium"
            lines.append(
                f"FINDING|{sev}|Reflected Origin|Server echoed attacker Origin '{origin}'"
                + (" with credentials allowed" if creds else "")
            )
            _bump(sev)
        if label == "null" and acao_s.lower() == "null":
            sev = "High" if creds else "Medium"
            lines.append(
                f"FINDING|{sev}|Null Origin allowed|Access-Control-Allow-Origin: null"
                + (" with credentials" if creds else "")
            )
            _bump(sev)
        if acao_s == "*":
            if creds:
                lines.append(
                    "FINDING|High|Wildcard with credentials|ACAO=* combined with Allow-Credentials: true (invalid/dangerous)"
                )
                _bump("High")
            elif label == "baseline":
                lines.append(
                    "FINDING|Low|Wildcard ACAO|Access-Control-Allow-Origin: * (broad cross-origin read of non-credentialed responses)"
                )
                _bump("Low")

    lines.append(f"SUMMARY|issues={issue_count}|max_severity={max_sev}")
    return "\n".join(lines)


def parse_cors_misconfig_report(raw: str) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "url": None,
        "status": None,
        "probes": [],
        "findings": [],
        "summary": {"issues": 0, "max_severity": "Info"},
        "error": None,
    }
    if not raw or not str(raw).strip():
        result["error"] = "No CORS audit data."
        return result
    for line in str(raw).splitlines():
        line = line.strip()
        if line.startswith("ERROR|"):
            result["error"] = line[6:]
        elif line.startswith("META|"):
            for part in line[5:].split("|"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    if k == "url":
                        result["url"] = v
                    elif k == "status":
                        result["status"] = v
        elif line.startswith("PROBE|"):
            fields: Dict[str, str] = {}
            for part in line[6:].split("|"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    fields[k] = v
                elif "label" not in fields:
                    fields["label"] = part
            # first token after PROBE| is label without =
            bits = line[6:].split("|")
            if bits:
                fields["label"] = bits[0]
            result["probes"].append(fields)
        elif line.startswith("FINDING|"):
            parts = line[8:].split("|", 2)
            if len(parts) >= 3:
                result["findings"].append(
                    {"severity": parts[0], "title": parts[1], "detail": parts[2]}
                )
            elif len(parts) == 2:
                result["findings"].append(
                    {"severity": parts[0], "title": parts[1], "detail": ""}
                )
        elif line.startswith("SUMMARY|"):
            for part in line[8:].split("|"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    if k == "issues":
                        try:
                            result["summary"]["issues"] = int(v)
                        except ValueError:
                            result["summary"]["issues"] = 0
                    elif k == "max_severity":
                        result["summary"]["max_severity"] = v
    return result


def parse_cookie_security_report(raw: str) -> Dict[str, Any]:
    """Parse run_cookie_security_check output into structured data."""
    result: Dict[str, Any] = {
        "url": None,
        "status": None,
        "https": None,
        "notes": [],
        "info": [],
        "cookies": [],
        "summary": {"cookies": 0, "issues": 0, "max_severity": "Info"},
        "error": None,
    }
    if not raw or not str(raw).strip():
        result["error"] = "No cookie audit data."
        return result

    for line in str(raw).splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("ERROR|"):
            result["error"] = line[6:]
        elif line.startswith("META|"):
            for part in line[5:].split("|"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    if k == "url":
                        result["url"] = v
                    elif k == "status":
                        result["status"] = v
                    elif k == "https":
                        result["https"] = v == "1"
        elif line.startswith("NOTE|"):
            result["notes"].append(line[5:])
        elif line.startswith("INFO|"):
            result["info"].append(line[5:])
        elif line.startswith("COOKIE|"):
            fields: Dict[str, str] = {}
            # issues may contain ';' — split carefully: last key is issues=
            body = line[7:]
            if "|issues=" in body:
                head, issues = body.split("|issues=", 1)
            else:
                head, issues = body, ""
            for part in head.split("|"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    fields[k] = v
            result["cookies"].append(
                {
                    "name": fields.get("name", ""),
                    "secure": fields.get("secure") == "1",
                    "httponly": fields.get("httponly") == "1",
                    "samesite": fields.get("samesite") or "missing",
                    "path": fields.get("path") or "",
                    "domain": fields.get("domain") or "",
                    "session_like": fields.get("session_like") == "1",
                    "issues": issues if issues and issues != "None" else "",
                }
            )
        elif line.startswith("SUMMARY|"):
            for part in line[8:].split("|"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    if k in ("cookies", "issues"):
                        try:
                            result["summary"][k] = int(v)
                        except ValueError:
                            result["summary"][k] = 0
                    elif k == "max_severity":
                        result["summary"]["max_severity"] = v
    return result


DANGEROUS_METHODS = {"PUT", "DELETE", "TRACE", "CONNECT", "PATCH"}

SENSITIVE_PATHS = [
    ("/robots.txt", "info", "robots"),
    ("/.well-known/security.txt", "info", "security_txt"),
    ("/security.txt", "info", "security_txt"),
    ("/.git/HEAD", "high", "vcs"),
    ("/.env", "high", "secrets"),
    ("/.env.local", "high", "secrets"),
    ("/.env.production", "high", "secrets"),
    ("/web.config", "medium", "config"),
    ("/server-status", "medium", "admin"),
    ("/server-info", "medium", "admin"),
    ("/phpinfo.php", "high", "admin"),
    ("/backup.zip", "high", "backup"),
    ("/backup.sql", "high", "backup"),
    ("/db.sql", "high", "backup"),
    ("/dump.sql", "high", "backup"),
    ("/.DS_Store", "low", "disclosure"),
    ("/crossdomain.xml", "low", "config"),
    ("/clientaccesspolicy.xml", "low", "config"),
]

OPENAPI_PATHS = [
    "/swagger.json",
    "/swagger/v1/swagger.json",
    "/swagger/v2/swagger.json",
    "/openapi.json",
    "/openapi.yaml",
    "/openapi.yml",
    "/v1/openapi.json",
    "/v2/openapi.json",
    "/api/openapi.json",
    "/api/swagger.json",
    "/api-docs",
    "/api-docs.json",
    "/v3/api-docs",
    "/swagger-ui.html",
    "/swagger-ui/",
    "/docs",
    "/redoc",
    "/graphql",
]


def _http_request(
    method: str,
    url: str,
    *,
    timeout: int = DEFAULT_TIMEOUT,
    allow_redirects: bool = False,
) -> Tuple[Optional[requests.Response], Optional[str]]:
    try:
        resp = requests.request(
            method,
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
            allow_redirects=allow_redirects,
            verify=True,
        )
        return resp, None
    except requests.exceptions.SSLError:
        try:
            resp = requests.request(
                method,
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=timeout,
                allow_redirects=allow_redirects,
                verify=False,
            )
            return resp, "tls_verify_failed"
        except Exception as exc:  # noqa: BLE001
            return None, str(exc)
    except Exception as exc:  # noqa: BLE001
        return None, str(exc)


def run_http_methods_check(target: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    """Inventory Allow methods via OPTIONS/GET; single TRACE probe if enabled."""
    host = _normalize_host(target)
    if not host:
        return "ERROR|No target host provided for HTTP methods check."

    base = None
    err = None
    for url in _candidate_urls(host):
        resp, err = _http_get(url, allow_redirects=True, timeout=timeout)
        if resp is not None:
            base = resp.url or url
            break
    if not base:
        return f"ERROR|Could not fetch target for methods check: {err or 'unknown'}"

    lines = [f"META|url={base}"]
    methods_seen = set()
    issue_count = 0
    max_rank = 0
    rank = {"Info": 0, "Low": 1, "Medium": 2, "High": 3, "Critical": 4}
    max_sev = "Info"

    def bump(sev: str) -> None:
        nonlocal issue_count, max_rank, max_sev
        issue_count += 1
        if rank.get(sev, 0) > max_rank:
            max_rank = rank[sev]
            max_sev = sev

    opt, oerr = _http_request("OPTIONS", base, timeout=timeout, allow_redirects=False)
    if opt is not None:
        allow = opt.headers.get("Allow", "") or opt.headers.get("Access-Control-Allow-Methods", "")
        lines.append(f"OPTIONS|status={opt.status_code}|allow={allow}")
        for m in re.split(r"[\s,]+", allow.upper()):
            if m:
                methods_seen.add(m)
    else:
        lines.append(f"OPTIONS|error={oerr}")

    get_resp, _ = _http_request("GET", base, timeout=timeout, allow_redirects=False)
    if get_resp is not None:
        allow_g = get_resp.headers.get("Allow", "")
        if allow_g:
            lines.append(f"GET_ALLOW|allow={allow_g}")
            for m in re.split(r"[\s,]+", allow_g.upper()):
                if m:
                    methods_seen.add(m)

    trace_resp, _ = _http_request("TRACE", base, timeout=min(timeout, 8), allow_redirects=False)
    if trace_resp is not None:
        lines.append(f"TRACE|status={trace_resp.status_code}")
        if trace_resp.status_code < 400:
            methods_seen.add("TRACE")
            lines.append(
                "FINDING|Medium|TRACE enabled|TRACE method appears permitted (cross-site tracing risk)"
            )
            bump("Medium")

    for m in sorted(methods_seen & DANGEROUS_METHODS):
        if m == "TRACE":
            continue
        sev = "Medium" if m in {"PUT", "DELETE", "PATCH"} else "Low"
        lines.append(
            f"FINDING|{sev}|Dangerous method advertised|{m} appears in Allow/CORS methods on the origin"
        )
        bump(sev)

    if methods_seen:
        lines.append(f"METHODS|{','.join(sorted(methods_seen))}")
    else:
        lines.append("METHODS|")
        lines.append(
            "INFO|No Allow methods advertised; server may still accept verbs without listing them."
        )

    lines.append(
        f"SUMMARY|issues={issue_count}|max_severity={max_sev}|method_count={len(methods_seen)}"
    )
    return "\n".join(lines)


def parse_http_methods_report(raw: str) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "url": None,
        "methods": [],
        "findings": [],
        "info": [],
        "summary": {"issues": 0, "max_severity": "Info", "method_count": 0},
        "error": None,
    }
    if not raw or not str(raw).strip():
        result["error"] = "No HTTP methods data."
        return result
    for line in str(raw).splitlines():
        line = line.strip()
        if line.startswith("ERROR|"):
            result["error"] = line[6:]
        elif line.startswith("META|"):
            for part in line[5:].split("|"):
                if part.startswith("url="):
                    result["url"] = part[4:]
        elif line.startswith("METHODS|"):
            result["methods"] = [m for m in line[8:].split(",") if m]
        elif line.startswith("FINDING|"):
            parts = line[8:].split("|", 2)
            if len(parts) >= 3:
                result["findings"].append(
                    {"severity": parts[0], "title": parts[1], "detail": parts[2]}
                )
        elif line.startswith("INFO|"):
            result["info"].append(line[5:])
        elif line.startswith("SUMMARY|"):
            for part in line[8:].split("|"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    if k in ("issues", "method_count"):
                        try:
                            result["summary"][k] = int(v)
                        except ValueError:
                            result["summary"][k] = 0
                    elif k == "max_severity":
                        result["summary"]["max_severity"] = v
    return result


def _looks_like_soft_404(resp: requests.Response, path: str) -> bool:
    if resp.status_code != 200:
        return False
    ctype = (resp.headers.get("Content-Type") or "").lower()
    body = (resp.text or "")[:4000].lower()
    if path.endswith((".sql", ".zip", ".env")) or ".env" in path:
        if "text/html" in ctype and ("<html" in body or "<!doctype" in body):
            return True
    if path.endswith("/.git/HEAD") or path.endswith(".git/HEAD"):
        return not body.startswith("ref:")
    if any(x in path for x in ("swagger", "openapi", "api-docs")):
        if (
            "swagger" in body
            or "openapi" in body
            or body.strip().startswith("{")
            or "paths" in body
        ):
            return False
        if "text/html" in ctype and "swagger" not in body and "openapi" not in body:
            return True
    return False


def run_sensitive_path_check(target: str, timeout: int = 8) -> str:
    """Low-rate GET probes for common sensitive files (no recursive brute force)."""
    host = _normalize_host(target)
    if not host:
        return "ERROR|No target host provided for sensitive path check."

    base = None
    err = None
    for url in _candidate_urls(host):
        resp, err = _http_get(url, allow_redirects=True, timeout=timeout)
        if resp is not None:
            p = urlparse(resp.url or url)
            base = f"{p.scheme}://{p.netloc}"
            break
    if not base:
        return f"ERROR|Could not reach target for path check: {err or 'unknown'}"

    lines = [f"META|base={base}"]
    issue_count = 0
    max_rank = 0
    rank = {"Info": 0, "Low": 1, "Medium": 2, "High": 3, "Critical": 4}
    max_sev = "Info"
    exposed = 0

    def bump(sev: str) -> None:
        nonlocal issue_count, max_rank, max_sev
        issue_count += 1
        if rank.get(sev, 0) > max_rank:
            max_rank = rank[sev]
            max_sev = sev

    for path, severity, category in SENSITIVE_PATHS:
        url = base.rstrip("/") + path
        resp, perr = _http_request("GET", url, timeout=timeout, allow_redirects=False)
        if resp is None:
            lines.append(f"PATH|{path}|error={perr}")
            continue
        status = resp.status_code
        size = len(resp.content or b"")
        if status == 200 and not _looks_like_soft_404(resp, path):
            exposed += 1
            snippet = re.sub(r"\s+", " ", (resp.text or "")[:120])
            lines.append(
                f"EXPOSED|{severity}|{category}|{path}|status={status}|size={size}|snippet={snippet}"
            )
            bump("Info" if severity == "info" else severity.capitalize())
        else:
            lines.append(f"PATH|{path}|status={status}|size={size}")

    lines.append(f"SUMMARY|exposed={exposed}|issues={issue_count}|max_severity={max_sev}")
    return "\n".join(lines)


def parse_sensitive_path_report(raw: str) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "base": None,
        "exposed": [],
        "summary": {"exposed": 0, "issues": 0, "max_severity": "Info"},
        "error": None,
    }
    if not raw or not str(raw).strip():
        result["error"] = "No sensitive path data."
        return result
    for line in str(raw).splitlines():
        line = line.strip()
        if line.startswith("ERROR|"):
            result["error"] = line[6:]
        elif line.startswith("META|"):
            for part in line[5:].split("|"):
                if part.startswith("base="):
                    result["base"] = part[5:]
        elif line.startswith("EXPOSED|"):
            parts = line[8:].split("|")
            item = {
                "severity": "",
                "category": "",
                "path": "",
                "status": "",
                "size": "",
                "snippet": "",
            }
            if len(parts) >= 3:
                item["severity"] = parts[0]
                item["category"] = parts[1]
                item["path"] = parts[2]
            for part in parts[3:]:
                if "=" in part:
                    k, v = part.split("=", 1)
                    if k in item:
                        item[k] = v
            result["exposed"].append(item)
        elif line.startswith("SUMMARY|"):
            for part in line[8:].split("|"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    if k in ("exposed", "issues"):
                        try:
                            result["summary"][k] = int(v)
                        except ValueError:
                            result["summary"][k] = 0
                    elif k == "max_severity":
                        result["summary"]["max_severity"] = v
    return result


def run_openapi_discovery_check(target: str, timeout: int = 8) -> str:
    """Discover publicly exposed OpenAPI/Swagger/GraphQL docs (GET only)."""
    host = _normalize_host(target)
    if not host:
        return "ERROR|No target host provided for OpenAPI discovery."

    base = None
    err = None
    for url in _candidate_urls(host):
        resp, err = _http_get(url, allow_redirects=True, timeout=timeout)
        if resp is not None:
            p = urlparse(resp.url or url)
            base = f"{p.scheme}://{p.netloc}"
            break
    if not base:
        return f"ERROR|Could not reach target for OpenAPI discovery: {err or 'unknown'}"

    lines = [f"META|base={base}"]
    found = 0
    for path in OPENAPI_PATHS:
        url = base.rstrip("/") + path
        resp, perr = _http_request("GET", url, timeout=timeout, allow_redirects=False)
        if resp is None:
            lines.append(f"PATH|{path}|error={perr}")
            continue
        status = resp.status_code
        body = (resp.text or "")[:2000]
        body_l = body.lower()
        interesting = False
        kind = "doc"
        if status == 200 and not _looks_like_soft_404(resp, path):
            if "graphql" in path:
                interesting = True
                kind = "graphql"
            elif any(
                x in body_l
                for x in ("swagger", "openapi", '"paths"', "openapi:", "swagger-ui", "redoc")
            ) or body.strip().startswith("{"):
                interesting = True
                kind = "openapi"
            elif path in ("/docs", "/redoc", "/swagger-ui.html", "/swagger-ui/"):
                if "swagger" in body_l or "redoc" in body_l or "openapi" in body_l:
                    interesting = True
                    kind = "ui"

        if interesting:
            found += 1
            lines.append(
                f"FOUND|{kind}|{path}|status={status}|size={len(resp.content or b'')}"
            )
        else:
            lines.append(f"PATH|{path}|status={status}")

    sev = "Medium" if found else "Info"
    if found:
        lines.append(
            f"FINDING|{sev}|API documentation exposed|"
            f"{found} OpenAPI/Swagger/GraphQL surface path(s) reachable without auth"
        )
    lines.append(f"SUMMARY|found={found}|max_severity={sev}")
    return "\n".join(lines)


def parse_openapi_discovery_report(raw: str) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "base": None,
        "found": [],
        "findings": [],
        "summary": {"found": 0, "max_severity": "Info"},
        "error": None,
    }
    if not raw or not str(raw).strip():
        result["error"] = "No OpenAPI discovery data."
        return result
    for line in str(raw).splitlines():
        line = line.strip()
        if line.startswith("ERROR|"):
            result["error"] = line[6:]
        elif line.startswith("META|"):
            for part in line[5:].split("|"):
                if part.startswith("base="):
                    result["base"] = part[5:]
        elif line.startswith("FOUND|"):
            parts = line[6:].split("|")
            item = {"kind": "", "path": "", "status": "", "size": ""}
            if len(parts) >= 2:
                item["kind"] = parts[0]
                item["path"] = parts[1]
            for part in parts[2:]:
                if "=" in part:
                    k, v = part.split("=", 1)
                    if k in item:
                        item[k] = v
            result["found"].append(item)
        elif line.startswith("FINDING|"):
            parts = line[8:].split("|", 2)
            if len(parts) >= 3:
                result["findings"].append(
                    {"severity": parts[0], "title": parts[1], "detail": parts[2]}
                )
        elif line.startswith("SUMMARY|"):
            for part in line[8:].split("|"):
                if "=" in part:
                    k, v = part.split("=", 1)
                    if k == "found":
                        try:
                            result["summary"]["found"] = int(v)
                        except ValueError:
                            result["summary"]["found"] = 0
                    elif k == "max_severity":
                        result["summary"]["max_severity"] = v
    return result


def run_all_passive_web_checks(target: str, cancel_event=None) -> Dict[str, str]:
    """Run Phase-1 passive/safe-active checks; returns scan_results key → report text."""
    out: Dict[str, str] = {}
    checks = [
        ("Cookie Security Audit", run_cookie_security_check),
        ("CORS Misconfiguration Check", run_cors_misconfig_check),
        ("HTTP Methods Inventory", run_http_methods_check),
        ("Sensitive Path Exposure", run_sensitive_path_check),
        ("OpenAPI Discovery", run_openapi_discovery_check),
    ]
    for key, fn in checks:
        if cancel_event is not None and cancel_event.is_set():
            break
        try:
            out[key] = fn(target)
        except Exception as exc:  # noqa: BLE001
            out[key] = f"ERROR|{key} failed: {exc}"
    return out
