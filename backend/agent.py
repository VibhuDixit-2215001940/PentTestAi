import sys, os, datetime, time, socket, platform, json, subprocess, shutil, ctypes, threading, argparse, re, queue, html
# Force PyInstaller to bundle standard modules used by dynamic scripts
import xml.etree.ElementTree
import concurrent.futures
import ipaddress
import functools

# --- Constants & Early Config ---
CURRENT_VERSION = "1.2.4" # BUILD_INJECT_VERSION
DEFAULT_BACKEND_URL = "http://BA_PLACEHOLDER_URL/api/agent" # BUILD_INJECT_URL
CREATE_NO_WINDOW = 0x08000000 # Windows flag to hide CMD/PowerShell windows

# --- Early Debugging (Always active, writes to local temp if needed) ---
DEBUG_LOG_PATH = os.path.join(os.environ.get('TEMP', os.getcwd()), "AstraAgent_Debug.log")
BOOTSTRAP_LOG = os.path.join(os.environ.get('ProgramData', 'C:\\ProgramData'), 'AstraAgent', 'bootstrap.log')

def debug_log(msg):
    try:
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"{ts} - {msg}\n"
        with open(DEBUG_LOG_PATH, "a") as f:
            f.write(line)
        # Also try to write to bootstrap log if possible
        try:
            os.makedirs(os.path.dirname(BOOTSTRAP_LOG), exist_ok=True)
            with open(BOOTSTRAP_LOG, "a") as f:
                f.write(line)
        except: pass
    except: pass

debug_log(f"Process started. Args: {sys.argv}")

def early_crash_handler(e):
    try:
        import ctypes
        import traceback
        # DO NOT show message box in background/task mode (Session 0)
        if "--task" in sys.argv:
            debug_log(f"FATAL EARLY CRASH (TASK MODE): {e}\n{traceback.format_exc()}")
            return

        error_info = f"Astra Agent Early Crash:\n\n{str(e)}\n\n{traceback.format_exc()}"
        ctypes.windll.user32.MessageBoxW(0, error_info, "Astra Agent Fatal Error", 0x10)
    except:
        pass
    sys.exit(1)

try:
    import uuid
    import requests
    import logging
    import msvcrt 

    # Note: Stream redirection moved to finalize_paths() for better early debugging

    # Add astra_scripts to sys.path
    if getattr(sys, 'frozen', False):
        # This is where PyInstaller extracts the bundled files (astra_scripts, etc)
        bundle_dir = sys._MEIPASS
        # This is where the actual EXE resides (for logs, identity)
        base_path = os.path.dirname(sys.executable)
    else:
        bundle_dir = os.path.dirname(os.path.abspath(__file__))
        base_path = bundle_dir

    # --- Paths Configuration ---
    APPDATA_DIR = os.path.join(os.environ.get('ProgramData', 'C:\\ProgramData'), 'AstraAgent')
    IDENTITY_FILE = os.path.join(APPDATA_DIR, 'astra_agent.json')
    LOG_FILE = os.path.join(APPDATA_DIR, 'astra_agent.log')
    LOCK_FILE = os.path.join(APPDATA_DIR, 'astra_agent.lock')

    def finalize_paths():
        """Ensures directories exist and sets up environment."""
        global APPDATA_DIR, IDENTITY_FILE, LOG_FILE, LOCK_FILE
        try:
            if not os.path.exists(APPDATA_DIR):
                os.makedirs(APPDATA_DIR, exist_ok=True)
                debug_log(f"Created APPDATA_DIR: {APPDATA_DIR}")
        except Exception as e:
            fallback = os.path.join(os.environ.get('LOCALAPPDATA', os.getcwd()), 'AstraAgentData')
            APPDATA_DIR = fallback
            os.makedirs(APPDATA_DIR, exist_ok=True)
            debug_log(f"Using fallback APPDATA_DIR: {APPDATA_DIR} (due to {e})")
        
        IDENTITY_FILE = os.path.join(APPDATA_DIR, 'astra_agent.json')
        LOG_FILE = os.path.join(APPDATA_DIR, 'astra_agent.log')
        LOCK_FILE = os.path.join(APPDATA_DIR, 'astra_agent.lock')
        
        logging.debug(f"Paths finalized: ID={IDENTITY_FILE}, LOG={LOG_FILE}")

        try:
            os.chdir(APPDATA_DIR)
        except:
            pass

        # Now that we're past early setup, we can safely redirect streams if needed
        if getattr(sys, 'frozen', False) and sys.stdout is None:
            sys.stdout = open(os.devnull, 'w', encoding='utf-8')
            sys.stderr = open(os.devnull, 'w', encoding='utf-8')

    sys.path.append(os.path.join(bundle_dir, 'astra_scripts'))

except Exception as e:
    early_crash_handler(e)

# Configure logging with retry (Fixes race condition with installer closing file)
# (Paths defined above in APPDATA_DIR section)

def setup_logging():
    """Configures the standard logging system."""
    for i in range(15): # INCREASED RETRY to 15 seconds to be safe
        try:
            logging.basicConfig(
                level=logging.INFO,
                format='%(asctime)s - %(levelname)s - %(message)s',
                handlers=[
                    logging.FileHandler(LOG_FILE, encoding='utf-8'),
                    logging.StreamHandler(sys.stdout)
                ],
                force=True
            )
            logging.info("--- Standard Logging Initialized ---")
            return True
        except Exception as e:
            debug_log(f"Logging setup retry {i+1}: {e}")
            time.sleep(1)
    
    # If we still fail, log the permanent failure to the debug log
    debug_log(f"CRITICAL: Failed to acquire log file after 15 retries.")
    return False

def discover_backend_url():
    """Tries to find the backend URL from various sources."""
    # 0. Check .env if in development (not frozen)
    if not getattr(sys, 'frozen', False):
        try:
            # Check both base_path AND current directory for .env
            env_paths = [os.path.join(base_path, ".env"), os.path.join(os.getcwd(), ".env")]
            for env_path in env_paths:
                if os.path.exists(env_path):
                    with open(env_path, "r", encoding="utf-8") as f:
                        content = f.read()
                        import re
                        match = re.search(r'BACKEND_URL=["\'](.+?)["\']', content)
                        if match:
                            url = match.group(1).rstrip('/')
                            return f"{url}/api/agent"
        except: pass

    # 1. Environment Variable
    env_url = os.environ.get("ASTRA_BACKEND_URL")
    if env_url:
        return env_url.rstrip('/')
    
    # 2. backend.txt file in the same directory as EXE
    backend_txt = os.path.join(base_path, "backend.txt")
    if os.path.exists(backend_txt):
        try:
            with open(backend_txt, "r") as f:
                url = f.read().strip()
                if url.startswith("http"):
                    return url.rstrip('/')
        except: pass

    # 3. Extract from filename: AstraAgent_HOST_PORT.exe or AstraAgent_DOMAIN.exe
    exe_name = os.path.basename(sys.executable)
    # Match pattern: AstraAgent_URL.exe (where URL replaces dots with dashes or similar)
    # For now, let's just use a simple check
    if "_" in exe_name and exe_name.startswith("AstraAgent"):
        parts = exe_name.split("_")
        if len(parts) > 1:
            potential_host = parts[1].replace(".exe", "").replace("-", ".")
            if "." in potential_host or "localhost" in potential_host:
                # Basic heuristic: if it looks like a host, use it
                return f"http://{potential_host}:5032/api/agent"

    if "BA_PLACEHOLDER_URL" in DEFAULT_BACKEND_URL:
        # Dev fallback: Try to import from project config if nearby 
        try:
            from config import config
            url = config.BACKEND_URL.rstrip('/')
            # Ensure it has a scheme for the generic case
            if "://" not in url: url = f"http://{url}"
            return f"{url}/api/agent"
        except:
            return "http://localhost:5032/api/agent"
    
    # Ensure returned URL has a scheme or is at least a valid starting point
    return DEFAULT_BACKEND_URL

# --- Utilities ---

import threading
_lock_fd = None

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def run_as_admin():
    if is_admin():
        return True
    
    # Use better argument passing for re-launch
    params = subprocess.list2cmdline(sys.argv[1:])
    try:
        # 1 = SW_SHOWNORMAL, 0 = SW_HIDE
        # base_path is the directory where the EXE resides
        import shlex
        ret = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, base_path, 1)
        if int(ret) <= 32:
            raise Exception(f"ShellExecute failed with code {ret}")
        debug_log("Relaunched as admin successfully. Exiting parent.")
        sys.exit(0)
    except Exception as e:
        msg = f"Failed to escalate privileges: {e}\n\nPlease try right-clicking and 'Run as Administrator'."
        debug_log(msg)
        if "--task" not in sys.argv:
            ctypes.windll.user32.MessageBoxW(0, msg, "Astra Agent Escalation Error", 0x10)
        sys.exit(1)

def install_as_service(agent):
    """Sets up the agent to run in the background via Windows Task Scheduler."""
    global _lock_fd
    if platform.system() != "Windows":
        return

    if not is_admin():
        logging.error("Admin privileges required for background setup.")
        return

    # --- CRITICAL: Register FIRST so we have identity/secret before backgrounding ---
    if not agent.register():
        logging.error("❌ Agent registration failed. Cannot proceed with background setup.")
        if "--task" not in sys.argv:
            msg = "Automatic setup failed! Please ensure you downloaded the agent from the dashboard and have internet access."
            ctypes.windll.user32.MessageBoxW(0, msg, "Astra Agent Error", 0x10)
        return

    task_name = "AstraAgentTask"
    
    # 1. Stop existing task and killing background process safely
    # We check if the task actually exists first to avoid hangs or errors
    try:
        # 1. Stop existing task and killing background process safely
        # We check if the task actually exists first to avoid hangs or errors
        check_task = subprocess.run(['schtasks', '/query', '/tn', task_name], capture_output=True, text=True)
        task_exists = (check_task.returncode == 0)
        
        if task_exists:
            logging.info(f"Existing AstraAgentTask found. Stopping and cleaning up...")
            subprocess.run(['schtasks', '/stop', '/tn', task_name, '/f'], capture_output=True)
            
            # Safely kill only OTHER background instances (running from ProgramData), excluding ourselves
            ps_kill = f'Get-Process AstraAgent -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -like \'*ProgramData*\' -and $_.Id -ne {os.getpid()} }} | Stop-Process -Force'
            subprocess.run(['powershell', '-Command', ps_kill], capture_output=True, creationflags=CREATE_NO_WINDOW)
            time.sleep(1)
        else:
            logging.info("No existing background task found. Proceeding with fresh setup.")
    except Exception as e:
        logging.warning(f"Note: Error while checking for existing task: {e}")
        
    try:
        # Permanent path for stability (C:\ProgramData\AstraAgent)
        permanent_exe = os.path.join(APPDATA_DIR, "AstraAgent.exe")
        
        # Prepare the command for schtasks
        bg_exe = sys.executable
        if getattr(sys, 'frozen', False):
            # Self-migration to ProgramData if necessary
            if os.path.abspath(sys.executable).lower() != os.path.abspath(permanent_exe).lower():
                logging.info(f"Self-migrating to production location: {permanent_exe}")
                try:
                    # Retry logic for file replacement
                    success = False
                    for _ in range(3):
                        try:
                            shutil.copy2(sys.executable, permanent_exe)
                            success = True
                            break
                        except:
                            subprocess.run(['schtasks', '/stop', '/tn', task_name, '/f'], capture_output=True, creationflags=CREATE_NO_WINDOW)
                            time.sleep(2)
                    if success:
                        bg_exe = permanent_exe
                    else:
                        msg = "Failed to update AstraAgent.exe because the file is locked by another process.\n\nPlease close any running Astra Agent windows and try again."
                        logging.error(msg)
                        if "--task" not in sys.argv:
                            ctypes.windll.user32.MessageBoxW(0, msg, "Astra Agent Update Error", 0x10)
                        sys.exit(1)
                except Exception as e:
                    logging.critical(f"Self-migration error: {e}")
                    sys.exit(1)
            
            # 2. Create/Update the task in Task Scheduler
            # CRITICAL: Use /sc ONSTART and /ru SYSTEM for production reliability after PC restart
            task_cmd = f'"{bg_exe}" --task --backend "{agent.backend_url}"'
            create_cmd = [
                'schtasks', '/create', '/tn', task_name, 
                '/tr', task_cmd, 
                '/sc', 'onstart', '/ru', 'System', '/rl', 'highest', '/f'
            ]
            subprocess.run(create_cmd, check=True, creationflags=CREATE_NO_WINDOW)

            # 2b. Disable battery restrictions (critical for laptops)
            disable_battery_cmd = f'$t = Get-ScheduledTask -TaskName "{task_name}"; $t.Settings.DisallowStartIfOnBatteries = $false; $t.Settings.StopIfGoingOnBatteries = $false; Set-ScheduledTask -TaskName "{task_name}" -Settings $t.Settings'
            subprocess.run(['powershell', '-Command', disable_battery_cmd], capture_output=True, creationflags=CREATE_NO_WINDOW)

            # 3. Start the task via Task Scheduler AND locally
            logging.info("Starting background task via Task Scheduler...")
            subprocess.run(['schtasks', '/run', '/tn', task_name], capture_output=True, creationflags=CREATE_NO_WINDOW)
            
            # Always ensure an immediate instance starts! Task Scheduler might delay or refuse due to missing AC power.
            try:
                env = os.environ.copy()
                for key in list(env.keys()):
                    if key.startswith("_MEI"): env.pop(key, None)
                subprocess.Popen([bg_exe, "--task", "--backend", agent.backend_url], 
                                 creationflags=0x00000008 | 0x00000200, close_fds=True, env=env)
                logging.info("Immediate background instance spawned successfully via Popen.")
            except Exception as e:
                logging.error(f"Failed to spawn immediate instance: {e}")

        # 4. Success notification and clean exit
        msg = f"Astra Agent is now running in the background.\n\nBackend: {agent.backend_url}\n\nIt will now show as 'Online' in the dashboard."
        logging.info("Migration and backgrounding successful. Displaying notification.")
        
        # Give Task Scheduler a moment to actually start the process before we release the lock
        time.sleep(2)
        
        logging.info("Releasing logs and lock for final handoff BEFORE showing message box...")
        for handler in logging.root.handlers[:]:
            handler.close()
            logging.root.removeHandler(handler)

        global _lock_fd
        if _lock_fd:
            try:
                msvcrt.locking(_lock_fd.fileno(), msvcrt.LK_UNLCK, 1)
                _lock_fd.close()
                _lock_fd = None
            except: pass
            
        # NOW show message box (since we've released locks) - ONLY in installer mode
        if "--task" not in sys.argv:
            ctypes.windll.user32.MessageBoxW(0, msg, "Astra Agent Backgrounded", 0x40)
        sys.exit(0)

        
    except subprocess.CalledProcessError as e:
        logging.error(f"❌ Failed to setup background task: {e}")
    except Exception as e:
        logging.error(f"❌ Unexpected error during installation: {e}")


# --- Agent Logic ---

class AstraAgent:
    def __init__(self, override_backend=None):
        self.identity = self.load_identity()
        # Migration/Backward Compatibility: Support both 'access_key' and 'token'
        self.access_key = self.identity.get("access_key") or self.identity.get("token")
        self.agent_id = self.identity.get("agent_id")
        self._scan_lock = threading.Lock() # Legacy lock (retained for backward compatibility if needed)
        self._task_queue = queue.Queue()
        self._active_tasks = {} # {task_id: cancel_event}
        self._active_tasks_lock = threading.Lock()
        
        # Priority: 
        # 1. Command line override
        # 2. DEFAULT_BACKEND_URL (If it was injected during build, i.e., not the generic one)
        # 3. Saved identity
        
        # Check if the injected DEFAULT_BACKEND_URL is different from what's in identity
        # and it's not the "generic" default (to avoid overwriting user's custom changes in dev)
        injected_default = DEFAULT_BACKEND_URL
        saved_backend = self.identity.get("backend_url")
        
        if override_backend:
            self.backend_url = override_backend
        elif "BA_PLACEHOLDER_URL" not in DEFAULT_BACKEND_URL:
            # Build-time injection detected: prefer it over saved config to allow seamless updates
            self.backend_url = DEFAULT_BACKEND_URL
        else:
            # Not a frozen build or no injection: use saved or discover
            self.backend_url = saved_backend or discover_backend_url()
        
        # Always remove trailing slash
        self.backend_url = self.backend_url.rstrip('/')

        # Update identity if backend changed (Ensures we don't stay stuck on stale URLs like mocks)
        if self.backend_url != self.identity.get("backend_url"):
            logging.info(f"Backend URL updated: {self.backend_url}")
            self.identity["backend_url"] = self.backend_url
            self.save_identity(self.identity)
        
        self.consecutive_401s = 0

    def _make_request(self, method, path, **kwargs):
        """Unified request handler with HTTPS -> HTTP fallback support."""
        # Ensure path doesn't start with slash
        path = path.lstrip('/')
        
        # Determine domain and initial schemes
        raw_url = self.backend_url
        if "://" in raw_url:
            scheme, domain = raw_url.split("://", 1)
            # If the user specifically provided a protocol, we use that first
            schemes = [scheme]
            if scheme == "https":
                schemes.append("http") # Fallback to HTTP if HTTPS fails
        else:
            domain = raw_url
            schemes = ["https", "http"]

        last_err = None
        for proto in schemes:
            target_url = f"{proto}://{domain}/{path}"
            try:
                # logging.debug(f"Request: {method} {target_url}")
                resp = requests.request(method, target_url, **kwargs)
                return resp
            except (requests.exceptions.SSLError, requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
                logging.debug(f"Protocol {proto} failed for {domain}: {e}")
                last_err = e
                continue 
            except Exception as e:
                logging.error(f"Unexpected error during {method} to {target_url}: {e}")
                raise e
        
        if last_err:
            raise last_err

    @staticmethod
    def get_current_backend():
        path = IDENTITY_FILE
        if not os.path.exists(path):
            legacy = os.path.join(APPDATA_DIR, "agent_identity.json")
            if os.path.exists(legacy): path = legacy
            
        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    data = json.load(f)
                    return data.get("backend_url", DEFAULT_BACKEND_URL)
            except: pass
        return DEFAULT_BACKEND_URL

    def load_identity(self):
        path = IDENTITY_FILE
        if not os.path.exists(path):
            legacy = os.path.join(APPDATA_DIR, "agent_identity.json")
            if os.path.exists(legacy): path = legacy

        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    identity = json.load(f)
                    # Support migration from legacy 'token' or 'secret' fields
                    if "access_key" not in identity:
                        identity["access_key"] = identity.get("token") or identity.get("secret")
                        if identity["access_key"]:
                            logging.info("Migrated legacy identity field to 'access_key'.")
                    
                    logging.info("Identity loaded successfully from local config.")
                    return identity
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
        logging.info("Resetting local identity due to connection failure.")
        self.access_key = None
        self.agent_id = None
        if os.path.exists(IDENTITY_FILE):
            try:
                os.remove(IDENTITY_FILE)
            except Exception as e:
                logging.error(f"Failed to delete identity file: {e}")

    def register(self):
        if self.access_key:
            logging.info(f"Agent already identified. Ready.")
            return True
        
        # SILENT REGISTRATION: Just call /register and let the backend handle user matching via IP
        logging.info("Attempting silent registration...")
        activation_code = None
        
        logging.info("Finalizing registration...")
        headers = {}
        
        payload = {
            "hostname": socket.gethostname(),
            "os": f"{platform.system()} {platform.release()}",
            "version": CURRENT_VERSION,
            "download_token": activation_code
        }
        try:
            logging.info(f"Connecting to: {self.backend_url}")
            
            # Robust registration with retry (essential for boot-up sequence)
            response = None
            last_ex = None
            for attempt in range(1, 6): # 5 attempts
                try:
                    response = self._make_request("POST", "register", json=payload, headers=headers, timeout=20)
                    break
                except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
                    last_ex = e
                    logging.warning(f"Registration attempt {attempt}/5 failed (Network might be starting): {e}")
                    time.sleep(min(30, 2 ** attempt)) # Exponential backoff: 2s, 4s, 8s, 16s, 30s
            
            if not response or response.status_code != 200:
                status_msg = response.status_code if response else "NO_RESPONSE"
                body_msg = response.text if response else str(last_ex)
                logging.error(f"Registration rejected! Status: {status_msg}, Body: {body_msg}")
                return False

            data = response.json()
            self.agent_id = data["agent_id"]
            self.access_key = data["secret"]
            self.save_identity({
                "agent_id": self.agent_id, 
                "access_key": self.access_key,
                "backend_url": self.backend_url,
                "hostname": payload["hostname"]
            })
            logging.info(f"✨ Agent linked successfully! ID: {self.agent_id}")
            # Trigger immediate heartbeat to show as 'Online' instantly
            threading.Thread(target=self.heartbeat, daemon=True).start()
            return True
        except requests.exceptions.ConnectionError:
            logging.error(f"❌ Connection refused at {self.backend_url}. Is the backend running?")
            return False
        except Exception as e:
            logging.error(f"Registration connection failed: {e}")
            return False

    def heartbeat(self, status="online"):
        if not self.access_key:
            return
        headers = {"Authorization": f"Bearer {self.access_key}"}
        payload = {
            "status": status,
            "version": CURRENT_VERSION
        }
        try:
            response = self._make_request("POST", "heartbeat", json=payload, headers=headers, timeout=15)
            if response.status_code == 401:
                self.consecutive_401s += 1
                logging.warning(f"Heartbeat unauthorized ({self.consecutive_401s}/3). Identity may be stale.")
                if self.consecutive_401s >= 3:
                    self.clear_identity()
                    logging.info("Stale identity cleared. Re-registering on next loop.")
            else:
                self.consecutive_401s = 0 
                response.raise_for_status()
                if not hasattr(self, '_hb_count'): self._hb_count = 0
                self._hb_count += 1
                if self._hb_count % 6 == 0:
                    logging.info(f"💓 Heartbeat successful. ({self._hb_count})")
                
                # Process cancellations from backend
                try:
                    data = response.json()
                    cancel_tasks = data.get("cancel_tasks", [])
                    if cancel_tasks:
                        with self._active_tasks_lock:
                            for task_id in cancel_tasks:
                                if task_id in self._active_tasks:
                                    logging.warning(f"🛑 Cancellation requested from backend for task {task_id}")
                                    self._active_tasks[task_id].set()
                except (ValueError, json.JSONDecodeError):
                    pass # Ignore non-json responses
        except requests.exceptions.ConnectionError:
            # Less scary message for expected downtime during updates
            if not hasattr(self, '_last_conn_fail'): self._last_conn_fail = 0
            self._last_conn_fail += 1
            if self._last_conn_fail <= 1 or self._last_conn_fail % 10 == 0:
                logging.info(f"Retrying connection to backend at {self.backend_url}... (Backend may be restarting)")
        except Exception as e:
            logging.warning(f"Heartbeat failed: {e}")

    def poll_task(self):
        if not self.access_key:
            return {}
        headers = {"Authorization": f"Bearer {self.access_key}"}
        try:
            response = self._make_request("GET", "task", headers=headers, timeout=10)
            if response.status_code == 401:
                self.consecutive_401s += 1
                if self.consecutive_401s >= 10:
                    self.clear_identity()
                return {}
            
            self.consecutive_401s = 0 # Reset on success
            response.raise_for_status()
            return response.json()
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            return {} # silent retry for polling
        except Exception as e:
            logging.warning(f"Task polling failed: {e}")
            return {}

    def report_result(self, task_id, results, report_html=None, is_failed=False, error_message=None):
        if not self.access_key:
            return False
        headers = {"Authorization": f"Bearer {self.access_key}"}
        payload = {
            "task_id": task_id,
            "results": results or {},
            "report_html": report_html,
            "is_failed": is_failed,
            "error_message": error_message
        }
        # Internal retry for reliability (3 attempts)
        for attempt in range(1, 4):
            try:
                # Debug: Dump results to a file for local recovery if needed
                if attempt == 1:
                    try:
                        dump_path = os.path.join(APPDATA_DIR, "debug_last_results.json")
                        with open(dump_path, "w", encoding="utf-8") as f:
                            json.dump(results, f, indent=4)
                    except: pass

                logging.info(f"Sending report for task {task_id} (Attempt {attempt}/3)...")
                response = self._make_request("POST", "report", json=payload, headers=headers, timeout=30)
                
                if response.status_code == 401:
                    self.consecutive_401s += 1
                    if self.consecutive_401s >= 10:
                        self.clear_identity()
                    return False
                
                self.consecutive_401s = 0 # Reset on success
                response.raise_for_status()
                logging.info(f"Report for task {task_id} sent successfully.")
                return True
            except Exception as e:
                logging.warning(f"Failed attempt {attempt}/3 to send report: {e}")
                if attempt < 3:
                    time.sleep(2 ** attempt) # Exponential backoff: 2s, 4s
        
        logging.error(f"❌ Final failure: Could not send report for task {task_id} after 3 attempts.")
        return False

    def check_for_updates(self):
        """Checks the backend for a newer version of the agent."""
        try:
            logging.info(f"Checking for updates... (Current: {CURRENT_VERSION})")
            response = self._make_request("GET", "latest-version", timeout=10)
            if response.status_code == 200:
                data = response.json()
                latest_version = data.get("version")
                download_url = data.get("download_url")
                
                if latest_version and latest_version != CURRENT_VERSION:
                    logging.info(f"🚀 New version found: {latest_version}. Starting update...")
                    self.trigger_self_update(download_url)
                    return True
            return False
        except Exception as e:
            logging.error(f"Update check failed: {e}")
            return False

    def trigger_self_update(self, download_url):
        """Downloads the new version and executes it in installer mode."""
        try:
            temp_dir = os.path.join(APPDATA_DIR, "temp")
            os.makedirs(temp_dir, exist_ok=True)
            
            new_exe_path = os.path.join(temp_dir, "AstraAgent_update.exe")
            
            logging.info(f"Downloading update from {download_url}...")
            # We don't use _make_request for downloading from external URLs potentially
            # But let's assume it's from the same backend if relative or just use requests directly
            if download_url.startswith("/"):
                response = self._make_request("GET", download_url, stream=True, timeout=60)
            else:
                response = requests.get(download_url, stream=True, timeout=60)
            response.raise_for_status()
            
            with open(new_exe_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            logging.info("Update downloaded. Starting new installer...")
            # Run the new EXE as a detached process (No arguments = Installer Mode)
            # Add CREATE_NO_WINDOW to hide the window
            subprocess.Popen([new_exe_path], creationflags=0x00000008 | 0x00000200 | CREATE_NO_WINDOW, close_fds=True)
            
            logging.info("Exiting to allow update to proceed...")
            sys.exit(0)
            
        except Exception as e:
            logging.error(f"❌ Self-update failed: {e}")

    def run_task(self, task):
        task_id = task.get("task_id")
        target = task.get("target")
        scan_type = task.get("type")
        
        timeout_timer = None
        cancel_event = threading.Event()
        
        with self._active_tasks_lock:
            self._active_tasks[task_id] = cancel_event

        try:
            from Astra import run_astra  # Deferred import for build stability
            logging.info(f"Starting task {task_id}: {scan_type} on {target}")
            
            # Check for Nmap availability
            nmap_cmd = "nmap.exe" if platform.system() == "Windows" else "nmap"
            if not shutil.which(nmap_cmd):
                 local_nmap = os.path.join(os.getcwd(), "nmap", nmap_cmd)
                 if os.path.exists(local_nmap):
                      os.environ["PATH"] += os.pathsep + os.path.dirname(local_nmap)
            
            # Identify scan type for specific timeouts
            is_network = False
            if scan_type:
                if scan_type.lower() in ["network_scan", "network scan"]:
                    is_network = True

            if is_network:
                logging.info(f"Setting 75-minute timeout for network scan {task_id}")
                timeout_timer = threading.Timer(75 * 60, lambda: cancel_event.set())
                timeout_timer.start()
            elif scan_type and "endpoint" in scan_type.lower():
                logging.info(f"Setting 15-minute timeout for endpoint scan {task_id}")
                timeout_timer = threading.Timer(15 * 60, lambda: cancel_event.set())
                timeout_timer.start()

            # Execute scan logic via dispatcher
            results = run_astra(target=target, ref=task_id, return_results=True, cancel_event=cancel_event, scan_type=scan_type)
            
            if timeout_timer:
                 timeout_timer.cancel()
            scan_results = None
            report_html = None
            if isinstance(results, tuple) and len(results) == 2:
                scan_results, report_html = results
            else:
                scan_results = results

            if scan_results:
                is_failed = scan_results.get("is_failed", False)
                error_msg = scan_results.get("error", "Scan reported failure") if is_failed else None
                self.report_result(task_id, scan_results, report_html=report_html, is_failed=is_failed, error_message=error_msg)
            else:
                self.report_result(task_id, {}, is_failed=True, error_message="Scan returned no results.")
                logging.error(f"Scan for task {task_id} returned no results.")
                
        except Exception as e:
            if timeout_timer:
                 timeout_timer.cancel()
            logging.error(f"Task execution failed: {e}")
            self.report_result(task_id, {}, is_failed=True, error_message=str(e))
        finally:
            with self._active_tasks_lock:
                if task_id in self._active_tasks:
                    del self._active_tasks[task_id]

    def heartbeat_loop(self):
        logging.info("Heartbeat thread started.")
        last_heartbeat = 0
        last_update_check = 0
        while True:
            try:
                if not self.access_key:
                    if not hasattr(self, '_last_ident_warn') or time.time() - self._last_ident_warn > 60:
                        logging.warning("Heartbeat skipped: No access_key found. (identity file might be missing or empty)")
                        self._last_ident_warn = time.time()
                    time.sleep(10)
                    continue
                
                now = time.time()
                # Heartbeat every 10 seconds
                if now - last_heartbeat >= 10:
                    self.heartbeat()
                    last_heartbeat = now
                
                # Update check every 24 hours
                if now - last_update_check >= (24 * 3600):
                    self.check_for_updates()
                    last_update_check = now
            except Exception as e:
                logging.error(f"Heartbeat loop error: {e}")
            
            time.sleep(1)

    def start(self):
        logging.info(f"--- Astra Agent Polling Mode Started Background ---")
        
        # Start heartbeat in a separate thread
        hb_thread = threading.Thread(target=self.heartbeat_loop, daemon=True)
        hb_thread.start()

        # Start task worker in a separate thread
        worker_thread = threading.Thread(target=self._task_worker, daemon=True)
        worker_thread.start()
        
        while True:
            try:
                if not self.access_key:
                    if not self.register():
                        logging.error("Setup not finalized. Retrying in 10s...")
                        time.sleep(10)
                        continue
                
                # Check for task
                task = self.poll_task()
                if task and task.get("task_id"):
                    logging.info(f"📥 Task {task.get('task_id')} received and added to queue.")
                    self._task_queue.put(task)
                
                time.sleep(5)
                
            except Exception as e:
                logging.error(f"Main loop error: {e}. Recovering in 10s...")
                time.sleep(10)

    def _task_worker(self):
        logging.info("Task worker thread started.")
        while True:
            try:
                task = self._task_queue.get()
                if task:
                    self.run_task(task)
                self._task_queue.task_done()
            except Exception as e:
                logging.error(f"Task worker error: {e}")
            time.sleep(0.1)

    def stop(self):
        """Gracefully notify backend that we are going offline."""
        if self.access_key:
            logging.info("Agent shutting down gracefully... Notifying backend.")
            try:
                # Fast timeout for shutdown heartbeat
                headers = {"Authorization": f"Bearer {self.access_key}"}
                payload = {"status": "offline", "version": CURRENT_VERSION}
                self._make_request("POST", "heartbeat", json=payload, headers=headers, timeout=3)
            except:
                pass

if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser(description="Astra Security Agent")
        parser.add_argument("--backend", help="Backend API URL")
        parser.add_argument("--task", action="store_true", help="Run in task mode (skip installation)")
        parser.add_argument("--silent", action="store_true", help="Suppress UI message boxes during setup")
        args = parser.parse_args()

        # 1. Admin escalation if starting as installer
        if platform.system() == "Windows" and not args.task:
            if not is_admin():
                run_as_admin()

        # 2. Finalize paths (ensure ProgramData dir only after we are likely admin)
        finalize_paths()
        
        # 3. Initialize logging (Now that LOG_FILE is set)
        if not setup_logging():
            logging.basicConfig(level=logging.INFO, handlers=[logging.StreamHandler(sys.stdout)])

        logging.info(f"Agent starting... (Version: {CURRENT_VERSION})")

        # 4. Singleton check using file lock (only for the --task runner)
        # 4. Singleton check using file lock (only for the --task runner)
        if args.task:
            locked = False
            # Patience: Wait up to 30s for lock (installer might be finishing up)
            for attempt in range(60): # 60 * 0.5s = 30s
                try:
                    _lock_fd = open(LOCK_FILE, "a")
                    msvcrt.locking(_lock_fd.fileno(), msvcrt.LK_NBLCK, 1)
                    locked = True
                    break
                except (IOError, OSError):
                    if attempt % 20 == 0: # Every 10s
                        logging.info("Waiting for lock (installer may still be running)...")
                    time.sleep(0.5)
            
            if not locked:
                logging.error("❌ Could not acquire singleton lock after 60s. Another instance might be stuck.")
                sys.exit(0)
        else:
            # Installer mode: Check if existing one is running to stop it if necessary
            try:
                temp_lock = open(LOCK_FILE, "a")
                msvcrt.locking(temp_lock.fileno(), msvcrt.LK_NBLCK, 1)
                temp_lock.close()
                # If we got the lock, it means no background process is running
            except:
                logging.info("Existing agent detected.")

        # Create agent instance
        try:
            agent = AstraAgent(args.backend)
            
            import atexit
            atexit.register(agent.stop)

            if platform.system() == "Windows" and not args.task:
                # Check if task exists, if not install it
                install_as_service(agent)
        except Exception as e:
            logging.critical(f"Failed during initialization: {e}")
            if not args.task:
                ctypes.windll.user32.MessageBoxW(0, f"Initialization Error: {e}", "Astra Agent Error", 0x10)
            sys.exit(1)
        
        if args.task:
            # Give installer a moment to exit and release its temp lock if any
            time.sleep(1)
            logging.info("Running in Background Mode.")

        try:
            agent.start()
        except KeyboardInterrupt:
            logging.info("Agent stopping...")
            sys.exit(0)
        except Exception as e:
            logging.critical(f"FATAL ERROR: {e}")
            time.sleep(10)
            sys.exit(1)

    except Exception as e:
        import traceback
        error_msg = f"A critical error occurred at startup:\n\n{e}\n\n{traceback.format_exc()}"
        debug_log(error_msg)
        print(error_msg)
        if not getattr(args, 'task', False) and not getattr(args, 'silent', False):
            try:
                ctypes.windll.user32.MessageBoxW(0, error_msg, "Astra Agent Fatal Error", 0x10)
            except: pass
        sys.exit(1)
