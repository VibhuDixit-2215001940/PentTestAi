import requests
import re
import json
import textwrap
import html
import sys
import os
from functools import lru_cache
from jinja2 import Template

# Add current directory to sys.path to ensure local imports work regardless of execution context
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from .data import recommendation_mapping, alias_mapping
    from .mean import get_cwe_name
except (ImportError, ValueError):
    from data import recommendation_mapping, alias_mapping
    from mean import get_cwe_name

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(): pass

# Get the directory where the .exe or script is located
if getattr(sys, 'frozen', False):
    app_path = os.path.dirname(sys.executable)
else:
    path_in_sub = os.path.dirname(os.path.abspath(__file__))
    app_path = os.path.abspath(os.path.join(path_in_sub, ".."))

bin_path = os.path.join(app_path, 'bin')
redis_path = os.path.join(app_path, 'redis')
astra_scripts_path = os.path.join(app_path, 'astra_scripts')

def categorize_severity(severity_score):
    try:
        score = float(severity_score)
    except (ValueError, TypeError):
        score = 7.5
    if score >= 9.0:
        return "Critical Severity Vulnerabilities"
    elif score >= 7.0:
        return "High Severity Vulnerabilities"
    elif score >= 4.0:
        return "Medium Severity Vulnerabilities"
    else:
        return "Low Severity Vulnerabilities"

def extract_vulnerable_cves(raw_nmap_output):
    """
    Parses Nmap output to extract only CVEs that are marked as VULNERABLE.
    Splits the output into script blocks and checks for vulnerability status.
    """
    if not raw_nmap_output or raw_nmap_output.strip() in ["N.A.", ""]:
        return set()

    cves = set()
    lines = raw_nmap_output.splitlines()
    
    blocks = []
    current_block = []
    
    for line in lines:
        if line.startswith('|') or line.startswith('|_') or (line.startswith(' ') and current_block):
            current_block.append(line)
        else:
            if current_block:
                blocks.append(current_block)
                current_block = []
            stripped = line.strip()
            if stripped.startswith('|') or stripped.startswith('|_'):
                current_block.append(line)
                
    if current_block:
        blocks.append(current_block)

    if not blocks:
        blocks = [lines]

    for block in blocks:
        block_text = "\n".join(block)
        block_cves = re.findall(r"(CVE-\d{4}-\d+)", block_text)
        if not block_cves:
            continue
            
        block_lower = block_text.lower()
        is_vuln = False
        if "vulnerable" in block_lower:
            if "not vulnerable" not in block_lower and "not-vulnerable" not in block_lower:
                is_vuln = True
                
        if is_vuln:
            for cve in block_cves:
                cves.add(cve)
                
    return cves

def get_severity_table(scan_results):
    raw_data = scan_results.get("Network Mapper", "N.A.")
    severity_counts = {
        "Critical Severity Vulnerabilities": 0,
        "High Severity Vulnerabilities": 0,
        "Medium Severity Vulnerabilities": 0,
        "Low Severity Vulnerabilities": 0
    }
    total_vuln = 0
    if raw_data != "N.A." and raw_data.strip():
        # Do not parse CVEs if the target host resolution failed or Nmap scanned 0 hosts
        if not ("Failed to resolve" in raw_data or "0 hosts scanned" in raw_data or "0 IP addresses" in raw_data):
            cve_ids_found = extract_vulnerable_cves(raw_data)
            for cve_id in cve_ids_found:
                cve_data = get_cve_details(cve_id) or {}
                score = cve_data.get("cvss_score", "7.5")
                if score in ["N/A", "N.A.", ""]:
                    score = "7.5"
                category = categorize_severity(score)
                severity_counts[category] += 1
                total_vuln += 1

    table_html = """
    <h2>Severity Breakdown</h2>
    <table class="table">
        <tr>
            <th>Vulnerability Risk</th>
            <th>Unique Count</th>
        </tr>
    """
    for severity, count in severity_counts.items():
        table_html += f"<tr><td>{severity}</td><td>{count}</td></tr>"

    table_html += f"<tr><td><strong>Total Vulnerabilities</strong></td><td><strong>{total_vuln}</strong></td></tr>"
    table_html += "</table>"
    return table_html, total_vuln

def get_network_severity_table(scan_results):
    """
    Returns an HTML table summarizing UNIQUE *VULNERABLE* CVEs by severity.
    - Counts only CVEs inside 'VULNERABLE:' blocks
    - Ignores NOT VULNERABLE, errors, duplicates
    """

    raw_data = scan_results.get("Finding Out CVEs", "N.A.")

    severity_counts = {
        "Critical Severity Vulnerabilities": 0,
        "High Severity Vulnerabilities": 0,
        "Medium Severity Vulnerabilities": 0,
        "Low Severity Vulnerabilities": 0,
    }

    total_vuln = 0
    vulnerable_block = False
    unique_cves = set()

    if raw_data != "N.A." and raw_data.strip():

        for line in raw_data.splitlines():

            # 🔹 Start of vulnerable block
            if "VULNERABLE:" in line:
                vulnerable_block = True
                continue

            # 🔹 Stop counting if NOT vulnerable
            if "NOT VULNERABLE" in line:
                vulnerable_block = False
                continue

            # 🔹 Extract CVE only inside vulnerable block
            if vulnerable_block:
                match = re.search(r"(CVE-\d{4}-\d+)", line)
                if match:
                    cve_id = match.group(1)

                    # avoid duplicate CVE count
                    if cve_id not in unique_cves:
                        unique_cves.add(cve_id)

                        # severity score (if present in same line)
                        score_match = re.search(r"(CVE-\d{4}-\d+)\s+([\d.]+)", line)
                        score = score_match.group(2) if score_match else None

                        category = categorize_severity(score)
                        severity_counts[category] += 1
                        total_vuln += 1

    # 🔽 Build HTML table
    table_html = """
    <h2>Severity Breakdown (Vulnerable CVEs Only)</h2>
    <table class="table" border="1" cellspacing="0" cellpadding="5">
        <tr>
            <th>Vulnerability Risk</th>
            <th>Unique Count</th>
        </tr>
    """

    for severity, count in severity_counts.items():
        table_html += f"<tr><td>{severity}</td><td>{count}</td></tr>"

    table_html += f"""
        <tr>
            <td><strong>Total Vulnerabilities</strong></td>
            <td><strong>{total_vuln}</strong></td>
        </tr>
    </table>
    """

    return table_html, total_vuln

def generate_recommendation(description, html_output=False):
    """Extracts keywords from description and provides a relevant recommendation."""
    description = description.lower()
 
    # Replace aliases with full keyword terms
    for alias, full_form in alias_mapping.items():
        if alias in description:
            description = description.replace(alias, full_form.lower())
 
    extracted_recommendations = []
 
    for keyword, rec in recommendation_mapping.items():
        if keyword.lower() in description:
            if isinstance(rec, list):
                extracted_recommendations.extend(rec)
            else:
                extracted_recommendations.append(rec)
 
    if extracted_recommendations:
        if html_output:
            return "<br><br>".join(f"• {r}" for r in set(extracted_recommendations))
        else:
            return "\n".join(f"- {r}" for r in set(extracted_recommendations))
 
    return "No specific recommendation available. Follow security best practices."

def format_asset_results(scan_results, premium_user=True):
    """Formats 'Asset Finder' results into a premium UI grid."""
    
    raw_data = scan_results.get("Asset Finder", "N.A.")
    if raw_data == "N.A." or not raw_data.strip():
        return "<p><b>No asset data available</b></p>"

    assets = raw_data.strip().split("\n")
    unique_assets = sorted(set(asset.strip() for asset in assets if asset.strip()))
    grid_html = """
    <style>
             /* Vulnerability UI Styles */
        .cve-tables-wrap {
            margin-top: 15px;
            margin-bottom: 15px;
            font-family: Arial, sans-serif;
        }
        .epss-title {
            font-size: 14px;
            font-weight: bold;
            text-transform: uppercase;
            margin-bottom: 8px;
            color: #000;
            letter-spacing: 0.5px;
        }
        .epss-card {
            background: #ffffff;
            border: 1px solid #dcdcdc;
            border-radius: 8px;
            padding: 15px 25px;
            margin-bottom: 25px;
            display: flex;
            justify-content: space-between;
        }
        .epss-card div {
            text-align: left;
        }
        .epss-card .lbl {
            display: block;
            font-size: 10px;
            color: #777;
            text-transform: uppercase;
            margin-bottom: 5px;
        }
        .epss-card .val {
            display: block;
            font-size: 16px;
            font-weight: bold;
            color: #000;
        }
        .report-table-cve {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
            font-size: 12px;
        }
        .report-table-cve th, .report-table-cve td {
            border: 1px solid #000;
            padding: 8px;
            text-align: left;
            background-color: #fff;
            color: #000 !important;
        }
        .report-table-cve th {
            background-color: #e8e8e8;
            font-weight: bold;
        }
        .cvss-score-visual {
            background-color: #fbf8f1;
            border: 1px solid #e5e0d8;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 15px;
            display: flex;
            gap: 10px;
            align-items: stretch;
        }
        .cvss-chart-box {
            background-color: #ffffff;
            border: 1px solid #dcdcdc;
            border-radius: 4px;
            flex: 1 1 0; /* Forces all cards to have exactly the same width */
            display: flex;
            flex-direction: column;
            padding: 10px 5px 25px 5px;
            position: relative;
        }
        .cvss-chart-box.wide {
            flex: 1.8 1 0; /* Takes ~1.8x the width to accommodate 8 bars nicely */
        }
        .cvss-chart-title {
            text-align: center;
            font-size: 11px;
            font-weight: bold;
            color: #333;
            margin-bottom: 10px;
        }
        .cvss-grid-area {
            position: relative;
            height: 100px;
            border-left: 1px solid #ccc;
            border-bottom: 1px solid #ccc;
            margin-left: 20px;
            margin-right: 5px;
            margin-top: 12px;
            display: flex;
            align-items: flex-end;
            justify-content: center;
            gap: 2px;
        }
        .cvss-grid-area::before {
            content: "";
            position: absolute;
            top: -10px;
            left: -1px;
            width: 1px;
            height: 10px;
            background-color: #ccc;
        }
        .y-axis-labels {
            position: absolute;
            left: -18px;
            top: 0;
            bottom: 0;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            font-size: 9px;
            color: #666;
            transform: translateY(4px);
        }
        .y-axis-labels span {
            line-height: 0;
        }
        .y-axis-labels-string {
            position: absolute;
            left: -15px;
            top: 0;
            bottom: 0;
            width: 10px;
        }
        .y-axis-labels-string span {
            position: absolute;
            font-size: 9px;
            color: #666;
            line-height: 0;
            transform: translateY(4px);
        }
        .grid-line {
            position: absolute;
            left: 0;
            right: 0;
            height: 1px;
            background-color: #eee;
            z-index: 0;
        }
        .cvss-bar-wrapper {
            position: relative;
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: flex-end;
            flex: 1 1 0;
            max-width: 28px; /* Standard size, shrinks if needed */
            z-index: 1;
        }
        .cvss-bar-fill {
            width: 100%;
            display: flex;
            justify-content: center;
            align-items: flex-start;
            padding-top: 4px;
            color: #fff;
            font-size: 9px;
            font-weight: bold;
            border-radius: 2px 2px 0 0;
        }
        .cvss-bar-fill.green { background-color: #4caf50; }
        .cvss-bar-fill.blue { background-color: #42a5f5; }
        .cvss-bar-fill.grey { background-color: #b0bec5; }
        .x-axis-label {
            position: absolute;
            bottom: -20px;
            font-size: 9px;
            color: #555;
            width: 30px;
            left: 50%;
            transform: translateX(-50%);
            text-align: center;
        }
        .cvss-summary-text-box {
            flex: 1.5;
            padding-left: 15px;
            font-size: 11px;
            color: #333;
            line-height: 1.4;
            border-left: 1px solid #e5e0d8;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        .cvss-summary-text-box p {
            margin: 0 0 6px 0;
            padding: 0;
        }
    </style>
    <script>
    function showAllAssets() {
        var btn = document.getElementById('show-more-btn');
        if(btn) btn.style.display = 'none';
        var hidden = document.getElementsByClassName('hidden-row');
        for(var i=0; i<hidden.length; i++) {
            hidden[i].style.display = 'inline-block';
        }
    }
    </script>
    <div class="asset-grid">
    """
    for i, asset in enumerate(unique_assets):
        # Infer icons
        icon = "🌍"
        if "api" in asset: icon = "🔧"
        elif "admin" in asset: icon = "🔐"
        elif "support" in asset: icon = "📞"
        elif "intranet" in asset: icon = "💼"
        
        if premium_user or i < 3:
            asset_html = f'<a href="https://{asset}" target="_blank">{asset}</a>'
        else:
            asset_html = '<span class="hidden-subdomain">Subdomain Hidden</span>'

        # Interaction Logic
        if i == 10:
            remaining = len(unique_assets) - 11
            grid_html += f"""
            <div id="show-more-btn" class="asset-card" style="background-color:#eee;color:#777;cursor:pointer;" onclick="showAllAssets()">
                <span class="icon">➕</span> <strong>+ {remaining} more subdomains</strong>
            </div>
            """

        style = ""
        cls = "asset-card"
        if i >= 10:
            style = 'style="display:none;"'
            cls += " hidden-row"

        grid_html += f"""
        <div class="{cls}" {style}>
            <span class="icon">{icon}</span> {asset_html}
        </div>
        """

    grid_html += "</div>"

    if not premium_user:
        grid_html += "<p style='color:red;font-weight:bold;margin-top:10px;'>🔒 Upgrade to premium to view all subdomains.</p>"

    return grid_html


#@lru_cache(maxsize=1000)
def get_cve_details(cve_id):
    """Fetches CVE description, recommendations, and extra details from NIST NVD API."""
    import time
    api_key = "75193253-8f4b-4651-a2eb-b954ec0a4f57"
    api_url = f"https://services.nvd.nist.gov/rest/json/cves/2.0?cveId={cve_id}"
    headers = {"apiKey": api_key}
 
    try:
        data = None
        for attempt in range(4):
            response = requests.get(api_url, headers=headers, timeout=10)
            if response.status_code in [403, 429]:
                time.sleep(3)
                continue
            response.raise_for_status()
            data = response.json()
            break
            
        if not data:
            raise requests.exceptions.RequestException("Rate limit hit repeatedly.")
 
        result = {
            "description": "No description available",
            "remediation": "No recommendations available",
            "cwe_id": "N/A",
            "cvss_vector": "N/A",
            "cvss_score": "N/A",
            "published": "N/A",
            "last_modified": "N/A",
            "references": [],
            "remediation_links": [],
            "raw_nvd_data": {}
        }
 
        if "vulnerabilities" in data and len(data["vulnerabilities"]) > 0:
            item = data["vulnerabilities"][0]
            cve_info = item.get("cve", {})
            
            # Basic info
            result["published"] = cve_info.get("published", "N/A")
            result["last_modified"] = cve_info.get("lastModified", "N/A")
            result["source_identifier"] = cve_info.get("sourceIdentifier", "N/A")
            
            # CWE ID
            weaknesses = cve_info.get("weaknesses", [])
            if weaknesses:
                weak_desc = weaknesses[0].get("description", [])
                if weak_desc:
                    result["cwe_id"] = weak_desc[0].get("value", "N/A")
            
            # CVSS Score and Vector
            metrics = cve_info.get("metrics", {})
            metric_data = None
            metric_item = None
            for version in ["cvssMetricV31", "cvssMetricV30", "cvssMetricV2"]:
                if version in metrics and metrics[version]:
                    metric_item = metrics[version][0]
                    metric_data = metric_item.get("cvssData", {})
                    break
            
            if metric_data:
                result["cvss_score"] = metric_data.get("baseScore", "N/A")
                result["cvss_vector"] = metric_data.get("vectorString", "N/A")
                result["impact_score"] = metric_item.get("impactScore", 0) if metric_item else 0
                result["exploit_score"] = metric_item.get("exploitabilityScore", 0) if metric_item else 0
            
            # References & Remediation links
            references = cve_info.get("references", [])
            for ref in references:
                url = ref.get("url")
                tags = ref.get("tags", [])
                if url:
                    result["references"].append(url)
                    if tags and any(tag.lower() in ['patch', 'mitigation', 'vendor advisory'] for tag in tags):
                        result["remediation_links"].append(url)
            
            # Description
            descriptions = cve_info.get("descriptions", [])
            if descriptions:
                raw_description = descriptions[0].get("value", "No description available")
                # Escape content before adding HTML tags
                escaped_desc = html.escape(raw_description)
                result["description"] = "<br>".join(textwrap.wrap(escaped_desc, width=80))
                
                # Also try generating recommendations from keywords
                result["remediation"] = generate_recommendation(raw_description)
 
            # Store the complete raw CVE data for future use
            result["raw_nvd_data"] = cve_info
 
        return result
 
    except requests.exceptions.RequestException as e:
        return {"description": f"Error fetching CVE data: {e}", "remediation": "Error fetching recommendations"}

#@lru_cache(maxsize=500)
def get_epss_score(cve_id):
    """Fetches EPSS score and percentile from FIRST API."""
    api_url = f"https://api.first.org/data/v1/epss?cve={cve_id}"
    try:
        response = requests.get(api_url, timeout=10)
        response.raise_for_status()
        data = response.json()
        if "data" in data and len(data["data"]) > 0:
            epss_data = data["data"][0]
            return {
                "epss": epss_data.get("epss", "N/A"),
                "percentile": epss_data.get("percentile", "N/A"),
                "date": epss_data.get("date", "N/A"),
                "version": data.get("version", "N/A")
            }
    except Exception:
        pass
    return {"epss": "N/A", "percentile": "N/A", "date": "N/A", "version": "N/A"}

def generate_cvss_visual_html(vector_string, base_score, impact_score, exploit_score, epss_val):
    """Generates the CVSS bar chart HTML block dynamically to match the design."""
    if not vector_string or vector_string == "N/A":
        return ""
    
    parts = vector_string.split('/')
    metrics = {}
    for p in parts:
        if ':' in p and 'CVSS' not in p:
            k, v = p.split(':', 1)
            metrics[k] = v
            
    def get_color(val):
        if val in ['H', 'C']: return 'green'
        elif val in ['M']: return 'green'
        elif val in ['L', 'R']: return 'blue'
        else: return 'grey'

    try: base = float(base_score)
    except: base = 0.0
    try: impact = float(impact_score)
    except: impact = 0.0
    try: exploit = float(exploit_score)
    except: exploit = 0.0
    try: epss = float(epss_val)
    except: epss = 0.0

    if base > 8.5: threat = 8
    elif base > 6.5: threat = 6
    elif base > 4.5: threat = 4
    elif base > 1.0: threat = 1
    else: threat = 0

    sri_score = round((base * 0.4) + (epss * 10 * 0.4) + (threat * 0.2), 1)

    val_map = {'H': 2, 'C': 2, 'L': 1, 'M': 1, 'R': 1, 'N': 0, 'U': 0}
    temporal = val_map.get(metrics.get('AV', ''), 0) + val_map.get(metrics.get('AC', ''), 0)
    environmental = val_map.get(metrics.get('PR', ''), 0) + val_map.get(metrics.get('UI', ''), 0) + val_map.get(metrics.get('S', ''), 0)
    modified_impact = val_map.get(metrics.get('C', ''), 0) + val_map.get(metrics.get('I', ''), 0) + val_map.get(metrics.get('A', ''), 0)

    def render_chart(title, bars, chart_type="numeric"):
        grid_html = ""
        if chart_type == "numeric":
            for i in [100, 80, 60, 40, 20, 0]:
                grid_html += f'<div class="grid-line" style="bottom: {i}%;"></div>'
            y_labels = '<div class="y-axis-labels"><span>10</span><span>8</span><span>6</span><span>4</span><span>2</span><span>0</span></div>'
        else:
            for i in [100, 75, 50, 25, 0]:
                grid_html += f'<div class="grid-line" style="bottom: {i}%;"></div>'
            y_labels = '''<div class="y-axis-labels-string">
                <span style="bottom: 100%;">H</span>
                <span style="bottom: 50%;">L</span>
                <span style="bottom: 25%;">N</span>
                <span style="bottom: 0%;">U</span>
            </div>'''
        
        bars_html = ""
        for label, val, color in bars:
            if chart_type == "numeric":
                height_pct = min(100, max(5, int(float(val) * 10))) if isinstance(val, (int, float)) else 5
                display_val = str(val)
            else:
                if val in ['H', 'C']:
                    height_pct = 100
                    display_val = val
                elif val in ['M', 'L', 'R']:
                    height_pct = 50
                    display_val = val
                elif val in ['N']:
                    height_pct = 25
                    display_val = 'N'
                elif val in ['U']:
                    height_pct = 5
                    display_val = 'U'
                else:
                    height_pct = 5
                    display_val = str(val)

            bars_html += f'''
            <div class="cvss-bar-wrapper">
                <div class="cvss-bar-fill {color}" style="height: {height_pct}%;">
                    {display_val}
                </div>
                <div class="x-axis-label">{label}</div>
            </div>'''
            
        box_class = "cvss-chart-box wide" if chart_type == "string" else "cvss-chart-box"
        return f'''
        <div class="{box_class}">
            <div class="cvss-chart-title">{title}</div>
            <div class="cvss-grid-area">
                {grid_html}
                {y_labels}
                {bars_html}
            </div>
        </div>'''

    chart1 = render_chart("Base Scores", [("Base", base, "green"), ("Impact", impact, "green"), ("SRI", sri_score, "green")])
    chart2 = render_chart("Impact Score", [("Impact", impact, "blue")])
    chart3 = render_chart("SRI Score", [("SRI", sri_score, "grey")])
    
    order = ['AC', 'PR', 'UI', 'C', 'I', 'A', 'AV', 'S']
    string_bars = [(k, metrics.get(k, 'N'), get_color(metrics.get(k, 'N'))) for k in order]
    chart4 = render_chart("CVSS String", string_bars, chart_type="string")
    chart5 = render_chart("Overall", [("Overall", base, "green")])
    
    return f'''
    <div class="cvss-score-visual">
        {chart1}{chart2}{chart3}{chart4}{chart5}
        <div class="cvss-summary-text-box">
            <p><strong>CVSS Base Score: {base}</strong></p>
            <p>Impact Subscore: {impact}</p>
            <p style="margin-bottom: 10px;">Exploitability Subscore: {exploit}</p>
            
            <p><strong>CVSS Temporal Score: {temporal}</strong></p>
            
            <p style="margin-top: 10px;">CVSS Environmental Score: {environmental}</p>
            <p style="margin-bottom: 10px;">Modified Impact Subscore: {modified_impact}</p>
            
            <p><strong>Overall CVSS Score: {base}</strong></p>
        </div>
    </div>'''

def format_vuln_results(scan_results, premium_user=True):
    """Formats CVE scan results into HTML. Hides details if user is not premium."""
    
    try:
        if not isinstance(scan_results, dict):
            return "<p>Error: Invalid scan results format</p>"

        raw_data = scan_results.get("Network Mapper", "N.A.")
        if not raw_data or raw_data.strip() in ["N.A.", ""]:
            return "<h2>Vulnerability Scan Results</h2><p><b>No vulnerabilities found.</b></p>"

        # Do not parse CVEs if the target host resolution failed or Nmap scanned 0 hosts
        if "Failed to resolve" in raw_data or "0 hosts scanned" in raw_data or "0 IP addresses" in raw_data:
            return "<h2>Vulnerability Scan Results</h2><p><b>No vulnerabilities found.</b></p>"

        # Extract CVE IDs from raw nmap data
        cve_ids_found = extract_vulnerable_cves(raw_data)
        if not cve_ids_found:
            return "<h2>Vulnerability Scan Results</h2><p><b>No vulnerabilities found.</b></p>"
            
        cve_entries = []
        for cve_id in cve_ids_found:
            cve_data = get_cve_details(cve_id) or {}
            score = cve_data.get("cvss_score", "N.A.")
            if score == "N/A": score = "7.5"
            cve_entries.append((cve_id, score, f"https://cve.mitre.org/cgi-bin/cvename.cgi?name={cve_id}"))

        severity_colors = {
            "Critical Severity Vulnerabilities": "#ff4c4c",
            "High Severity Vulnerabilities": "#ff944c",
            "Medium Severity Vulnerabilities": "#ffd700",
            "Low Severity Vulnerabilities": "#90ee90"
        }

        report_parts = ["<h2>Vulnerability Scan Results</h2>"]

        if not premium_user:
            # 🔒 Free user view
            report_parts.append(f"<p><strong>Total Vulnerabilities Detected:</strong> {len(cve_entries)}</p>")
            for _ in cve_entries:
                report_parts.append("""
                <div style="border-left: 5px solid #ccc; padding: 10px; margin-bottom: 10px; background: #f9f9f9;">
                    <h3 style="color: #999;">CVE-XXXX-XXXX <span style="color: #999;">(Severity: --)</span></h3>
                    <p><strong>Description:</strong> <span style="color: #bbb;">[Premium Content Hidden]</span></p>
                </div>
                """)
            return ''.join(report_parts)

        # 🔓 Premium view
        # 🔢 Severity priority (Enterprise standard)
        SEVERITY_PRIORITY = {
            "Critical": 4,
            "High": 3,
            "Medium": 2,
            "Low": 1,
            "Unknown": 0
        }

        def get_score_val(sc):
            try: return float(sc)
            except: return 0.0

        # 🔽 Sort CVEs: Severity → CVSS score
        cve_entries = sorted(
            cve_entries,
            key=lambda x: (
                SEVERITY_PRIORITY.get(categorize_severity(x[1]).split()[0], 0),
                get_score_val(x[1])
            ),
            reverse=True
        )

        for cve_id, score, link in cve_entries:
            severity_category = categorize_severity(score)
            color = severity_colors.get(severity_category, "#ffffff")

            cve_data = get_cve_details(cve_id) or {}
            description = cve_data.get("description", "No description available")
            remediation = cve_data.get("remediation", "No remediation available")
            epss = get_epss_score(cve_id)
            cvss_visual_block = generate_cvss_visual_html(
                cve_data.get('cvss_vector', 'N/A'),
                cve_data.get('cvss_score', 0),
                cve_data.get('impact_score', 0),
                cve_data.get('exploit_score', 0),
                epss.get('epss', 0)
            )

            # Parse remediation
            remediation_html = "<p>No remediation available</p>"
            if isinstance(remediation, list):
                remediation_html = "<ul>" + "".join(f"<li>{r.lstrip('- ').strip()}</li>" for r in remediation) + "</ul>"
            elif isinstance(remediation, str):
                remediation_points = [r.strip() for r in remediation.split("\n") if r.strip()]
                if remediation_points:
                    remediation_html = "<ul>" + "".join(f"<li>{r.lstrip('- ').strip()}</li>" for r in remediation_points) + "</ul>"

            # References
            refs = cve_data.get('references', [])
            references_html = ""
            if refs:
                safe_id = cve_id.replace('-', '_')
                references_html = "<ul>"
                for i, rlink in enumerate(refs):
                    display_style = "list-item" if i < 5 else "none"
                    class_attr = f"class='ref-item-{safe_id}'" if i >= 5 else ""
                    references_html += f"<li {class_attr} style='display: {display_style};'><a href='{rlink}' target='_blank'>{rlink}</a></li>"
                if len(refs) > 5:
                    references_html += f'<a href="javascript:void(0)" onclick="var items=document.querySelectorAll(\'.ref-item-{safe_id}\');var isHidden=items[0].style.display===\'none\';items.forEach(function(item){{item.style.display=isHidden?\'list-item\':\'none\';}});this.innerText=isHidden?\'Show less\':\'Show all ({len(refs)})\';" style="cursor:pointer;color:#007bff;font-size:0.9em;font-weight:bold;">Show all ({len(refs)})</a>'
                references_html += "</ul>"

            report_parts.append(f"""
            <div style="border-left: 5px solid {color}; padding: 10px; margin-bottom: 10px;">
                <h3><a href='{link}' target='_blank' style='color: {color};'>{cve_id}</a> <span style='color: {color};'>(Severity: {score})</span></h3>
                <div class="cve-tables-wrap">
                    <div class="epss-title">EPSS [EXPLOIT PREDICTION SCORING SYSTEM]</div>
                    <div class="epss-card">
                        <div><span class="lbl">EPSS VERSION</span><span class="val">{epss.get('version','N/A')}</span></div>
                        <div><span class="lbl">EPSS SCORE</span><span class="val">{epss.get('epss','N/A')}</span></div>
                        <div><span class="lbl">EPSS %</span><span class="val">{epss.get('percentile','N/A')}</span></div>
                        <div><span class="lbl">DATE OF PUBLISH</span><span class="val">{epss.get('date','N/A')}</span></div>
                    </div>
                    <div class="epss-title">CVE DETAILS</div>
                    <table class="report-table-cve">
                        <thead><tr><th>CVE published</th><th>CWE ID</th><th>CWE meaning</th><th>CVSS vector string</th><th>References</th><th>Modified date</th></tr></thead>
                        <tbody><tr>
                            <td>{str(cve_data.get('published','N/A')).split('T')[0]}</td>
                            <td>{cve_data.get('cwe_id','N/A')}</td>
                            <td>{get_cwe_name(cve_data.get('cwe_id','N/A'))}</td>
                            <td>{cve_data.get('cvss_vector','N/A')}</td>
                            <td>{cve_data.get('source_identifier','N/A')}</td>
                            <td>{str(cve_data.get('last_modified','N/A')).split('T')[0]}</td>
                        </tr></tbody>
                    </table>
                    {cvss_visual_block}
                </div>
                <p><strong>Description:</strong> {description}</p>
                <p><strong>Remediation:</strong></p>{remediation_html}
                {f"<p><strong>References:</strong></p>{references_html}" if references_html else ""}
            </div>
            """)

        return ''.join(report_parts)

    except Exception as e:
        print(f"Unexpected error in format_vuln_results: {e}")
        return "<p>Error: Unable to process vulnerability data</p>"

def format_network_vuln_results(scan_results, premium_user=True):
    """
    Parses 'Finding Out CVEs' specifically. 
    Focuses on 'Vulnerable:' blocks.
    - Sorting by CVSS score / Severity
    - Unique vulnerabilities only
    - Includes Affected Hosts
    """
    raw_data = scan_results.get("Finding Out CVEs", "N.A.")
    if not raw_data or raw_data.strip() == "N.A.":
        return "<h2>Vulnerability Scan Results</h2><p><b>No vulnerabilities found.</b></p>"

    severity_colors = {
        "Critical Severity Vulnerabilities": "#e74c3c",
        "High Severity Vulnerabilities": "#e67e22",
        "Medium Severity Vulnerabilities": "#f1c40f",
        "Low Severity Vulnerabilities": "#2ecc71"
    }

    vulnerabilities = []
    current_host = "Unknown"
    vulnerable_block = False
    seen_cves = set()

    # 🔹 Parse raw output line-by-line
    for line in raw_data.splitlines():
        line = line.strip()

        # Extract IP from host report line
        host_match = re.search(r"Nmap scan report for\s+(.+?)(?:\s+\(([\d.]+)\))?$", line)
        if host_match:
            current_host = host_match.group(2) if host_match.group(2) else host_match.group(1)
            continue

        if "VULNERABLE:" in line:
            vulnerable_block = True
            continue
        
        if "NOT VULNERABLE" in line or "State: ERROR" in line:
            vulnerable_block = False
            continue

        if vulnerable_block:
            # Extract CVE ID and Score
            cve_match = re.search(r"(CVE-\d{4}-\d+)\s+([\d.]+)", line)
            if cve_match:
                cve_id = cve_match.group(1)
                score = cve_match.group(2)
                
                # Deduplicate and enrich
                if cve_id not in seen_cves:
                    seen_cves.add(cve_id)
                    vulnerabilities.append({
                        "id": cve_id,
                        "score": score,
                        "host": current_host,
                        "category": categorize_severity(score)
                    })

    if not vulnerabilities:
        return "<h2>Vulnerability Scan Results</h2><p><b>No vulnerabilities found.</b></p>"

    # 🔹 Sort by CVSS Score
    vulnerabilities.sort(key=lambda x: float(x['score']), reverse=True)

    report_html = "<h2>Detailed Vulnerability Results</h2>"

    for vuln in vulnerabilities:
        color = severity_colors.get(vuln['category'], "#333")
        
        # Premium Check
        if premium_user:
            cve_d = get_cve_details(vuln['id']) or {}
            desc = cve_d.get("description", "No description available")
            rec = cve_d.get("remediation", "No remediation available")
        else:
            desc = "[Lock] Upgrade to Premium to see description"
            rec = "[Lock] Upgrade to Premium to see recommendations"

        report_html += f"""
        <div style="border-left: 8px solid {color}; padding:15px; margin-bottom: 20px; background: #f9f9f9; border-radius: 5px;">
            <h3 style="color:{color};">{vuln['id']} <span style="font-size: 0.7em;">(Score: {vuln['score']})</span></h3>
            <p><strong>Affected Host:</strong> {vuln['host']}</p>
            <p><strong>Description:</strong> {desc}</p>
            <p><strong>Recommendation:</strong> {rec}</p>
        </div>
        """

    if not premium_user:
        report_html += "<p style='color:red;'><strong>Limited View:</strong> Only unique vulnerabilities shown. Full details hidden.</p>"

    return report_html

def format_whois_data(scan_results):
    """Formats WHOIS (RDAP) registration data into an HTML table."""
    try:
        rdap_raw = scan_results.get("WHOIS - Gather domain registration info", "N.A.")
        if rdap_raw == "N.A." or not rdap_raw.strip():
            return "<table border='1' cellspacing='0' cellpadding='5'><tr><th>Category</th><th>Field</th><th>Value</th></tr><tr><td colspan='3'><b>No RDAP data available</b></td></tr></table>"

        # 🔹 Try parsing as JSON (RDAP)
        try:
            data = json.loads(rdap_raw)
            domain_name = data.get("ldhName", "N.A.")
            unicode_name = data.get("unicodeName", "N.A.")
            handle = data.get("handle", "N.A.")

            # DNSSEC
            secure_dns = data.get("secureDNS", {})
            dnssec = str(secure_dns.get("delegationSigned", "N.A.")) if isinstance(secure_dns, dict) else "N.A."

            # Nameservers
            nameservers = ", ".join([ns.get("ldhName") for ns in data.get("nameservers", []) if "ldhName" in ns]) or "N.A."

            # Events (Reg, Expiry, Updated)
            events = {e.get("eventAction"): e.get("eventDate") for e in data.get("events", [])}
            registration = events.get("registration", "N.A.")
            expiry = events.get("expiration", "N.A.")
            last_changed = events.get("last changed", "N.A.")
            rdap_updated = events.get("last update of RDAP database", "N.A.")

            # Status
            status = ", ".join(data.get("status", [])) or "N.A."

            # Registrar
            registrar = "N.A."
            for entity in data.get("entities", []):
                if isinstance(entity, dict) and "registrar" in entity.get("roles", []):
                    vcard = entity.get("vcardArray", [])
                    if len(vcard) > 1 and isinstance(vcard[1], list):
                        for item in vcard[1]:
                            if len(item) > 3 and item[0] == "fn":
                                registrar = item[3]
                                break
                if registrar != "N.A.": break

            # Registry Platform
            registry_platform = "N.A."
            for link in data.get("links", []):
                href = link.get("href", "")
                match = re.search(r"https://rdap\.([a-z0-9\-\.]+)/", href, re.IGNORECASE)
                if match:
                    registry_platform = match.group(1)
                    break

        except json.JSONDecodeError:
            # 🔹 Fallback regex parsing (for non-JSON RDAP/WHOIS text)
            def extract(pattern):
                match = re.search(pattern, rdap_raw, re.IGNORECASE | re.DOTALL)
                return match.group(1).strip() if match else "N.A."

            domain_name = extract(r"ldhName\s*:\s*([^\n]+)")
            unicode_name = extract(r"unicodeName\s*:\s*([^\n]+)")
            handle = extract(r"handle\s*:\s*([^\n]+)")
            dnssec = extract(r"delegationSigned\s*=\s*(True|False)")
            nameservers = ", ".join(set(re.findall(r"ldhName=([a-zA-Z0-9\.\-]+)", rdap_raw)))

            registration = extract(r"eventAction=registration.*?eventDate=([^\};]+)")
            expiry = extract(r"eventAction=expiration.*?eventDate=([^\};]+)")
            last_changed = extract(r"eventAction=last changed.*?eventDate=([^\};]+)")
            rdap_updated = extract(r"eventAction=last update of RDAP database.*?eventDate=([^\};]+)")

            status_match = re.search(r"status\s*:\s*\{([^\}]+)\}", rdap_raw, re.DOTALL)
            status = status_match.group(1).replace("\n", "").strip() if status_match else "N.A."

            registrar = extract_registrar(rdap_raw)
            registry_platform = extract_registry_platform(rdap_raw)

        # 🔽 Format table rows
        rows = [
            ("Domain Info", "Domain Name", domain_name),
            ("Domain Info", "Unicode Name", unicode_name),
            ("Domain Info", "Registry Handle", handle),
            ("Registration Timeline", "Registration Date", format_datetime(registration)),
            ("Registration Timeline", "Last Modified", format_datetime(last_changed)),
            ("Registration Timeline", "Expiry Date", format_datetime(expiry)),
            ("Registration Timeline", "RDAP DB Updated", format_datetime(rdap_updated)),
            ("Registrar / Registry", "Registrar", registrar),
            ("Registrar / Registry", "Registry Platform", registry_platform),
            ("Security Status", "Domain Locks", status),
            ("DNS Infrastructure", "Name Servers", nameservers),
            ("DNS Security", "DNSSEC Enabled", dnssec),
        ]

        table_rows = "".join(f"<tr><td>{cat}</td><td>{field}</td><td>{value}</td></tr>" for cat, field, value in rows)
        return f"<table border='1' cellpadding='6' cellspacing='0'><tr><th>Category</th><th>Field</th><th>Value</th></tr>{table_rows}</table>"

    except Exception as e:
        return "<p>Error displaying RDAP data</p>"

def format_datetime(value):
    if value == "N.A." or "T" not in value: return value
    date, time = value.split("T", 1); return f"{date}({time})"

def extract_registrar(rdap_raw):
    patterns = [r"registrar.*?name\s*=\s*([^\n;]+)", r"registrar.*?fn\s*=\s*([^\n;]+)", r"registrar.*?org\s*=\s*([^\n;]+)", r"Registrar:\s*([^\n]+)"]
    for p in patterns:
        match = re.search(p, rdap_raw, re.IGNORECASE | re.DOTALL)
        if match: return match.group(1).strip()
    return "N.A."

def extract_registry_platform(rdap_raw):
    match = re.search(r"https://rdap\.([a-z0-9\-\.]+)/", rdap_raw, re.IGNORECASE)
    return match.group(1) if match else "N.A."

def format_nslookup_data(scan_results):
    data = scan_results.get("Nslookup - Resolve domain to IP", "N.A.")
    if data == "N.A.": return "No NSLookup data available."
    ip_matches = re.findall(r"Address:\s*([\d\.]+)", data)
    resolved_ips = ", ".join(ip_matches[1:]) if len(ip_matches) > 1 else "Unknown"
    return f"The domain resolved to {html.escape(resolved_ips)} using the DNS server. "

def format_subdomain_results(scan_results):
    data = scan_results.get("Asset Finder", "N.A.")
    return f"<p>{data}</p>" if data != "N.A." else "<p>No data available</p>"

def format_waf_results(scan_results):
    waf_data = scan_results.get("Wafw00f - Detect web application firewalls", "N.A.")
    if waf_data == "N.A." or not waf_data.strip(): return "No WAF detected"
    clean_data = re.sub(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])', '', waf_data)
    match = re.search(r"is behind (.+?) WAF", clean_data)
    return html.escape(match.group(1)) if match else "Unknown WAF"

def format_sqlmap_results(scan_results):
    data = scan_results.get("SQLMap - Detect and exploit SQL injection vulnerabilities", "N.A.")
    return f"<p>{data}</p>" if data != "N.A." else "<p>No SQLMap results</p>"

def format_nmap_results(scan_results, premium_user=True):
    """Parses Nmap OS detection results for basic info and open ports."""
    nmap_data = scan_results.get("Network Mapper", "N.A.")
    if nmap_data == "N.A." or not nmap_data.strip():
        return {"Open Ports": "<b>No open ports detected</b>"}
    
    extracted_info = {}
    # Extract Target Host and IP
    host_match = re.search(r"Nmap scan report for\s+(.+?)(?:\s+\(([\d.]+)\))?$", nmap_data, re.MULTILINE)
    if host_match:
        extracted_info["Target Host"] = host_match.group(1)
        extracted_info["IP Address"] = host_match.group(2) if host_match.group(2) else host_match.group(1)

    # Extract Host Status
    status_match = re.search(r"Host is up \(([\d.]+s) latency\)", nmap_data)
    extracted_info["Host Status"] = f"Up ({status_match.group(1)} latency)" if status_match else "Down"

    # Extract Open Ports (Comma separated for report template JS)
    ports = re.findall(r"(\d+/tcp)\s+open\s+(\S+)", nmap_data)
    port_list = []
    if ports:
        for port, service in ports:
            port_number = int(port.split("/")[0])
            if premium_user or port_number in [22, 80, 443]:
                port_list.append(f"{port} ({service})")
            else:
                port_list.append("Hidden (Premium)")

        # 🔒 Add Premium upgrade note if user is not premium
        if not premium_user:
            port_list.append("Upgrade to premium for full list")

        extracted_info["Open Ports"] = ", ".join(port_list)
    else:
        extracted_info["Open Ports"] = "<b>No open ports detected</b>"

    # Extract device type & OS
    match = re.search(r"Device type:\s*(.+)", nmap_data)
    extracted_info["Device Type"] = match.group(1) if match else "Unknown"

    match = re.search(r"Aggressive OS guesses:\s*(.+)", nmap_data)
    extracted_info["Detected OS"] = match.group(1).split(",")[0] if match else "Unknown"

    # Extract network distance (hops)
    match = re.search(r"Network Distance:\s*(\d+) hops", nmap_data)
    extracted_info["Network Distance"] = f"{match.group(1)} hops" if match else "Unknown"

    return extracted_info

def format_security_headers(scan_results):
    raw_data = scan_results.get("Security Headers Check", "").strip()
    headers_list = {"x-xss-protection", "x-frame-options", "referrer-policy", "content-security-policy", "x-content-type-options", "strict-transport-security", "permissions-policy"}
    present_headers = {line.split(":", 1)[0].strip().lower() for line in raw_data.split("\n") if ":" in line}
    missing_count = len(headers_list - present_headers)
    grade_colors = {0: ("A+ ✅", "#4CAF50"), 1: ("A 🟢", "#8BC34A"), 2: ("B 🟡", "#FFC107"), 3: ("C 🟠", "#FF9800"), 4: ("D 🔴", "#F44336")}
    grade, color = grade_colors.get(missing_count, ("F ❌", "#D32F2F"))
    table_html = f"<table class='security-headers' style='width: 100%; border-collapse: collapse; margin-top: 10px;'><thead><tr><th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Header</th><th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important; text-align: right;'>Status <span style='margin-left: 10px; padding: 5px 10px; background: rgba(0,0,0,0.2); border-radius: 3px;'>{grade}</span></th></tr></thead><tbody>"
    for h in headers_list:
        status = "✅ Present" if h in present_headers else "❌ Not Present"
        table_html += f"<tr><td style='padding: 10px; border: 1px solid black;'>{html.escape(h)}</td><td style='padding: 10px; border: 1px solid black;'>{status}</td></tr>"
    return table_html + "</tbody></table>"


def format_cookie_security(scan_results):
    """Render Cookie Security Audit section from passive_checks output."""
    try:
        from .passive_checks import parse_cookie_security_report
    except (ImportError, ValueError):
        from passive_checks import parse_cookie_security_report

    raw = scan_results.get("Cookie Security Audit", "")
    parsed = parse_cookie_security_report(raw)
    if parsed.get("error"):
        return (
            "<p class='cookie-security-empty'>"
            f"{html.escape(str(parsed['error']))}"
            "</p>"
        )

    sev = parsed.get("summary", {}).get("max_severity", "Info")
    issue_count = parsed.get("summary", {}).get("issues", 0)
    cookie_count = parsed.get("summary", {}).get("cookies", 0)
    color_map = {
        "Critical": "#D32F2F",
        "High": "#F44336",
        "Medium": "#FF9800",
        "Low": "#FFC107",
        "Info": "#4CAF50",
    }
    color = color_map.get(sev, "#4CAF50")

    meta_bits = []
    if parsed.get("url"):
        meta_bits.append(f"URL: {html.escape(str(parsed['url']))}")
    if parsed.get("status") is not None:
        meta_bits.append(f"HTTP {html.escape(str(parsed['status']))}")
    meta_html = (
        f"<p style='margin: 8px 0 12px; color: #555;'>{' · '.join(meta_bits)}</p>"
        if meta_bits
        else ""
    )
    notes = "".join(
        f"<p style='margin: 4px 0; color: #666;'>{html.escape(n)}</p>"
        for n in (parsed.get("notes") or []) + (parsed.get("info") or [])
    )

    if not parsed.get("cookies"):
        return (
            f"{meta_html}{notes}"
            "<p class='cookie-security-empty'>No Set-Cookie headers observed on the assessed response. "
            "Session cookies may still be set after authentication — re-test authenticated flows manually.</p>"
        )

    rows = []
    for c in parsed["cookies"]:
        ok_secure = "✅" if c.get("secure") else "❌"
        ok_http = "✅" if c.get("httponly") else "❌"
        ss = c.get("samesite") or "missing"
        ok_ss = "✅" if ss and ss.lower() != "missing" else "❌"
        issues = c.get("issues") or "None"
        badge = "session" if c.get("session_like") else "other"
        rows.append(
            "<tr>"
            f"<td style='padding: 10px; border: 1px solid black;'>"
            f"<code>{html.escape(c.get('name') or '')}</code>"
            f" <span style='font-size: 11px; color: #777;'>({badge})</span></td>"
            f"<td style='padding: 10px; border: 1px solid black; text-align: center;'>{ok_secure}</td>"
            f"<td style='padding: 10px; border: 1px solid black; text-align: center;'>{ok_http}</td>"
            f"<td style='padding: 10px; border: 1px solid black; text-align: center;'>{ok_ss} {html.escape(ss)}</td>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(issues)}</td>"
            "</tr>"
        )

    header = (
        f"<table class='cookie-security' style='width: 100%; border-collapse: collapse; margin-top: 10px;'>"
        f"<thead><tr>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Cookie</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Secure</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>HttpOnly</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>SameSite</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>"
        f"Issues <span style='margin-left: 8px; padding: 3px 8px; background: rgba(0,0,0,0.2); border-radius: 3px;'>"
        f"{html.escape(sev)} · {issue_count} issue(s) · {cookie_count} cookie(s)</span></th>"
        f"</tr></thead><tbody>"
    )
    return meta_html + notes + header + "".join(rows) + "</tbody></table>"


def format_cors_misconfig(scan_results):
    """Render CORS Misconfiguration Check from passive_checks output."""
    try:
        from .passive_checks import parse_cors_misconfig_report
    except (ImportError, ValueError):
        from passive_checks import parse_cors_misconfig_report

    raw = scan_results.get("CORS Misconfiguration Check", "")
    parsed = parse_cors_misconfig_report(raw)
    if parsed.get("error"):
        return f"<p class='cors-check-empty'>{html.escape(str(parsed['error']))}</p>"

    sev = parsed.get("summary", {}).get("max_severity", "Info")
    issue_count = parsed.get("summary", {}).get("issues", 0)
    color_map = {
        "Critical": "#D32F2F",
        "High": "#F44336",
        "Medium": "#FF9800",
        "Low": "#FFC107",
        "Info": "#4CAF50",
    }
    color = color_map.get(sev, "#4CAF50")
    meta = ""
    if parsed.get("url"):
        meta = (
            f"<p style='margin: 8px 0 12px; color: #555;'>URL: {html.escape(str(parsed['url']))}"
            f"{' · HTTP ' + html.escape(str(parsed['status'])) if parsed.get('status') else ''}</p>"
        )

    findings = parsed.get("findings") or []
    if not findings:
        return (
            f"{meta}"
            "<p class='cors-check-empty'>No CORS misconfiguration indicators detected on probed Origins "
            "(baseline, attacker Origin, null). This is a safe-active check of response headers only.</p>"
        )

    rows = []
    for f in findings:
        rows.append(
            "<tr>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(f.get('severity') or '')}</td>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(f.get('title') or '')}</td>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(f.get('detail') or '')}</td>"
            "</tr>"
        )
    return (
        f"{meta}"
        f"<table class='cors-check' style='width: 100%; border-collapse: collapse; margin-top: 10px;'>"
        f"<thead><tr>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Severity</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Finding</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>"
        f"Detail <span style='margin-left: 8px; padding: 3px 8px; background: rgba(0,0,0,0.2); border-radius: 3px;'>"
        f"{html.escape(sev)} · {issue_count} issue(s)</span></th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )


def _finding_table(css_class, findings, empty_msg, sev, issue_count, meta_html=""):
    if not findings:
        return f"{meta_html}<p class='{css_class}-empty'>{empty_msg}</p>"
    color_map = {
        "Critical": "#D32F2F",
        "High": "#F44336",
        "Medium": "#FF9800",
        "Low": "#FFC107",
        "Info": "#4CAF50",
    }
    color = color_map.get(sev, "#4CAF50")
    rows = []
    for f in findings:
        rows.append(
            "<tr>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(f.get('severity') or '')}</td>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(f.get('title') or '')}</td>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(f.get('detail') or '')}</td>"
            "</tr>"
        )
    return (
        f"{meta_html}"
        f"<table class='{css_class}' style='width: 100%; border-collapse: collapse; margin-top: 10px;'>"
        f"<thead><tr>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Severity</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Finding</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>"
        f"Detail <span style='margin-left: 8px; padding: 3px 8px; background: rgba(0,0,0,0.2); border-radius: 3px;'>"
        f"{html.escape(sev)} · {issue_count} issue(s)</span></th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )


def format_http_methods(scan_results):
    try:
        from .passive_checks import parse_http_methods_report
    except (ImportError, ValueError):
        from passive_checks import parse_http_methods_report

    parsed = parse_http_methods_report(scan_results.get("HTTP Methods Inventory", ""))
    if parsed.get("error"):
        return f"<p class='http-methods-empty'>{html.escape(str(parsed['error']))}</p>"
    meta = ""
    if parsed.get("url"):
        meta = f"<p style='margin: 8px 0 12px; color: #555;'>URL: {html.escape(str(parsed['url']))}</p>"
    methods = parsed.get("methods") or []
    method_html = (
        f"<p><strong>Advertised methods:</strong> {html.escape(', '.join(methods)) if methods else 'None listed'}</p>"
    )
    info = "".join(f"<p style='color:#666'>{html.escape(i)}</p>" for i in (parsed.get("info") or []))
    sev = parsed.get("summary", {}).get("max_severity", "Info")
    issues = parsed.get("summary", {}).get("issues", 0)
    return method_html + info + _finding_table(
        "http-methods",
        parsed.get("findings") or [],
        "No dangerous HTTP methods advertised or TRACE-enabled indicators on this origin.",
        sev,
        issues,
        meta_html=meta,
    )


def format_sensitive_paths(scan_results):
    try:
        from .passive_checks import parse_sensitive_path_report
    except (ImportError, ValueError):
        from passive_checks import parse_sensitive_path_report

    parsed = parse_sensitive_path_report(scan_results.get("Sensitive Path Exposure", ""))
    if parsed.get("error"):
        return f"<p class='sensitive-paths-empty'>{html.escape(str(parsed['error']))}</p>"
    meta = ""
    if parsed.get("base"):
        meta = f"<p style='margin: 8px 0 12px; color: #555;'>Base: {html.escape(str(parsed['base']))}</p>"
    exposed = parsed.get("exposed") or []
    if not exposed:
        return (
            f"{meta}<p class='sensitive-paths-empty'>No common sensitive files/paths returned a confident 200 "
            "on this low-rate probe set (soft-404 filtered).</p>"
        )
    sev = parsed.get("summary", {}).get("max_severity", "Info")
    color_map = {
        "Critical": "#D32F2F",
        "High": "#F44336",
        "Medium": "#FF9800",
        "Low": "#FFC107",
        "Info": "#4CAF50",
    }
    color = color_map.get(sev, "#4CAF50")
    rows = []
    for item in exposed:
        rows.append(
            "<tr>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(item.get('severity') or '')}</td>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(item.get('category') or '')}</td>"
            f"<td style='padding: 10px; border: 1px solid black;'><code>{html.escape(item.get('path') or '')}</code></td>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(item.get('status') or '')}</td>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape((item.get('snippet') or '')[:100])}</td>"
            "</tr>"
        )
    count = parsed.get("summary", {}).get("exposed", len(exposed))
    return (
        f"{meta}"
        f"<table class='sensitive-paths' style='width: 100%; border-collapse: collapse; margin-top: 10px;'>"
        f"<thead><tr>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Severity</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Category</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Path</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Status</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>"
        f"Snippet <span style='margin-left: 8px; padding: 3px 8px; background: rgba(0,0,0,0.2); border-radius: 3px;'>"
        f"{html.escape(sev)} · {count} exposed</span></th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )


def format_openapi_discovery(scan_results):
    try:
        from .passive_checks import parse_openapi_discovery_report
    except (ImportError, ValueError):
        from passive_checks import parse_openapi_discovery_report

    parsed = parse_openapi_discovery_report(scan_results.get("OpenAPI Discovery", ""))
    if parsed.get("error"):
        return f"<p class='openapi-discovery-empty'>{html.escape(str(parsed['error']))}</p>"
    meta = ""
    if parsed.get("base"):
        meta = f"<p style='margin: 8px 0 12px; color: #555;'>Base: {html.escape(str(parsed['base']))}</p>"
    found = parsed.get("found") or []
    if not found:
        return (
            f"{meta}<p class='openapi-discovery-empty'>No public OpenAPI/Swagger/GraphQL documentation paths "
            "were confidently detected.</p>"
        )
    sev = parsed.get("summary", {}).get("max_severity", "Info")
    color = {"Medium": "#FF9800", "Info": "#4CAF50", "High": "#F44336"}.get(sev, "#4CAF50")
    rows = []
    for item in found:
        rows.append(
            "<tr>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(item.get('kind') or '')}</td>"
            f"<td style='padding: 10px; border: 1px solid black;'><code>{html.escape(item.get('path') or '')}</code></td>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(item.get('status') or '')}</td>"
            f"<td style='padding: 10px; border: 1px solid black;'>{html.escape(item.get('size') or '')}</td>"
            "</tr>"
        )
    finding_note = ""
    for f in parsed.get("findings") or []:
        finding_note += (
            f"<p><strong>{html.escape(f.get('severity') or '')}:</strong> "
            f"{html.escape(f.get('title') or '')} — {html.escape(f.get('detail') or '')}</p>"
        )
    return (
        f"{meta}{finding_note}"
        f"<table class='openapi-discovery' style='width: 100%; border-collapse: collapse; margin-top: 10px;'>"
        f"<thead><tr>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Kind</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Path</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Status</th>"
        f"<th style='padding: 10px; border: 1px solid white; background-color: {color} !important; color: white !important;'>Size</th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )


def format_executive_summary(scan, total_vuln, target):
    """Generates a cross-compatible executive summary for web and network scans."""
    # Web keys
    security_headers = scan.get("Security Headers Check", "")
    waf_detection = scan.get("Wafw00f - Detect web application firewalls", "")
    subdomains = scan.get("Asset Finder", "")
    
    # Network keys
    active_hosts = scan.get("Nmap - Host Discovery", "")
    open_ports_net = scan.get("Finding out open Ports", "")
    open_ports_web = scan.get("Nmap OS detection", "")
    
    # Unified indicators
    has_minor_issues = bool(security_headers.strip())
    has_waf = "waf" in waf_detection.lower()
    
    # Count open ports from either web or network scan
    num_open_ports = 0
    if isinstance(open_ports_web, str):
        num_open_ports += open_ports_web.lower().count("open")
    if isinstance(open_ports_net, str):
        num_open_ports += open_ports_net.lower().count("open")
        
    num_subdomains = (
        len(set(filter(None, subdomains.split("\n")))) if isinstance(subdomains, str) else 0
    )
    
    is_network = bool(active_hosts.strip())

    summary = (
        "This executive summary, prepared by <strong>PentestAI</strong>, highlights the key observations from the security assessment of the target environment. "
        "The assessment focused on identifying existing vulnerabilities, configuration weaknesses, and exposed services that could affect the overall security posture. "
        "It also evaluated the presence of basic security mechanisms such as firewalls, secure headers, and asset visibility.<br><br>"
    )

    if total_vuln > 0:
        summary += (
            f"A total of <strong>{total_vuln} {'vulnerability was' if total_vuln == 1 else 'vulnerabilities were'}</strong> detected, which could be exploited to gain unauthorized access or disrupt services. "
        )
    else:
        summary += (
            "<strong>No critical vulnerabilities were found</strong>, indicating a generally secure environment at the time of assessment. "
        )

    if is_network:
        # Extract host count
        host_count = len(re.findall(r"Nmap scan report for", active_hosts))
        summary += f"The network scan identified <strong>{host_count} active host{'s' if host_count != 1 else ''}</strong> within the target range. "
    
    if has_minor_issues:
        summary += (
            "Additionally, <strong>security header misconfigurations</strong> were identified in the web layer. These headers play a crucial role in preventing attacks like XSS and clickjacking. "
        )
    
    if has_waf:
        summary += (
            "A <strong>Web Application Firewall (WAF)</strong> was detected, which helps in filtering and monitoring HTTP traffic — a positive sign of perimeter security. "
        )
    
    if num_open_ports > 0:
        summary += (
            f"The scan revealed <strong>{num_open_ports} open service port{'s' if num_open_ports > 1 else ''}</strong>. These should be reviewed to minimize unnecessary exposure. "
        )
    
    if num_subdomains > 1:
        summary += (
            f"Furthermore, <strong>{num_subdomains} subdomains</strong> were discovered, expanding the potential attack surface.<br><br>"
        )
    else:
        summary += "<br><br>"

    summary += (
        "In summary, while some security mechanisms are already in place, addressing the identified issues will further enhance the environment’s resilience. "
        "It is recommended to apply patches, enforce secure configurations, and conduct periodic reviews to maintain a strong security posture aligned with industry standards."
    )

    return summary

def generate_security_summary(scan_results):
    """Generates a security summary using Jinja2 templating, compatible with web and network scans."""

    # Extract formatted data
    nslookup_data = format_nslookup_data(scan_results)
    waf_results = format_waf_results(scan_results)
    active_hosts = scan_results.get("Nmap - Host Discovery", "")

    # Determine which WAF paragraph to use
    if waf_results and waf_results.lower() not in ["not detected", ""]:
        waf_paragraph = (
            f"A Web Application Firewall (WAF) was detected, likely identified as <strong>{waf_results}</strong>. "
            "The presence of a WAF indicates that the application is actively employing security measures to monitor "
            "and restrict potentially malicious traffic."
        )
    elif active_hosts:
         # Network context - substitute WAF with network specific note
         waf_paragraph = (
            "The network scan mapped active hosts and internal services. The absence of a WAF in this context "
            "suggests a direct exposure of internal services, highlighting the importance of host-based security controls."
         )
    else:
        waf_paragraph = (
            "No Web Application Firewall (WAF) was detected. The absence of a WAF indicates that the "
            "application may be exposed to direct attack vectors without traffic filtering."
        )

    # Template string
    summary_template = Template(
        '<p><strong>{{ nslookup if nslookup != "No NSLookup data available." else "" }}</strong> {{ waf }}</p>'
    )

    # Render with values
    summary_filled = summary_template.render(nslookup=nslookup_data, waf=waf_paragraph)

    return summary_filled

def format_conclusion(scan, total_vuln):
    """Generates a conclusion cross-compatible with web and network scans."""
    security_headers = scan.get("Security Headers Check", "")
    waf_detection = scan.get("Wafw00f - Detect web application firewalls", "")
    active_hosts = scan.get("Nmap - Host Discovery", "")
    
    open_ports_web = scan.get("Nmap OS detection", "")
    open_ports_net = scan.get("Finding out open Ports", "")

    has_minor_issues = bool(security_headers.strip())
    has_waf = waf_detection.lower().find("waf") != -1
    is_network = bool(active_hosts.strip())
    
    num_open_ports = 0
    if isinstance(open_ports_web, str):
         num_open_ports += open_ports_web.lower().count("open")
    if isinstance(open_ports_net, str):
         num_open_ports += open_ports_net.lower().count("open")

    conclusion = "The security assessment conducted by PentestAI has been successfully completed. "

    if total_vuln > 0:
        conclusion += (
            f"The scan identified {total_vuln} security vulnerabilities (CVEs) that pose potential risks. "
            "It is highly recommended to review these vulnerabilities and apply necessary patches or mitigations immediately. "
        )
    elif has_minor_issues:
        conclusion += (
            "No critical vulnerabilities were detected, but minor security misconfigurations were found. "
            "Addressing these will enhance protection against common threats. "
        )
    else:
        conclusion += (
            "No security vulnerabilities or misconfigurations were detected, indicating a well-secured system. "
        )

    if has_waf:
        conclusion += "A Web Application Firewall (WAF) was detected, providing an additional security layer. "
    
    if is_network:
        conclusion += "The network topology and exposed services were mapped to ensure visibility across the segment. "

    if num_open_ports > 0:
        conclusion += f"The scan revealed {num_open_ports} open ports, which should be reviewed to minimize exposure. "

    conclusion += "Regular security assessments are recommended to maintain a strong security posture."

    return conclusion

def format_dns_records(scan_results):
    dns_data = scan_results.get(" For DNS Recon ", "").strip()
    if not dns_data:
        return """
        <h2>🔍 DNS Configuration Status</h2>
        <p><b>No DNS records found.</b></p>
        """
    sections = {"A Records": [], "MX Records": [], "NS Records": [], "SOA Records": [], "TXT Records": [], "DNSKEY Records": []}
    record_map = {"A ": "A Records", "MX ": "MX Records", "NS ": "NS Records", "SOA ": "SOA Records", "TXT ": "TXT Records", "DNSKEY": "DNSKEY Records"}
    for line in dns_data.split("\n"):
        if line.startswith("[*]"):
            clean = line.replace("[*]", "").strip()
            for k, v in record_map.items():
                if clean.startswith(k): sections[v].append(html.escape(clean)); break
    explanations = {"A Records": "A (Address) records map a domain name to an IPv4 address.", "MX Records": "MX (Mail Exchange) records define mail servers.", "NS Records": "NS (Name Server) records specify authoritative name servers.", "SOA Records": "SOA (Start of Authority) records contain admin info.", "TXT Records": "TXT records hold miscellaneous data (e.g., SPF).", "DNSKEY Records": "DNSKEY records store cryptographic keys for DNSSEC."}
    short_explanations = {
        "A Records": "A records ensure your domain points to the correct web server. "
                     "If missing, your website may not be accessible.",
        "MX Records": "MX records direct emails to your mail server. "
                      "If missing, emails won’t be delivered properly.",
        "NS Records": "NS records tell the internet which servers hold your domain’s DNS settings. "
                      "If missing, your domain may not resolve correctly.",
        "TXT Records": "TXT records store important information like SPF (for email security). "
                       "If missing, your emails might go to spam.",
        "SOA Records": "SOA records define how DNS changes propagate. "
                       "If missing, DNS updates might not work properly.",
        "DNSKEY Records": "DNSKEY records improve security by preventing DNS spoofing. "
                          "If missing, your domain may be vulnerable to attacks."
    }

    configuration_status = {section: "✅ Yes" if sections[section] else "❌ No" for section in sections}

    summary_paragraph = """
    <h2>🔍 DNS Configuration Status</h2>
    <p>
    The following tables display the DNS records found for this domain.
    Each table explains what the record means and whether it is properly configured.
    If any record is missing, it should be added to ensure optimal domain configuration.
    </p>
    """
    tables_html = ""
    for section, records in sections.items():
        table_rows = "".join(
            f"<tr><td style='padding: 8px; border: 1px solid black;'>{html.escape(section)}</td>"
            f"<td style='padding: 8px; border: 1px solid black;'>{record}</td>"
            f"<td style='padding: 8px; border: 1px solid black;'>{explanations.get(section, 'No explanation available')}</td>"
            f"<td style='padding: 8px; border: 1px solid black; font-weight: bold;'>{configuration_status[section]}</td></tr>"
            for record in records
        )
 
        if not table_rows:
            table_rows = f"<tr><td colspan='4' style='padding: 8px; border: 1px solid black; text-align: center;'>No {section} Found</td></tr>"
 
        explanation_paragraph = f"<p style='font-style: italic;'>📝 {short_explanations[section]}</p>"
 
        tables_html += f"""
        <h3>{section}</h3>
        <table style='width: 100%; border-collapse: collapse; margin-top: 10px;'>
            <thead>
                <tr>
                    <th style='padding: 8px; border: 1px solid white; background-color: black; color: white;'>Record Type</th>
                    <th style='padding: 8px; border: 1px solid white; background-color: black; color: white;'>Raw Output</th>
                    <th style='padding: 8px; border: 1px solid white; background-color: black; color: white;'>Meaning</th>
                    <th style='padding: 8px; border: 1px solid white; background-color: black; color: white;'>Configured?</th>
                </tr>
            </thead>
            <tbody>
                {table_rows}
            </tbody>
        </table>
        {explanation_paragraph}
        """
 
    return summary_paragraph + tables_html

def generate_nmap_html_report(scan_results: dict) -> str:
    raw = scan_results.get("Finding out open Ports", "")
    hosts = raw.split("Nmap scan report for ")[1:]
    html_content = '<div class="nmap-report-container"><style>.nmap-report-container{font-family:Arial;padding:10px;}.host-card{border:1px solid #ccc;border-radius:8px;margin-bottom:10px;}.host-header{background:#f0f0f0;padding:10px;cursor:pointer;font-weight:bold;}.host-body{display:none;padding:10px;}table{width:100%;border-collapse:collapse;}th,td{padding:8px;border:1px solid #ccc;}</style><script>function toggleHost(id){const el=document.getElementById(id);el.style.display=el.style.display===\'none\'?\'block\':\'none\';}</script>'
    for i, h in enumerate(hosts):
        lines = h.strip().splitlines(); ip = lines[0].strip()
        ports = [l.strip() for l in lines[1:] if re.match(r'^\d+/tcp', l)]
        html_content += f'<div class="host-card"><div class="host-header" onclick="toggleHost(\'host{i}\')">{html.escape(ip)}</div><div class="host-body" id="host{i}">'
        if ports:
            html_content += '<table><thead><tr><th>Port</th><th>State</th><th>Service</th><th>Version</th></tr></thead><tbody>'
            for p in ports:
                parts = p.split()
                html_content += f'<tr><td>{html.escape(parts[0])}</td><td>{html.escape(parts[1])}</td><td>{html.escape(parts[2] if len(parts)>2 else "")}</td><td>{html.escape(" ".join(parts[3:]) if len(parts)>3 else "")}</td></tr>'
            html_content += '</tbody></table>'
        else: html_content += "<p>No open ports found.</p>"
        html_content += "</div></div>"
    return html_content + "</div>"

def format_ActiveHosts(scan_results: dict) -> str:
    raw = scan_results.get("Nmap - Host Discovery", "")
    matches = []
    if raw:
        matches = re.findall(r"Nmap scan report for\s+([^\r\n]+?)(?:\s+\(([\d.]+)\))?\r?\n.*?Host is up \(([\d.]+)s latency\)", raw, re.DOTALL)
    
    if not raw or not matches:
        return """
        <h2>Active Hosts Discovery</h2>
        <p><b>No active hosts discovered.</b></p>
        """
    
    rows = "".join(f"<tr><td>{html.escape(m[1] if m[1] else m[0])}</td><td><span style='color:green;'>● Up</span></td><td>{html.escape(m[2])}s</td></tr>" for m in matches)
    
    return f"""
    <h2>Active Hosts Discovery</h2>
    <div class='info-box' style='background-color: #e8f5e9; padding: 15px; border-radius: 8px; border-left: 5px solid #2e7d32; margin-bottom: 20px;'>
        <p><strong>Description:</strong> Identifies all live devices on the network, helping confirm asset visibility
            and detect unknown or unauthorized systems that may pose security risks.</p>
    </div>
    <table border='1' cellspacing='0' cellpadding='5' style='border-collapse: collapse; margin-top: 10px; width: 100%; background: white;'>
        <thead style="background-color: #333; color: white;">
            <tr><th>IP Address</th><th>Status</th><th>Latency</th></tr>
        </thead>
        <tbody>{rows}</tbody>
    </table>
    <p style='margin-top: 10px; padding: 10px; background: rgba(0,0,0,0.05); border-radius: 4px;'>
        <strong>Note:</strong> Active hosts are targets for further service and vulnerability scanning.
    </p>
    """

def format_httpservices(scan_results: dict) -> str:
    raw = scan_results.get("HTTP Services", "")
    if not raw:
        return """
        <h2>Internally Hosted Web Services Identified</h2>
        <p><b>No HTTP web services identified.</b></p>
        """
    sections = re.split(r"Nmap scan report for ", raw)[1:]
    html_content = '<h2>Internally Hosted Web Services Identified</h2><div class="card-container"><style>.card-container{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:1rem;}.card{background:#fefefe;border:1px solid #ddd;border-radius:16px;padding:1rem;box-shadow:0 4px 10px rgba(0,0,0,0.1);text-decoration:none;color:inherit;}.highlight{font-weight:bold;color:#007bff;}</style>'
    for s in sections:
        if "Host is up" not in s: continue
        lines = s.strip().splitlines(); ip = lines[0].strip()
        lm = re.search(r"Host is up \(([\d.]+)s latency\)", s); lat = lm.group(1) if lm else "N/A"
        mac = (re.search(r"MAC Address:\s*([0-9A-Fa-f:]{17})", s) or re.search(r"MAC Address", s)).group(1) if re.search(r"MAC Address", s) else "N/A"
        ports = []
        for p, proto, svc in re.findall(r"(\d+)/(tcp|udp)\s+open(?:\|filtered)?\s+(\S+)", s, re.IGNORECASE):
            l = f"{p}/{proto} ({html.escape(svc)})"
            if p == "80" and proto.lower() == "tcp":
                ports.append(f"<a href='http://{ip}' target='_blank' class='highlight' style='text-decoration: underline;'>{l}</a>")
            elif p == "443" and proto.lower() == "tcp":
                ports.append(f"<a href='https://{ip}' target='_blank' class='highlight' style='text-decoration: underline;'>{l}</a>")
            else:
                ports.append(l)
        pd = ", ".join(ports) if ports else "No open ports detected"
        html_content += f'<div class="card"><h3>{html.escape(ip)}</h3><p><strong>MAC:</strong> {html.escape(mac)}</p><p><strong>Latency:</strong> {html.escape(lat)}s</p><p class="ports"><strong>Ports:</strong> {pd}</p></div>'
    html_content += '</div><div style="padding:10px; background:#fff3cd; border-left:4px solid #f1c40f; border-radius:6px; margin-top: 1rem; font-family: Arial, sans-serif;"><p>All live hosts are shown regardless of service exposure. This ensures complete visibility of internal assets.</p></div>'
    return html_content

#@lru_cache(maxsize=1000)
def get_cve_severity_from_nvd(cve_id):
    """Fetches CVE severity and score from NIST NVD API with caching."""
    import requests
    import time

    # Manual fallback CVE DB
    manual_cve_db = {
        "CVE-2007-6750": ("High", "7.5"),
    }

    if cve_id in manual_cve_db:
        return manual_cve_db[cve_id]

    # Try both v2 and v1 APIs if needed, but stick to v1 style for simplicity here 
    # as per existing code structure
    url = f"https://services.nvd.nist.gov/rest/json/cve/2.0?cveId={cve_id}"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            items = data.get("result", {}).get("CVE_Items", [])
            if items:
                impact = items[0].get("impact", {})
                if "baseMetricV3" in impact:
                    score = impact["baseMetricV3"]["cvssV3"]["baseScore"]
                    severity = impact["baseMetricV3"]["cvssV3"]["baseSeverity"]
                    return severity, score
                elif "baseMetricV2" in impact:
                    score = impact["baseMetricV2"]["cvssV2"]["baseScore"]
                    severity = impact["baseMetricV2"]["severity"]
                    return severity, score
        return "Unknown", "N/A"
    except Exception as e:
        return "Unknown", "N/A"

def summarize_netdiscover_html(scan_results):
    import re
    import time

    key = "Finding Out CVEs"
    if key not in scan_results:
        return f"<p style='color:red;'>No data found under key: <strong>{key}</strong></p>"

    raw_data = scan_results.get(key, "")
    lines = raw_data.strip().split("\n")

    results = []
    current_ip = None
    current_cves = []

    severity_counts = {
        "Critical": 0,
        "High": 0,
        "Medium": 0,
        "Low": 0
    }
    total_vuln = 0

    # Manual CVE database
    manual_cve_db = {
        "CVE-2007-6750": ("High", "7.5"),
        # Add more static CVEs here if needed
    }

    for line in lines:
        line = line.strip()

        ip_match = re.match(r'Nmap scan report for (\d+\.\d+\.\d+\.\d+)', line)
        if ip_match:
            if current_ip:
                results.append({
                    "IP Address": current_ip,
                    "CVEs": current_cves if current_cves else ['None found']
                })
            current_ip = ip_match.group(1)
            current_cves = []
        else:
            # Match CVEs only (without score)
            cve_entries = re.findall(r"(CVE-\d{4}-\d+)", line)
            for cve_id in cve_entries:
                # Check manual first
                if cve_id in manual_cve_db:
                    severity, score = manual_cve_db[cve_id]
                else:
                    severity, score = get_cve_severity_from_nvd(cve_id)
                    time.sleep(0.6)

                total_vuln += 1
                if severity in severity_counts:
                    severity_counts[severity] += 1
                current_cves.append(f"{cve_id} (CVSS: {score}, Severity: {severity})")

    if current_ip:
        results.append({
            "IP Address": current_ip,
            "CVEs": current_cves if current_cves else ['None found']
        })

    if not results:
        return "<p><strong>No valid hosts found during scan.</strong></p>"

    # HTML: IP-wise CVE Summary
    html = """
    <h2>Nmap CVE Scan Summary</h2>
    <table border="1" cellpadding="6" cellspacing="0" style="border-collapse: collapse; font-family: Arial, sans-serif;">
        <thead style="background-color: #f2f2f2;">
            <tr>
                <th>IP Address</th>
                <th>CVEs (with CVSS Scores & Severity)</th>
            </tr>
        </thead>
        <tbody>
    """

    for entry in results:
        html += f"""
            <tr>
                <td>{entry['IP Address']}</td>
                <td>{"<br>".join(entry['CVEs'])}</td>
            </tr>
        """

    html += """
        </tbody>
    </table>
    <br>
    """

    # HTML: Severity Summary Table
    html += """
    <h3>Severity Breakdown</h3>
    <table border="1" cellpadding="6" cellspacing="0" style="border-collapse: collapse; font-family: Arial, sans-serif;">
        <thead style="background-color: #d0e0f0;">
            <tr>
                <th>Vulnerability Risk</th>
                <th>Count</th>
            </tr>
        </thead>
        <tbody>
    """

    for severity, count in severity_counts.items():
        html += f"<tr><td>{severity}</td><td>{count}</td></tr>"

    html += f"""
        <tr style='font-weight:bold;'>
            <td>Total Vulnerabilities</td>
            <td>{total_vuln}</td>
        </tr>
        </tbody>
    </table>
    """

    return html

def generate_report(scan_results, template_name="report.html", output_name="final_report.html", resource_path=None, write_path=None):
    """Orchestrates Web Scan Report Generation."""
    if resource_path is None:
        resource_path = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

    template_path = os.path.join(resource_path, template_name)
    if not os.path.exists(template_path):
        template_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), template_name)

    with open(template_path, "r", encoding="utf-8") as file:
        html_template = file.read()

    severity_table, total_vuln_cached = get_severity_table(scan_results)
    
    load_dotenv()
    premium_user = (os.getenv("PREMIUM_KEY", "") == "premium")

    report = html_template
    replacements = {
        "{{ EXECUTIVE_SUMMARY }}": format_executive_summary(scan_results, total_vuln_cached, scan_results.get("Target", "N.A.")),
        "{{ SECURITY_SUMMARY }}": generate_security_summary(scan_results),
        "{{ WHOIS_TABLE }}": format_whois_data(scan_results),
        "{{ NSLOOKUP_TABLE }}": format_nslookup_data(scan_results),
        "{{ WAF_RESULTS }}": format_waf_results(scan_results),
        "{{ SCAN_DATE }}": scan_results.get("Scan Date", "N.A."),
        "{{ TARGET }}": scan_results.get("Target", "N.A."),
        "{{ SECURITY_HEADERS }}": format_security_headers(scan_results),
        "{{ COOKIE_SECURITY }}": format_cookie_security(scan_results),
        "{{ CORS_CHECK }}": format_cors_misconfig(scan_results),
        "{{ HTTP_METHODS }}": format_http_methods(scan_results),
        "{{ SENSITIVE_PATHS }}": format_sensitive_paths(scan_results),
        "{{ OPENAPI_DISCOVERY }}": format_openapi_discovery(scan_results),
        "{{ ASSET_RESULTS }}": format_asset_results(scan_results, premium_user),
        "{{DNS RECORDS}}": format_dns_records(scan_results),
        "{{TOTAL_VULNS}}": str(total_vuln_cached),
        "{{ SEVERITY_TABLE }}": severity_table,
        "{{ CONCLUSION }}": format_conclusion(scan_results, total_vuln_cached),
        "{{ VULN_RESULTS }}": format_vuln_results(scan_results, premium_user),
        "{{ OPEN PORTS }}": format_nmap_results(scan_results).get("Open Ports", "N.A.")
    }

    for k, v in replacements.items():
        report = report.replace(k, str(v))

    if write_path:
        with open(os.path.join(write_path, output_name), "w", encoding="utf-8") as f:
            f.write(report)

    return report

def format_network_vuln_results(scan_results):
    """
    STRICT CVE PARSER:
    - CVE sirf tab count hogi jab host context present ho
    - NOT VULNERABLE ignore
    - Ambiguous CVE ignore
    - Har CVE ke liye comma-separated affected hosts
    """

    try:
        if not isinstance(scan_results, dict):
            return "<p>Error: Invalid scan results format</p>"

        raw_data = scan_results.get("Finding Out CVEs", "")
        if not raw_data.strip():
            return "<h2>Vulnerability Scan Results</h2><p><b>No vulnerabilities found.</b></p>"

        cve_host_map = {}
        current_host = None
        vulnerable_block = False

        for line in raw_data.splitlines():

            # 🔹 Detect Host Context
            host_match = re.search(r"Nmap scan report for (\d+\.\d+\.\d+\.\d+)", line)
            if host_match:
                current_host = host_match.group(1)
                vulnerable_block = False
                continue

            # 🔹 Detect VULNERABLE block start
            if "VULNERABLE:" in line:
                vulnerable_block = True
                continue

            # 🔹 Ignore non-vulnerable results
            if "NOT VULNERABLE" in line:
                vulnerable_block = False
                continue

            # 🔹 Capture CVE only if inside vulnerable block AND host exists
            if vulnerable_block and current_host:
                cve_match = re.search(r"(CVE-\d{4}-\d+)", line)
                if cve_match:
                    cve_id = cve_match.group(1)
                    cve_host_map.setdefault(cve_id, set()).add(current_host)

        if not cve_host_map:
            return "<p>No valid vulnerable CVEs found</p>"

        severity_order = {
            "Critical Severity Vulnerabilities": 1,
            "High Severity Vulnerabilities": 2,
            "Medium Severity Vulnerabilities": 3,
            "Low Severity Vulnerabilities": 4
        }

        enriched = []
        for cve_id, hosts in cve_host_map.items():
            # severity, score = get_cve_severity_from_nvd(cve_id) # Using cached version
            severity, score = get_cve_severity_from_nvd(cve_id)
            if score == "N/A": score = "7.5"
            enriched.append((cve_id, score, sorted(hosts)))

        enriched.sort(
            key=lambda x: severity_order.get(
                categorize_severity(x[1]), 5
            )
        )

        severity_colors = {
            "Critical Severity Vulnerabilities": "#ff4c4c",
            "High Severity Vulnerabilities": "#ff944c",
            "Medium Severity Vulnerabilities": "#ffd700",
            "Low Severity Vulnerabilities": "#90ee90"
        }

        if not enriched:
            return "<h2>Vulnerability Scan Results</h2><p><b>No vulnerabilities found.</b></p>"

        report = ["<h2>Vulnerability Scan Results</h2>"]

        for cve_id, severity, hosts in enriched:
            category = categorize_severity(severity)
            color = severity_colors.get(category, "#ffffff")

            cve_d = get_cve_details(cve_id) or {}
            description = cve_d.get("description", "No description available")
            remediation = cve_d.get("remediation", "No remediation available")
            refs = cve_d.get("references", [])

            hosts_str = ", ".join(hosts)

            remediation_html = "<p>No remediation available</p>"
            if isinstance(remediation, list):
                remediation_html = "<ul>" + "".join(
                    f"<li>{r.lstrip('- ').strip()}</li>" for r in remediation
                ) + "</ul>"
            elif isinstance(remediation, str):
                pts = [r.strip() for r in remediation.splitlines() if r.strip()]
                if pts:
                    remediation_html = "<ul>" + "".join(
                        f"<li>{r.lstrip('- ').strip()}</li>" for r in pts
                    ) + "</ul>"

            references_html = ""
            if refs:
                safe_id = cve_id.replace('-', '_')
                references_html = "<ul>"
                for i, rlink in enumerate(refs):
                    display_style = "list-item" if i < 5 else "none"
                    class_attr = f"class='ref-item-{safe_id}'" if i >= 5 else ""
                    references_html += f"<li {class_attr} style='display: {display_style};'><a href='{rlink}' target='_blank'>{rlink}</a></li>"
                if len(refs) > 5:
                    references_html += f'<a href="javascript:void(0)" onclick="var items=document.querySelectorAll(\'.ref-item-{safe_id}\');var isHidden=items[0].style.display===\'none\';items.forEach(function(item){{item.style.display=isHidden?\'list-item\':\'none\';}});this.innerText=isHidden?\'Show less\':\'Show all ({len(refs)})\';" style="cursor:pointer;color:#007bff;font-size:0.9em;font-weight:bold;">Show all ({len(refs)})</a>'
                references_html += "</ul>"

            report.append(f"""
            <div style="border-left:5px solid {color}; padding:10px; margin-bottom:10px;">
                <h3>
                    <a href="https://cve.mitre.org/cgi-bin/cvename.cgi?name={cve_id}"
                       target="_blank"
                       style="color:{color}; font-weight:bold;">
                        {cve_id}
                    </a>
                    <span style="color:{color};">(Severity: {severity})</span>
                </h3>

                <p><strong>Affected Hosts:</strong> {hosts_str}</p>

                <p><strong>Description:</strong> {description}</p>
                <p><strong>Remediation:</strong></p>
                {remediation_html}
                {f"<p><strong>References:</strong></p>{references_html}" if references_html else ""}
            </div>
            """)

        return "".join(report)

    except Exception as e:
        print(f"Unexpected error: {e}")
        return "<p>Error processing vulnerability data</p>"

def format_sshaudit(scan_results):
    key = "Auditing the SSH "

    if key not in scan_results:
        return f"<div style='color:red;'>No data found under key: <strong>{key}</strong></div>"

    raw_data = scan_results.get(key, "")
    
    # ANSI escape code regex to clean colored text
    ansi_escape = re.compile(r'(?:\x1B[@-_][0-?]*[ -/]*[@-~])')

    # Strip ANSI codes and keep only lines with (gen)
    lines = [ansi_escape.sub('', line.strip()) for line in raw_data.strip().split("\n") if "(gen)" in line]

    icon_map = {
        "banner": "📝",
        "software": "💻",
        "compatibility": "🔧",
        "compression": "📦"
    }

    html_entries = ""
    for line in lines:
        try:
            key_value = line.replace("(gen)", "").strip()
            key, value = key_value.split(":", 1)
            key = key.strip()
            value = value.strip()
            icon = icon_map.get(key.lower(), "ℹ️")

            html_entries += f"""
                <div style="margin: 10px 0;">
                    <strong>{icon} {key.capitalize()}:</strong>
                    <span>{value}</span>
                </div>
            """
        except ValueError:
            continue

    # Include the (kex) raw data as it is
    kex_data = scan_results.get(key ,"")
    ansi_escape2 = re.compile(r'(?:\x1B[@-_][0-?]*[ -/]*[@-~])')

    # Strip ANSI codes and keep only lines with (gen)
    lines = [ansi_escape2.sub('', line.strip()) for line in raw_data.strip().split("\n") if "(key exchange algorithms)" in line]

    kex_html = ""
    
    if kex_data:
        kex_html += "<div style='margin-top: 20px;'>"
        kex_html += "<h3>Key Exchange Algorithms</h3>"
        kex_html += "<pre>" + kex_data + "</pre>"
        kex_html += "</div>"

    html_output = f"""
    <div>
        <h2>SSH Audit - General Information</h2>
        {html_entries}
        {kex_html}
    </div>
    """

    return html_output

#SMP AND SNMP ENUMERATION
import re
from html import escape

def format_smb_snmp_enumeration(scan_results: dict) -> str:
    smb_raw = scan_results.get("SMB Enumeration", "")
    snmp_raw = scan_results.get("SNMP Enumeration", "")

    if not smb_raw and not snmp_raw:
        return """
        <h2>SMB & SNMP Enumeration Summary</h2>
        <p><b>No SMB or SNMP enumeration data available.</b></p>
        """

    def parse_service(raw_text: str, port: str):
        results = {}
        sections = re.findall(
            r"Nmap scan report for .*?(?=\nNmap scan report for |\nNmap done:|$)",
            raw_text,
            re.DOTALL
        )

        for section in sections:
            ip_match = re.search(r"Nmap scan report for ([\d.]+)", section)
            if not ip_match:
                continue
            ip = ip_match.group(1)

            mac_match = re.search(
                r"MAC Address:\s*([0-9A-Fa-f:]{17})\s*\((.*?)\)", section
            )
            mac = mac_match.group(1) if mac_match else "N/A"
            vendor = mac_match.group(2) if mac_match else "Unknown"

            state_match = re.search(
                rf"{port}\s+(open\|filtered|open|filtered|closed)",
                section,
                re.IGNORECASE
            )
            state = state_match.group(1).replace("|", " | ").title() if state_match else "Closed"

            results[ip] = {
                "state": state,
                "mac": mac,
                "vendor": vendor
            }

        return results

    smb_data = parse_service(smb_raw, "445/tcp")
    snmp_data = parse_service(snmp_raw, "161/udp")
    all_ips = sorted(
    set(smb_data) | set(snmp_data),
    key=lambda ip: tuple(int(octet) for octet in ip.split("."))
    )
    def security_observation(smb, snmp, vendor):
        smb = smb.lower()
        snmp = snmp.lower()
        vendor_l = vendor.lower()

        if "open" in smb and "open" in snmp:
            return "High risk - increased chances of lateral movement and device enumeration"
        if "open" in smb and "filtered" in snmp:
            return "SMB exposed; SNMP partially restricted. Additional security hardening recommended"
        if "open" in smb and "closed" in snmp:
            return "SMB exposure present; SNMP secured. Risk depends on SMB configuration"
        if "filtered" in smb and "open" in snmp:
            return "Firewall restricting SMB; SNMP may still expose device information"
        if "filtered" in smb and "filtered" in snmp:
            return "Firewall controls applied; limited exposure"
        if "filtered" in smb and "closed" in snmp:
            return "Reduced attack surface with controlled access"
        if "closed" in smb and "open" in snmp:
            if "hikvision" in vendor_l:
                return "SNMP enabled on IoT device – device information exposure risk"
            return "SNMP enabled – device information may be retrievable"
        if "closed" in smb and "filtered" in snmp:
            return "Minimal risk with partial restrictions"
        if "closed" in smb and "closed" in snmp:
            if "unknown" in vendor_l:
                return "Minimal attack surface"
            return "Secure default configuration observed"

        return "Review required"

    html = """
    <h2>SMB & SNMP Enumeration Summary</h2>

    <div style="padding:12px; background:#eef5ff; border-left:4px solid #3498db; border-radius:6px; font-family: Arial, sans-serif;">
    <p>
    SMB and SNMP checks help ensure that internal systems are not unintentionally sharing sensitive access or device information within the network.
    </p>
    </div>

    <table border="1" cellspacing="0" cellpadding="5" style="border-collapse: collapse; width:100%; font-family: Arial, sans-serif;">
    <thead style="background-color:#333; color:white;">
    <tr>
        <th style="background-color:#070707;">IP Address</th>
        <th style="background-color:#070707;">MAC Address</th>
        <th style="background-color:#070707;">Vendor</th>
        <th style="background-color:#070707;">SMB (445/tcp)</th>
        <th style="background-color:#070707;">SNMP (161/udp)</th>
        <th style="background-color:#070707;">Security Observation</th>
    </tr>
    </thead>
    <tbody style="background:#f2f2f2;">
    """

    for ip in all_ips:
        smb = smb_data.get(ip, {}).get("state", "Closed")
        snmp = snmp_data.get(ip, {}).get("state", "Closed")
        mac = smb_data.get(ip, {}).get("mac") or snmp_data.get(ip, {}).get("mac") or "N/A"
        vendor = smb_data.get(ip, {}).get("vendor") or snmp_data.get(ip, {}).get("vendor") or "Unknown"
        observation = security_observation(smb, snmp, vendor)

        html += f"""
    <tr>
        <td>{escape(ip)}</td>
        <td>{escape(mac)}</td>
        <td>{escape(vendor)}</td>
        <td>{escape(smb)}</td>
        <td>{escape(snmp)}</td>
        <td>{escape(observation)}</td>
    </tr>
    """

    html += """
    </tbody>
    </table>

    <br>

    <div style="padding:10px; background:#fff3cd; border-left:4px solid #f1c40f; border-radius:6px;">
    <strong>Assessment Note:</strong><br>
    SMB services are either <b>closed or filtered</b> across the network, significantly reducing lateral movement risks.
    However, <b>SNMP exposure on select devices (notably IoT/Hikvision)</b> may allow device enumeration if weak community strings are configured.
    </div>
    """

    return html

# Network Traceroute Analaysis
import re
from html import escape

def format_traceroute_analysis(scan_results: dict) -> str:
    raw_data = scan_results.get("Network Path & Traceroute Analysis", "")
    if not raw_data:
        return """
        <h2>Network Path & Traceroute Analysis</h2>
        <p><b>No traceroute data available.</b></p>
        """

    # Split per host
    sections = re.findall(
        r"Nmap scan report for .*?(?=\nNmap scan report for |\nNmap done:|$)",
        raw_data,
        re.DOTALL
    )

    hosts = []

    for section in sections:
        ip_match = re.search(r"Nmap scan report for ([\d.]+)", section)
        if not ip_match:
            continue
        ip = ip_match.group(1)

        mac_match = re.search(r"MAC Address:\s*([0-9A-Fa-f:]{17})", section)
        mac = mac_match.group(1) if mac_match else "N/A"

        # Extract traceroute hops
        hop_lines = re.findall(r"^\s*(\d+)\s+([\d.]+)\s+ms", section, re.MULTILINE)

        hop_count = len(hop_lines)
        avg_rtt = (
            f"~{round(sum(float(rtt) for _, rtt in hop_lines) / hop_count)} ms"
            if hop_lines else "N/A"
        )

        # Observation logic
        if hop_count == 1:
            if ip.endswith(".1"):
                observation = "Gateway / firewall device directly reachable"
            else:
                observation = "Internal device on same subnet"
        elif hop_count > 1:
            observation = "Internal device reachable with intermediate routing"
        else:
            observation = "Traceroute data unavailable"

        hosts.append({
            "ip": ip,
            "mac": mac,
            "hop_count": hop_count if hop_count else "N/A",
            "rtt": avg_rtt,
            "observation": observation
        })

    # Summary logic
    all_single_hop = all(h["hop_count"] == 1 for h in hosts if isinstance(h["hop_count"], int))

    if all_single_hop:
        summary = (
            "Traceroute analysis confirms that all identified hosts are directly reachable "
            "within the local network segment with no intermediate routing hops."
        )
        description = (
            "The traceroute results show a single-hop path to each active device, indicating "
            "a flat internal network architecture. This validates low-latency communication "
            "and confirms that all scanned services are hosted within the same local subnet."
        )
        security_note = (
            "A single-hop traceroute across all hosts indicates a flat network topology, "
            "which simplifies management but may increase lateral movement risk if internal "
            "segmentation controls are not enforced."
        )
        security_color = "green"
        security_bg = "#d7f7d7"
    else:
        summary = (
            "Traceroute analysis shows that some devices are reachable with intermediate "
            "routing hops within the internal network."
        )
        description = (
            "Multiple hops observed in traceroute results indicate internal routing or "
            "segmentation between certain devices, which may impact latency and visibility."
        )
        security_note = (
            "The presence of multiple routing hops suggests partial segmentation, which can "
            "help reduce lateral movement but should be reviewed for performance impact."
        )
        security_color = "#f1c40f"
        security_bg = "#fff3cd"

    # HTML Output
    html = f"""
    <h2>Network Path & Traceroute Analysis</h2>

    <div style="padding:12px; background:#eef5ff; border-left:4px solid #3498db; border-radius:6px; margin-bottom:15px; font-family: Arial, sans-serif;">
        <p style="margin:0;">
            <strong>Summary:</strong> {escape(summary)}
        </p>
        <p style="margin:6px 0 0;">
            <strong>Description:</strong> {escape(description)}
        </p>
    </div>

    <table border="1" cellspacing="0" cellpadding="5" style="border-collapse: collapse; width:100%; font-family: Arial, sans-serif;">
        <thead style="background-color:#333; color:white;">
            <tr>
                <th style="background-color:#070707;">IP Address</th>
                <th style="background-color:#070707;">MAC Address</th>
                <th style="background-color:#070707;">Hop Count</th>
                <th style="background-color:#070707;">Average RTT</th>
                <th style="background-color:#070707;">Network Observation</th>
            </tr>
        </thead>
        <tbody style="background:#f2f2f2;">
    """

    for h in hosts:
        html += f"""
        <tr>
            <td>{escape(h["ip"])}</td>
            <td>{escape(h["mac"])}</td>
            <td>{escape(str(h["hop_count"]))}</td>
            <td>{escape(h["rtt"])}</td>
            <td>{escape(h["observation"])}</td>
        </tr>
        """

    html += f"""
        </tbody>
    </table>

    <div style="padding:10px; background:{security_bg}; border-left:4px solid {security_color}; border-radius:6px; margin-top:15px;">
        <strong>Security Insight:</strong> {escape(security_note)}
    </div>
    """

    return html

# Service and Device Identification
import re
from html import escape

def format_service_device_identification(scan_results: dict) -> str:
    raw_data = scan_results.get("Service & Device Identification", "")
    if not raw_data:
        return """
        <h2>Service & Device Identification</h2>
        <p><b>No service identification data available.</b></p>
        """

    sections = re.findall(
        r"Nmap scan report for .*?(?=\nNmap scan report for |\nNmap done:|$)",
        raw_data,
        re.DOTALL
    )

    def infer_device_type(ports, services):
        ports_set = set(ports)
        services_str = " ".join(services).lower()

        if {"22", "25", "53", "443"}.issubset(ports_set):
            return "Firewall / Gateway"
        if "rtsp" in services_str or "camera" in services_str:
            return "IP Camera"
        if ports_set & {"554", "8000", "8443"}:
            return "IP Camera / NVR"
        if not ports:
            return "Workstation / Endpoint"
        return "Unknown / Inactive Device"

    def infer_services(services):
        mapping = {
            "ssh": "SSH",
            "smtp": "SMTP",
            "domain": "DNS",
            "https": "HTTPS",
            "http": "Web Interface",
            "rtsp": "RTSP",
            "squid-http": "Proxy",
            "https-alt": "Secure Web",
        }
        readable = []
        for s in services:
            readable.append(mapping.get(s.lower(), s.upper()))
        return ", ".join(sorted(set(readable)))

    def security_observation(device_type):
        if "Firewall" in device_type:
            return "Acts as central security gateway; services align with role"
        if "Camera" in device_type:
            return "Expected services for surveillance device"
        if "Workstation" in device_type:
            return "Likely endpoint protected by host firewall"
        if "Unknown" in device_type:
            return "No exposure identified"
        return "Review recommended"

    rows = []

    for section in sections:
        ip_match = re.search(r"Nmap scan report for ([\d.]+)", section)
        if not ip_match:
            continue
        ip = ip_match.group(1)

        port_matches = re.findall(
            r"(\d+)/(tcp|udp)\s+open\s+(\S+)",
            section,
            re.IGNORECASE
        )

        ports = [p for p, _, _ in port_matches]
        services = [s for _, _, s in port_matches]

        device_type = infer_device_type(ports, services)
        key_ports = ", ".join(sorted(set(ports))) if ports else "None Detected"
        primary_services = infer_services(services) if services else "All ports filtered"
        observation = security_observation(device_type)

        rows.append({
            "ip": ip,
            "device": device_type,
            "ports": key_ports,
            "services": primary_services,
            "observation": observation
        })

    # ---------- HTML OUTPUT ----------
    html = """
    <h2>Service & Device Identification</h2>

    <div style="padding:12px; background:#eef5ff; border-left:4px solid #3498db; border-radius:6px; margin-bottom:15px; font-family: Arial, sans-serif;">
    <p>
    This scan identifies which network services are running on each device and helps determine the device’s role
    (such as firewall, camera, or workstation).
    </p>
    </div>

    <table border="1" cellspacing="0" cellpadding="5" style="border-collapse: collapse; width:100%; font-family: Arial, sans-serif;">
    <thead style="background-color:#333; color:white;">
    <tr>
        <th style="background-color:#070707;">IP Address</th>
        <th style="background-color:#070707;">Detected Device Type</th>
        <th style="background-color:#070707;">Key Open Ports</th>
        <th style="background-color:#070707;">Primary Services Identified</th>
        <th style="background-color:#070707;">Security Observation</th>
    </tr>
    </thead>
    <tbody style="background:#f2f2f2;">
    """

    for r in rows:
        html += f"""
    <tr>
        <td>{escape(r["ip"])}</td>
        <td>{escape(r["device"])}</td>
        <td>{escape(r["ports"])}</td>
        <td>{escape(r["services"])}</td>
        <td>{escape(r["observation"])}</td>
    </tr>
    """

    html += """
    </tbody>
    </table>

    <div style="padding:10px; background:#d7f7d7; border-left:4px solid green; border-radius:6px; margin-top:15px;">
    <p>
    <strong>Why this matters:</strong><br>
    Understanding exposed services allows organizations to verify that each device is only running services
    required for its intended purpose and that no unnecessary access points exist.
    </p>
    </div>
    """

    return html

#SSL/TLS security

import re
from html import escape

def format_ssl_tls_security(scan_results: dict) -> str:
    raw = scan_results.get("SSL / TLS Security Analysis", "")
    if not raw:
        return """
        <h2>SSL / TLS Security Analysis</h2>
        <p><b>No SSL/TLS scan data available.</b></p>
        """

    sections = re.findall(
        r"Nmap scan report for .*?(?=\nNmap scan report for |\nNmap done:|$)",
        raw,
        re.DOTALL
    )

    rows = []
    all_grades_a = True

    for section in sections:
        ip_match = re.search(r"Nmap scan report for ([\d.]+)", section)
        if not ip_match:
            continue
        ip = ip_match.group(1)

        https_state = "Closed"
        if re.search(r"443/tcp\s+open", section):
            https_state = "Open"
        elif re.search(r"443/tcp\s+filtered", section):
            https_state = "Filtered"

        tls_versions = set(re.findall(r"(TLSv1\.[23])", section))
        tls_display = ", ".join(sorted(tls_versions)) if tls_versions else (
            "Not Applicable" if https_state == "Closed" else "Not Enumerated"
        )

        grades = re.findall(r"-\s+([A-F])", section)
        if grades:
            if all(g == "A" for g in grades):
                cipher_strength = "Strong (Grade A)"
            else:
                cipher_strength = "Weak / Mixed"
                all_grades_a = False
        else:
            cipher_strength = (
                "Not Applicable" if https_state == "Closed" else "Not Determined"
            )
            if https_state == "Open":
                all_grades_a = False

        vendor_match = re.search(r"\((.*?)\)", section)
        vendor = vendor_match.group(1).lower() if vendor_match else ""

        # Security assessment logic
        if https_state == "Open" and "tlsv1.3" in tls_versions:
            assessment = "Modern and secure encryption detected"
        elif https_state == "Open" and cipher_strength == "Strong (Grade A)":
            if "sophos" in vendor:
                assessment = "Secure firewall-managed HTTPS service"
            else:
                assessment = "Secure TLS configuration with no weak ciphers"
        elif https_state == "Filtered":
            assessment = "Firewall filtering HTTPS traffic"
        elif https_state == "Closed":
            assessment = "No HTTPS service exposed"
        else:
            assessment = "TLS configuration aligns with expected security standards"

        rows.append(
            (ip, https_state, tls_display, cipher_strength, assessment)
        )

    summary_text = (
        "All identified HTTPS services use strong encryption (Grade A), indicating a secure SSL/TLS posture."
        if all_grades_a
        else
        "Strong encryption is present, but minor improvements are recommended to remove weak or unverified configurations."
    )

    html = """
<h2>SSL / TLS Security Analysis</h2>
<div style="padding:12px; background:#eef5ff; border-left:4px solid #3498db; border-radius:6px; font-family: Arial, sans-serif;">
<p>A strong SSL/TLS configuration ensures that sensitive information such as login credentials, internal dashboards, and device management portals cannot be intercepted or decrypted by attackers.</p>
</div>

<table border="1" cellspacing="0" cellpadding="5" style="border-collapse: collapse; width:100%; font-family: Arial, sans-serif;">
<thead style="background-color:#333; color:white;">
<tr>
    <th style="background-color:#070707;">IP Address</th>
    <th style="background-color:#070707;">HTTPS (443)</th>
    <th style="background-color:#070707;">TLS Versions</th>
    <th style="background-color:#070707;">Cipher Strength</th>
    <th style="background-color:#070707;">Security Assessment</th>
</tr>
</thead>
<tbody style="background:#f2f2f2;">
"""

    for ip, https, tls, strength, assessment in rows:
        html += f"""
<tr>
    <td>{escape(ip)}</td>
    <td>{escape(https)}</td>
    <td>{escape(tls)}</td>
    <td>{escape(strength)}</td>
    <td>{escape(assessment)}</td>
</tr>
"""

    html += f"""
</tbody>
</table>

<div style="padding:10px; background:#d7f7d7; border-left:4px solid green; border-radius:6px;">
<p>{escape(summary_text)}</p>
</div>
"""

    return html

def Network_generate_report(scan_results, template_name="network_report.html", output_name="Network_final_report.html", resource_path=None, write_path=None):
    """Orchestrates Network Scan Report Generation."""
    if resource_path is None:
        resource_path = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

    template_path = os.path.join(resource_path, template_name)
    if not os.path.exists(template_path):
        template_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), template_name)

    with open(template_path, "r", encoding="utf-8") as file:
        html_template = file.read()

    # 🔹 Data Preparation
    target = scan_results.get("Target", "N.A.")
    severity_table, total_vuln = get_network_severity_table(scan_results)

    report = html_template
    replacements = {
        "{{ VULN_RESULTS }}": format_network_vuln_results(scan_results),
        "{{ SEVERITY_TABLE }}": severity_table,
        "{{TOTAL_VULNS}}": str(total_vuln),
        "{{ EXECUTIVE_SUMMARY }}": format_executive_summary(scan_results, total_vuln, target),
        "{{ SECURITY_SUMMARY }}": generate_security_summary(scan_results),
        "{{ CONCLUSION }}": format_conclusion(scan_results, total_vuln),
        
        # Network Specific Sections
        "{{ TRACEROUTE }}": format_traceroute_analysis(scan_results),
        "{{ SSL_TLS }}": format_ssl_tls_security(scan_results),
        "{{ SEVICES_DEVICES }}": format_service_device_identification(scan_results),
        "{{ SMB_AND_SNMP }}": format_smb_snmp_enumeration(scan_results),
        "{{ HTTP_SERVICES }}": format_httpservices(scan_results),
        "{{ ACTIVE_HOSTS }}": format_ActiveHosts(scan_results),
        "{{ NMAP_REPORT }}": generate_nmap_html_report(scan_results),
        "{{ CVE_TABLE }}": summarize_netdiscover_html(scan_results),
        "{{ SCAN_DATE }}": scan_results.get("Scan Date", "N.A."),
        "{{ TARGET }}": target
    }

    for k, v in replacements.items():
        report = report.replace(k, str(v))

    if write_path:
        with open(os.path.join(write_path, output_name), "w", encoding="utf-8") as f:
            f.write(report)
            
    return report
# ----------------------------------- Device Scan formatting ------------------------------------------

import re as _re
from html import escape as _esc

_TH  = "padding:8px;border:1px solid #ddd;background:#555;color:white;"
_TD  = "padding:8px;border:1px solid #ddd;"
_TDG = "padding:8px;border:1px solid #ddd;color:green;font-weight:bold;"
_TDR = "padding:8px;border:1px solid #ddd;color:red;font-weight:bold;"

def _head(*cols):
    return "<tr>" + "".join(f"<th style='{_TH}'>{c}</th>" for c in cols) + "</tr>"

def _row(*cells):
    return "<tr>" + "".join(f"<td style='{_TD}'>{_esc(str(c))}</td>" for c in cells) + "</tr>"

def _table(header_row, body, note="", note_color="#27ae60"):
    note_html = f"<p style='font-style:italic;color:{note_color};margin-top:5px;'>{note}</p>" if note else ""
    return f"<table border='1' style='width:100%;border-collapse:collapse;text-align:left;'>{header_row}{body}</table>{note_html}"

def parse_device_sections(lines):
    sections, cur_num, cur_name, cur_lines = {}, None, "", []
    pat = _re.compile(r"===\s*(\d+)\.\s*(.+?)\s*===")
    for raw in lines:
        line = raw.strip()
        m = pat.match(line)
        if m:
            if cur_num is not None:
                sections[cur_num] = {"name": cur_name, "lines": cur_lines}
            cur_num, cur_name, cur_lines = int(m.group(1)), m.group(2).strip(), []
        elif cur_num is not None:
            cur_lines.append(line)
    if cur_num is not None:
        sections[cur_num] = {"name": cur_name, "lines": cur_lines}
    return sections

def _kv_blocks(lines, sep=": "):
    blocks, cur = [], {}
    for line in lines:
        if not line: continue
        if line == "---":
            if cur: blocks.append(cur); cur = {}
            continue
        if sep in line:
            k, v = line.split(sep, 1); cur[k.strip()] = v.strip()
        else:
            cur.setdefault("_raw", []).append(line)
    if cur: blocks.append(cur)
    return blocks

def _get(lines, pattern, default="N/A"):
    for l in lines:
        m = _re.search(pattern, l, _re.IGNORECASE)
        if m: return m.group(1).strip()
    return default


# ── 1. System Time Validation ─────────────────────────────────────────────────
def format_device_time_validation(sections):
    lines = sections.get(1, {}).get("lines", [])
    computer  = _get(lines, r"Computer\s*:\s*(.+)")
    local_t   = _get(lines, r"LocalTime\s*:\s*(.+)")
    inet_t    = _get(lines, r"InternetTime\s*:\s*(.+)")
    diff      = _get(lines, r"DifferenceSeconds\s*:\s*(.+)")
    status    = _get(lines, r"Status\s*:\s*(.+)")
    s_style   = _TDG if status.lower() == "ok" else _TDR
    body = (
        _row("Computer", computer) +
        _row("LocalTime", local_t) +
        _row("InternetTime", inet_t) +
        _row("DifferenceSeconds", diff) +
        f"<tr><td style='{_TD}'>Status</td><td style='{s_style}'>{_esc(status)}</td></tr>"
    )
    note = ("**Local time and Internet time synchronization is checked to ensure system clock integrity. "
            "This validation helps detect any unauthorized time manipulation attempts — "
            "a common tactic used by attackers to alter or hide activity logs after compromising a device.")
    return f"<br><h2>System Time Validation</h2>" + _table(_head("Parameter", "Value"), body, note)


# ── 2. Default Services ───────────────────────────────────────────────────────
def format_device_default_services(sections):
    lines  = sections.get(3, {}).get("lines", [])
    blocks = _kv_blocks(lines)
    if not blocks:
        return "<br><h2>Default Services</h2><p><b>No default services data available.</b></p>"
    body = ""
    for b in blocks:
        name  = b.get("Name", b.get("Name", ""))
        dname = b.get("DisplayName", "")
        start = b.get("StartMode", b.get("StartType", ""))
        body += _row(name, dname, start)
    note = ("**This section lists the system's default running services to ensure no unauthorized or suspicious "
            "services have been enabled. Attackers often start hidden services or modify existing ones to maintain "
            "persistence and avoid detection.")
    return (f"<br><h2>Default Services</h2>" +
            _table(_head("Name", "Display Name", "Start Type"), body, note))


# ── 3. Suspicious Auto-Start Services ────────────────────────────────────────
def format_device_suspicious_services(sections):
    lines  = sections.get(2, {}).get("lines", [])
    blocks = _kv_blocks(lines)
    if not blocks:
        return "<br><h2>Suspicious Auto-Start Services</h2><p>None found.</p>"

    # Known-suspicious keywords that get a red highlight row
    SUSPICIOUS = {"nessus", "ngrok", "cobalt", "metasploit", "meterpreter",
                  "nc.exe", "netcat", "psexec", "anydesk", "teamviewer"}

    body = ""
    for b in blocks:
        name  = b.get("Name", "")
        dname = b.get("DisplayName", "")
        state = b.get("State", "")
        smode = b.get("StartMode", "")
        path  = b.get("Path", "")
        is_sus = any(s in name.lower() or s in dname.lower() or s in path.lower() for s in SUSPICIOUS)
        row_style = " style='background:rgb(211,104,104);'" if is_sus else ""
        body += (
            f"<tr{row_style}>"
            f"<td style='{_TD}'>{_esc(name)}</td>"
            f"<td style='{_TD}'>{_esc(dname)}</td>"
            f"<td style='{_TD}'>{_esc(state)}</td>"
            f"<td style='{_TD}'>{_esc(smode)}</td>"
            f"<td style='{_TD};font-size:0.85em;word-break:break-all;'>{_esc(path)}</td>"
            f"</tr>"
        )
    note = ("**Attackers often abuse auto-start services to maintain persistence after gaining access. "
            "Reviewing these services helps detect unwanted or potentially unauthorized background activities.")
    return (f"<br><h2>Suspicious Auto-Start Services</h2>" +
            _table(_head("Service Name", "Display Name", "Status", "Start Type", "Executable Path"),
                   body, note, note_color="#c0392b"))


# ── 4. EDR / XDR Detection ───────────────────────────────────────────────────
def format_device_edr(sections):
    lines = sections.get(12, {}).get("lines", [])
    edr_svc   = _get(lines, r"EDR_Services\s*:\s*(.+)")
    edr_procs = _get(lines, r"EDR_Processes\s*:\s*(.+)")
    known     = _get(lines, r"Known_Security_Agents\s*:\s*(.+)")

    def edr_row(category, raw_val):
        present = raw_val.lower() not in ("none", "n/a", "not present", "")
        status  = "Present" if present else "Not Present"
        detail  = (raw_val if present
                   else f"No {category.lower()} were detected running in the system.")
        s_style = _TDR if present else _TDG
        return (
            f"<tr><td style='{_TD}'>{_esc(category)}</td>"
            f"<td style='{s_style}'>{_esc(status)}</td>"
            f"<td style='{_TD};font-size:0.9em;word-break:break-all;'>{_esc(detail)}</td></tr>"
        )

    body = (edr_row("Known EDR Services", edr_svc) +
            edr_row("Active EDR / XDR Processes", edr_procs) +
            edr_row("Known Security Agents", known))
    note = ("*Note: Absence of EDR/XDR increases post-compromise risks. Attackers can remain undetected, "
            "disable logs, lateral move, or exfiltrate data without generating alerts. "
            "If not present, the system may lack advanced breach protection and post-attack visibility.*")
    return (f"<br><h2>Outside EDR / XDR / Security Agent Detection</h2>" +
            _table(_head("Category", "Status", "Details"), body, note, note_color="#555"))


# ── 5. ATP Status ─────────────────────────────────────────────────────────────
def format_device_atp(sections):
    lines  = sections.get(4, {}).get("lines", [])
    name   = _get(lines, r"DisplayName\s*:\s*(.+)")
    sname  = _get(lines, r"Name\s*:\s*(.+)")
    status = _get(lines, r"Status\s*:\s*(.+)")
    stype  = _get(lines, r"StartType\s*:\s*(.+)")
    running = status.lower() == "running"
    s_style = _TDG if running else _TDR
    note_c  = "#27ae60" if running else "#c0392b"
    note    = ("*ATP is active and running, indicating real-time monitoring and threat-response capabilities are enabled.*"
               if running else
               "*ATP service is NOT running — advanced threat detection may be unavailable.*")
    body = (
        f"<tr style='background:#e8f6ff;'>"
        f"<td style='{_TD}'>{_esc(sname)}</td>"
        f"<td style='{_TD}'>{_esc(name)}</td>"
        f"<td style='{s_style}'>{_esc(status)}</td>"
        f"<td style='{_TD}'>{_esc(stype)}</td>"
        f"</tr>"
    )
    intro = "<p style='font-style:italic;color:#555;margin-top:2px;'>Shows whether Microsoft Defender ATP (Sense) is active, providing advanced threat detection and response protection.</p>"
    return (f"<br><h2>Advanced Threat Protection (ATP) / Sense Service Status</h2>{intro}" +
            _table(_head("Service Name", "Display Name", "Status", "Start Type"), body, note, note_c))


# ── 6. Boot Mode & Secure Boot ────────────────────────────────────────────────
def format_device_boot_mode(sections):
    lines    = sections.get(5, {}).get("lines", [])
    computer = _get(lines, r"ComputerName\s*:\s*(.+)")
    boot     = _get(lines, r"BootMode\s*:\s*(.+)")
    secure   = _get(lines, r"SecureBoot\s*:\s*(.+)")
    is_legacy = "legacy" in boot.lower()
    row_style = " style='background:#f8d7da;'" if is_legacy else " style='background:#e8f6ff;'"
    sc_style  = _TDR if secure.lower() in ("unsupported", "disabled", "off") else _TDG
    body = (
        f"<tr{row_style}>"
        f"<td style='{_TD}'>{_esc(computer)}</td>"
        f"<td style='{_TD}'>{_esc(boot)}</td>"
        f"<td style='{sc_style}'>{_esc(secure)}</td>"
        f"</tr>"
    )
    intro = "<p style='font-style:italic;color:#555;margin-top:5px;'>Boot mode controls how the OS starts and depends on partition type (MBR/GPT), and modern systems recommend UEFI with Secure Boot to prevent unauthorized or malicious bootloader execution.</p>"
    note  = ("*Legacy BIOS boot mode is considered outdated and lacks security measures like Secure Boot. "
             "For enhanced endpoint protection, migrating to UEFI with Secure Boot enabled is strongly recommended.*"
             if is_legacy else
             "*UEFI boot mode with Secure Boot provides strong firmware-level protection against bootkits.*")
    nc    = "#c0392b" if is_legacy else "#27ae60"
    return (f"<br><h2>Boot Mode &amp; Secure Boot Status</h2>{intro}" +
            _table(_head("Computer Name", "Boot Mode", "Secure Boot Status"), body, note, nc))


# ── 7. Disk Partition Style ───────────────────────────────────────────────────
def format_device_partition(sections):
    lines  = sections.get(10, {}).get("lines", [])
    number = _get(lines, r"Number\s*:\s*(\d+)")
    style  = _get(lines, r"PartitionStyle\s*:\s*(.+)")
    is_gpt = style.lower() == "gpt"
    row_s  = " style='background:#e8f6ff;'" if is_gpt else " style='background:#f8d7da;'"
    body   = f"<tr{row_s}><td style='{_TD}'>{_esc(number)}</td><td style='{_TD}'>{_esc(style)}</td></tr>"
    intro  = "<p style='font-style:italic;color:#555;margin-top:5px;'>The partition style defines how disk data structures are organized and affects compatibility with BIOS or UEFI boot modes. Modern systems use GPT for improved reliability, large drive support, and Secure Boot compatibility.</p>"
    note   = ("*GPT partition style is recommended as it offers better security, supports UEFI boot mode, and enables Secure Boot functionality.*"
              if is_gpt else
              "*MBR partition style is legacy and does not support UEFI Secure Boot. Migration to GPT is recommended.*")
    nc = "#27ae60" if is_gpt else "#c0392b"
    return (f"<br><h2>Disk Partition Style</h2>{intro}" +
            _table(_head("Disk Number", "Partition Style"), body, note, nc))


# ── 8. BitLocker Status ───────────────────────────────────────────────────────
def format_device_bitlocker(sections):
    lines = sections.get(9, {}).get("lines", [])
    # Check for access denied error
    all_text = " ".join(lines).lower()
    if "access" in all_text and ("denied" in all_text or "error" in all_text):
        body = (
            f"<tr style='background:#f8d7da;'>"
            f"<td style='{_TD}'>C:</td>"
            f"<td style='{_TDR}'>Unable to retrieve</td>"
            f"<td style='{_TD}'>N/A</td>"
            f"<td style='{_TD}'>N/A</td>"
            f"<td style='{_TDR}'>Requires Admin Rights</td>"
            f"<td style='{_TD}'>N/A</td>"
            f"</tr>"
        )
        note  = "*BitLocker status could not be retrieved. Run the scan with administrator privileges to see full disk encryption details.*"
        nc    = "#c0392b"
    else:
        vol    = _get(lines, r"Volume\s*:\s*(.+)", "C:")
        enc    = _get(lines, r"EncryptionStatus\s*:\s*(.+)", _get(lines, r"Encryption\s*:\s*(.+)", "Unknown"))
        pct    = _get(lines, r"Percentage\s*:\s*(.+)", "N/A")
        method = _get(lines, r"Method\s*:\s*(.+)", "N/A")
        prot   = _get(lines, r"Protection\s*:\s*(.+)", "N/A")
        keys   = _get(lines, r"KeyProtectors\s*:\s*(.+)", _get(lines, r"Key.*?Protectors\s*:\s*(.+)", "N/A"))
        on     = "on" in prot.lower() or "encrypted" in enc.lower()
        p_sty  = _TDG if on else _TDR
        body   = (
            f"<tr style='background:#e8f6ff;'>"
            f"<td style='{_TD}'>{_esc(vol)}</td>"
            f"<td style='{_TD}'>{_esc(enc)}</td>"
            f"<td style='{_TD}'>{_esc(pct)}</td>"
            f"<td style='{_TD}'>{_esc(method)}</td>"
            f"<td style='{p_sty}'>{_esc(prot)}</td>"
            f"<td style='{_TD}'>{_esc(keys)}</td>"
            f"</tr>"
        )
        note = "*BitLocker encryption status retrieved successfully.*"
        nc   = "#27ae60"
    intro = "<p style='font-style:italic;color:#555;margin-top:5px;'>Disk encryption secures data by making it unreadable without authorization, and BitLocker with TPM adds protection against physical attacks and offline data theft.</p>"
    return (f"<br><h2>Disk Encryption (BitLocker) Status</h2>{intro}" +
            _table(_head("Volume", "Encryption Status", "Percentage Encrypted", "Method", "Protection", "Key Protectors"),
                   body, note, nc))


# ── 9. Tamper Protection ─────────────────────────────────────────────────────
def format_device_tamper(sections):
    lines  = sections.get(8, {}).get("lines", [])
    status = _get(lines, r"IsTamperProtected\s*:\s*(.+)")
    active = status.lower() == "true"
    s_sty  = _TDG if active else _TDR
    label  = "True (Active)" if active else "False (Inactive)"
    body   = (
        f"<tr style='background:#e8f6ff;'>"
        f"<td style='{_TD}'>Tamper Protection Enabled</td>"
        f"<td style='{s_sty}'>{_esc(label)}</td>"
        f"</tr>"
    )
    intro = "<p style='font-style:italic;color:#555;margin-top:5px;'>Tamper Protection prevents unauthorized changes to Microsoft Defender security settings, blocking attackers or malicious tools from disabling real-time protection, altering configurations, or stopping critical services.</p>"
    note  = ("*Tamper Protection is enabled, ensuring that key security configurations cannot be modified by malware, attackers, or unauthorized users.*"
             if active else
             "*Tamper Protection is NOT active. Malware could potentially disable Defender settings.*")
    nc    = "#27ae60" if active else "#c0392b"
    return (f"<br><h2>Microsoft Defender Tamper Protection Status</h2>{intro}" +
            _table(_head("Feature", "Status"), body, note, nc))


# ── 10. Defender / Antivirus ─────────────────────────────────────────────────
def format_device_defender(sections):
    lines = sections.get(11, {}).get("lines", [])
    rt  = _get(lines, r"RealTimeProtectionEnabled\s*:\s*(.+)")
    am  = _get(lines, r"AMServiceEnabled\s*:\s*(.+)")
    body = (
        f"<tr>"
        f"<td style='{_TD}'>Windows Defender</td>"
        f"<td style='{_TDG if rt.lower()=='true' else _TDR}'>{_esc(rt)}</td>"
        f"<td style='{_TDG if am.lower()=='true' else _TDR}'>{_esc(am)}</td>"
        f"</tr>"
    )
    note = ("This section verifies the status of the antivirus and real-time protection features. "
            "Ensuring that antivirus and real-time scanning are enabled is critical for preventing malware infections and detecting threats as they occur.")
    return (f"<br><h2>Defender / Antivirus</h2>" +
            _table(_head("Antivirus", "Real-Time Protection", "Enabled"), body, note))


# ── 11. Installed HotFixes ────────────────────────────────────────────────────
def format_device_hotfixes(sections):
    lines = sections.get(13, {}).get("lines", [])
    entries = []
    for l in lines:
        m = _re.match(r"(KB\d+)\s+([\d\-]+ [\d:]+|Not Installed)", l)
        if m: entries.append((m.group(1), m.group(2)))
    if not entries:
        return "<br><h2>Installed Hotfixes</h2><p><b>No hotfix data available.</b></p>"
    body = ""
    for kb, date in entries:
        installed = "Not Installed" not in date
        s_sty = _TDG if installed else _TDR
        body += (
            f"<tr>"
            f"<td style='{_TD}'>{_esc(kb)}</td>"
            f"<td style='{_TD}'>{_esc(date if installed else '-')}</td>"
            f"<td style='{s_sty}'>{'Installed' if installed else 'Not Installed'}</td>"
            f"</tr>"
        )
    return (f"<br><h2>Installed Hotfixes</h2>" +
            _table(_head("HotFix ID", "Installed On", "Status"), body))


# ── 12. Administrators Group ─────────────────────────────────────────────────
def format_device_admin_users(sections):
    lines  = sections.get(15, {}).get("lines", [])
    blocks = _kv_blocks(lines)
    if not blocks:
        return "<br><h2>Administrators Group Accounts</h2><p><b>No data available.</b></p>"
    body = ""
    for b in blocks:
        name  = b.get("Name", "")
        oclass= b.get("ObjectClass", "")
        is_sid = name.startswith("S-")
        row_s = " style='background:#f8d7da;'" if is_sid else ""
        nc_sty= _TDR if is_sid else _TD
        body += (
            f"<tr{row_s}>"
            f"<td style='{_TD}'>{_esc(name)}</td>"
            f"<td style='{nc_sty}'>{_esc(oclass)}</td>"
            f"</tr>"
        )
    intro = "<p style='font-style:italic;color:#555;margin-top:5px;'>This section lists accounts with administrative privileges. The Object Class field shows whether an entry is a valid user or an unresolved SID, which may indicate orphaned or unknown accounts that should be reviewed for security risks.</p>"
    note  = "**Unknown or unresolved SID entries should be validated and removed if not needed, as attackers often use abandoned SID references to maintain hidden persistence on systems.*"
    return (f"<br><h2>Administrators Group Accounts</h2>{intro}" +
            _table(_head("Name", "Object Class"), body, note, "#c0392b"))


# ── 13. OS / Architecture ────────────────────────────────────────────────────
def format_device_os_arch(sections):
    lines = sections.get(14, {}).get("lines", [])
    os_name  = _get(lines, r"OS Name\s*:\s*(.+)")
    os_ver   = _get(lines, r"OS Version\s*:\s*(.+)")
    os_build = _get(lines, r"OS Build Number\s*:\s*(.+)")
    os_disp  = _get(lines, r"OS Display Version\s*:\s*(.+)")
    arch     = _get(lines, r"Architecture\s*:\s*(.+)")
    prod_id  = _get(lines, r"Product ID\s*:\s*(.+)")
    dep      = _get(lines, r"Data Execution Prevention\s*:\s*(.+)")
    body = (
        f"<tr>"
        f"<td style='{_TD}'>{_esc(os_name)}</td>"
        f"<td style='{_TD}'>{_esc(os_ver)}</td>"
        f"<td style='{_TD}'>{_esc(os_build)}</td>"
        f"<td style='{_TD}'>{_esc(os_disp)}</td>"
        f"<td style='{_TD}'>{_esc(arch)}</td>"
        f"<td style='{_TD}'>{_esc(prod_id)}</td>"
        f"<td style='{_TD}'>{_esc(dep)}</td>"
        f"</tr>"
    )
    note = "**This section summarizes key operating system details to verify version, architecture, licensing, and security features like Data Execution Prevention."
    return (f"<br><h2>OS / Architecture</h2>" +
            _table(_head("OS Name","OS Version","OS Build Number","OS Display Version","Architecture","Product ID","Data Execution Prevention"),
                   body, note))


# ── 14. OS CSDVersion ────────────────────────────────────────────────────────
def format_device_csd_version(sections):
    lines   = sections.get(6, {}).get("lines", [])
    caption = _get(lines, r"Caption\s*:\s*(.+)")
    version = _get(lines, r"Version\s*:\s*(.+)")
    build   = _get(lines, r"BuildNumber\s*:\s*(.+)")
    csd     = _get(lines, r"CSDVersion\s*:\s*(.+)", "N/A")
    if not csd or csd.strip() == "":
        csd = "N/A"
    body = (
        f"<tr style='background:#e8f6ff;'>"
        f"<td style='{_TD}'>{_esc(caption)}</td>"
        f"<td style='{_TD}'>{_esc(version)}</td>"
        f"<td style='{_TD}'>{_esc(build)}</td>"
        f"<td style='{_TD};color:#555;font-weight:bold;'>{_esc(csd)}</td>"
        f"</tr>"
    )
    intro = "<p style='font-style:italic;color:#555;margin-top:5px;'>Customer Service Pack (CSD) version indicates the service pack level installed on the operating system. Modern Windows versions typically do not use service packs, as updates are delivered through cumulative updates.</p>"
    note = "*No service pack layer is reported, which is expected for modern Windows 11 releases where updates are handled through cumulative servicing.*"
    return (f"<br><h2>OS CSDVersion (Service Pack Level)</h2>{intro}" +
            _table(_head("OS Caption", "Version", "Build Number", "CSDVersion"), body, note))


# ── 15. Windows License Status ───────────────────────────────────────────────
def format_device_license(sections):
    lines = sections.get(17, {}).get("lines", [])
    # License line: "Description    LicenseStatus" then data rows
    desc, lic_status = "Windows(R) Operating System, RETAIL channel", "Unknown"
    for l in lines:
        m = _re.match(r"(Windows.*?)\s{2,}(\d+)", l)
        if m:
            desc       = m.group(1).strip()
            lic_status = m.group(2).strip()
            break
    is_licensed = lic_status == "1"
    s_sty = _TDG if is_licensed else _TDR
    label = f"Licensed (Status: {lic_status})" if is_licensed else f"Unlicensed (Status: {lic_status})"
    body = (
        f"<tr style='background:#e8f6ff;'>"
        f"<td style='{_TD}'>{_esc(desc)}</td>"
        f"<td style='{s_sty}'>{_esc(label)}</td>"
        f"</tr>"
    )
    # Reference table — styled the same as all other report tables
    ref_rows = "".join(
        f"<tr style='background:#e8f6ff;'>"
        f"<td style='{_TD}text-align:center;'>{code}</td>"
        f"<td style='{_TD}'>{meaning}</td>"
        f"</tr>"
        for code, meaning in [
            ("0", "Unlicensed (Not activated)"),
            ("<strong>1</strong>", "<strong>Licensed / Activated (Valid)</strong>"),
            ("2", "Out-of-Box Grace Period (Trial Mode)"),
            ("3", "Out-of-Tolerance Grace (Hardware changed)"),
            ("4", "Non-Genuine Grace (Pirated / failed activation)"),
            ("5", "Notification Mode (Activation watermark shown)"),
            ("6", "Extended Grace (Temporary extension)"),
        ]
    )
    ref_table = (
        "<br><h3>License Status Codes Reference</h3>"
        f"<table style='width:100%;border-collapse:collapse;'>"
        f"<tr>{_head('License Status Value', 'Meaning')}</tr>"
        f"{ref_rows}"
        f"</table>"
    )
    intro = "<p style='font-style:italic;color:#555;margin-top:5px;'>This section verifies whether the operating system is properly activated and licensed. A valid license ensures full system functionality, security updates, and compliance.</p>"
    note  = f"*License Status: {'The system is fully activated with a valid retail license, ensuring full functionality and ongoing security updates.' if is_licensed else 'The system license status requires attention.'}*"
    nc    = "#27ae60" if is_licensed else "#c0392b"
    return (f"<br><h2>Windows License Status</h2>{intro}" +
            _table(_head("Description", "License Status"), body, note, nc) + ref_table)


# ── 16. Kernel Version ───────────────────────────────────────────────────────
def format_device_kernel(sections):
    lines  = sections.get(7, {}).get("lines", [])
    kernel = next((l for l in lines if _re.match(r"\d+\.\d+", l)), "N/A")
    # Minimum recommended: 10.0.26100.0
    try:
        parts = [int(x) for x in kernel.split(".")]
        min_parts = [10, 0, 26100, 0]
        up_to_date = parts >= min_parts
    except Exception:
        up_to_date = None

    if up_to_date is True:
        s_sty, status_label = _TDG, "Up-to-Date"
    elif up_to_date is False:
        s_sty, status_label = _TDR, "Outdated — Update Recommended"
    else:
        s_sty, status_label = _TD, "Unknown"

    body = (
        f"<tr style='background:#e8f6ff;'>"
        f"<td style='{_TD}'>C:\\Windows\\System32\\ntoskrnl.exe</td>"
        f"<td style='{_TD}'>{_esc(kernel)}</td>"
        f"<td style='{s_sty}'>{status_label}</td>"
        f"</tr>"
    )
    intro = "<p style='font-style:italic;color:#555;margin-top:5px;'>The Windows kernel (ntoskrnl.exe) controls core system operations, memory management, and process scheduling.</p>"
    note  = ("*The kernel is running a recent version, indicating the system has applied modern stability and security patches.*"
             if up_to_date else
             "*The kernel version may be outdated. Applying the latest Windows updates is recommended.*")
    nc    = "#27ae60" if up_to_date else "#c0392b"
    return (f"<br><h2>Kernel Version (ntoskrnl.exe)</h2>{intro}" +
            _table(_head("Executable", "Product Version", "Status"), body, note, nc))


# ── 17. Port Versioning ──────────────────────────────────────────────────────
def format_device_port_versioning(sections):
    lines = sections.get(16, {}).get("lines", [])  # section 16 has nmap data
    ports = []
    for l in lines:
        m = _re.match(r"(\d+/tcp)\s+(open|filtered|closed)\s+(\S+)\s*(.*)", l)
        if m:
            ports.append((m.group(1), m.group(2), m.group(3), m.group(4).strip() or "N/A"))
    if not ports:
        return "<br><h2>Port Versioning</h2><p><b>No port scan data available.</b></p>"
    body = ""
    for port, state, svc, ver in ports:
        body += (
            f"<tr>"
            f"<td style='{_TD}'>{_esc(port)}</td>"
            f"<td style='{_TD}'>{_esc(state)}</td>"
            f"<td style='{_TD}'>{_esc(svc)}</td>"
            f"<td style='{_TD}'>{_esc(ver)}</td>"
            f"</tr>"
        )
    note = "**Multiple open network ports and exposed services were detected, indicating active communication endpoints that should be reviewed to prevent unauthorized access."
    return (f"<br><h2>Port Versioning</h2>" +
            _table(_head("PORT", "STATE", "SERVICE", "VERSION"), body, note, "#c0392b"))


# ── 18. External USB Devices ─────────────────────────────────────────────────
def format_device_usb(sections):
    lines  = sections.get(18, {}).get("lines", [])
    blocks = _kv_blocks(lines)
    if not blocks:
        return "<br><h2>External Device History</h2><p><b>No USB device history found.</b></p>"
    body = ""
    for b in blocks:
        body += (
            f"<tr style='background:#e8f6ff;'>"
            f"<td style='{_TD}'>{_esc(b.get('DeviceName','N/A'))}</td>"
            f"<td style='{_TD}'>{_esc(b.get('VID_PID','N/A'))}</td>"
            f"<td style='{_TD}'>{_esc(b.get('Serial','N/A'))}</td>"
            f"<td style='{_TD}'>{_esc(b.get('FirstSeen','N/A'))}</td>"
            f"</tr>"
        )
    intro = "<p style='font-style:italic;color:#555;margin-top:5px;'>This section tracks external USB storage devices connected to the system. Monitoring attached devices helps detect unauthorized data transfer, data exfiltration attempts, or the use of malicious USB drives.</p>"
    note  = "*Review any unknown or unexpected USB devices and remove authorisation if not required.*"
    return (f"<br><h2>External Device History</h2>{intro}" +
            _table(_head("Device Name","VID/PID","Serial Number","First Seen"), body, note))


# ── 19. RDP Security Status ──────────────────────────────────────────────────
def format_device_rdp(sections):
    lines       = sections.get(19, {}).get("lines", [])
    rdp_en      = _get(lines, r"RDP Enabled.*?:\s*(.+)")
    nla         = _get(lines, r"Network Level Authentication.*?:\s*(.+)")
    fw          = _get(lines, r"Firewall Rules for RDP\s*:\s*(.+)")
    port_listen = _get(lines, r"RDP Port \(3389\) Listening\s*:\s*(.+)")
    logon       = _get(lines, r"Logon Auditing\s*:\s*(.+)")

    rdp_disabled = "disabled" in rdp_en.lower()
    nla_enabled  = "enabled"  in nla.lower()
    fw_blocked   = "blocked"  in fw.lower()
    port_closed  = "not open" in port_listen.lower()

    def colored_row(setting, value, good):
        sty = _TDG if good else _TDR
        bg  = " style='background:#2ecc71;color:black;'" if good else " style='background:#e8f6ff;'"
        return f"<tr{bg}><td style='{_TD}'>{_esc(setting)}</td><td style='{sty}'>{_esc(value)}</td></tr>"

    body = (
        colored_row("RDP Enabled (fDenyTSConnections)", ("❌ Disabled" if rdp_disabled else "✅ Enabled"), rdp_disabled) +
        colored_row("Network Level Authentication (NLA)", nla, nla_enabled) +
        colored_row("Firewall Rules for RDP", fw, fw_blocked) +
        colored_row("RDP Port (3389) Listening", ("🔒 Not Open" if port_closed else port_listen), port_closed) +
        f"<tr style='background:#fce4e4;'><td style='{_TD}'>Logon Auditing</td><td style='{_TD}'>⚠️ {_esc(logon)}</td></tr>"
    )
    intro = "<p style='font-style:italic;color:#555;margin-top:5px;'>This section evaluates whether Remote Desktop Protocol (RDP) is enabled, properly secured, and protected by firewall rules. Securing RDP is critical, as it is one of the most commonly exploited entry points for ransomware and remote attacks.</p>"
    note  = "*RDP is currently disabled, firewall rules are inactive, and no active listening session exists — reducing remote attack exposure. NLA is enabled, strengthening security if RDP is ever enabled.*"
    return (f"<br><h2>Remote Desktop (RDP) Security Status</h2>{intro}" +
            _table(_head("Setting", "Status"), body, note))


# ── 20. Password Complexity Policy ──────────────────────────────────────────
def format_device_password_policy(sections):
    lines = sections.get(20, {}).get("lines", [])
    all_text = " ".join(lines).lower()
    if "error" in all_text or "could not" in all_text or "denied" in all_text:
        status  = "❌ Disabled"
        s_sty   = _TDR
        bg      = " style='background:#f8d7da;'"
        note    = "*Password complexity is currently disabled. This means users may create weak passwords, increasing vulnerability to credential brute-force or password spraying attacks. Enabling this policy is strongly recommended.*"
        nc      = "#c0392b"
    else:
        enabled = "enabled" in all_text or "true" in all_text
        status  = "✅ Enabled" if enabled else "❌ Disabled"
        s_sty   = _TDG if enabled else _TDR
        bg      = " style='background:#e8f6ff;'" if enabled else " style='background:#f8d7da;'"
        note    = ("*Password complexity is enabled, enforcing strong password requirements.*"
                   if enabled else
                   "*Password complexity is currently disabled. Enabling this policy is strongly recommended.*")
        nc      = "#27ae60" if enabled else "#c0392b"
    body  = f"<tr{bg}><td style='{_TD}'>Password Complexity</td><td style='{s_sty}'>{status}</td></tr>"
    intro = "<p style='font-style:italic;color:#555;margin-top:5px;'>This section checks whether Windows enforces password complexity rules, which help prevent weak or guessable passwords.</p>"
    return (f"<br><h2>Password Complexity Policy Status</h2>{intro}" +
            _table(_head("Setting", "Status"), body, note, nc))


# ── 21. Endpoint Malware Scan ────────────────────────────────────────────────
def format_device_malware_scan(scan_results):
    """
    Parses scan_results.get('Malware Scan', []) — a list of lines in format:
    FileName | Path | Status | Remediation
    Falls back gracefully if not present.
    """
    lines = scan_results.get("Malware Scan", [])
    if not lines:
        return ""  # Section omitted if no malware scan data

    body = ""
    for l in lines:
        parts = [p.strip() for p in l.split("|")]
        if len(parts) < 4:
            continue
        fname, path, status, rem = parts[0], parts[1], parts[2], parts[3]
        safe = status.lower() == "safe"
        s_sty = ("background-color:#2ecc71;color:black;font-weight:bold;"
                 if safe else
                 "background-color:#c0392b;color:black;font-weight:bold;")
        body += (
            f"<tr>"
            f"<td style='{_TD}'>{_esc(fname)}</td>"
            f"<td style='{_TD};font-size:0.85em;word-break:break-all;'>{_esc(path)}</td>"
            f"<td style='{s_sty}'>{_esc(status)}</td>"
            f"<td style='{_TD}'>{_esc(rem)}</td>"
            f"</tr>"
        )
    if not body:
        return ""
    note = "**The malware scan detected files; any items flagged as unsafe require immediate remediation to prevent potential security risks."
    return (f"<br><h2>Endpoint Malware Scan</h2>" +
            _table(_head("File-Name","Path","Status","Remediation"), body, note, "#c0392b"))


# ── 22. Firewall High-Risk Rules ─────────────────────────────────────────────
def format_device_firewall(sections):
    lines  = sections.get(21, {}).get("lines", [])
    blocks = _kv_blocks(lines)
    if not blocks:
        return "<br><h2>Firewall High-Risk Rules</h2><p><b>No high-risk firewall rules found.</b></p>"
    body = ""
    for b in blocks:
        rule    = b.get("Rule", "")
        proto   = b.get("Proto", "Any")
        ports   = b.get("Ports", "Any")
        app     = b.get("App",   "Any")
        profile = b.get("Profile", "Any")
        # Active = rule that allows wide access (App=Any AND Ports=Any)
        is_active = app.lower() == "any" and ports.lower() == "any"
        s_sty = _TDG if is_active else _TDR
        status = "Active" if is_active else "Inactive"
        # Build a human-readable description from proto+ports
        if proto.lower() in ("any", "") and ports.lower() in ("any", ""):
            desc = "Allows all protocols and ports"
        else:
            desc = f"{proto} on port(s) {ports}"
        body += (
            f"<tr>"
            f"<td style='{_TD}'>{_esc(rule)}</td>"
            f"<td style='{_TD};font-size:0.9em;'>{_esc(desc)}</td>"
            f"<td style='{s_sty}'>{status}</td>"
            f"</tr>"
        )
    intro = "<p style='font-style:italic;color:#555;margin-top:5px;'>This section lists potentially risky firewall rules that affect network traffic control. Description explains the rule purpose to help identify unnecessary exposure.</p>"
    note  = "*Active rules allow external or internal traffic flow, while inactive rules are blocked for security.*"
    return (f"<br><h2>Firewall High-Risk Rules</h2>{intro}" +
            _table(_head("Base Name","Description","Status"), body, note, "#555"))


# ── 23. Summary ──────────────────────────────────────────────────────────────
def format_device_summary(sections, scan_results):
    s5  = sections.get(5,  {}).get("lines", [])
    s11 = sections.get(11, {}).get("lines", [])
    s9  = sections.get(9,  {}).get("lines", [])
    s8  = sections.get(8,  {}).get("lines", [])
    s12 = sections.get(12, {}).get("lines", [])
    s19 = sections.get(19, {}).get("lines", [])
    s21 = sections.get(21, {}).get("lines", [])

    boot     = _get(s5,  r"BootMode\s*:\s*(.+)")
    rt       = _get(s11, r"RealTimeProtectionEnabled\s*:\s*(.+)")
    bitlock  = " ".join(s9).lower()
    tamper   = _get(s8,  r"IsTamperProtected\s*:\s*(.+)")
    edr_svc  = _get(s12, r"EDR_Services\s*:\s*(.+)")
    rdp_en   = _get(s19, r"RDP Enabled.*?:\s*(.+)")
    fw_count = len(_kv_blocks(s21))

    bits = []
    if rt.lower() == "true":
        bits.append("Microsoft Defender Antivirus with real-time protection is active")
    if tamper.lower() == "true":
        bits.append("Tamper Protection is enabled")
    if "access" not in bitlock or "denied" not in bitlock:
        bits.append("BitLocker disk encryption is configured")

    gaps = []
    if "legacy" in boot.lower():
        gaps.append("legacy BIOS boot mode without Secure Boot support")
    if edr_svc.lower() in ("none", "n/a", "not present", ""):
        gaps.append("absence of a dedicated EDR/XDR solution")
    if fw_count > 5:
        gaps.append(f"presence of {fw_count} high-risk firewall rules that increase the attack surface")
    if "disabled" not in rdp_en.lower():
        gaps.append("RDP appears enabled, which is a common ransomware entry point")

    positives = (("The endpoint benefits from several key protection mechanisms: " + ", ".join(bits) + ". ")
                 if bits else "")

    gap_text  = (("However, the assessment identified configuration gaps including: " + "; ".join(gaps) + ". ")
                 if gaps else "")

    end = ("Applying the latest available patches, reviewing administrator accounts, and enforcing security baselines "
           "are recommended to improve overall device resilience.")

    return f"<p>{positives}{gap_text}{end}</p>"


# ── 24. Conclusion ───────────────────────────────────────────────────────────
def format_device_conclusion(sections, scan_results):
    s11 = sections.get(11, {}).get("lines", [])
    s9  = sections.get(9, {}).get("lines", [])
    s5  = sections.get(5, {}).get("lines", [])
    s8  = sections.get(8, {}).get("lines", [])

    rt     = _get(s11, r"RealTimeProtectionEnabled\s*:\s*(.+)")
    tamper = _get(s8,  r"IsTamperProtected\s*:\s*(.+)")
    boot   = _get(s5,  r"BootMode\s*:\s*(.+)")
    bitlock= " ".join(s9).lower()
    has_bitlocker = "access" not in bitlock or "denied" not in bitlock

    active = []
    if rt.lower() == "true":     active.append("real-time antivirus protection")
    if tamper.lower() == "true": active.append("Defender Tamper Protection")
    if has_bitlocker:            active.append("disk encryption")

    recs = []
    if "legacy" in boot.lower(): recs.append("migrate from Legacy BIOS to UEFI with Secure Boot")
    recs.append("deploy an enterprise-grade EDR/XDR solution")
    recs.append("review and remove unknown administrator SID entries")
    recs.append("limit exposed and unnecessary open ports")
    recs.append("install the latest available security hotfixes")

    active_str = ", ".join(active) if active else "existing security controls"
    recs_str   = "; ".join(recs)

    return (
        f"<p>The endpoint is currently in a mostly secure state with {active_str} active. "
        f"To strengthen the security posture further, it is recommended to: {recs_str}. "
        f"Implementing these improvements will significantly reduce attack vectors and enhance system integrity, "
        f"resilience, and compliance with modern security standards.</p>"
    )


# ── Severity Breakdown ────────────────────────────────────────────────────────
def collect_device_findings(sections, scan_results):
    """
    Build structured endpoint findings used by the severity table + detail list.

    Severity rules:
      Critical : (reserved)
      High     : Endpoint Malware Scan — any file with status != "safe"
      Medium   : System Time Validation not OK
                 Suspicious Auto-Start Services found (any rows)
                 Tamper Protection == False
                 Defender / Antivirus real-time == False
      Low      : EDR third-party agent present
                 Boot Mode contains BIOS/Legacy
                 Partition Style is MBR
                 Latest hotfix KB5072033 is NOT present
                 License Status is Unlicensed (status != 1)
                 Kernel version < 10.0.26100.6899
    """
    findings = []

    def add(severity, name, description, remediation=""):
        findings.append(
            {
                "name": name,
                "severity": severity,
                "description": description,
                "remediation": remediation,
                "impact": "",
                "evidence": "",
                "url": "",
            }
        )

    malware_lines = scan_results.get("Malware Scan", []) or []
    if isinstance(malware_lines, str):
        malware_lines = malware_lines.splitlines()
    unsafe_files = []
    for l in malware_lines:
        parts = [p.strip() for p in str(l).split("|")]
        if len(parts) >= 3 and parts[2].lower() != "safe":
            unsafe_files.append(parts[0])
    if unsafe_files:
        add(
            "High",
            "Endpoint Malware Scan",
            f"{len(unsafe_files)} unsafe file(s) detected: {', '.join(unsafe_files)}",
            "Quarantine or remove the flagged files and re-run a full antivirus scan.",
        )

    s1 = sections.get(1, {}).get("lines", [])
    time_status = _get(s1, r"Status\s*:\s*(.+)", "")
    if time_status and time_status.strip().upper() != "OK":
        add(
            "Medium",
            "System Time Validation",
            f"Status is '{time_status}' (expected OK).",
            "Sync the system clock with a trusted NTP source and investigate unexpected time drift.",
        )

    s2 = sections.get(2, {}).get("lines", [])
    service_names = [
        _get([l], r"Name\s*:\s*(.+)", "")
        for l in s2
        if l.lower().startswith("name:")
    ]
    service_names = [n for n in service_names if n]
    if s2:
        preview = ", ".join(service_names[:8])
        more = f" (+{len(service_names) - 8} more)" if len(service_names) > 8 else ""
        add(
            "Medium",
            "Suspicious Auto-Start Services",
            f"{len(service_names) or len(s2)} auto-start service(s) flagged"
            + (f": {preview}{more}." if preview else "."),
            "Review each auto-start service, disable unused ones, and verify publisher/path integrity.",
        )

    s8 = sections.get(8, {}).get("lines", [])
    tamper = _get(s8, r"IsTamperProtected\s*:\s*(.+)", "")
    if tamper.strip().lower() == "false":
        add(
            "Medium",
            "Microsoft Defender Tamper Protection",
            "Tamper Protection is disabled.",
            "Enable Tamper Protection in Windows Security → Virus & threat protection settings.",
        )

    s11 = sections.get(11, {}).get("lines", [])
    rt = _get(s11, r"RealTimeProtectionEnabled\s*:\s*(.+)", "")
    if rt.strip().lower() == "false":
        add(
            "Medium",
            "Defender / Antivirus",
            "Real-Time Protection is disabled.",
            "Enable real-time protection and confirm antivirus signatures are up to date.",
        )

    s12 = sections.get(12, {}).get("lines", [])
    edr_proc = _get(s12, r"EDR_Processes\s*:\s*(.+)", "")
    ms_keywords = ("microsoftwindows", "windows", "windefend", "sense", "mdcoresvc", "mddlpsvc")
    if edr_proc and edr_proc.lower() not in ("none", "not present", "n/a", ""):
        procs = [p.strip() for p in edr_proc.split(",") if p.strip()]
        third_party = [p for p in procs if not any(k in p.lower() for k in ms_keywords)]
        if third_party:
            add(
                "Low",
                "Outside EDR / XDR",
                f"Third-party agent(s) present: {', '.join(third_party)}",
                "Confirm these agents are approved security tools; remove unknown EDR processes.",
            )

    s5 = sections.get(5, {}).get("lines", [])
    boot = _get(s5, r"BootMode\s*:\s*(.+)", "")
    if "legacy" in boot.lower() or "bios" in boot.lower():
        add(
            "Low",
            "Boot Mode & Secure Boot",
            f"Legacy BIOS detected ('{boot}'). UEFI with Secure Boot is recommended.",
            "Migrate the disk to GPT/UEFI and enable Secure Boot in firmware settings.",
        )

    s10 = sections.get(10, {}).get("lines", [])
    partition = _get(s10, r"PartitionStyle\s*:\s*(.+)", "")
    if "mbr" in partition.lower():
        add(
            "Low",
            "Disk Partition Style",
            "MBR partition detected. GPT is recommended.",
            "Convert the system disk to GPT when hardware and recovery options allow.",
        )

    target_kb = "KB5072033"
    s13 = sections.get(13, {}).get("lines", [])
    kb_ids = [_re.search(r"(KB\d+)", l).group(1) for l in s13 if _re.search(r"KB\d+", l)]
    if target_kb not in kb_ids:
        add(
            "Low",
            "Installed Hotfixes",
            f"Latest recommended hotfix {target_kb} is not installed.",
            f"Install Windows Update package {target_kb} (or the current cumulative update) and reboot.",
        )

    s17 = sections.get(17, {}).get("lines", [])
    lic_status = "Unknown"
    for l in s17:
        m = _re.match(r"Windows.*?\s{2,}(\d+)", l)
        if m:
            lic_status = m.group(1).strip()
            break
    if lic_status != "1":
        add(
            "Low",
            "Windows License Status",
            f"Unlicensed or non-standard activation (status code: {lic_status}).",
            "Activate Windows with a valid license and verify licensing health with `slmgr /dlv`.",
        )

    s7 = sections.get(7, {}).get("lines", [])
    kernel = next((l for l in s7 if _re.match(r"\d+\.\d+", l)), "")
    if kernel:
        try:
            parts_k = [int(x) for x in kernel.split(".")]
            min_k = [10, 0, 26100, 6899]
            if parts_k < min_k:
                add(
                    "Low",
                    "Kernel Version",
                    f"{kernel} is below recommended minimum 10.0.26100.6899.",
                    "Install the latest Windows cumulative updates to raise the kernel build.",
                )
        except Exception:
            pass

    return findings


def format_device_severity_breakdown(sections, scan_results):
    """Counts findings per severity level and renders summary + detail list."""
    findings = collect_device_findings(sections, scan_results)
    critical = [f for f in findings if f["severity"] == "Critical"]
    high = [f for f in findings if f["severity"] == "High"]
    medium = [f for f in findings if f["severity"] == "Medium"]
    low = [f for f in findings if f["severity"] == "Low"]
    total = len(findings)

    th_style = ("background:#4a4a4a;color:#fff;font-weight:bold;"
                "padding:12px 16px;text-align:center;font-size:0.95em;")

    def _row(label, color, text_color, items):
        return (
            f"<tr>"
            f"<td style='background:{color};color:{text_color};font-weight:bold;"
            f"padding:11px 16px;text-align:center;border:1px solid #ccc;'>{label}</td>"
            f"<td style='background:{color};color:{text_color};font-weight:bold;"
            f"padding:11px 16px;text-align:center;border:1px solid #ccc;'>{len(items)}</td>"
            f"</tr>"
        )

    sev_table = f"""
<table style='width:100%;border-collapse:collapse;margin:12px 0 18px 0;'>
  <tr>
    <th style='{th_style}border:1px solid #555;width:70%;'>Vulnerability Risk</th>
    <th style='{th_style}border:1px solid #555;width:30%;'>Unique Count</th>
  </tr>
  {_row("Critical Severity Vulnerabilities", "#c0392b", "#fff", critical)}
  {_row("High Severity Vulnerabilities",     "#e67e22", "#fff", high)}
  {_row("Medium Severity Vulnerabilities",   "#f1c40f", "#222", medium)}
  {_row("Low Severity Vulnerabilities",      "#27ae60", "#fff", low)}
  <tr>
    <td style='padding:11px 16px;text-align:center;border:1px solid #ccc;
               font-weight:bold;background:#f4f4f4;color:#222;'>Total Vulnerabilities</td>
    <td style='padding:11px 16px;text-align:center;border:1px solid #ccc;
               font-weight:bold;background:#f4f4f4;color:#222;'>{total}</td>
  </tr>
</table>"""

    color_map = {
        "Critical": "#c0392b",
        "High": "#e67e22",
        "Medium": "#f1c40f",
        "Low": "#27ae60",
        "Info": "#7f8c8d",
    }
    detail_rows = ""
    for f in findings:
        sev = f["severity"]
        color = color_map.get(sev, "#7f8c8d")
        detail_rows += (
            f"<tr>"
            f"<td style='padding:10px 14px;border:1px solid #ddd;'>"
            f"<span style='display:inline-block;background:{color};color:#fff;"
            f"border-radius:999px;padding:3px 10px;font-size:12px;font-weight:700;'>{_esc(sev)}</span></td>"
            f"<td style='padding:10px 14px;border:1px solid #ddd;'>"
            f"<div style='font-weight:700;margin-bottom:4px;'>{_esc(f['name'])}</div>"
            f"<div style='color:#444;margin-bottom:4px;'>{_esc(f['description'])}</div>"
            f"<div style='color:#666;font-size:0.92em;'><b>Remediation:</b> {_esc(f.get('remediation') or 'Review and remediate according to policy.')}</div>"
            f"</td></tr>"
        )

    details = ""
    if findings:
        details = f"""
<br><h2 style='margin-bottom:6px;'>Finding Details</h2>
<p style='color:#555;margin:0 0 10px 0;'>Expandable detail for each counted issue — same items as the severity totals above.</p>
<table class='endpoint-findings' style='width:100%;border-collapse:collapse;margin:0 0 18px 0;'>
  <tr>
    <th style='{th_style}border:1px solid #555;width:120px;'>Severity</th>
    <th style='{th_style}border:1px solid #555;'>Finding</th>
  </tr>
  {detail_rows}
</table>"""

    return (
        "<br><h2 style='margin-bottom:6px;'>Severity Breakdown</h2>"
        f"{sev_table}"
        f"{details}"
    )




# ── Master report generator ───────────────────────────────────────────────────
def Device_generate_report(scan_results, template_name="device_report.html",
                           output_name="Device_final_report.html",
                           resource_path=None, write_path=None):

    if resource_path is None:
        resource_path = os.path.abspath(
            os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    if write_path is None:
        output_path = None
    else:
        output_path = os.path.join(write_path, output_name)

    template_path = os.path.join(resource_path, template_name)

    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template file not found: {template_path}")

    with open(template_path, "r", encoding="utf-8") as f:
        html = f.read()

    raw_lines = scan_results.get("Device Scan", [])
    if isinstance(raw_lines, str):
        raw_lines = raw_lines.splitlines()
    sections = parse_device_sections(raw_lines)

    html = html.replace("{{ SCAN_DATE }}",          scan_results.get("Scan Date", "N/A"))
    # Build enriched target: "IP (DeviceName)" using Computer from System Time Validation
    _s1_lines   = sections.get(1, {}).get("lines", [])
    _device_name = _get(_s1_lines, r"Computer\s*:\s*(.+)", "").strip()
    _raw_target  = scan_results.get("Target", "Local Device")
    if _device_name and _device_name.lower() not in _raw_target.lower():
        _target_str = f"{_raw_target} ({_device_name})"
    else:
        _target_str = _raw_target
    html = html.replace("{{ TARGET }}",             _target_str)

    html = html.replace("{{ EXECUTIVE_SUMMARY }}",      format_device_summary(sections, scan_results))
    html = html.replace("{{ SEVERITY_BREAKDOWN }}",    format_device_severity_breakdown(sections, scan_results))
    html = html.replace("{{ TIME_VALIDATION }}",    format_device_time_validation(sections))
    html = html.replace("{{ DEFAULT_SERVICES }}",   format_device_default_services(sections))
    html = html.replace("{{ AUTO_SERVICES }}",      format_device_suspicious_services(sections))
    html = html.replace("{{ EDR_STATUS }}",         format_device_edr(sections))
    html = html.replace("{{ ATP_STATUS }}",         format_device_atp(sections))
    html = html.replace("{{ BOOT_MODE }}",          format_device_boot_mode(sections))
    html = html.replace("{{ PARTITION_STYLE }}",    format_device_partition(sections))
    html = html.replace("{{ BITLOCKER }}",          format_device_bitlocker(sections))
    html = html.replace("{{ TAMPER_PROTECTION }}",  format_device_tamper(sections))
    html = html.replace("{{ DEFENDER_STATUS }}",    format_device_defender(sections))
    html = html.replace("{{ HOTFIXES }}",           format_device_hotfixes(sections))
    html = html.replace("{{ ADMIN_USERS }}",        format_device_admin_users(sections))
    html = html.replace("{{ OS_ARCH }}",            format_device_os_arch(sections))
    html = html.replace("{{ CSD_VERSION }}",        format_device_csd_version(sections))
    html = html.replace("{{ LICENSE_STATUS }}",     format_device_license(sections))
    html = html.replace("{{ KERNEL_VERSION }}",     format_device_kernel(sections))
    html = html.replace("{{ PORT_VERSIONING }}",    format_device_port_versioning(sections))
    html = html.replace("{{ USB_DEVICES }}",        format_device_usb(sections))
    html = html.replace("{{ RDP_STATUS }}",         format_device_rdp(sections))
    html = html.replace("{{ PASSWORD_POLICY }}",    format_device_password_policy(sections))
    html = html.replace("{{ MALWARE_SCAN }}",       format_device_malware_scan(scan_results))
    html = html.replace("{{ FIREWALL_RULES }}",     format_device_firewall(sections))
    html = html.replace("{{ CONCLUSION }}",         format_device_conclusion(sections, scan_results))

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"Device report generated: {output_path}")

    return html

