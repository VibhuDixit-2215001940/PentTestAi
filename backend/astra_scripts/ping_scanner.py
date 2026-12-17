"""Ping-only / host-alive discovery scan (nmap -sn)."""
import os
import re
import sys
import html
import logging
import datetime
import subprocess
import platform

CREATE_NO_WINDOW = 0x08000000 if platform.system() == "Windows" else 0

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)


def _run_nmap_ping(target, cancel_event=None):
    """Run nmap -sn and return (raw_stdout, alive_hosts)."""
    cmd = f"nmap -sn -T4 --host-timeout 2m --min-rate 1000 {target}"
    logging.info("Ping scan command: %s", cmd)
    alive = []
    raw = ""
    try:
        process = subprocess.Popen(
            cmd,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            creationflags=CREATE_NO_WINDOW,
        )
        ip_pattern = r"Nmap scan report for (?:.*\()?(?P<ip>\d+\.\d+\.\d+\.\d+)\)?"
        while True:
            if cancel_event and cancel_event.is_set():
                process.terminate()
                return raw, []
            try:
                stdout_data, stderr_data = process.communicate(timeout=2)
                raw = (stdout_data or "") + (("\n" + stderr_data) if stderr_data else "")
                for line in (stdout_data or "").splitlines():
                    match = re.search(ip_pattern, line)
                    if match:
                        alive.append(match.group("ip"))
                break
            except subprocess.TimeoutExpired:
                continue
            except Exception as e:
                logging.error("Ping scan pipe error: %s", e)
                process.terminate()
                break
    except Exception as e:
        logging.error("Ping scan failed: %s", e)
        raw = f"Error: {e}"
    # de-dupe preserving order
    seen = set()
    uniq = []
    for ip in alive:
        if ip not in seen:
            seen.add(ip)
            uniq.append(ip)
    return raw, uniq


def _latency_map(raw_output):
    """Map IP -> latency seconds from nmap -sn text."""
    out = {}
    blocks = re.split(r"Nmap scan report for ", raw_output or "")
    for block in blocks[1:]:
        ip_m = re.search(r"(?:.*\()?(\d+\.\d+\.\d+\.\d+)\)?", block)
        lat_m = re.search(r"Host is up \(([\d.]+)s latency\)", block)
        if ip_m:
            out[ip_m.group(1)] = lat_m.group(1) if lat_m else "—"
    return out


def Ping_generate_report(scan_results, resource_path=None):
    """Build a compact HTML report for ping-only results."""
    target = html.escape(str(scan_results.get("Target", "—")))
    scan_date = html.escape(str(scan_results.get("Scan Date", "—")))
    hosts = scan_results.get("Alive Hosts") or []
    raw = scan_results.get("Nmap - Host Discovery", "") or ""
    latencies = _latency_map(raw)

    rows = ""
    for ip in hosts:
        lat = html.escape(str(latencies.get(ip, "—")))
        rows += (
            f"<tr>"
            f"<td style='padding:10px 12px;border:1px solid #ddd;'>{html.escape(ip)}</td>"
            f"<td style='padding:10px 12px;border:1px solid #ddd;color:#047857;font-weight:700;'>Up</td>"
            f"<td style='padding:10px 12px;border:1px solid #ddd;'>{lat}s</td>"
            f"</tr>"
        )
    if not rows:
        rows = (
            "<tr><td colspan='3' style='padding:14px;border:1px solid #ddd;color:#66706a;'>"
            "No hosts responded to ping for this target."
            "</td></tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Ping Only Scan Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; color: #152018; }}
    .container {{ max-width: 900px; margin: auto; background: #fff; padding: 24px; border-radius: 8px;
                  box-shadow: 0 0 10px rgba(0,0,0,0.08); }}
    h1 {{ font-size: 36px; margin: 0 0 8px; }}
    h2 {{ margin-top: 28px; }}
    .meta {{ color: #555; margin-bottom: 18px; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; }}
    th {{ background: #333; color: #fff; padding: 10px 12px; text-align: left; }}
    .note {{ margin-top: 12px; padding: 12px; background: #e8f5e9; border-left: 4px solid #2e7d32; border-radius: 6px; }}
    .footer {{ margin-top: 28px; padding: 12px; background: #333; color: #fff; border-radius: 6px; text-align: center; font-size: 13px; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>Ping Only Scan Report</h1>
    <div class="meta">
      <p><strong>Scan Date:</strong> {scan_date}</p>
      <p><strong>Target:</strong> {target}</p>
      <p><strong>Alive hosts:</strong> {len(hosts)}</p>
    </div>

    <h2>Summary</h2>
    <p>This ping-only assessment, prepared by <strong>PentestAI</strong>, checks which hosts on the
       target respond to ICMP / host-discovery probes. It does not perform port or vulnerability scanning.</p>

    <h2>Severity Breakdown</h2>
    <table>
      <tr><th>Finding</th><th>Count</th></tr>
      <tr><td>Alive hosts discovered</td><td>{len(hosts)}</td></tr>
      <tr><td>Critical / High / Medium / Low findings</td><td>0 (discovery only)</td></tr>
    </table>

    <h2>Active Hosts Discovery</h2>
    <table>
      <thead><tr><th>IP Address</th><th>Status</th><th>Latency</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
    <div class="note">
      <strong>Note:</strong> Alive hosts are candidates for deeper Network or Endpoint scans.
      Hosts that do not reply may still exist if ICMP is blocked by a firewall.
    </div>

    <h2>Conclusion</h2>
    <p>{"Discovered " + str(len(hosts)) + " responding host(s) for " + target + ". Use Network Scan for service and CVE coverage on live assets."
       if hosts else
       "No hosts replied to ping for " + target + ". Verify the CIDR, VPN/LAN path, and that ICMP is allowed."}</p>

    <div class="footer">Generated by <strong>PentestAI</strong> · Ping Only discovery</div>
  </div>
</body>
</html>"""


def run_ping_scan(target="", ref="123", return_results=False, cancel_event=None):
    """Execute ping-only discovery and return (results_dict, html_report)."""
    logging.info("Starting Ping Only scan (ref: %s) target=%s", ref, target)
    if not target:
        err = {"error": "Target is required for Ping Only scan"}
        html = "<html><body><h1>Ping Only failed: target required</h1></body></html>"
        return (err, html) if return_results else err

    if cancel_event and cancel_event.is_set():
        return ({"error": "cancelled"}, "<p>Scan cancelled</p>")

    raw, alive = _run_nmap_ping(target, cancel_event=cancel_event)
    results = {
        "Target": target,
        "Scan Date": datetime.datetime.now().strftime("%d %B, %Y"),
        "Reference ID": str(ref),
        "Alive Hosts": alive,
        "Alive Host Count": len(alive),
        "Nmap - Host Discovery": raw,
        "Scan Type": "Ping Only",
    }
    html_report = Ping_generate_report(results)
    if return_results:
        return results, html_report
    return results
