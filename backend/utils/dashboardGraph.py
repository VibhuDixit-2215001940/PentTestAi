import re

def categorize_severity(score: str) -> str:
    score = float(score)
    if score >= 9.0:
        return "Critical"
    elif score >= 7.0:
        return "High"
    elif score >= 4.0:
        return "Medium"
    else:
        return "Low"

def extract_vulnerabilities_nmap(raw_text: str):
    results = []
    current_ip = None
    ip_vulns = {}
    lines = raw_text.splitlines()
    for line in lines:
        ip_match = re.match(r"Nmap scan report for ([\d.]+)", line)
        if ip_match:
            current_ip = ip_match.group(1)
            ip_vulns[current_ip] = []

        cve_match = re.search(r"(CVE-\d{4}-\d{4,5})", line)
        if cve_match and current_ip:
            cve_id = cve_match.group(1)
            dummy_score = "7.5"
            severity = categorize_severity(dummy_score)
            ip_vulns[current_ip].append({
                "name": cve_id,
                "severity": severity,
                "score": dummy_score
            })

    for ip, vulns in ip_vulns.items():
        results.append({ip: vulns})

    return results
