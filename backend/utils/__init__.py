from .auth_utils import hash_password, verify_password, create_access_token
from .open_browser import open_browser
from .password_validator import get_password_validation_error
from .regex_checker import escape_regex, is_valid_url, is_valid_ip
from .scanner import run_scan_task
from .admin_privileges import is_admin_privilege, elevate_privilege
try:
    from .win_setup import start_gui
except ImportError:
    # Linux/Cloud compatibility
    def start_gui(done_event):
        pass
from .dashboardGraph import categorize_severity, extract_vulnerabilities_nmap