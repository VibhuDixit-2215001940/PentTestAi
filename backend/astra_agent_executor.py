import os
import sys
import uuid
import json
import socket
import platform
import requests
import argparse
import logging
import time
import subprocess
import shutil
import ctypes

# Force unbuffered output
if sys.stdout:
    sys.stdout.reconfigure(line_buffering=True)
if sys.stderr:
    sys.stderr.reconfigure(line_buffering=True)

# Add astra_scripts to sys.path
if getattr(sys, 'frozen', False):
    # This is where PyInstaller extracts the bundled files (astra_scripts, etc)
    bundle_dir = sys._MEIPASS
    # This is where the actual EXE resides (for logs, identity)
    base_path = os.path.dirname(sys.executable)
else:
    bundle_dir = os.path.dirname(os.path.abspath(__file__))
    base_path = bundle_dir

sys.path.append(os.path.join(bundle_dir, 'astra_scripts'))
from astra_scripts.Astra import run_astra

# Configure logging - both console and file
LOG_FILE = os.path.join(base_path, "astra_agent.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)

IDENTITY_FILE = os.path.join(base_path, "agent_identity.json")
BACKEND_URL = "http://localhost:5032/agent" # Base URL

# --- Utilities ---

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def run_as_admin():
    if is_admin():
        return True
    print("[INFO] Requesting Administrator privileges...")
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit(0)

def install_as_service():
    """Optional: logic to install as a Windows service using NSSM or similar."""
    # This is a placeholder for actual service installation script.
    # For now, we assume the user might run it as admin or we use a separate installer.
    # But the 'background' requirement is key.
    pass

# --- Agent Logic ---

class AstraAgent:
    def __init__(self, backend_url):
        self.backend_url = backend_url
        self.identity = self.load_identity()
        self.token = self.identity.get("token")
        self.agent_id = self.identity.get("agent_id")

    def load_identity(self):
        if os.path.exists(IDENTITY_FILE):
            try:
                with open(IDENTITY_FILE, "r") as f:
                    return json.load(f)
            except Exception as e:
                logging.error(f"Failed to load identity: {e}")
        return {}

    def save_identity(self, identity):
        try:
            with open(IDENTITY_FILE, "w") as f:
                json.dump(identity, f, indent=4)
        except Exception as e:
            logging.error(f"Failed to save identity: {e}")

    def clear_identity(self):
        logging.info("Clearing local identity due to authentication failure.")
        self.token = None
        self.agent_id = None
        if os.path.exists(IDENTITY_FILE):
            try:
                os.remove(IDENTITY_FILE)
            except Exception as e:
                logging.error(f"Failed to delete identity file: {e}")

    def register(self):
        if self.token:
            return True
        
        logging.info("Registering agent with backend...")
        payload = {
            "hostname": socket.gethostname(),
            "os": f"{platform.system()} {platform.release()}",
            "version": "1.1.0"
        }
        try:
            response = requests.post(f"{self.backend_url}/register", json=payload)
            response.raise_for_status()
            data = response.json()
            self.agent_id = data["agent_id"]
            self.token = data["token"]
            self.save_identity({"agent_id": self.agent_id, "token": self.token})
            logging.info(f"Agent registered! ID: {self.agent_id}")
            return True
        except Exception as e:
            logging.error(f"Registration failed: {e}")
            return False

    def heartbeat(self):
        if not self.token:
            return
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            response = requests.post(f"{self.backend_url}/heartbeat", json={"status": "online"}, headers=headers, timeout=10)
            if response.status_code == 401:
                self.clear_identity()
            else:
                response.raise_for_status()
        except Exception as e:
            logging.warning(f"Heartbeat failed: {e}")

    def poll_task(self):
        if not self.token:
            return {}
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            response = requests.get(f"{self.backend_url}/task", headers=headers, timeout=10)
            if response.status_code == 401:
                self.clear_identity()
                return {}
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logging.warning(f"Task polling failed: {e}")
            return {}

    def report_result(self, task_id, results):
        if not self.token:
            return False
        headers = {"Authorization": f"Bearer {self.token}"}
        payload = {
            "task_id": task_id,
            "results": results
        }
        try:
            response = requests.post(f"{self.backend_url}/report", json=payload, headers=headers)
            if response.status_code == 401:
                self.clear_identity()
                return False
            response.raise_for_status()
            print(f"[SUCCESS] Report for task {task_id} sent successfully.")
            return True
        except Exception as e:
            logging.error(f"Report submission failed: {e}")
            return False

    def run_task(self, task):
        task_id = task.get("task_id")
        target = task.get("target")
        scan_type = task.get("type")
        
        logging.info(f"Starting task {task_id}: {scan_type} on {target}")
        
        try:
            # Check for Nmap availability
            nmap_cmd = "nmap.exe" if platform.system() == "Windows" else "nmap"
            if not shutil.which(nmap_cmd):
                 local_nmap = os.path.join(os.getcwd(), "nmap", nmap_cmd)
                 if os.path.exists(local_nmap):
                      os.environ["PATH"] += os.pathsep + os.path.dirname(local_nmap)
            
            # Execute scan
            results = run_astra(target=target, ref=task_id, return_results=True)
            
            if isinstance(results, tuple):
                 scan_results = results[0]
            else:
                 scan_results = results

            if scan_results:
                self.report_result(task_id, scan_results)
            else:
                logging.error(f"Scan for task {task_id} returned no results.")
                
        except Exception as e:
            logging.error(f"Task execution failed: {e}")

    def start(self):
        if not self.register():
            logging.error("Could not register agent. Retrying in 60s...")
            time.sleep(60)
            return

        logging.info(f"--- Astra Agent Polling Mode Started Background ---")
        logging.info(f"Agent ID: {self.agent_id}")
        
        last_heartbeat = 0
        while True:
            # Re-register if token lost (e.g. after 401)
            if not self.token:
                if not self.register():
                    logging.error("Re-registration failed. Retrying in 60s...")
                    time.sleep(60)
                    continue

            now = time.time()
            
            # Heartbeat every 30s
            if now - last_heartbeat > 30:
                self.heartbeat()
                last_heartbeat = now
            
            # Check for task
            task = self.poll_task()
            if task and task.get("task_id"):
                self.run_task(task)
            
            time.sleep(20)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Astra Security Agent")
    parser.add_argument("--backend", default=BACKEND_URL, help="Backend API URL")
    args = parser.parse_args()

    if platform.system() == "Windows":
        run_as_admin()

    agent = AstraAgent(args.backend)
    try:
        agent.start()
    except KeyboardInterrupt:
        logging.info("Agent stopping...")
        sys.exit(0)
    except Exception as e:
        logging.critical(f"FATAL ERROR: {e}")
        time.sleep(10)
        sys.exit(1)
