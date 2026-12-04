import re
import json
import sys
import argparse
import subprocess
import ipaddress
import os
import time
import datetime
from concurrent.futures import ThreadPoolExecutor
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

import logging

try:
    from .subdomain_formatiing import generate_report
    from .data import subdomain_tool_cmd, subdomain_tool_names, tool_resp, tool_status, tools_precheck, bcolors
    from .astra_utils import display_time, url_maker, check_internet, vul_remed_info, helper, clear
    from .style import Spinner, logo
    from .passive_checks import run_all_passive_web_checks
except (ImportError, ValueError):
    from subdomain_formatiing import generate_report
    from data import subdomain_tool_cmd, subdomain_tool_names, tool_resp, tool_status, tools_precheck, bcolors
    from astra_utils import display_time, url_maker, check_internet, vul_remed_info, helper, clear
    from style import Spinner, logo
    from passive_checks import run_all_passive_web_checks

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
    if os.path.exists(os.path.join(p, "report.html")):
        astra_scripts_resource_path = p
        break

if getattr(sys, "frozen", False):
    app_base = os.path.dirname(sys.executable)
else:
    app_base = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
astra_scripts_write_path = os.path.join(app_base, "astra_scripts")
os.makedirs(astra_scripts_write_path, exist_ok=True)

spinner = Spinner()

def run_subdomain_scan(target='', ref='123', return_results=False, cancel_event=None):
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

    target = url_maker(target)
    target = target.strip()
    
    # Copy subdomain_tool_names to avoid mutating global state
    tool_names = [list(tn) for tn in subdomain_tool_names]
    tool_cmd = subdomain_tool_cmd
    tool_checks = len(tool_names)
    
    scan_results["Target"] = target
    if ref_id:
        scan_results["Reference ID"] = f"SCAN-REF-{ref_id}"
    else:
        print("❌ Error: Please provide a reference ID")
        return None, None

    logo()
    print(bcolors.BG_HEAD_TXT+"[ Subdomain Scan Phase... Initiated. ]"+bcolors.ENDC)

    unavail_tools_names = list()

    # Pre-check web tools
    while (rs_avail_tools < len(tools_precheck)):
        precmd = str(tools_precheck[rs_avail_tools][arg1])
        # Only check tools used in web scan
        is_web_tool = False
        for tn in tool_names:
            if tn[2] == precmd:
                is_web_tool = True
                break
        
        if not is_web_tool:
            rs_avail_tools += 1
            continue

        try:
            p = subprocess.Popen([precmd], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True, creationflags=CREATE_NO_WINDOW)
            try:
                output, err = p.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
                output, err = b"", b"timeout"
            val = output + err
        except:
            print("\t"+bcolors.BG_ERR_TXT+"Astra was terminated abruptly..."+bcolors.ENDC)
            return None, None
        
        if b"not found" in val or precmd in skip:
            if b"not found" in val:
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

    print(bcolors.BG_HEAD_TXT+f"[ Starting {tool_checks} web vulnerability checks. ]"+bcolors.ENDC)

    def run_single_scan_tool(tool_index):
        tool_start = time.time()
        if tool_names[tool_index][arg4] == 0:
            return (tool_index, None, "skipped", 0)
        
        cmd = tool_cmd[tool_index][arg1] + target + tool_cmd[tool_index][arg2]
        print(f"[{tool_index+1}/{len(tool_names)}] Running: {tool_names[tool_index][arg2]}")
        
        try:
            process = subprocess.Popen(cmd, shell=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=CREATE_NO_WINDOW)
            # Check for cancellation and avoid deadlocks by using communicate with timeout
            stdout_data = ""
            while True:
                if cancel_event and cancel_event.is_set():
                    if platform.system() == "Windows":
                        subprocess.run(f"taskkill /F /T /PID {process.pid}", shell=True, capture_output=True)
                    else:
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                    return (tool_index, "Cancelled", "error", time.time() - tool_start)
                
                try:
                    # stderr is redirected to stdout in this file
                    chunk_out, _ = process.communicate(timeout=2)
                    stdout_data += (chunk_out or "")
                    break # Process finished
                except subprocess.TimeoutExpired:
                    continue # Still running
                except Exception as e:
                    process.terminate()
                    break
            output = stdout_data.strip() if stdout_data else ""
            elapsed = time.time() - tool_start
            return (tool_index, output, None, elapsed)
        except Exception as e:
            return (tool_index, str(e), "error", time.time() - tool_start)

    results_lock = threading.Lock()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        future_to_index = {executor.submit(run_single_scan_tool, i): i for i in range(len(tool_names))}
        futures = set(future_to_index.keys())
        
        completed_count = 0
        while futures:
            if cancel_event and cancel_event.is_set():
                print(bcolors.WARNING + "\n🛑 Scan cancelled by user. Aborting..." + bcolors.ENDC)
                # Attempt to cancel remaining futures
                for f in futures:
                    f.cancel()
                executor.shutdown(wait=False, cancel_futures=True)
                return {}, "<p>Scan Cancelled</p>"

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

    if cancel_event and cancel_event.is_set():
        return {}, "<p>Scan Cancelled</p>"
    print(bcolors.OKBLUE + "[+] Running passive web security checks..." + bcolors.ENDC)
    passive = run_all_passive_web_checks(target, cancel_event=cancel_event)
    scan_results.update(passive)
    for key in passive:
        print(bcolors.OKGREEN + f"✅ {key} completed" + bcolors.ENDC)
    if cancel_event and cancel_event.is_set():
        return {}, "<p>Scan Cancelled</p>"

    html_filename = f"{scan_results['Reference ID']}_final_report.html"
    write_target = None if return_results else astra_scripts_write_path
    
    html_content = generate_report(scan_results, "subdomain_report.html", html_filename,
                                resource_path=astra_scripts_resource_path, write_path=write_target)
    
    if not return_results:
        filename = f"{scan_results['Reference ID']}_scan_results.json"
        data_path = os.path.join(astra_scripts_write_path, filename)
        with open(data_path, "w") as json_file:
            json.dump(scan_results, json_file, indent=4)

    print(bcolors.BG_HEAD_TXT+f"[ Subdomain Scan Phase... Completed. Total time: {display_time(int(rs_total_elapsed))} ]"+bcolors.ENDC)
    return scan_results, html_content
