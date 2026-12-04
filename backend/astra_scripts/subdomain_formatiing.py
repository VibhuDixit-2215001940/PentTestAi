import os
import sys
import re
import html
from jinja2 import Template

# Add current directory to sys.path to ensure local imports work regardless of execution context
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from .formating import *
except (ImportError, ValueError):
    from formating import *

# Overrides for Subdomain-specific scan keys (Nmap - Service & Vulnerability Scan)

def get_severity_table(scan_results):
    raw_data = scan_results.get("Nmap - Service & Vulnerability Scan", "N.A.")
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

def format_vuln_results(scan_results, premium_user=True):
    """Formats CVE scan results for subdomains into HTML."""
    try:
        if not isinstance(scan_results, dict):
            return "<p>Error: Invalid scan results format</p>"

        raw_data = scan_results.get("Nmap - Service & Vulnerability Scan", "N.A.")
        if not raw_data or raw_data.strip() in ["N.A.", ""]:
            return "<h2>Vulnerability Scan Results</h2><p><b>No vulnerabilities found.</b></p>"

        # Do not parse CVEs if the target host resolution failed or Nmap scanned 0 hosts
        if "Failed to resolve" in raw_data or "0 hosts scanned" in raw_data or "0 IP addresses" in raw_data:
            return "<h2>Vulnerability Scan Results</h2><p><b>No vulnerabilities found.</b></p>"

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
            report_parts.append(f"<p><strong>Total Vulnerabilities Detected:</strong> {len(cve_entries)}</p>")
            for _ in cve_entries:
                report_parts.append("""
                <div style="border-left: 5px solid #ccc; padding: 10px; margin-bottom: 10px; background: #f9f9f9;">
                    <h3 style="color: #999;">CVE-XXXX-XXXX <span style="color: #999;">(Severity: --)</span></h3>
                    <p><strong>Description:</strong> <span style="color: #bbb;">[Premium Content Hidden]</span></p>
                </div>
                """)
            return ''.join(report_parts)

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

            # Clean and format description
            clean_desc = description.replace("<br>", " ").replace("\n", " ")
            clean_desc = re.sub(r'\s+', ' ', clean_desc).strip()

            # Format remediation
            if isinstance(remediation, list):
                remediation_clean = " ".join(remediation).strip()
            else:
                remediation_clean = str(remediation).strip()
            if (not remediation_clean or 
                "no recommendations available" in remediation_clean.lower() or 
                "no specific recommendation" in remediation_clean.lower()):
                remediation_html = (
                    "<ul>"
                    "<li>Apply vendor-supplied security patches or software updates as soon as they are released.</li>"
                    "<li>Review configuration settings for the affected service/daemon, keeping it hardened.</li>"
                    "<li>Limit network access to the exposed service using network firewalls or access control lists.</li>"
                    "</ul>"
                )
            else:
                if isinstance(remediation, list):
                    remediation_html = "<ul>" + "".join(f"<li>{r.lstrip('- ').strip()}</li>" for r in remediation if r.strip()) + "</ul>"
                elif isinstance(remediation, str):
                    remediation_points = [r.strip() for r in remediation.split("\n") if r.strip()]
                    cleaned_points = []
                    for r in remediation_points:
                        item = r.lstrip('- ').strip()
                        if item:
                            cleaned_points.append(item)
                    if cleaned_points:
                        remediation_html = "<ul>" + "".join(f"<li>{item}</li>" for item in cleaned_points) + "</ul>"
                    else:
                        remediation_html = "<ul><li>Apply the latest vendor updates and restrict exposure.</li></ul>"

            # Deduplicate and format references
            refs = cve_data.get('references', [])
            unique_refs = []
            for rlink in refs:
                if rlink and rlink not in unique_refs:
                    unique_refs.append(rlink)

            references_html = ""
            if unique_refs:
                safe_id = cve_id.replace('-', '_')
                references_html = "<ul>"
                for i, rlink in enumerate(unique_refs):
                    display_style = "list-item" if i < 5 else "none"
                    class_attr = f"class='ref-item-{safe_id}'" if i >= 5 else ""
                    disp_text = rlink
                    if len(disp_text) > 75:
                        disp_text = disp_text[:72] + "..."
                    references_html += f"<li {class_attr} style='display: {display_style};'><a href='{rlink}' target='_blank' style='word-break: break-all; color: #007bff; text-decoration: none;'>{html.escape(disp_text)}</a></li>"
                if len(unique_refs) > 5:
                    references_html += f'<a href="javascript:void(0)" onclick="var items=document.querySelectorAll(\'.ref-item-{safe_id}\');var isHidden=items[0].style.display===\'none\';items.forEach(function(item){{item.style.display=isHidden?\'list-item\':\'none\';}});this.innerText=isHidden?\'Show less\':\'Show all ({len(unique_refs)})\';" style="cursor:pointer;color:#007bff;font-size:0.9em;font-weight:bold;">Show all ({len(unique_refs)})</a>'
                references_html += "</ul>"
            else:
                references_html = "<p>No references available.</p>"

            report_parts.append(f"""
            <div style="border-left: 5px solid {color}; padding: 10px; margin-bottom: 10px;">
                <h3><a href='{link}' target='_blank' style='color: {color};'>{cve_id}</a> <span style='color: {color};'>(Severity: {score})</span></h3>
                <div class="cve-tables-wrap">
                    <div class="epss-title">EPSS [EXPLOIT PREDICTION SCORING SYSTEM]</div>
                    <div class="epss-card">
                        <div>
                            <span class="lbl">EPSS Probability</span>
                            <span class="val">{epss.get('epss', 'N/A')}</span>
                        </div>
                        <div>
                            <span class="lbl">EPSS Percentile</span>
                            <span class="val">{epss.get('percentile', 'N/A')}</span>
                        </div>
                        <div>
                            <span class="lbl">FIRST Date</span>
                            <span class="val">{epss.get('date', 'N/A')}</span>
                        </div>
                    </div>
                    <div class="epss-title">CVE DETAILS</div>
                    <table class="report-table-cve">
                        <thead>
                            <tr>
                                <th>CVE published</th>
                                <th>CWE ID</th>
                                <th>CWE meaning</th>
                                <th>CVSS vector string</th>
                                <th>References</th>
                                <th>Modified date</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td>{str(cve_data.get('published','N/A')).split('T')[0]}</td>
                                <td>{cve_data.get('cwe_id','N/A')}</td>
                                <td>{get_cwe_name(cve_data.get('cwe_id','N/A'))}</td>
                                <td>{cve_data.get('cvss_vector','N/A')}</td>
                                <td>{cve_data.get('source_identifier','N/A')}</td>
                                <td>{str(cve_data.get('last_modified','N/A')).split('T')[0]}</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
                {cvss_visual_block}
                <p><strong>Description:</strong> {clean_desc}</p>
                <p><strong>Remediation:</strong></p>{remediation_html}
                {f"<p><strong>References:</strong></p>{references_html}" if unique_refs else ""}
            </div>
            """)
        return "".join(report_parts)
    except Exception as e:
        return f"<p>Error formatting vulnerabilities: {e}</p>"

def format_nmap_results(scan_results, premium_user=True):
    nmap_data = scan_results.get("Nmap - Service & Vulnerability Scan", "N.A.")
    if nmap_data == "N.A." or not nmap_data.strip():
        return {"Open Ports": "<b>No open ports detected</b>"}
    
    extracted_info = {}
    host_match = re.search(r"Nmap scan report for\s+(.+?)(?:\s+\(([\d.]+)\))?$", nmap_data, re.MULTILINE)
    if host_match:
        extracted_info["Target Host"] = host_match.group(1)
        extracted_info["IP Address"] = host_match.group(2) if host_match.group(2) else host_match.group(1)

    status_match = re.search(r"Host is up \(([\d.]+s) latency\)", nmap_data)
    extracted_info["Host Status"] = f"Up ({status_match.group(1)} latency)" if status_match else "Down"

    ports = re.findall(r"(\d+/tcp)\s+open\s+(\S+)", nmap_data)
    port_list = []
    if ports:
        for port, service in ports:
            port_number = int(port.split("/")[0])
            if premium_user or port_number in [22, 80, 443]:
                port_list.append(f"{port} ({service})")
            else:
                port_list.append("Hidden (Premium)")
        if not premium_user:
            port_list.append("Upgrade to premium for full list")
        extracted_info["Open Ports"] = ", ".join(port_list)
    else:
        extracted_info["Open Ports"] = "<b>No open ports detected</b>"

    match = re.search(r"Device type:\s*(.+)", nmap_data)
    extracted_info["Device Type"] = match.group(1) if match else "Unknown"

    match = re.search(r"Aggressive OS guesses:\s*(.+)", nmap_data)
    extracted_info["Detected OS"] = match.group(1).split(",")[0] if match else "Unknown"

    match = re.search(r"Network Distance:\s*(\d+) hops", nmap_data)
    extracted_info["Network Distance"] = f"{match.group(1)} hops" if match else "Unknown"

    return extracted_info

# Helper to format RDAP domain registration data
def format_rdap_data(scan_results):
    raw_data = scan_results.get("RDAP - Domain Registration Info Lookup", "N.A.")
    if raw_data == "N.A." or not raw_data.strip():
        return "<p><b>No domain registration information available.</b></p>"
    if "Invoke-RestMethod" in raw_data or "404 Not Found" in raw_data or "Error" in raw_data:
        return f"<p><b>RDAP lookup completed (No records found or service offline).</b></p>"
    
    try:
        import json
        data = json.loads(raw_data)
        if not data:
            return "<p><b>No domain registration records found.</b></p>"
        
        target = scan_results.get("Target", "Unknown")
        domain_name = data.get("ldhName", "Unknown")
        
        # Extract registrar
        registrar = "Unknown"
        entities = data.get("entities", [])
        for entity in entities:
            roles = entity.get("roles", [])
            if "registrar" in roles:
                vcard_array = entity.get("vcardArray", [])
                if len(vcard_array) > 1 and isinstance(vcard_array[1], list):
                    for field in vcard_array[1]:
                        if len(field) > 3 and field[0] == "fn":
                            registrar = field[3]
                            break
            if registrar != "Unknown":
                break
                
        # Extract events (dates)
        created_date = "Unknown"
        expired_date = "Unknown"
        updated_date = "Unknown"
        events = data.get("events", [])
        for event in events:
            action = event.get("eventAction", "")
            date_str = event.get("eventDate", "")
            if date_str:
                date_str = date_str.split("T")[0]
            if action == "registration":
                created_date = date_str
            elif action == "expiration":
                expired_date = date_str
            elif action == "last changed":
                updated_date = date_str
                
        # Extract nameservers
        nameservers = []
        ns_list = data.get("nameservers", [])
        for ns in ns_list:
            ns_name = ns.get("ldhName", "")
            if ns_name:
                nameservers.append(ns_name)
        nameservers_str = ", ".join(nameservers) if nameservers else "Unknown"
        
        # Extract status
        status_list = data.get("status", [])
        status_str = ", ".join(status_list) if status_list else "Active"
        
        # Build a beautiful key-value table
        table_html = f"""
        <table class="table" style="width: 100%; border-collapse: collapse; margin-top: 10px;">
            <thead>
                <tr>
                    <th colspan="2" style="padding: 10px; border: 1px solid #ddd; background-color: #555; color: white;">Target Information</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold; width: 30%;">Sub-Domain Name</td>
                    <td style="padding: 10px; border: 1px solid #ddd;">{html.escape(target)}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Domain Name</td>
                    <td style="padding: 10px; border: 1px solid #ddd;">{html.escape(domain_name)}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Registrar</td>
                    <td style="padding: 10px; border: 1px solid #ddd;">{html.escape(registrar)}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Creation Date</td>
                    <td style="padding: 10px; border: 1px solid #ddd;">{html.escape(created_date)}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Expiration Date</td>
                    <td style="padding: 10px; border: 1px solid #ddd;">{html.escape(expired_date)}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Last Updated</td>
                    <td style="padding: 10px; border: 1px solid #ddd;">{html.escape(updated_date)}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Name Servers</td>
                    <td style="padding: 10px; border: 1px solid #ddd;">{html.escape(nameservers_str)}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #ddd; font-weight: bold;">Domain Status</td>
                    <td style="padding: 10px; border: 1px solid #ddd;">{html.escape(status_str)}</td>
                </tr>
            </tbody>
        </table>
        """
        return table_html
    except Exception:
        # Fallback for plain text output
        lines = [html.escape(l.strip()) for l in raw_data.split("\n") if l.strip()]
        return "<br>".join(lines)

# Custom parser for Nslookup mapping Address and Addresses
def format_nslookup_data(scan_results):
    data = scan_results.get("Nslookup - Resolve domain to IP", "N.A.")
    if data == "N.A." or not data.strip():
        return "<b>No NSLookup data available.</b>"
    cleaned = re.sub(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])', '', data)
    
    # Extract IPs after the Name: line to filter out DNS server IP
    target_ips = []
    lines = [l.strip() for l in cleaned.split("\n") if l.strip()]
    after_name = False
    for line in lines:
        if line.lower().startswith("name:"):
            after_name = True
        elif after_name:
            ips = re.findall(r"([\d\.]+)", line)
            target_ips.extend(ips)
            
    if not target_ips:
        # Fallback logic: check for Address/Addresses
        ip_matches = re.findall(r"Address(?:es)?:?\s*([\d\.]+)", cleaned)
        if len(ip_matches) > 1:
            target_ips = ip_matches[1:]
        elif ip_matches:
            target_ips = ip_matches
            
    resolved_ips = ", ".join(target_ips) if target_ips else "Unknown"
    return f"The domain resolved to <strong>{html.escape(resolved_ips)}</strong> using the DNS server. "

# Custom WAF parser to handle "No WAF detected" instead of falling back to "Unknown WAF"
def format_waf_results(scan_results):
    waf_data = scan_results.get("Wafw00f - Detect web application firewalls", "N.A.")
    if waf_data == "N.A." or not waf_data.strip(): 
        return "<b>No WAF detected</b>"
    clean_data = re.sub(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])', '', waf_data)
    if "no waf" in clean_data.lower():
        return "<b>No WAF detected</b>"
    match = re.search(r"is behind (.+?) WAF", clean_data, re.IGNORECASE)
    if match:
        return html.escape(match.group(1))
    match2 = re.search(r"behind (.+?)$", clean_data, re.IGNORECASE)
    if match2:
        return html.escape(match2.group(1).strip())
    return "Unknown WAF"

def format_executive_summary(scan, total_vuln, target):
    security_headers = scan.get("Security Headers Check", "")
    subdomains = scan.get("Asset Finder", "")
    open_ports_web = scan.get("Nmap - Service & Vulnerability Scan", "")
    
    has_minor_issues = bool(security_headers.strip())
    
    waf_res = format_waf_results(scan)
    has_waf = waf_res not in ["No WAF detected", "Unknown WAF"]
    
    num_open_ports = 0
    if isinstance(open_ports_web, str):
        num_open_ports += open_ports_web.lower().count("open")
        
    num_subdomains = (
        len(set(filter(None, subdomains.split("\n")))) if isinstance(subdomains, str) else 0
    )
    
    summary = (
        f"<p>A comprehensive security audit and vulnerability assessment was conducted on "
        f"<strong>{target}</strong>. "
    )
    if has_waf:
        summary += f"The application is protected by a Web Application Firewall (WAF), likely identified as <strong>{waf_res}</strong>, which reduces direct exposure. "
    else:
        summary += "No Web Application Firewall was detected, leaving the application directly exposed to potential attacks. "

    if num_open_ports > 0:
        summary += f"The scan revealed <strong>{num_open_ports} open port(s)</strong>. "
    else:
        summary += "No critical open ports were identified. "

    if total_vuln > 0:
        summary += (
            f"A total of <strong>{total_vuln} unique vulnerability/vulnerabilities</strong> were found. "
            f"Immediate remediation is recommended to secure the system."
        )
    else:
        summary += "No critical vulnerabilities were detected during this scan."
    summary += "</p>"
    return summary

def format_conclusion(scan, total_vuln):
    security_headers = scan.get("Security Headers Check", "")
    open_ports_web = scan.get("Nmap - Service & Vulnerability Scan", "")

    has_minor_issues = bool(security_headers.strip())
    
    waf_res = format_waf_results(scan)
    has_waf = waf_res not in ["No WAF detected", "Unknown WAF"]
    
    num_open_ports = 0
    if isinstance(open_ports_web, str):
        num_open_ports += open_ports_web.lower().count("open")
        
    conclusion = "<p>"
    if total_vuln > 0:
        conclusion += (
            f"The assessment identified several vulnerabilities requiring attention. "
            f"Securing the open ports and patching identified software vulnerabilities should be prioritized."
        )
    else:
        conclusion += "The target application showed a solid security posture with no major vulnerabilities identified."

    if not has_waf:
        conclusion += " Implementing a WAF is highly recommended to filter malicious web traffic."
    conclusion += "</p>"
    return conclusion

def generate_security_summary(scan_results):
    nslookup_data = format_nslookup_data(scan_results)
    waf_results = format_waf_results(scan_results)

    if waf_results and waf_results.lower() not in ["not detected", "no waf detected", "unknown waf", ""]:
        waf_paragraph = (
            f"A Web Application Firewall (WAF) was detected, likely identified as <strong>{waf_results}</strong>. "
            "The presence of a WAF indicates that the application is actively employing security measures to monitor "
            "and restrict potentially malicious traffic."
        )
    else:
        waf_paragraph = (
            "No Web Application Firewall (WAF) was detected. The absence of a WAF indicates that the "
            "application may be exposed to direct attack vectors without traffic filtering."
        )

    summary_template = Template(
        '<p><strong>{{ nslookup if nslookup != "No NSLookup data available." else "" }}</strong> {{ waf }}</p>'
    )
    return summary_template.render(nslookup=nslookup_data, waf=waf_paragraph)

def generate_report(scan_results, template_name="subdomain_report.html", output_name="final_report.html", resource_path=None, write_path=None):
    """Orchestrates Subdomain Scan Report Generation."""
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
        "{{ OPEN PORTS }}": format_nmap_results(scan_results).get("Open Ports", "N.A."),
        "{{ RDAP_TABLE }}": format_rdap_data(scan_results)
    }

    for k, v in replacements.items():
        report = report.replace(k, str(v))

    if write_path:
        with open(os.path.join(write_path, output_name), "w", encoding="utf-8") as f:
            f.write(report)

    return report
