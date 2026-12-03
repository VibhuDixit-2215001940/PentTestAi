# Add current directory to sys.path to ensure local imports work regardless of execution context
import os
import sys
import shutil
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from .data import bcolors
except (ImportError, ValueError):
    from data import bcolors
import sys
import random
import time
import threading
import subprocess
import io

# Removed global stdout/stderr replacement as it conflicts with web servers like Uvicorn
# if sys.stdout and hasattr(sys.stdout, "buffer"):
#     sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
# else:
#     sys.stdout = io.open("stdout.log", "w", encoding="utf-8")

# if sys.stderr and hasattr(sys.stderr, "buffer"):
#     sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")
# else:
#     sys.stderr = io.open("stderr.log", "w", encoding="utf-8")

def terminal_size():
    try:
        columns = shutil.get_terminal_size().columns
        return int(columns)
    except Exception:
        return 80
    
# Astra Logo
def logo():
    print(bcolors.WARNING)
    logo_ascii = """
 ▗▄▄▖▗▄▄▄▖ ▗▄▄▖▗▖ ▗▖▗▄▄▖ ▗▄▄▄▖▗▄▄▄▖▗▖  ▗▖     ▗▄▖  ▗▄▄▖▗▄▄▄▖▗▄▄▖  ▗▄▖ 
▐▌   ▐▌   ▐▌   ▐▌ ▐▌▐▌ ▐▌  █    █   ▝▚▞▘     ▐▌ ▐▌▐▌     █  ▐▌ ▐▌▐▌ ▐▌
 ▝▀▚▖▐▛▀▀▘▐▌   ▐▌ ▐▌▐▛▀▚▖  █    █    ▐▌      ▐▛▀▜▌ ▝▀▚▖  █  ▐▛▀▚▖▐▛▀▜▌
▗▄▄▞▘▐▙▄▄▖▝▚▄▄▖▝▚▄▞▘▐▌ ▐▌▗▄█▄▖  █    ▐▌      ▐▌ ▐▌▗▄▄▞▘  █  ▐▌ ▐▌▐▌ ▐▌
                     """+bcolors.ENDC+"""(The Multi-Tool Web Vulnerability Scanner)

                     Check out our new software, """+bcolors.BG_LOW_TXT+"""NetBot"""+bcolors.ENDC+""" for simulating DDoS attacks - https://github.com/skavngr/netbot
    """
    print(logo_ascii)
    print(bcolors.ENDC)


# Initiliazing the idle loader/spinner class
class Spinner:
    busy = False
    delay = 0.005 # 0.05

    @staticmethod
    def spinning_cursor():
        while 1:
            #for cursor in '|/-\\/': yield cursor #←↑↓→
            #for cursor in '←↑↓→': yield cursor
            #for cursor in '....scanning...please..wait....': yield cursor
            for cursor in ' ': yield cursor
    def __init__(self, delay=None):
        self.spinner_generator = self.spinning_cursor()
        if delay and float(delay): self.delay = delay
        self.disabled = False

    def spinner_task(self):
        inc = 0
        try:
            while self.busy:
                if not self.disabled:
                    x = bcolors.BG_SCAN_TXT_START+next(self.spinner_generator)+bcolors.BG_SCAN_TXT_END
                    inc = inc + 1
                    print(x,end='')
                    if inc>random.uniform(0,terminal_size()): #30 init
                        print(end="\r")
                        bcolors.BG_SCAN_TXT_START = '\x1b[6;30;'+str(round(random.uniform(40,47)))+'m'
                        inc = 0
                    sys.stdout.flush()
                time.sleep(self.delay)
                if not self.disabled:
                    sys.stdout.flush()

        except (KeyboardInterrupt, SystemExit, OSError):
            # OSError: [Errno 5] I/O error often happens in background tasks
            self.busy = False

    def start(self):
        self.busy = True
        try:
            threading.Thread(target=self.spinner_task).start()
        except Exception as e:
            print("\n")
        
    def stop(self):
        try:
            self.busy = False
            time.sleep(self.delay)
        except (KeyboardInterrupt, SystemExit):
            print("\n\t"+ bcolors.BG_ERR_TXT+"Astra received a series of Ctrl+C hits. Quitting..." +bcolors.ENDC)
            sys.exit(1)

# End ofloader/spinner class
