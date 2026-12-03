import subprocess
import os
import sys
from config import config
from time import time
import ctypes
from .admin_privileges import is_admin_privilege, elevate_privilege
import winreg
import tkinter as tk
import time
from tkinter import ttk
import threading
import asyncio
import venv

# Global GUI elements
root = None
progress_var = None
status_label = None
restart = False

# Get the directory where the .exe or script is located
if getattr(sys, 'frozen', False):
    # If running as a bundled executable
    app_path = os.path.dirname(sys.executable)
else:
    # If running as a script
    path_in_sub = os.path.dirname(os.path.abspath(__file__))
    app_path = os.path.abspath(os.path.join(path_in_sub, ".."))

# Define paths to the bundled folders
bin_path = os.path.join(app_path, 'bin')
redis_path = os.path.join(app_path, 'redis')
astra_scripts_path = os.path.join(app_path, 'astra_scripts')

# ----------------------- Microsoft Visual C++ Redistributable ----------------------------
def is_vcredist_installed():
    try:
        key_path = r"SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
            value, _ = winreg.QueryValueEx(key, "Installed")
            print("✅ Visual C++ installation found.")
            return value == 1
    except Exception as e:
        print("❌ Error at Visual C++ Setup Checker:", e)
        return False

def run_vcredist_installer():
    try: 
        installer_path = os.path.join(redis_path, "vc_redist.x64.exe")
            
        if not os.path.exists(installer_path):
            print("❌ Visual C++ installer not found.")
            return False

        print("📦 Installing Microsoft Visual C++ Redistributable...")
        subprocess.run([installer_path, "/quiet", "/norestart"], check=True)
        print("✅ Visual C++ Redistributable installed successfully.")
        return True
    except Exception as e:
        print("❌ Error at Visual C++ Setup Installer:", e)
        return False

# -------------------------- MongoDB (removed) -----------------------------------------
async def is_mongodb_running():
    print("ℹ️ MongoDB removed — PentestAI uses Postgres/SQLAlchemy.")
    return True

async def launch_mongodb():
    print("ℹ️ MongoDB launch skipped — Mongo is removed from PentestAI.")
    return

# ----------------------- Nmap -------------------------------------------------------
def is_nmap_installed():
    common_paths = [
        os.path.join("C:\\", "Program Files", "Nmap", "nmap.exe"),
        os.path.join("C:\\", "Program Files (x86)", "Nmap", "nmap.exe")
    ]

    for path in common_paths:
        if os.path.exists(path):
            print(f"✅ Nmap is already installed at {path}")
            return True

    print("🔍 Nmap not found in standard locations.")
    return False

def add_nmap_to_path():
    global restart
    try:
        nmap_path = None
        # Try detecting where it got installed
        possible_paths = [
            os.path.join("C:\\", "Program Files", "Nmap"),
            os.path.join("C:\\", "Program Files (x86)", "Nmap")
        ]
        for path in possible_paths:
            if os.path.exists(os.path.join(path, "nmap.exe")):
                nmap_path = path
                break

        if not nmap_path:
            print("❌ Nmap install path not found.")
            return False

        # Access environment variables (system-wide)
        reg_path = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
        with winreg.ConnectRegistry(None, winreg.HKEY_LOCAL_MACHINE) as hkey:
            with winreg.OpenKey(hkey, reg_path, 0, winreg.KEY_READ | winreg.KEY_WRITE) as env_key:
                current_path, _ = winreg.QueryValueEx(env_key, "Path")
                if nmap_path.lower() in current_path.lower():
                    print("ℹ️ Nmap path already in system PATH.")
                    return True

                new_path = current_path + ";" + nmap_path
                winreg.SetValueEx(env_key, "Path", 0, winreg.REG_EXPAND_SZ, new_path)
                print(f"✅ Nmap path added to system PATH: {nmap_path}")
                restart = True
                return True
    except Exception as e:
        print("❌ Error while updating system PATH for Nmap:", e)
        return False

def run_nmap_installer():
    try: 
        installer_path = os.path.join(redis_path, "nmap-setup.exe")
        
        if not os.path.exists(installer_path):
            print("❌ Nmap installer not found.")
            return False

        print("📦 Installing Nmap...")
        subprocess.run([installer_path], check=True)  # Silent mode
        print("✅ Nmap installed successfully.")
        if not add_nmap_to_path():
            print("⚠️ Nmap failed to add PATH.")
            return False
        else:
            print("✅ Nmap added to PATH.")
        return True

    except Exception as e:
        print("❌ Error at Nmap Setup Installer:", e)
        return False

# ------------------- Go ----------------------------
def add_go_bin_to_path():
    global restart
    try:
        # Get the absolute path to ./bin/go/bin relative to the script location
        go_bin_path = os.path.join(bin_path, "go", "bin")

        if not os.path.exists(os.path.join(go_bin_path, "go.exe")):
            print("❌ Go binary not found at expected location:", go_bin_path)
            return False

        # Access system environment variables
        reg_path = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
        with winreg.ConnectRegistry(None, winreg.HKEY_LOCAL_MACHINE) as hkey:
            with winreg.OpenKey(hkey, reg_path, 0, winreg.KEY_READ | winreg.KEY_WRITE) as env_key:
                current_path, _ = winreg.QueryValueEx(env_key, "Path")

                # Normalize path comparisons (Windows is case-insensitive)
                if go_bin_path.lower() in current_path.lower():
                    print("ℹ️ Go path already in system PATH.")
                    return True

                new_path = current_path + ";" + go_bin_path
                winreg.SetValueEx(env_key, "Path", 0, winreg.REG_EXPAND_SZ, new_path)
                print(f"✅ Go path added to system PATH: {go_bin_path}")
                restart = True
                return True
    except Exception as e:
        print("❌ Error while updating system PATH for Go:", e)
        return False

# ---------------- Assetfinder -----------------------------
def install_assetfinder():
    try:
        go_bin_path = os.path.join(bin_path, "go", "bin")

        go_exe_path = os.path.join(go_bin_path, "go.exe")
        if not os.path.exists(go_exe_path):
            print("❌ Go binary not found at expected location:", go_exe_path)
            return False

        # Run 'go env GOPATH' to determine where the bin dir is
        result = subprocess.run(
            [go_exe_path, "env", "GOPATH"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env={**os.environ, "PATH": go_bin_path + ";" + os.environ.get("PATH", "")}
        )

        if result.returncode != 0:
            print("❌ Failed to get GOPATH:", result.stderr)
            return False

        gopath = result.stdout.strip()
        assetfinder_path = os.path.join(gopath, "bin", "assetfinder.exe")

        if os.path.exists(assetfinder_path):
            print("✅ Assetfinder already installed.")
            return True

        # Install assetfinder using embedded Go
        print("🔄 Installing assetfinder...")
        subprocess.run(
            [go_exe_path, "install", "github.com/tomnomnom/assetfinder@latest"],
            check=True,
            env={**os.environ, "PATH": go_bin_path + ";" + os.environ.get("PATH", "")}
        )
        print("✅ Assetfinder installed successfully.")
        return True

    except subprocess.CalledProcessError as e:
        print("❌ Failed to install assetfinder:", e)
        return False
    except Exception as e:
        print("❌ Error while installing assetfinder:", e)
        return False


def add_assetfinder_bin_to_path():
    global restart
    try:            
        go_bin_path = os.path.join(bin_path, "go", "bin")

        go_exe_path = os.path.join(go_bin_path, "go.exe")

        # Run 'go env GOPATH' to determine where the bin dir is
        result = subprocess.run(
            [go_exe_path, "env", "GOPATH"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env={**os.environ, "PATH": go_bin_path + ";" + os.environ.get("PATH", "")}
        )

        if result.returncode != 0:
            print("❌ Failed to get GOPATH:", result.stderr)
            return False

        gopath = result.stdout.strip()
        assetfinder_bin_path = os.path.join(gopath, "bin")

        # Add GOPATH/bin to system PATH if not already there
        reg_path = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
        with winreg.ConnectRegistry(None, winreg.HKEY_LOCAL_MACHINE) as hkey:
            with winreg.OpenKey(hkey, reg_path, 0, winreg.KEY_READ | winreg.KEY_WRITE) as env_key:
                current_path, _ = winreg.QueryValueEx(env_key, "Path")

                if assetfinder_bin_path.lower() in current_path.lower():
                    print("ℹ️ Assetfinder path already in system PATH.")
                    return True

                new_path = current_path + ";" + assetfinder_bin_path
                winreg.SetValueEx(env_key, "Path", 0, winreg.REG_EXPAND_SZ, new_path)
                print(f"✅ Assetfinder path added to system PATH: {assetfinder_bin_path}")
                restart = True
                return True
    except Exception as e:
        print("❌ Error while updating system PATH for assetfinder:", e)
        return False

# ----------------- Whois ------------------------------------
def add_whois_to_path():
    global restart
    try:
        # Get the absolute path to ./bin/whois relative to this script
        whois_path = os.path.join(bin_path, "whois")

        # Check if whois.exe exists in that folder
        if not any(fname.lower().startswith("whois") and fname.lower().endswith(".exe") for fname in os.listdir(whois_path)):
            print("❌ whois.exe not found in:", whois_path)
            return False

        # Access system environment variables
        reg_path = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
        with winreg.ConnectRegistry(None, winreg.HKEY_LOCAL_MACHINE) as hkey:
            with winreg.OpenKey(hkey, reg_path, 0, winreg.KEY_READ | winreg.KEY_WRITE) as env_key:
                current_path, _ = winreg.QueryValueEx(env_key, "Path")

                if whois_path.lower() in current_path.lower():
                    print("ℹ️ Whois path already in system PATH.")
                    return True

                new_path = current_path + ";" + whois_path
                winreg.SetValueEx(env_key, "Path", 0, winreg.REG_EXPAND_SZ, new_path)
                print(f"✅ Whois path added to system PATH: {whois_path}")
                restart = True
                return True

    except Exception as e:
        print("❌ Error while updating system PATH for Whois:", e)
        return False

# ------------------ GUI --------------------------
def create_gui():
    global root, progress_var, status_label
    root = tk.Tk()
    root.title("PentestAI - Launcher")
    root.geometry("400x150")
    root.resizable(False, False)

    root.protocol("WM_DELETE_WINDOW", graceful_exit)

    ttk.Label(root, text="System Dependencies Check...", font=("Segoe UI", 12)).pack(pady=10)

    progress_var = tk.DoubleVar()
    progress = ttk.Progressbar(root, variable=progress_var, maximum=100, length=350)
    progress.pack(pady=10)

    status_label = ttk.Label(root, text="Initializing...", font=("Segoe UI", 10))
    status_label.pack()

    # Bind custom event
    root.bind("<<Shutdown>>", lambda e: root.destroy())

def update_status(text, progress):
    status_label.config(text=text)
    progress_var.set(progress)
    root.update_idletasks()

def start_gui(done_event: threading.Event):
    def async_with_signal():
        asyncio.run(win_setup(done_event))

    create_gui()
    threading.Thread(target=async_with_signal, daemon=True).start()
    root.mainloop()

def safe_destroy():
    if root:
        root.after(0, root.destroy)
    
# ----------------------- Main Runner -------------------------------------------------
async def win_setup(done_event: threading.Event):
    if not is_admin_privilege() and "--elevated" not in sys.argv:
        print("🛑 Not running as admin. Relaunching with elevated privileges...")
        elevate_privilege()
    else:
        print("✅ Admin privileges found (win_setup).")

    update_status("🔃 Starting dependencies check and installation...", 5)
    print("🔃 Starting dependencies check and installation...")

    update_status("Checking Visual C++ Redistributable...", 10)
    print("------ Visual C++ Redistributable ------")
    if not is_vcredist_installed():
        update_status("Installing Visual C++ Redistributable...", 20)
        if not run_vcredist_installer():
            update_status("❌ Failed to install Visual C++ Redistributable.", 0)
            print("❌ Failed to install Visual C++ Redistributable.")
            graceful_exit(1)
    update_status("✔️ Visual C++ Ready", 30)

    update_status("Skipping MongoDB (removed)...", 40)
    print("------ MongoDB (removed) ------")
    await is_mongodb_running()
    update_status("✔️ Database: Postgres (Mongo removed)", 60)

    update_status("Checking Nmap...", 70)
    print("------ Nmap ------")
    if not is_nmap_installed():
        update_status("Installing Nmap...", 80)
        if not run_nmap_installer():
            update_status("❌ Failed to install Nmap.", 0)
            print("❌ Failed to install Nmap.")
            graceful_exit(1)
    update_status("✔️ Nmap Ready", 90)

    update_status("Checking Go System Path...", 95)
    print("------ Go System Env Path ------")
    if not add_go_bin_to_path():
            update_status("❌ Failed to add go bin path to system environments.", 0)
            print("❌ Failed to add go bin path to system environments.")
            graceful_exit(1)
    update_status("✔️ Go Ready", 95)

    update_status("Installing AssetFinder...", 95)
    print("------ AssetFinder Install ------")
    if not install_assetfinder():
            update_status("❌ Failed to install assetfinder.", 0)
            print("❌ Failed to install assetfinder.")
            graceful_exit(1)
    update_status("✔️ AssetFinder Installed", 95)

    update_status("Checking AsssetFinder System Path...", 95)
    print("------ AssetFinder System Env Path ------")
    if not add_assetfinder_bin_to_path():
            update_status("❌ Failed to add assetfinder bin path to system environments.", 0)
            print("❌ Failed to add assetfinder bin path to system environments.")
            graceful_exit(1)
    update_status("✔️ AssetFinder Ready", 95)

    update_status("Checking whois System Path...", 95)
    print("------ whois System Env Path ------")
    if not add_whois_to_path():
            update_status("❌ Failed to add whois bin path to system environments.", 0)
            print("❌ Failed to add whois bin path to system environments.")
            graceful_exit(1)
    update_status("✔️ whois Ready", 95)

    update_status("🎉 All dependencies are ready!", 100)
    print("🎉 All dependencies are ready!")
    await asyncio.sleep(3)

    if restart: 
        update_status("ℹ️ Please relaunch this application!", 100)
        print("ℹ️ Please relaunch this application!")
        await asyncio.sleep(3)
        graceful_exit(1)
        return

    update_status("🌐 PentestAI is live!", 100)
    print("🌐 PentestAI is live!")

    # Signal setup complete
    done_event.set()

def run_inside_virtualenv(env_name, script_command):
    activate_path = os.path.join(app_path, env_name, "Scripts", "Activate.ps1")
    ps_command = f"& '{activate_path}'; {script_command}"

    try:
        subprocess.run([
            "powershell.exe",
            "-ExecutionPolicy", "Bypass",
            "-NoLogo", "-NoProfile",
            "-Command", ps_command
        ], check=True)
        print("✅ Ran command inside virtualenv.")
    except subprocess.CalledProcessError as e:
        print("❌ Error running inside virtualenv:", e)

def graceful_exit(code=1):
    print(f"🚫 Exiting setup with code {code}")
    time.sleep(3)
    if root:
        root.after(0, root.destroy)
    os._exit(code)  # force exit, safer in threaded contexts