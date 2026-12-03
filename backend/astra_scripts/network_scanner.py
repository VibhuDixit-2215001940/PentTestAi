import re
import json
import sys
import argparse
import subprocess
import ipaddress
import os
import time
import datetime
import logging
import concurrent.futures
import threading
import platform
CREATE_NO_WINDOW = 0x08000000 if platform.system() == "Windows" else 0

# Add current directory to sys.path to ensure local imports work regardless of execution context
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# Force UTF-8 encoding for standard streams (Fixes Windows charmap errors)
if sys.stdout is not None:
    try: sys.stdout.reconfigure(encoding='utf-8')
    except: pass
if sys.stderr is not None:
    try: sys.stderr.reconfigure(encoding='utf-8')
    except: pass

try:
    from .formating import Network_generate_report
    from .data import network_tool_cmd, network_tool_names, tool_resp, tool_status, tools_precheck, bcolors
    from .astra_utils import display_time, url_maker, check_internet, vul_remed_info, helper, clear
    from .style import Spinner, logo
except (ImportError, ValueError):
    from formating import Network_generate_report
    from data import network_tool_cmd, network_tool_names, tool_resp, tool_status, tools_precheck, bcolors
    from astra_utils import display_time, url_maker, check_internet, vul_remed_info, helper, clear
    from style import Spinner, logo

resource_base = getattr(sys, "_MEIPASS", os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
current_dir = os.path.dirname(os.path.abspath(__file__))
docker_templates_path = "/app/templates"

# Determine resource path for templates
potential_paths = [
    docker_templates_path,
    current_dir,
    os.path.join(resource_base, "astra_scripts")
] + sys.path

astra_scripts_resource_path = current_dir # fallback
for p in potential_paths:
    if os.path.exists(os.path.join(p, "network_report.html")):
        astra_scripts_resource_path = p
        break

if getattr(sys, "frozen", False):
    app_base = os.path.dirname(sys.executable)
else:
    app_base = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
astra_scripts_write_path = os.path.join(app_base, "astra_scripts")
os.makedirs(astra_scripts_write_path, exist_ok=True)

spinner = Spinner()

def discover_alive_hosts(target, cancel_event=None):
    """Performs a fast Nmap ping scan to discover alive hosts in a network."""
    logging.info(f"🔍 Starting host discovery for: {target}")
    print(bcolors.BG_HEAD_TXT + f"[*] Discovering alive hosts in {target}..." + bcolors.ENDC)
    
    # Use -sn for ping scan (no port scan)
    cmd = f"nmap -sn -T4 --host-timeout 2m --min-rate 1000 {target}"
    
    alive_hosts = []
    try:
        process = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, creationflags=CREATE_NO_WINDOW)
        
        # Parse Nmap output for alive hosts line by line to avoid buffer deadlocks
        ip_pattern = r"Nmap scan report for (?:.*\()?(?P<ip>\d+\.\d+\.\d+\.\d+)\)?"
        
        while True:
            # Check for cancellation
            if cancel_event and cancel_event.is_set():
                process.terminate()
                logging.info("Host discovery cancelled.")
                return []
            
            try:
                # We use a short timeout so we can check cancel_event and prevent deadlocks
                stdout_data, stderr_data = process.communicate(timeout=2)
                # If communicate succeeds, the process has finished
                for line in stdout_data.splitlines():
                    match = re.search(ip_pattern, line)
                    if match:
                        alive_hosts.append(match.group("ip"))
                break
            except subprocess.TimeoutExpired:
                # Still running, loop again and check cancel_event
                continue
            except Exception as e:
                logging.error(f"Error during host discovery pipes: {e}")
                process.terminate()
                break
                
        logging.info(f"✅ Discovery complete. Found {len(alive_hosts)} alive hosts.")
        if alive_hosts:
            print(bcolors.OKGREEN + f"✅ Found {len(alive_hosts)} alive hosts: {', '.join(alive_hosts[:5])}{'...' if len(alive_hosts) > 5 else ''}" + bcolors.ENDC)
        else:
            print(bcolors.WARNING + "⚠️ No alive hosts discovered. Proceeding with original target." + bcolors.ENDC)
            
        return alive_hosts
    except Exception as e:
        logging.error(f"Error during host discovery: {e}")
        return []

def run_network_scan(target='', ref='123', return_results=False, cancel_event=None):
    tool = 0
    arg1 = 0
    arg2 = 1
    arg3 = 2
    arg4 = 3
    arg6 = 5
    rs_vul_list = list()
    rs_total_elapsed = 0
    rs_avail_tools = 0
    rs_skipped_checks = 0
    scan_results = {}
    ref_id = ref
    skip = []
    scan_results["Scan Date"] = datetime.datetime.now().strftime("%d %B, %Y")

    # Network target parsing logic
    is_cidr = "/" in target
    alive_hosts = []
    
    if is_cidr:
        alive_hosts = discover_alive_hosts(target, cancel_event)
        # If we found specific hosts, we will scan them specifically to avoid redundant CIDR scans
        if alive_hosts:
            target_to_scan = " ".join(alive_hosts)
        else:
            target_to_scan = target
    else:
        target_to_scan = target

    tool_names = network_tool_names
    tool_cmd = network_tool_cmd
    tool_checks = len(tool_names)
    
    scan_results["Target"] = target
    if ref_id:
        scan_results["Reference ID"] = f"SCAN-REF-{ref_id}"
    else:
        print("❌ Error: Please provide a reference ID")
        return None, None

    logo()
    print(bcolors.BG_HEAD_TXT+"[ Network Scan Phase... Initiated. ]"+bcolors.ENDC)

    unavail_tools_names = list()

    # Pre-check network tools
    while (rs_avail_tools < len(tools_precheck)):
        precmd = str(tools_precheck[rs_avail_tools][arg1])
        is_network_tool = False
        for tn in tool_names:
            if tn[2] == precmd:
                is_network_tool = True
                break
        
        if not is_network_tool:
            rs_avail_tools += 1
            continue

        try:
            p = subprocess.Popen([precmd], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True, text=True, creationflags=CREATE_NO_WINDOW)
            # Add timeout to pre-check to prevent hanging before scan starts
            try:
                output, err = p.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
                output, err = "", "timeout"
            val = (output or "") + (err or "")
        except:
            print("\t"+bcolors.BG_ERR_TXT+"Astra was terminated abruptly..."+bcolors.ENDC)
            return None, None
        
        if "not found" in val.lower() or precmd in skip:
            if "not found" in val.lower():
                print("\t"+bcolors.OKBLUE+precmd+bcolors.ENDC+bcolors.BADFAIL+"...unavailable."+bcolors.ENDC)
            else:
                print("\t"+bcolors.OKBLUE+precmd+bcolors.ENDC+bcolors.BADFAIL+"...skipped."+bcolors.ENDC)
            
            for scanner_index, scanner_val in enumerate(tool_names):
                if scanner_val[2] == precmd:
                    scanner_val[3] = 0
                    unavail_tools_names.append(precmd)
        else:
            print("\t"+bcolors.OKBLUE+precmd+bcolors.ENDC+bcolors.OKGREEN+"...available."+bcolors.ENDC)
        rs_avail_tools += 1
        clear()

    print(bcolors.BG_HEAD_TXT+f"[ Starting {tool_checks} network vulnerability checks. ]"+bcolors.ENDC)

    # Initialize cancel_event if not provided
    if cancel_event is None:
        cancel_event = threading.Event()

    try:
        def run_single_scan_tool(tool_index):
            tool_start = time.time()
            if tool_names[tool_index][arg4] == 0:
                return (tool_index, None, "skipped", 0)
            
            # Use discoverable hosts if available, otherwise fallback to original target
            # Only Nmap tools should get the space-separated list of IPs
            is_nmap_tool = tool_names[tool_index][arg3] == "nmap"
            if is_nmap_tool and alive_hosts:
                current_target = target_to_scan
            elif not is_nmap_tool and alive_hosts:
                # For non-nmap tools (like ping), just use the first host
                current_target = alive_hosts[0]
            else:
                current_target = target
            
            cmd = tool_cmd[tool_index][arg1] + current_target + tool_cmd[tool_index][arg2]
            try:
                logging.info(f"[{tool_index+1}/{len(tool_names)}] Starting tool: {tool_names[tool_index][arg2]} with cmd: {cmd}")
                process = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, creationflags=CREATE_NO_WINDOW)
                
                # Check for cancellation and avoid deadlocks by using communicate with timeout
                stdout_data = ""
                stderr_data = ""
                while True:
                    if cancel_event and cancel_event.is_set():
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                        return (tool_index, "Cancelled/Timed Out", "error", time.time() - tool_start)
                    
                    try:
                        chunk_out, chunk_err = process.communicate(timeout=2)
                        stdout_data += (chunk_out or "")
                        stderr_data += (chunk_err or "")
                        break # Process finished
                    except subprocess.TimeoutExpired:
                        continue # Process still running, loop for cancel check
                    except Exception as e:
                        logging.error(f"Error during tool pipes: {e}")
                        process.terminate()
                        break
                output = stdout_data.strip() if stdout_data else ""
                if stderr_data and not output:
                    logging.warning(f"Tool {tool_names[tool_index][arg2]} stderr: {stderr_data}")
                
                elapsed = time.time() - tool_start
                logging.info(f"[{tool_index+1}/{len(tool_names)}] Completed tool: {tool_names[tool_index][arg2]} in {display_time(int(elapsed))}")
                return (tool_index, output, None, elapsed)
            except Exception as e:
                logging.error(f"Error running tool {tool_names[tool_index][arg2]}: {e}")
                return (tool_index, str(e), "error", time.time() - tool_start)

        results_lock = threading.Lock()
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            future_to_index = {executor.submit(run_single_scan_tool, i): i for i in range(len(tool_names))}
            futures = set(future_to_index.keys())
            
            completed_count = 0
            while futures:
                # Check for cancellation every 2 seconds
                if cancel_event and cancel_event.is_set():
                    print(bcolors.WARNING + "\n🛑 Scan cancelled or timed out. Finalizing partial report..." + bcolors.ENDC)
                    
                    # Fill in missing results with timeout message
                    for i in range(len(tool_names)):
                        tool_name = tool_names[i][arg2]
                        if tool_name not in scan_results:
                            scan_results[tool_name] = "⚠️ Execution timed out."
                    
                    # Attempt to cancel remaining futures
                    for f in futures:
                        f.cancel()
                    break

                # Wait for at least one future to complete with a small timeout
                done, futures = concurrent.futures.wait(futures, timeout=2, return_when=concurrent.futures.FIRST_COMPLETED)
                
                for future in done:
                    try:
                        tool_index, output, error, elapsed = future.result()
                        completed_count += 1
                        
                        if output:
                            with results_lock:
                                scan_results[tool_names[tool_index][arg2]] = output
                                rs_total_elapsed += elapsed
                        
                        if error == "skipped":
                            rs_skipped_checks += 1
                        elif error:
                            print(bcolors.WARNING+f"⚠️ [{completed_count}/{len(tool_names)}] {tool_names[tool_index][arg2]} - {error} ({display_time(int(elapsed))})"+bcolors.ENDC)
                        else:
                            print(bcolors.OKGREEN+f"✅ [{completed_count}/{len(tool_names)}] {tool_names[tool_index][arg2]} completed in {display_time(int(elapsed))}"+bcolors.ENDC)
                            
                            # Vulnerability check logic
                            if tool_status[tool_index][arg2] == 0:
                                if tool_names[tool_index][arg2] in scan_results and tool_status[tool_index][arg1].lower() in scan_results[tool_names[tool_index][arg2]].lower():
                                    vul_remed_info(tool_index, tool_resp[tool_index][arg2], tool_resp[tool_index][arg3])
                                    rs_vul_list.append(tool_names[tool_index][arg1] + "*" + tool_names[tool_index][arg2])
                            else:
                                if tool_names[tool_index][arg2] in scan_results and any(i in scan_results[tool_names[tool_index][arg2]] for i in tool_status[tool_index][arg6]):
                                    pass
                                else:
                                    vul_remed_info(tool_index, tool_resp[tool_index][arg2], tool_resp[tool_index][arg3])
                                    rs_vul_list.append(tool_names[tool_index][arg1] + "*" + tool_names[tool_index][arg2])
                    except Exception as e:
                        logging.error(f"Future execution error: {e}")

        html_content = ""
        if not return_results:
            html_filename = f"{scan_results['Reference ID']}_Network_final_report.html"
            html_content = Network_generate_report(scan_results, "network_report.html", html_filename,
                                        resource_path=astra_scripts_resource_path, write_path=astra_scripts_write_path)
            
            filename = f"{scan_results['Reference ID']}_network_scan_results.json"
            data_path = os.path.join(astra_scripts_write_path, filename)
            with open(data_path, "w") as json_file:
                json.dump(scan_results, json_file, indent=4)
        

        return scan_results, html_content
    finally:
        pass


