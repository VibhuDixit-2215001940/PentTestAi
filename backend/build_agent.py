
import PyInstaller.__main__
import os
import shutil
import re

from config import config  # Import backend config to get version & URL

# --- Configuration & Paths ---
base_dir = os.path.dirname(os.path.abspath(__file__))
agent_script = os.path.join(base_dir, "agent.py")
astra_scripts_dir = os.path.join(base_dir, "astra_scripts")
static_dir = os.path.join(base_dir, "static")

# Use values from backend config
agent_api_url = f"{config.BACKEND_URL}/api/agent"
agent_version = config.LATEST_AGENT_VERSION

print(f"Preparing PentestAI Agent Build...")
print(f"Target Backend: {agent_api_url}")

# --- Temporary Source Injection ---
original_content = None
try:
    with open(agent_script, "r", encoding="utf-8") as f:
        original_content = f.read()
    
    # Inject the URL and Version into the script
    new_content = re.sub(
        r'DEFAULT_BACKEND_URL = .*? # BUILD_INJECT_URL',
        f'DEFAULT_BACKEND_URL = "{agent_api_url}" # BUILD_INJECT_URL',
        original_content
    )
    new_content = re.sub(
        r'CURRENT_VERSION = .*? # BUILD_INJECT_VERSION',
        f'CURRENT_VERSION = "{agent_version}" # BUILD_INJECT_VERSION',
        new_content
    )
    
    with open(agent_script, "w", encoding="utf-8") as f:
        f.write(new_content)
    
    # --- PyInstaller Build ---
    print("🛠️ Running PyInstaller...")
    PyInstaller.__main__.run([
        agent_script,
        '--onefile',
        '--noconsole',
        '--name=PentestAI-Agent',
        f'--add-data={astra_scripts_dir};astra_scripts',
        '--hidden-import=requests',
        '--hidden-import=urllib3',
        '--hidden-import=html',
        '--hidden-import=jinja2',
        '--hidden-import=tldextract',
        '--hidden-import=filelock',
        '--hidden-import=idna',
        '--hidden-import=requests_file',
        '--collect-all=requests',
        '--collect-all=tldextract',
        '--clean',
        '--log-level=WARN',
        '--exclude-module=PyQt5',
        '--exclude-module=PyQt6',
        '--exclude-module=PySide2',
        '--exclude-module=PySide6',
        '--exclude-module=PySimpleGUI',
        '--exclude-module=tkinter',
        '--exclude-module=matplotlib',
        '--exclude-module=numpy',
        '--exclude-module=pandas',
        '--exclude-module=jedi',
        '--exclude-module=IPython',
        '--exclude-module=PIL',
        '--exclude-module=docutils'
    ])

finally:
    # --- Restore original agent.py ---
    if original_content:
        print("🧹 Restoring agent.py...")
        with open(agent_script, "w", encoding="utf-8") as f:
            f.write(original_content)

# --- Move Artifact ---
dist_path = os.path.join(base_dir, "dist", "PentestAI-Agent.exe")
os.makedirs(static_dir, exist_ok=True)

if os.path.exists(dist_path):
    dest = os.path.join(static_dir, "PentestAI-Agent.exe")
    # Keep legacy filename as a copy so older download routes still work.
    legacy_dest = os.path.join(static_dir, "AstraAgent.exe")
    if os.path.exists(dest):
        os.remove(dest)
    shutil.move(dist_path, dest)
    try:
        shutil.copy2(dest, legacy_dest)
    except Exception:
        pass
    print(f"Success! Build moved to: {dest}")
else:
    print("Build failed. Check PyInstaller output.")
