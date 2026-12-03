# Add current directory to sys.path to ensure local imports work regardless of execution context
import os
import sys
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from .data import bcolors,tool_resp,tools_fix,proc_high,proc_low,proc_med
except (ImportError, ValueError):
    from data import bcolors,tool_resp,tools_fix,proc_high,proc_low,proc_med
import subprocess
import sys
import os
import re
from urllib.parse import urlsplit

# Scan Time Elapser
intervals = (
    ('h', 3600),
    ('m', 60),
    ('s', 1),
    )


def display_time(seconds, granularity=3):
    result = []
    seconds = seconds + 1
    for name, count in intervals:
        value = seconds // count
        if value:
            seconds -= value * count
            result.append("{}{}".format(value, name))
    return ' '.join(result[:granularity])



def url_maker(url):
    # Check if the URL starts with http:// or https://
    if not re.match(r'^http(s?)\:', url):
        # If it's a CIDR or IP, don't prepend http:// yet as we might just want the host/network
        if re.match(r'^\d+\.\d+\.\d+\.\d+(/\d+)?$', url):
            pass
        else:
            url = 'http://' + url
   
    # Check for IP address with CIDR notation
    if "/" in url.split('://')[-1] and re.match(r'^\d+\.\d+\.\d+\.\d+/\d+$', url.split('://')[-1]):  # IP/CIDR check
        return url.split('://')[-1]  # Directly return the part after '://'
   
    # Parse the URL using urlsplit
    parsed = urlsplit(url)
    host = parsed.netloc if parsed.netloc else parsed.path
   
    # Remove the 'www.' prefix if present
    if host.startswith('www.'):
        host = host[4:]
   
    return host

def check_internet():
    import platform
    cmd = 'ping -n 1 github.com' if platform.system() == "Windows" else 'ping -c 1 github.com'
    try:
        # Use subprocess for cleaner check and to avoid temp files
        subprocess.run(cmd, shell=True, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return 1
    except subprocess.CalledProcessError:
        return 0



# Classifies the Vulnerability's Severity
def vul_info(val):
    result =''
    if val == 'c':
        result = bcolors.BG_CRIT_TXT+" critical "+bcolors.ENDC
    elif val == 'h':
        result = bcolors.BG_HIGH_TXT+" high "+bcolors.ENDC
    elif val == 'm':
        result = bcolors.BG_MED_TXT+" medium "+bcolors.ENDC
    elif val == 'l':
        result = bcolors.BG_LOW_TXT+" low "+bcolors.ENDC
    else:
        result = bcolors.BG_INFO_TXT+" info "+bcolors.ENDC
    return result


# Links the vulnerability with threat level and remediation database
def vul_remed_info(v1,v2,v3):
    print(bcolors.BOLD+"Vulnerability Threat Level"+bcolors.ENDC)
    print("\t"+vul_info(v2)+" "+bcolors.WARNING+str(tool_resp[v1][0])+bcolors.ENDC)
    print(bcolors.BOLD+"Vulnerability Definition"+bcolors.ENDC)
    print("\t"+bcolors.BADFAIL+str(tools_fix[v3-1][1])+bcolors.ENDC)
    print(bcolors.BOLD+"Vulnerability Remediation"+bcolors.ENDC)
    print("\t"+bcolors.OKGREEN+str(tools_fix[v3-1][2])+bcolors.ENDC)


# Security Astra Help Context
def helper():
        print(bcolors.OKBLUE+"Information:"+bcolors.ENDC)
        print("------------")
        print("\t./Astra.py example.com: Scans the domain example.com.")
        print("\t./Astra.py example.com --skip dmitry --skip theHarvester: Skip the 'dmitry' and 'theHarvester' tests.")
        print("\t./Astra.py example.com --nospinner: Disable the idle loader/spinner.")
        print("\t./Astra.py --update   : Updates the scanner to the latest version.")
        print("\t./Astra.py --help     : Displays this help context.")
        print(bcolors.OKBLUE+"Interactive:"+bcolors.ENDC)
        print("------------")
        print("\tCtrl+C: Skips current test.")
        print("\tCtrl+Z: Quits Astra.")
        print(bcolors.OKBLUE+"Legends:"+bcolors.ENDC)
        print("--------")
        print("\t["+proc_high+"]: Scan process may take longer times (not predictable).")
        print("\t["+proc_med+"]: Scan process may take less than 10 minutes.")
        print("\t["+proc_low+"]: Scan process may take less than a minute or two.")
        print(bcolors.OKBLUE+"Vulnerability Information:"+bcolors.ENDC)
        print("--------------------------")
        print("\t"+vul_info('c')+": Requires immediate attention as it may lead to compromise or service unavailability.")
        print("\t"+vul_info('h')+"    : May not lead to an immediate compromise, but there are considerable chances for probability.")
        print("\t"+vul_info('m')+"  : Attacker may correlate multiple vulnerabilities of this type to launch a sophisticated attack.")
        print("\t"+vul_info('l')+"     : Not a serious issue, but it is recommended to tend to the finding.")
        print("\t"+vul_info('i')+"    : Not classified as a vulnerability, simply an useful informational alert to be considered.\n")


# Clears Line
def clear():
        sys.stdout.write("\033[F")
        sys.stdout.write("\033[K") #clears until EOL

