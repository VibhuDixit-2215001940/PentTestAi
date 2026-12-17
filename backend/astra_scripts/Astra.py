import re
import sys
import argparse
import ipaddress
import os
from urllib.parse import urlparse
# Add current directory to sys.path to ensure local imports work regardless of execution context
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from .astra_utils import url_maker, helper
    from .web_scanner import run_web_scan
    from .subdomain_scanner import run_subdomain_scan
    from .network_scanner import run_network_scan
    from .endpoint_scanner import run_endpoint_scan
    from .ping_scanner import run_ping_scan
    from .iso_scanner import run_iso_scan
    from .style import logo
except (ImportError, ValueError):
    from astra_utils import url_maker, helper
    from web_scanner import run_web_scan
    from subdomain_scanner import run_subdomain_scan
    from network_scanner import run_network_scan
    from endpoint_scanner import run_endpoint_scan
    from ping_scanner import run_ping_scan
    from iso_scanner import run_iso_scan
    from style import logo

def is_ip_or_network(target):
    try:
        if not target: return False
        # Remove protocol if present for validation
        clean_target = target.split("//")[-1].split("/")[0]
        # Check if it's a valid IP or Network
        ipaddress.ip_network(clean_target, strict=False)
        return True
    except ValueError:
        return False

def is_subdomain(url):
    """
    Returns:
    True  -> if URL is a subdomain
    False -> if URL is a main/root domain
    """

    # Add scheme if missing
    if not url.startswith(("http://", "https://")):
        url = "http://" + url

    # Parse URL
    parsed = urlparse(url)
    host = parsed.hostname

    # Invalid URL check
    if not host:
        return False

    # Lazy import — endpoint/network scans must not require this package.
    import tldextract

    # Extract domain parts
    extracted = tldextract.extract(host)

    # Check if subdomain exists
    return bool(extracted.subdomain)

def get_parser():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('-h', '--help', action='store_true', help='Show help message and exit.')
    parser.add_argument('-u', '--update', action='store_true', help='Update scanner.')
    parser.add_argument('-s', '--skip', action='append', default=[], help='Skip some tools')
    parser.add_argument('-n', '--nospinner', action='store_true', help='Disable the idle loader/spinner.')
    parser.add_argument('target', nargs='?', metavar='URL', help='URL/IP to scan.', default='', type=str)
    parser.add_argument('--ref', type=str, help='Manual reference ID for this scan')
    parser.add_argument('--type', type=str, help='Type of scan (web_scan, network_scan, endpoint_scan)')
    return parser

def run_astra(target='', ref='123', return_results=False, cancel_event=None, scan_type=None):
    if not target and not scan_type:
        args_namespace = get_parser().parse_args()
        if args_namespace.help or (not args_namespace.update and not args_namespace.target and not args_namespace.type):
            logo()
            helper()
            sys.exit(0)
        
        target = args_namespace.target
        ref = args_namespace.ref if args_namespace.ref else ref
        scan_type = args_namespace.type

    # Dispatch logic
    if scan_type in ("endpoint_scan", "Endpoint Scan"):
        print(f"[*] Detected Endpoint Scan Task")
        return run_endpoint_scan(target, ref, return_results, cancel_event)

    if scan_type in ("ping_only", "Ping Only", "ping only"):
        print(f"[*] Detected Ping Only Task")
        return run_ping_scan(target, ref, return_results, cancel_event)

    if scan_type in ("iso", "ISO", "iso_27001", "ISO 27001"):
        print(f"[*] Detected ISO 27001 Website Assessment")
        return run_iso_scan(target, ref, return_results, cancel_event)

    is_network = is_ip_or_network(target)
    
    if is_network:
        print(f"[*] Detected Network Target: {target}")
        return run_network_scan(target, ref, return_results, cancel_event)
    else:
        if is_subdomain(target):
            print(f"[*] Detected Subdomain Target: {target}")
            print(f"[*] Running Subdomain Scan (skipping domain-specific tools)")
            scan_results, html_content = run_subdomain_scan(target, ref, return_results, cancel_event)
            if isinstance(scan_results, dict):
                scan_results["Target Type"] = "Subdomain"
            return scan_results, html_content
        else:
            print(f"[*] Detected Domain Target: {target}")
            print(f"[*] Running Full Web Scan")
            scan_results, html_content = run_web_scan(target, ref, return_results, cancel_event)
            if isinstance(scan_results, dict):
                scan_results["Target Type"] = "Domain"
            return scan_results, html_content

if __name__ == "__main__":
    run_astra()