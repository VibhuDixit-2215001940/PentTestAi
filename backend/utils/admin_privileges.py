import sys
import os
import platform

def is_admin_privilege():
    try:
        if platform.system() == "Windows":
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin()
        else:
            # On Linux/Unix, admin usually means root (uid 0)
            return os.geteuid() == 0
    except Exception as e:
        print(e)
        return False

def elevate_privilege():
    if platform.system() == "Windows":
        import ctypes
        if getattr(sys, 'frozen', False):
            exe_path = sys.executable
            params = " ".join([f'"{arg}"' for arg in sys.argv])
            params += " --elevated"
        else:
            exe_path = sys.executable
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.abspath(os.path.join(current_dir, ".."))
            astra_path = os.path.join(project_root, "main.py")
            params = f'"{astra_path}" --elevated'

        print(f"🔁 Relaunching with: {exe_path} {params}")
        ctypes.windll.shell32.ShellExecuteW(None, "runas", exe_path, params, None, 1)
        sys.exit(0)
    else:
        print("⚠️ Elevation not supported automatically on Linux. Please run with 'sudo'.")
        sys.exit(1)