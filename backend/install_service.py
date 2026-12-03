import os
import sys
import subprocess
import ctypes
import platform

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def install_service():
    if not platform.system() == "Windows":
        print("This script is only for Windows.")
        return

    if not is_admin():
        print("Please run this script as Administrator.")
        return

    service_name = "AstraAgentService"
    # Use the FINAL EXE built by build_agent.py
    static_dir = os.path.join(os.getcwd(), "static")
    agent_exe_source = os.path.join(static_dir, "AstraAgent.exe")
    
    # Destination in C:\ProgramData for persistence and production readiness
    appdata_dir = os.path.join(os.environ.get("ProgramData", "C:\\ProgramData"), "AstraAgent")
    agent_exe_dest = os.path.join(appdata_dir, "AstraAgent.exe")

    if not os.path.exists(agent_exe_source):
        print(f"❌ Could not find agent executable at: {agent_exe_source}")
        print("Please run 'python build_agent.py' first.")
        return

    try:
        # Create destination directory if it doesn't exist
        if not os.path.exists(appdata_dir):
            print(f"Creating directory: {appdata_dir}")
            os.makedirs(appdata_dir, exist_ok=True)

        # Check if service exists
        check_cmd = f'sc query {service_name}'
        result = subprocess.run(check_cmd, shell=True, capture_output=True, text=True)
        
        if service_name in result.stdout:
            print(f"Service {service_name} already exists. Stopping and removing for update...")
            subprocess.run(f'sc stop {service_name}', shell=True)
            subprocess.run(f'sc delete {service_name}', shell=True)
            # Give it a moment to release the file
            import time
            time.sleep(2)

        # Copy the EXE to the permanent location
        print(f"🚚 Copying agent to: {agent_exe_dest}")
        import shutil
        shutil.copy2(agent_exe_source, agent_exe_dest)

        # Build command pointing directly to the PERMANENT EXE
        create_cmd = f'sc create {service_name} binPath= "{agent_exe_dest}" start= auto DisplayName= "Security Astra Agent"'
        subprocess.run(create_cmd, shell=True, check=True)
        
        subprocess.run(f'sc start {service_name}', shell=True)
        
        # Add recovery options: Restart after 1 minute on failure
        recovery_cmd = f'sc failure {service_name} reset= 0 actions= restart/60000'
        subprocess.run(recovery_cmd, shell=True)
        
        print(f"✅ Service '{service_name}' installed, started, and recovery options set successfully.")
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install service: {e}")

if __name__ == "__main__":
    install_service()
