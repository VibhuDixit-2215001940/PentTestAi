import os
import sys
import json
import time
import logging
import datetime
import subprocess

# Add current directory to sys.path to ensure local imports work
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from formating import Device_generate_report
except ImportError:
    from .formating import Device_generate_report

def run_endpoint_scan(target='', ref='123', return_results=False, cancel_event=None):
    logging.info(f"Starting Endpoint Scan (ref: {ref})")
    
    script_path = os.path.join(current_dir, "device.ps1")
    if not os.path.exists(script_path):
        error_msg = f"Error: device.ps1 not found at {script_path}"
        logging.error(error_msg)
        return {"error": error_msg}, f"<html><body><h1>{error_msg}</h1></body></html>"

    try:
        logging.info(f"Executing PowerShell script: {script_path}")
        # Run PowerShell script
        # Set execution policy to bypass to ensure the script can run
        # Hide window on Windows
        creation_flags = 0
        if sys.platform == "win32":
            creation_flags = 0x08000000 # CREATE_NO_WINDOW

        # Redirect stdout to a temporary file to avoid pipe buffer issues (64KB limit)
        temp_out_path = os.path.join(current_dir, f"temp_out_{ref}.txt")
        with open(temp_out_path, "w", encoding="utf-8") as out_f:
            process = subprocess.Popen(
                ["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", script_path],
                stdout=out_f,
                stderr=out_f, # Redirect both to the same file
                text=True,
                creationflags=creation_flags
            )
        
            # Poll for completion to allow for cancellation
            while process.poll() is None:
                if cancel_event and cancel_event.is_set():
                    logging.warning(f"Endpoint scan {ref} cancelled or timed out. Terminating process...")
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                    
                    # Read whatever was already printed from the file
                    partial_stdout = ""
                    try:
                        with open(temp_out_path, "r", encoding="utf-8") as rf:
                            partial_stdout = rf.read()
                    except:
                        pass
                    
                    # Cleanup
                    try: os.remove(temp_out_path)
                    except: pass
                    
                    # Parse available output for a "Partial" report
                    scan_results = {
                        "Scan Date": datetime.datetime.now().strftime("%d %B, %Y"),
                        "Target": f"{target} (Partial - Timed Out)",
                        "Reference ID": ref,
                        "Device Scan": partial_stdout.splitlines() if partial_stdout else ["Scan timed out before output received."]
                    }
                    
                    # Attempt to generate the nice HTML report even on timeout
                    try:
                        output_name = f"Endpoint_Report_{ref}.html"
                        report_html = Device_generate_report(
                            scan_results, 
                            template_name="device_report.html", 
                            output_name=output_name,
                            resource_path=current_dir,
                            write_path=None
                        )
                        return scan_results, report_html
                    except Exception as e:
                        logging.error(f"Failed to generate partial report: {e}")
                        return {
                            "error": "Scan timed out or was cancelled", 
                            "is_failed": True,
                            "partial_results": partial_stdout.splitlines() if partial_stdout else []
                        }, f"<html><body><h1>Scan Timed Out (15m)</h1><p>The scan was terminated. Last known output:</p><pre>{partial_stdout}</pre></body></html>"
                
                time.sleep(1)
            
            # Read final output
            with open(temp_out_path, "r", encoding="utf-8") as rf:
                stdout = rf.read()
            stderr = "" # Already merged into stdout
        
        # Cleanup
        try: os.remove(temp_out_path)
        except: pass
        
        if process.returncode != 0:
            logging.error(f"PowerShell script failed with return code {process.returncode}")
        
        # Parse the output
        scan_results = {
            "Scan Date": datetime.datetime.now().strftime("%d %B, %Y"),
            "Target": target if target else "Local Device",
            "Reference ID": ref,
            "Device Scan": stdout.splitlines()
        }
        
        # Generate HTML report
        template_name = "device_report.html"
        output_name = f"Endpoint_Report_{ref}.html"
        
        # Resource path is the directory containing templates (astra_scripts)
        resource_path = current_dir
        
        try:
            logging.info("Generating device report...")
            report_html = Device_generate_report(
                scan_results, 
                template_name=template_name, 
                output_name=output_name,
                resource_path=resource_path,
                write_path=None
            )
            
            logging.info("Report content generated successfully.")
            return scan_results, report_html
            
        except Exception as e:
            error_msg = f"Error generating report: {str(e)}"
            logging.error(error_msg)
            return scan_results, f"<html><body><h1>{error_msg}</h1><pre>{stdout}</pre></body></html>"

    except Exception as e:
        error_msg = f"Exception running endpoint scan: {str(e)}"
        logging.error(error_msg)
        return {"error": error_msg}, f"<html><body><h1>{error_msg}</h1></body></html>"

if __name__ == "__main__":
    results, html = run_endpoint_scan()
    print("Scan completed.")
