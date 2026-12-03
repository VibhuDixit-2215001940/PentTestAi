import platform
import os
import sys

# Add current directory to sys.path to ensure local imports work regardless of execution context
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

IS_WINDOWS = platform.system() == "Windows"
# Initializing the color module class
class bcolors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    BADFAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

    BG_ERR_TXT  = '\033[41m' # For critical errors and crashes
    BG_HEAD_TXT = '\033[100m'
    BG_ENDL_TXT = '\033[46m'
    BG_CRIT_TXT = '\033[45m'
    BG_HIGH_TXT = '\033[41m'
    BG_MED_TXT  = '\033[43m'
    BG_LOW_TXT  = '\033[44m'
    BG_INFO_TXT = '\033[42m'

    BG_SCAN_TXT_START = '\x1b[6;30;42m'
    BG_SCAN_TXT_END   = '\x1b[0m'


#Legends
proc_high = bcolors.BADFAIL + "●" + bcolors.ENDC
proc_med  = bcolors.WARNING + "●" + bcolors.ENDC
proc_low  = bcolors.OKGREEN + "●" + bcolors.ENDC
# Scanners that will be used and filename rotation (default: enabled (1))

web_tool_names = [

        ["nslookup", "Nslookup - Resolve domain to IP", "nslookup", 1],
        ["whois", "WHOIS - Gather domain registration info", "whois", 1],     
        ["wafw00f", "Wafw00f - Detect web application firewalls", "wafw00f", 1],
        # ["whatweb", "WhatWeb - Identify website technologies", "whatweb", 1],
        ["AssetFinder", "Asset Finder", "Assetfinder", 1],
        # ["dirb", "Dirb", " Dirb ", 1],
        ["dnsrecon" ," For DNS Recon " , "dnsrecon" , 1],
        ["curl", "Security Headers Check" , "curl" , 1],
        ["nmap", "Network Mapper" , "nmap" , 1],
        #["nmap" ," Nmap OS detction " , "nmap" , 1]
]

# Command that is used to initiate the tool (with parameters and extra params)

# Command that is used to initiate the tool (with parameters and extra params)
if IS_WINDOWS:
    web_tool_cmd = [
        # Information Gathering
        ["nslookup ", " 8.8.8.8 | findstr /I \"Name Address\""],  #CHANGED COMMAND
        ["powershell -Command \"Invoke-RestMethod https://rdap.org/domain/", "\""],
        ["wafw00f ", " | findstr /I \"behind detected\""],  # WAF detection CHANGED
        ["assetfinder --subs-only " , ""],
        # Security Analysis
        ["dnsrecon -d ", " --tcp | findstr /R /C:\"DNSSEC is configured\" /C:\"DNSKEYs\" /C:\"SOA \" /C:\"NS \" /C:\"MX \" /C:\"A \" /C:\"TXT \""],
        ["curl -IL -s https://", "| findstr /I /R \"strict-transport-security content-security-policy x-frame-options x-content-type-options referrer-policy permissions-policy x-xss-protection\""],
        # Vulnerability Assessment
        ["nmap -T4 --max-retries 2 --host-timeout 30m -sV --script vuln -Pn ",""],  # Restored 30m timeout with retries
        #["nmap -T4 --host-timeout 5m -sV -O -Pn ", ""],  # OS detection
    ]
else:
    # LINUX COMMANDS
    web_tool_cmd = [
        # Information Gathering
        ["nslookup ", " 8.8.8.8 | grep -iE 'Name|Address' || true"],
        ["curl -sL https://rdap.org/domain/", ""],
        ["wafw00f ", " | grep -i 'behind detected' || true"],
        ["assetfinder --subs-only " , ""],
        # Security Analysis
        ["dnsrecon -d ", " --tcp | grep -E 'DNSSEC is configured|DNSKEYs|SOA |NS |MX |A |TXT ' || true"], 
        ["curl -IL -s https://", "| grep -iE 'strict-transport-security|content-security-policy|x-frame-options|x-content-type-options|referrer-policy|permissions-policy|x-xss-protection' || true"],
        # Vulnerability Assessment
        ["nmap -T4 --max-retries 2 --host-timeout 30m -sV --script vuln -Pn ",""],
        #["nmap -T4 --host-timeout 5m -sV -O -Pn ", ""],
    ]

network_tool_names = [
    ["nmap", "Nmap - Host Discovery", "nmap", 1],
    ["nmap", "HTTP Services", "nmap", 1],
    ["nmap", "Finding Out CVEs", "nmap", 1],
    ["nmap", "SMB Enumeration", "nmap", 1],
    ["nmap", "SNMP Enumeration", "nmap", 1],
    ["nmap", "SSL / TLS Security Analysis", "nmap", 1],
    ["nmap", "Network Path & Traceroute Analysis", "nmap", 1],
    ["nmap", "Service & Device Identification", "nmap", 1]
    
]

if IS_WINDOWS:
    network_tool_cmd  = [
        ["nmap -T4 -sn --min-rate 500 --max-retries 2 ", ""],  # HOST discovery
        ["nmap -T4 -O -Pn --min-rate 500 --max-retries 2 ", ""],  # OS detection
        ["nmap -T4 -sV --script vuln --min-rate 500 --max-retries 2 ", ""],
        # SMB & SNMP Enumeration
        ["nmap -T4 --script smb-os-discovery -p 445 --min-rate 500 --max-retries 2 ", ""],
        ["nmap -T4 -sU -p 161 --script snmp-info --min-rate 500 --max-retries 2 ", ""],
        # SSL / TLS Security Analysis
        ["nmap -T4 --script ssl-enum-ciphers -p 443 --min-rate 500 --max-retries 2 ", ""],
        # Network Path & Traceroute Analysis
        ["nmap -T4 --traceroute --min-rate 500 --max-retries 2 ", ""],
        # Service & Device Identification
        ["nmap -T4 -p 21,22,23,25,3389,5900,8080,8443 --min-rate 500 --max-retries 2 ", ""]
    ]
else:
    network_tool_cmd  = [
        ["nmap -T4 -sn --min-rate 500 --max-retries 2 ", ""],  # HOST discovery
        ["nmap -T4 -O -Pn --min-rate 500 --max-retries 2 ", ""],  # OS detection
        ["nmap -T4 -sV --script vuln --min-rate 500 --max-retries 2 ", ""],
        # SMB & SNMP Enumeration
        ["nmap -T4 --script smb-os-discovery -p 445 --min-rate 500 --max-retries 2 ", ""],
        ["nmap -T4 -sU -p 161 --script snmp-info --min-rate 500 --max-retries 2 ", ""],
        # SSL / TLS Security Analysis
        ["nmap -T4 --script ssl-enum-ciphers -p 443 --min-rate 500 --max-retries 2 ", ""],
        # Network Path & Traceroute Analysis
        ["nmap -T4 --traceroute --min-rate 500 --max-retries 2 ", ""],
        # Service & Device Identification
        ["nmap -T4 -p 21,22,23,25,3389,5900,8080,8443 --min-rate 500 --max-retries 2 ", ""]
    ]

subdomain_tool_names = [
        ["nslookup", "Nslookup - Resolve domain to IP", "nslookup", 1],
        ["rdap_lookup", "RDAP - Domain Registration Info Lookup", "powershell", 1],     
        ["wafw00f", "Wafw00f - Detect web application firewalls", "wafw00f", 1],
        # ["whatweb", "WhatWeb - Identify website technologies", "whatweb", 1],
        ["AssetFinder", "Asset Finder", "Assetfinder", 1],
        # ["dirb", "Dirb", " Dirb ", 1],
        ["dnsrecon" ," For DNS Recon " , "dnsrecon" , 1],
        ["curl", "Security Headers Check" , "curl" , 1],
        ["nmap", "Nmap - Service & Vulnerability Scan", "nmap", 1],
]

if IS_WINDOWS:
    subdomain_tool_cmd = [
        # Information Gathering
        ["nslookup ", " 8.8.8.8 | findstr /I \"Name Address\""],  #CHANGED COMMAND
        ["powershell -Command \"$target='", "'; $domain=($target -split '\\.')[-2..-1] -join '.'; Invoke-RestMethod \\\"https://rdap.org/domain/$domain\\\" | ConvertTo-Json -Depth 10\""],
        ["wafw00f ", " | findstr /I \"behind detected\""],  # WAF detection CHANGED
        ["assetfinder --subs-only " , ""],
        # Security Analysis
        ["dnsrecon -d ", " --tcp | findstr /R /C:\"DNSSEC is configured\" /C:\"DNSKEYs\" /C:\"SOA \" /C:\"NS \" /C:\"MX \" /C:\"A \" /C:\"TXT \""],
        ["curl -IL -s https://", "| findstr /I /R \"strict-transport-security content-security-policy x-frame-options x-content-type-options referrer-policy permissions-policy x-xss-protection\""],
        # Vulnerability Assessment
        ["nmap -sV --script vuln ", ""],  # Restored 30m timeout with retries
    ]
else:
    # LINUX COMMANDS
    subdomain_tool_cmd = [
        # Information Gathering
        ["nslookup ", " 8.8.8.8 | grep -iE 'Name|Address' || true"],
        ["target='", "'; domain=$(echo \"$target\" | awk -F. '{print $(NF-1)\".\"$NF}'); curl -sL \"https://rdap.org/domain/$domain\""],
        ["wafw00f ", " | grep -i 'behind detected' || true"],
        ["assetfinder --subs-only " , ""],
        # Security Analysis
        ["dnsrecon -d ", " --tcp | grep -E 'DNSSEC is configured|DNSKEYs|SOA |NS |MX |A |TXT ' || true"], 
        ["curl -IL -s https://", "| grep -iE 'strict-transport-security|content-security-policy|x-frame-options|x-content-type-options|referrer-policy|permissions-policy|x-xss-protection' || true"],
        # Vulnerability Assessment
        ["nmap -sV --script vuln ", ""],
    ]

recommendation_mapping = {
    "remote code execution": [
        "Apply the latest security patches to mitigate known vulnerabilities.",
        "Enable application whitelisting to prevent unauthorized code execution.",
        "Use intrusion detection systems (IDS) to monitor suspicious activity."
    ],
    "sql injection": [
        "Use parameterized queries or ORM frameworks to prevent SQL Injection.",
        "Validate and sanitize all user inputs before executing database queries.",
        "Implement Web Application Firewalls (WAF) to filter malicious payloads."
    ],
    "cross-site scripting (XSS)": [
        "Implement strict input validation to block malicious scripts.",
        "Use Content Security Policy (CSP) to restrict script execution.",
        "Encode output data before rendering it in the browser."
    ],
    "buffer overflow": [
        "Use secure coding practices such as bounds checking to prevent overflows.",
        "Enable stack canaries and address space layout randomization (ASLR).",
        "Regularly test applications using fuzzing techniques to uncover vulnerabilities."
    ],
    "privilege escalation": [
        "Enforce the principle of least privilege (PoLP) to limit user access.",
        "Monitor system logs for unusual privilege escalation attempts.",
        "Implement robust authentication and authorization mechanisms."
    ],
    "denial of service (DoS/DDoS)": [
        "Rate-limit incoming requests to prevent resource exhaustion.",
        "Deploy Web Application Firewalls (WAF) and anti-DDoS services.",
        "Monitor traffic patterns to detect and mitigate volumetric attacks."
    ],
    "authentication bypass": [
        "Implement multi-factor authentication (MFA) to strengthen authentication security.",
        "Use strong access control mechanisms and enforce role-based access control (RBAC).",
        "Monitor failed login attempts and implement account lockout policies."
    ],
    "insecure deserialization": [
        "Validate and sanitize all serialized data before deserialization.",
        "Use digital signatures to verify the integrity of serialized objects.",
        "Restrict deserialization to trusted sources only."
    ],
    "security misconfiguration": [
        "Disable unnecessary services, features, and default accounts.",
        "Regularly update and review security configurations for all applications.",
        "Use automated configuration management tools to enforce security best practices."
    ],
    "insecure direct object references (IDOR)": [
        "Use proper access controls and authentication for all sensitive objects.",
        "Implement indirect reference maps instead of exposing direct object IDs.",
        "Validate user permissions before granting access to resources."
    ],
    "clickjacking": [
        "Use X-Frame-Options or Content Security Policy (CSP) to prevent UI redressing attacks.",
        "Ensure all frames and iframes are from trusted sources only.",
        "Educate users about potential risks and encourage awareness."
    ],
    "directory traversal": [
        "Sanitize and validate user input to prevent path traversal attempts.",
        "Restrict access to critical directories and implement proper file permissions.",
        "Use allowlist-based file access controls instead of relying on blacklists."
    ],
    "XML External Entity (XXE) Attack": [
        "Disable external entity processing in XML parsers.",
        "Use simpler data formats like JSON where possible.",
        "Validate and sanitize all XML input before parsing."
    ],
    "command injection": [
        "Sanitize and validate user inputs before executing system commands.",
        "Use allowlist-based command execution instead of user-provided input.",
        "Run commands with the lowest possible privileges."
    ],
    "man-in-the-middle (MITM)": [
        "Enforce TLS encryption for all data transmissions.",
        "Use strong authentication mechanisms such as mutual TLS (mTLS).",
        "Monitor network traffic for anomalies indicating interception attempts."
    ],
    "session hijacking": [
        "Implement secure session management practices (e.g., HTTPOnly, Secure cookies).",
        "Use short session expiration times and require re-authentication.",
        "Monitor user sessions for suspicious activity."
    ],
    "sensitive data exposure": [
        "Encrypt sensitive data at rest and in transit using strong encryption algorithms.",
        "Mask or tokenize sensitive information where applicable.",
        "Apply strict access controls to prevent unauthorized data access."
    ],
    "weak password policies": [
        "Enforce strong password complexity requirements.",
        "Implement account lockout mechanisms after multiple failed login attempts.",
        "Encourage the use of password managers and passphrases."
    ],
    "phishing attacks": [
        "Conduct regular security awareness training for employees.",
        "Use email filtering and anti-phishing solutions.",
        "Implement DMARC, DKIM, and SPF records to verify email authenticity."
    ],
    "brute force attacks": [
        "Implement rate-limiting and account lockout policies.",
        "Use CAPTCHA mechanisms to prevent automated login attempts.",
        "Enforce multi-factor authentication (MFA) for all sensitive systems."
    ],
    "malware attacks": [
        "Use endpoint detection and response (EDR) solutions.",
        "Regularly update antivirus and anti-malware software.",
        "Restrict the execution of untrusted scripts and executables."
    ],
    "insider threats": [
        "Implement strict access control policies based on job roles.",
        "Monitor and audit privileged user activities.",
        "Educate employees on security policies and data handling best practices."
    ],
    "cloud security misconfigurations": [
        "Use cloud security posture management (CSPM) tools to detect misconfigurations.",
        "Enforce least privilege access for cloud resources.",
        "Enable logging and monitoring for all cloud-based activities."
    ],
    "API security vulnerabilities": [
        "Use API gateways and rate limiting to control access.",
        "Validate and sanitize all API inputs to prevent injection attacks.",
        "Implement authentication and authorization mechanisms like OAuth2 and JWT."
    ],
    "third-party dependencies vulnerabilities": [
        "Regularly update and patch all third-party libraries and dependencies.",
        "Use software composition analysis (SCA) tools to detect vulnerabilities.",
        "Verify the integrity of software packages before deploying them."
    ],
    "IoT security risks": [
        "Ensure all IoT devices are running up-to-date firmware.",
        "Implement network segmentation to isolate IoT devices from critical systems.",
        "Use strong authentication and encryption mechanisms for IoT communications."
    ],
    "man-in-the-middle (MITM)": [
        "Enforce TLS encryption for all data transmissions.",
        "Use strong authentication mechanisms such as mutual TLS (mTLS).",
        "Monitor network traffic for anomalies indicating interception attempts."
    ],
    "privilege escalation": [
        "Enforce the principle of least privilege (PoLP) to limit user access.",
        "Monitor system logs for unusual privilege escalation attempts.",
        "Implement robust authentication and authorization mechanisms."
    ],
    "user enumeration": [
        "Implement generic error messages for failed authentication attempts to avoid disclosing valid usernames.",
        "Rate-limit authentication attempts to prevent automated enumeration.",
        "Use CAPTCHA or other user interaction mechanisms to prevent scripted attacks."
    ],
    "improper access control": [
        "Validate access permissions strictly on both client and server side.",
        "Ensure that readonly configurations are enforced at the file system and application levels.",
        "Regularly audit user privileges and file access patterns.",
        "Use access control lists (ACLs) and file system permissions effectively to restrict operations."
    ],
    "integrity bypass / downgrade attack": [
        "Use the latest version of OpenSSH or other affected software to ensure patches against downgrade attacks are applied.",
        "Enable strict host key checking and enforce strong algorithms only.",
        "Disable deprecated or weak cryptographic algorithms in SSH configurations.",
        "Consider using protocol-level monitoring and anomaly detection to catch tampered handshakes.",
        "Regularly audit and update SSH libraries and dependencies to prevent known protocol-level exploits."
    ],
    "email spoofing": [
        "Enforce SPF, DKIM, and DMARC policies to detect and prevent spoofed emails.",
        "Use strict validation for MAIL FROM and other SMTP headers.",
        "Monitor mail logs for suspicious or malformed SMTP sessions.",
        "Consider disabling unsupported or non-standard SMTP extensions like PIPELINING and CHUNKING if not needed."
]
}

alias_mapping = {
    "rce": "remote code execution",
    "xss": "cross-site scripting (XSS)",
    "sql injection": "sql injection",
    "ddos": "denial of service (DoS/DDoS)",
    "dos": "denial of service (DoS/DDoS)",
    "idor": "insecure direct object references (IDOR)",
    "mitm": "man-in-the-middle (MITM)",
    "xxe": "XML External Entity (XXE) Attack",
    "malicious server": "man-in-the-middle (MITM)",
    "man-in-the-middle attacker": "man-in-the-middle (MITM)",
    "intercepted traffic": "man-in-the-middle (MITM)",
    "client output manipulation": "man-in-the-middle (MITM)",
    "bypassing access restrictions": "privilege escalation",
    "modifying permissions": "privilege escalation",
    "changing directory permissions": "privilege escalation",
    "unauthorized access": "privilege escalation",
    "access control bypass": "privilege escalation",
    "remote ssh servers bypassing": "security misconfiguration",
    "man-in-the-middle attacker": "man-in-the-middle (MITM)",
    "man in the middle": "man-in-the-middle (MITM)",
    "modifying the permissions": "privilege escalation",
    "modifying permissions": "privilege escalation",
    "changing directory permissions": "privilege escalation",
    "bypass intended access restrictions": "privilege escalation",
    "access restriction bypass": "privilege escalation",
    "scp bypass": "privilege escalation",
    "detect existence of users": "user enumeration",
    "username enumeration": "user enumeration",
    "user oracle": "user enumeration",
    "oracle vulnerability": "user enumeration",
    "user existence disclosure": "user enumeration",
    "smtp smuggling": "email spoofing",
    "spoofed mail from": "email spoofing",
    "spf bypass": "email spoofing",
    "bypass of spf": "email spoofing",
    "write operations in readonly mode": "improper access control",
    "create zero-length files": "improper access control",
    "bypass integrity checks": "integrity bypass / downgrade attack",
    "connection for which some security features have been downgraded": "integrity bypass / downgrade attack",
    "Terrapin attack": "integrity bypass / downgrade attack"
}
 
# Tool Responses (Begins) [Responses + Severity (c - critical | h - high | m - medium | l - low | i - informational) + Reference for Vuln Definition and Remediation]
tool_resp   = [
                #1
                ["Does not have an IPv6 Address. It is good to have one.","i",1],

                #2
                ["ASP.Net is misconfigured to throw server stack errors on screen.","m",2],

                #3
                ["WordPress Installation Found. Check for vulnerabilities corresponds to that version.","i",3],

                #4
                ["Drupal Installation Found. Check for vulnerabilities corresponds to that version.","i",4],

                #5
                ["Joomla Installation Found. Check for vulnerabilities corresponds to that version.","i",5],

                #6
                ["robots.txt/sitemap.xml found. Check those files for any information.","i",6],

                #7
                ["No Web Application Firewall Detected","m",7],

                #8
                ["Some ports are open. Perform a full-scan manually.","l",8],

                #9
                ["Email Addresses Found.","l",9],

                #10
                ["Zone Transfer Successful using DNSRecon. Reconfigure DNS immediately.","h",10],

                #11
                #["Zone Transfer Successful using fierce. Reconfigure DNS immediately.","h",10],

                #12
                ["Zone Transfer Successful using dnswalk. Reconfigure DNS immediately.","h",10],

                #13
                ["Whois Information Publicly Available.","i",11],

                #14
                ["XSS Protection Filter is Disabled.","m",12],

                #15
                ["Vulnerable to Slowloris Denial of Service.","c",13],

                #16
                ["HEARTBLEED Vulnerability Found with SSLyze.","h",14],

                #17
                ["HEARTBLEED Vulnerability Found with Nmap.","h",14],

                #18
                ["POODLE Vulnerability Detected.","h",15],

                #19
                ["OpenSSL CCS Injection Detected.","h",16],

                #20
                ["FREAK Vulnerability Detected.","h",17],

                #21
                ["LOGJAM Vulnerability Detected.","h",18],

                #22
                ["Unsuccessful OCSP Response.","m",19],

                #23
                ["Server supports Deflate Compression.","m",20],

                #24
                ["Secure Client Initiated Renegotiation is supported.","m",21],

                #25
                ["Secure Resumption unsupported with (Sessions IDs/TLS Tickets).","m",22],

                #26
                ["No DNS/HTTP based Load Balancers Found.","l",23],

                #27
                ["Domain is spoofed/hijacked.","h",24],

                #28
                ["HEARTBLEED Vulnerability Found with Golismero.","h",14],

                #29
                ["Open Files Found with Golismero BruteForce.","m",25],

                #30
                ["Open Directories Found with Golismero BruteForce.","m",26],

                #31
                ["DB Banner retrieved with SQLMap.","l",27],

                #32
                ["Open Directories Found with DirB.","m",26],

                #33
                ["XSSer found XSS vulnerabilities.","c",28],

                #34
                ["Found SSL related vulnerabilities with Golismero.","m",29],

                #35
                ["Zone Transfer Successful with Golismero. Reconfigure DNS immediately.","h",10],

                #36
                ["Golismero Nikto Plugin found vulnerabilities.","m",30],

                #37
                ["Found Subdomains with Golismero.","m",31],

                #38
                ["Zone Transfer Successful using DNSEnum. Reconfigure DNS immediately.","h",10],

                #39
                ["Found Subdomains with Fierce.","m",31],

                #40
                ["Email Addresses discovered with DMitry.","l",9],

                #41
                ["Subdomains discovered with DMitry.","m",31],

                #42
                ["Telnet Service Detected.","h",32],

                #43
                ["FTP Service Detected.","c",33],

                #44
                ["Vulnerable to STUXNET.","c",34],

                #45
                ["WebDAV Enabled.","m",35],

                #46
                ["Found some information through Fingerprinting.","l",36],

                #47
                ["Open Files Found with Uniscan.","m",25],

                #48
                ["Open Directories Found with Uniscan.","m",26],

                #49
                ["Vulnerable to Stress Tests.","h",37],

                #50
                ["Uniscan detected possible LFI, RFI or RCE.","h",38],

                #51
                ["Uniscan detected possible XSS, SQLi, BSQLi.","h",39],

                #52
                ["Apache Expect XSS Header not present.","m",12],

                #53
                ["Found Subdomains with Nikto.","m",31],

                #54
                ["Webserver vulnerable to Shellshock Bug.","c",40],

                #55
                ["Webserver leaks Internal IP.","l",41],

                #56
                ["HTTP PUT DEL Methods Enabled.","m",42],

                #57
                ["Some vulnerable headers exposed.","m",43],

                #58
                ["Webserver vulnerable to MS10-070.","h",44],

                #59
                ["Some issues found on the Webserver.","m",30],

                #60
                ["Webserver is Outdated.","h",45],

                #61
                ["Some issues found with HTTP Options.","l",42],

                #62
                ["CGI Directories Enumerated.","l",26],

                #63
                ["Vulnerabilities reported in SSL Scans.","m",29],

                #64
                ["Interesting Files Detected.","m",25],

                #65
                ["Injectable Paths Detected.","l",46],

                #66
                ["Found Subdomains with DNSMap.","m",31],

                #67
                ["MS-SQL DB Service Detected.","l",47],

                #68
                ["MySQL DB Service Detected.","l",47],

                #69
                ["ORACLE DB Service Detected.","l",47],

                #70
                ["RDP Server Detected over UDP.","h",48],

                #71
                ["RDP Server Detected over TCP.","h",48],

                #72
                ["TCP Ports are Open","l",8],

                #73
                ["UDP Ports are Open","l",8],

                #74
                ["SNMP Service Detected.","m",49],

                #75
                ["Elmah is Configured.","m",50],

                #76
                ["SMB Ports are Open over TCP","m",51],

                #77
                ["SMB Ports are Open over UDP","m",51],

                #78
                ["Wapiti discovered a range of vulnerabilities","h",30],

                #79
                ["IIS WebDAV is Enabled","m",35],

                #80
                ["X-XSS Protection is not Present","m",12],

                #81
                ["Found Subdomains with AMass","m",31]



            ]

# Tool Responses (Ends)



# Tool Status (Response Data + Response Code (if status check fails and you still got to push it + Legends + Approx Time + Tool Identification + Bad Responses)
tool_status = [
                #1
                ["has IPv6",1,proc_low," < 15s","ipv6",["not found","has IPv6"]],

                #2
                ["Server Error",0,proc_low," < 30s","asp.netmisconf",["unable to resolve host address","Connection timed out"]],

                #3
                ["wp-login",0,proc_low," < 30s","wpcheck",["unable to resolve host address","Connection timed out"]],

                #4
                ["drupal",0,proc_low," < 30s","drupalcheck",["unable to resolve host address","Connection timed out"]],

                #5
                ["joomla",0,proc_low," < 30s","joomlacheck",["unable to resolve host address","Connection timed out"]],

                #6
                ["[+]",0,proc_low," < 40s","robotscheck",["Use of uninitialized value in unpack at"]],

                #7
                ["No WAF",0,proc_low," < 45s","wafcheck",["appears to be down"]],

                #8
                ["tcp open",0,proc_med," <  2m","nmapopen",["Failed to resolve"]],

                #9
                ["No emails found",1,proc_med," <  3m","harvester",["No hosts found","No emails found"]],

                #10
                ["[+] Zone Transfer was successful!!",0,proc_low," < 20s","dnsreconzt",["Could not resolve domain"]],

                #11
                #["Whoah, it worked",0,proc_low," < 30s","fiercezt",["none"]],

                #12
                ["0 errors",0,proc_low," < 35s","dnswalkzt",["!!!0 failures, 0 warnings, 3 errors."]],

                #13
                ["Admin Email:",0,proc_low," < 25s","whois",["No match for domain"]],

                #14
                ["XSS filter is disabled",0,proc_low," < 20s","nmapxssh",["Failed to resolve"]],

                #15
                ["VULNERABLE",0,proc_high," < 45m","nmapdos",["Failed to resolve"]],

                #16
                ["Server is vulnerable to Heartbleed",0,proc_low," < 40s","sslyzehb",["Could not resolve hostname"]],

                #17
                ["VULNERABLE",0,proc_low," < 30s","nmap1",["Failed to resolve"]],

                #18
                ["VULNERABLE",0,proc_low," < 35s","nmap2",["Failed to resolve"]],

                #19
                ["VULNERABLE",0,proc_low," < 35s","nmap3",["Failed to resolve"]],

                #20
                ["VULNERABLE",0,proc_low," < 30s","nmap4",["Failed to resolve"]],

                #21
                ["VULNERABLE",0,proc_low," < 35s","nmap5",["Failed to resolve"]],

                #22
                ["ERROR - OCSP response status is not successful",0,proc_low," < 25s","sslyze1",["Could not resolve hostname"]],

                #23
                ["VULNERABLE",0,proc_low," < 30s","sslyze2",["Could not resolve hostname"]],

                #24
                ["VULNERABLE",0,proc_low," < 25s","sslyze3",["Could not resolve hostname"]],

                #25
                ["VULNERABLE",0,proc_low," < 30s","sslyze4",["Could not resolve hostname"]],

                #26
                ["does NOT use Load-balancing",0,proc_med," <  4m","lbd",["NOT FOUND"]],

                #27
                ["No vulnerabilities found",1,proc_low," < 45s","golism1",["Cannot resolve domain name","No vulnerabilities found"]],

                #28
                ["No vulnerabilities found",1,proc_low," < 40s","golism2",["Cannot resolve domain name","No vulnerabilities found"]],

                #29
                ["No vulnerabilities found",1,proc_low," < 45s","golism3",["Cannot resolve domain name","No vulnerabilities found"]],

                #30
                ["No vulnerabilities found",1,proc_low," < 40s","golism4",["Cannot resolve domain name","No vulnerabilities found"]],

                #31
                ["No vulnerabilities found",1,proc_low," < 45s","golism5",["Cannot resolve domain name","No vulnerabilities found"]],

                #32
                ["FOUND: 0",1,proc_high," < 35m","dirb",["COULDNT RESOLVE HOST","FOUND: 0"]],

                #33
                ["Could not find any vulnerability!",1,proc_med," <  4m","xsser",["XSSer is not working propertly!","Could not find any vulnerability!"]],

                #34
                ["Occurrence ID",0,proc_low," < 45s","golism6",["Cannot resolve domain name"]],

                #35
                ["DNS zone transfer successful",0,proc_low," < 30s","golism7",["Cannot resolve domain name"]],

                #36
                ["Nikto found 0 vulnerabilities",1,proc_med," <  4m","golism8",["Cannot resolve domain name","Nikto found 0 vulnerabilities"]],

                #37
                ["Possible subdomain leak",0,proc_high," < 30m","golism9",["Cannot resolve domain name"]],

                #38
                ["AXFR record query failed:",1,proc_low," < 45s","dnsenumzt",["NS record query failed:","AXFR record query failed","no NS record for"]],

                #39
                ["Found 0 entries",1,proc_high," < 75m","fierce2",["Found 0 entries","is gimp"]],

                #40
                ["Found 0 E-Mail(s)",1,proc_low," < 30s","dmitry1",["Unable to locate Host IP addr","Found 0 E-Mail(s)"]],

                #41
                ["Found 0 possible subdomain(s)",1,proc_low," < 35s","dmitry2",["Unable to locate Host IP addr","Found 0 possible subdomain(s)"]],

                #42
                ["open",0,proc_low," < 15s","nmaptelnet",["Failed to resolve"]],

                #43
                ["open",0,proc_low," < 15s","nmapftp",["Failed to resolve"]],

                #44
                ["open",0,proc_low," < 20s","nmapstux",["Failed to resolve"]],

                #45
                ["SUCCEED",0,proc_low," < 30s","webdav",["is not DAV enabled or not accessible."]],

                #46
                ["No vulnerabilities found",1,proc_low," < 15s","golism10",["Cannot resolve domain name","No vulnerabilities found"]],

                #47
                ["[+]",0,proc_med," <  2m","uniscan2",["Use of uninitialized value in unpack at"]],

                #48
                ["[+]",0,proc_med," <  5m","uniscan3",["Use of uninitialized value in unpack at"]],

                #49
                ["[+]",0,proc_med," <  9m","uniscan4",["Use of uninitialized value in unpack at"]],

                #50
                ["[+]",0,proc_med," <  8m","uniscan5",["Use of uninitialized value in unpack at"]],

                #51
                ["[+]",0,proc_med," <  9m","uniscan6",["Use of uninitialized value in unpack at"]],

                #52
                ["0 item(s) reported",1,proc_low," < 35s","nikto1",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #53
                ["0 item(s) reported",1,proc_low," < 35s","nikto2",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #54
                ["0 item(s) reported",1,proc_low," < 35s","nikto3",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #55
                ["0 item(s) reported",1,proc_low," < 35s","nikto4",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #56
                ["0 item(s) reported",1,proc_low," < 35s","nikto5",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #57
                ["0 item(s) reported",1,proc_low," < 35s","nikto6",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #58
                ["0 item(s) reported",1,proc_low," < 35s","nikto7",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #59
                ["0 item(s) reported",1,proc_low," < 35s","nikto8",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #60
                ["0 item(s) reported",1,proc_low," < 35s","nikto9",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #61
                ["0 item(s) reported",1,proc_low," < 35s","nikto10",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #62
                ["0 item(s) reported",1,proc_low," < 35s","nikto11",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #63
                ["0 item(s) reported",1,proc_low," < 35s","nikto12",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #64
                ["0 item(s) reported",1,proc_low," < 35s","nikto13",["ERROR: Cannot resolve hostname","0 item(s) reported","No web server found","0 host(s) tested"]],

                #65
                ["0 item(s) reported",1,proc_low," < 35s","nikto14","ERROR: Cannot resolve hostname , 0 item(s) reported"],

                #66
                ["#1",0,proc_high," < 30m","dnsmap_brute",["[+] 0 (sub)domains and 0 IP address(es) found"]],

                #67
                ["open",0,proc_low," < 15s","nmapmssql",["Failed to resolve"]],

                #68
                ["open",0,proc_low," < 15s","nmapmysql",["Failed to resolve"]],

                #69
                ["open",0,proc_low," < 15s","nmaporacle",["Failed to resolve"]],

                #70
                ["open",0,proc_low," < 15s","nmapudprdp",["Failed to resolve"]],

                #71
                ["open",0,proc_low," < 15s","nmaptcprdp",["Failed to resolve"]],

                #72
                ["open",0,proc_high," > 50m","nmapfulltcp",["Failed to resolve"]],

                #73
                ["open",0,proc_high," > 75m","nmapfulludp",["Failed to resolve"]],

                #74
                ["open",0,proc_low," < 30s","nmapsnmp",["Failed to resolve"]],

                #75
                ["Microsoft SQL Server Error Log",0,proc_low," < 30s","elmahxd",["unable to resolve host address","Connection timed out"]],

                #76
                ["open",0,proc_low," < 20s","nmaptcpsmb",["Failed to resolve"]],

                #77
                ["open",0,proc_low," < 20s","nmapudpsmb",["Failed to resolve"]],

                #78
                ["Host:",0,proc_med," < 5m","wapiti",["none"]],

                #79
                ["WebDAV is ENABLED",0,proc_low," < 40s","nmapwebdaviis",["Failed to resolve"]],

                #80
                ["X-XSS-Protection[1",1,proc_med," < 3m","whatweb",["Timed out","Socket error","X-XSS-Protection[1"]],

                #81
                ["No names were discovered",1,proc_med," < 15m","amass",["The system was unable to build the pool of resolvers"]]



            ]

# Vulnerabilities and Remediation
tools_fix = [
                    [1, "Not a vulnerability, just an informational alert. The host does not have IPv6 support. IPv6 provides more security as IPSec (responsible for CIA - Confidentiality, Integrity and Availablity) is incorporated into this model. So it is good to have IPv6 Support.",
                            "It is recommended to implement IPv6. More information on how to implement IPv6 can be found from this resource. https://www.cisco.com/c/en/us/solutions/collateral/enterprise/cisco-on-cisco/IPv6-Implementation_CS.html"],
                    [2, "Sensitive Information Leakage Detected. The ASP.Net application does not filter out illegal characters in the URL. The attacker injects a special character (%7C~.aspx) to make the application spit sensitive information about the server stack.",
                            "It is recommended to filter out special charaters in the URL and set a custom error page on such situations instead of showing default error messages. This resource helps you in setting up a custom error page on a Microsoft .Net Application. https://docs.microsoft.com/en-us/aspnet/web-forms/overview/older-versions-getting-started/deploying-web-site-projects/displaying-a-custom-error-page-cs"],
                    [3, "It is not bad to have a CMS in WordPress. There are chances that the version may contain vulnerabilities or any third party scripts associated with it may possess vulnerabilities",
                            "It is recommended to conceal the version of WordPress. This resource contains more information on how to secure your WordPress Blog. https://codex.wordpress.org/Hardening_WordPress"],
                    [4, "It is not bad to have a CMS in Drupal. There are chances that the version may contain vulnerabilities or any third party scripts associated with it may possess vulnerabilities",
                            "It is recommended to conceal the version of Drupal. This resource contains more information on how to secure your Drupal Blog. https://www.drupal.org/docs/7/site-building-best-practices/ensure-that-your-site-is-secure"],
                    [5, "It is not bad to have a CMS in Joomla. There are chances that the version may contain vulnerabilities or any third party scripts associated with it may possess vulnerabilities",
                            "It is recommended to conceal the version of Joomla. This resource contains more information on how to secure your Joomla Blog. https://www.incapsula.com/blog/10-tips-to-improve-your-joomla-website-security.html"],
                    [6, "Sometimes robots.txt or sitemap.xml may contain rules such that certain links that are not supposed to be accessed/indexed by crawlers and search engines. Search engines may skip those links but attackers will be able to access it directly.",
                            "It is a good practice not to include sensitive links in the robots or sitemap files."],
                    [7, "Without a Web Application Firewall, An attacker may try to inject various attack patterns either manually or using automated scanners. An automated scanner may send hordes of attack vectors and patterns to validate an attack, there are also chances for the application to get DoS`ed (Denial of Service)",
                            "Web Application Firewalls offer great protection against common web attacks like XSS, SQLi, etc. They also provide an additional line of defense to your security infrastructure. This resource contains information on web application firewalls that could suit your application. https://www.gartner.com/reviews/market/web-application-firewall"],
                    [8, "Open Ports give attackers a hint to exploit the services. Attackers try to retrieve banner information through the ports and understand what type of service the host is running",
                            "It is recommended to close the ports of unused services and use a firewall to filter the ports wherever necessary. This resource may give more insights. https://security.stackexchange.com/a/145781/6137"],
                    [9, "Chances are very less to compromise a target with email addresses. However, attackers use this as a supporting data to gather information around the target. An attacker may make use of the username on the email address and perform brute-force attacks on not just email servers, but also on other legitimate panels like SSH, CMS, etc with a password list as they have a legitimate name. This is however a shoot in the dark scenario, the attacker may or may not be successful depending on the level of interest",
                            "Since the chances of exploitation is feeble there is no need to take action. Perfect remediation would be choosing different usernames for different services will be more thoughtful."],
                    [10, "Zone Transfer reveals critical topological information about the target. The attacker will be able to query all records and will have more or less complete knowledge about your host.",
                            "Good practice is to restrict the Zone Transfer by telling the Master which are the IPs of the slaves that can be given access for the query. This SANS resource  provides more information. https://www.sans.org/reading-room/whitepapers/dns/securing-dns-zone-transfer-868"],
                    [11, "The email address of the administrator and other information (address, phone, etc) is available publicly. An attacker may use these information to leverage an attack. This may not be used to carry out a direct attack as this is not a vulnerability. However, an attacker makes use of these data to build information about the target.",
                            "Some administrators intentionally would have made this information public, in this case it can be ignored. If not, it is recommended to mask the information. This resource provides information on this fix. http://www.name.com/blog/how-tos/tutorial-2/2013/06/protect-your-personal-information-with-whois-privacy/"],
                    [12, "As the target is lacking this header, older browsers will be prone to Reflected XSS attacks.",
                            "Modern browsers does not face any issues with this vulnerability (missing headers). However, older browsers are strongly recommended to be upgraded."],
                    [13, "This attack works by opening multiple simultaneous connections to the web server and it keeps them alive as long as possible by continously sending partial HTTP requests, which never gets completed. They easily slip through IDS by sending partial requests.",
                            "If you are using Apache Module, `mod_antiloris` would help. For other setup you can find more detailed remediation on this resource. https://www.acunetix.com/blog/articles/slow-http-dos-attacks-mitigate-apache-http-server/"],
                    [14, "This vulnerability seriously leaks private information of your host. An attacker can keep the TLS connection alive and can retrieve a maximum of 64K of data per heartbeat.",
                            "PFS (Perfect Forward Secrecy) can be implemented to make decryption difficult. Complete remediation and resource information is available here. http://heartbleed.com/"],
                    [15, "By exploiting this vulnerability, an attacker will be able gain access to sensitive data in a n encrypted session such as session ids, cookies and with those data obtained, will be able to impersonate that particular user.",
                            "This is a flaw in the SSL 3.0 Protocol. A better remediation would be to disable using the SSL 3.0 protocol. For more information, check this resource. https://www.us-cert.gov/ncas/alerts/TA14-290A"],
                    [16, "This attacks takes place in the SSL Negotiation (Handshake) which makes the client unaware of the attack. By successfully altering the handshake, the attacker will be able to pry on all the information that is sent from the client to server and vice-versa",
                            "Upgrading OpenSSL to latest versions will mitigate this issue. This resource gives more information about the vulnerability and the associated remediation. http://ccsinjection.lepidum.co.jp/"],
                    [17, "With this vulnerability the attacker will be able to perform a MiTM attack and thus compromising the confidentiality factor.",
                            "Upgrading OpenSSL to latest version will mitigate this issue. Versions prior to 1.1.0 is prone to this vulnerability. More information can be found in this resource. https://bobcares.com/blog/how-to-fix-sweet32-birthday-attacks-vulnerability-cve-2016-2183/"],
                    [18, "With the LogJam attack, the attacker will be able to downgrade the TLS connection which allows the attacker to read and modify any data passed over the connection.",
                            "Make sure any TLS libraries you use are up-to-date, that servers you maintain use 2048-bit or larger primes, and that clients you maintain reject Diffie-Hellman primes smaller than 1024-bit. More information can be found in this resource. https://weakdh.org/"],
                    [19, "Allows remote attackers to cause a denial of service (crash), and possibly obtain sensitive information in applications that use OpenSSL, via a malformed ClientHello handshake message that triggers an out-of-bounds memory access.",
                            " OpenSSL versions 0.9.8h through 0.9.8q and 1.0.0 through 1.0.0c are vulnerable. It is recommended to upgrade the OpenSSL version. More resource and information can be found here. https://www.openssl.org/news/secadv/20110208.txt"],
                    [20, "Otherwise termed as BREACH atack, exploits the compression in the underlying HTTP protocol. An attacker will be able to obtain email addresses, session tokens, etc from the TLS encrypted web traffic.",
                            "Turning off TLS compression does not mitigate this vulnerability. First step to mitigation is to disable Zlib compression followed by other measures mentioned in this resource. http://breachattack.com/"],
                    [21, "Otherwise termed as Plain-Text Injection attack, which allows MiTM attackers to insert data into HTTPS sessions, and possibly other types of sessions protected by TLS or SSL, by sending an unauthenticated request that is processed retroactively by a server in a post-renegotiation context.",
                            "Detailed steps of remediation can be found from these resources. https://securingtomorrow.mcafee.com/technical-how-to/tips-securing-ssl-renegotiation/ https://www.digicert.com/news/2011-06-03-ssl-renego/ "],
                    [22, "This vulnerability allows attackers to steal existing TLS sessions from users.",
                            "Better advice is to disable session resumption. To harden session resumption, follow this resource that has some considerable information. https://wiki.crashtest-security.com/display/KB/Harden+TLS+Session+Resumption"],
                    [23, "This has nothing to do with security risks, however attackers may use this unavailability of load balancers as an advantage to leverage a denial of service attack on certain services or on the whole application itself.",
                            "Load-Balancers are highly encouraged for any web application. They improve performance times as well as data availability on during times of server outage. To know more information on load balancers and setup, check this resource. https://www.digitalocean.com/community/tutorials/what-is-load-balancing"],
                    [24, "An attacker can forwarded requests that comes to the legitimate URL or web application to a third party address or to the attacker's location that can serve malware and affect the end user's machine.",
                            "It is highly recommended to deploy DNSSec on the host target. Full deployment of DNSSEC will ensure the end user is connecting to the actual web site or other service corresponding to a particular domain name. For more information, check this resource. https://www.cloudflare.com/dns/dnssec/how-dnssec-works/"],
                    [25, "Attackers may find considerable amount of information from these files. There are even chances attackers may get access to critical information from these files.",
                            "It is recommended to block or restrict access to these files unless necessary."],
                    [26, "Attackers may find considerable amount of information from these directories. There are even chances attackers may get access to critical information from these directories.",
                            "It is recommended to block or restrict access to these directories unless necessary."],
                    [27, "May not be SQLi vulnerable. An attacker will be able to know that the host is using a backend for operation.",
                            "Banner Grabbing should be restricted and access to the services from outside would should be made minimum."],
                    [28, "An attacker will be able to steal cookies, deface web application or redirect to any third party address that can serve malware.",
                            "Input validation and Output Sanitization can completely prevent Cross Site Scripting (XSS) attacks. XSS attacks can be mitigated in future by properly following a secure coding methodology. The following comprehensive resource provides detailed information on fixing this vulnerability. https://www.owasp.org/index.php/XSS_(Cross_Site_Scripting)_Prevention_Cheat_Sheet"],
                    [29, "SSL related vulnerabilities breaks the confidentiality factor. An attacker may perform a MiTM attack, intrepret and eavesdrop the communication.",
                            "Proper implementation and upgraded version of SSL and TLS libraries are very critical when it comes to blocking SSL related vulnerabilities."],
                    [30, "Particular Scanner found multiple vulnerabilities that an attacker may try to exploit the target.",
                            "Refer to RS-Vulnerability-Report to view the complete information of the vulnerability, once the scan gets completed."],
                    [31, "Attackers may gather more information from subdomains relating to the parent domain. Attackers may even find other services from the subdomains and try to learn the architecture of the target. There are even chances for the attacker to find vulnerabilities as the attack surface gets larger with more subdomains discovered.",
                            "It is sometimes wise to block sub domains like development, staging to the outside world, as it gives more information to the attacker about the tech stack. Complex naming practices also help in reducing the attack surface as attackers find hard to perform subdomain bruteforcing through dictionaries and wordlists."],
                    [32, "Through this deprecated protocol, an attacker may be able to perform MiTM and other complicated attacks.",
                            "It is highly recommended to stop using this service and it is far outdated. SSH can be used to replace TELNET. For more information, check this resource https://www.ssh.com/ssh/telnet"],
                    [33, "This protocol does not support secure communication and there are likely high chances for the attacker to eavesdrop the communication. Also, many FTP programs have exploits available in the web such that an attacker can directly crash the application or either get a SHELL access to that target.",
                            "Proper suggested fix is use an SSH protocol instead of FTP. It supports secure communication and chances for MiTM attacks are quite rare."],
                    [34, "The StuxNet is level-3 worm that exposes critical information of the target organization. It was a cyber weapon that was designed to thwart the nuclear intelligence of Iran. Seriously wonder how it got here? Hope this isn't a false positive Nmap ;)",
                            "It is highly recommended to perform a complete rootkit scan on the host. For more information refer to this resource. https://www.symantec.com/security_response/writeup.jsp?docid=2010-071400-3123-99&tabid=3"],
                    [35, "WebDAV is supposed to contain multiple vulnerabilities. In some case, an attacker may hide a malicious DLL file in the WebDAV share however, and upon convincing the user to open a perfectly harmless and legitimate file, execute code under the context of that user",
                            "It is recommended to disable WebDAV. Some critical resource regarding disbling WebDAV can be found on this URL. https://www.networkworld.com/article/2202909/network-security/-webdav-is-bad---says-security-researcher.html"],
                    [36, "Attackers always do a fingerprint of any server before they launch an attack. Fingerprinting gives them information about the server type, content- they are serving, last modification times etc, this gives an attacker to learn more information about the target",
                            "A good practice is to obfuscate the information to outside world. Doing so, the attackers will have tough time understanding the server's tech stack and therefore leverage an attack."],
                    [37, "Attackers mostly try to render web applications or service useless by flooding the target, such that blocking access to legitimate users. This may affect the business of a company or organization as well as the reputation",
                            "By ensuring proper load balancers in place, configuring rate limits and multiple connection restrictions, such attacks can be drastically mitigated."],
                    [38, "Intruders will be able to remotely include shell files and will be able to access the core file system or they will be able to read all the files as well. There are even higher chances for the attacker to remote execute code on the file system.",
                            "Secure code practices will mostly prevent LFI, RFI and RCE attacks. The following resource gives a detailed insight on secure coding practices. https://wiki.sei.cmu.edu/confluence/display/seccode/Top+10+Secure+Coding+Practices"],
                    [39, "Hackers will be able to steal data from the backend and also they can authenticate themselves to the website and can impersonate as any user since they have total control over the backend. They can even wipe out the entire database. Attackers can also steal cookie information of an authenticated user and they can even redirect the target to any malicious address or totally deface the application.",
                            "Proper input validation has to be done prior to directly querying the database information. A developer should remember not to trust an end-user's input. By following a secure coding methodology attacks like SQLi, XSS and BSQLi. The following resource guides on how to implement secure coding methodology on application development. https://wiki.sei.cmu.edu/confluence/display/seccode/Top+10+Secure+Coding+Practices"],
                    [40, "Attackers exploit the vulnerability in BASH to perform remote code execution on the target. An experienced attacker can easily take over the target system and access the internal sources of the machine",
                            "This vulnerability can be mitigated by patching the version of BASH. The following resource gives an indepth analysis of the vulnerability and how to mitigate it. https://www.symantec.com/connect/blogs/shellshock-all-you-need-know-about-bash-bug-vulnerability https://www.digitalocean.com/community/tutorials/how-to-protect-your-server-against-the-shellshock-bash-vulnerability"],
                    [41, "Gives attacker an idea on how the address scheming is done internally on the organizational network. Discovering the private addresses used within an organization can help attackers in carrying out network-layer attacks aiming to penetrate the organization's internal infrastructure.",
                            "Restrict the banner information to the outside world from the disclosing service. More information on mitigating this vulnerability can be found here. https://portswigger.net/kb/issues/00600300_private-ip-addresses-disclosed"],
                    [42, "There are chances for an attacker to manipulate files on the webserver.",
                            "It is recommended to disable the HTTP PUT and DEL methods incase if you don't use any REST API Services. Following resources helps you how to disable these methods. http://www.techstacks.com/howto/disable-http-methods-in-tomcat.html https://docs.oracle.com/cd/E19857-01/820-5627/gghwc/index.html https://developer.ibm.com/answers/questions/321629/how-to-disable-http-methods-head-put-delete-option/"],
                    [43, "Attackers try to learn more about the target from the amount of information exposed in the headers. An attacker may know what type of tech stack a web application is emphasizing and many other information.",
                            "Banner Grabbing should be restricted and access to the services from outside would should be made minimum."],
                    [44, "An attacker who successfully exploited this vulnerability could read data, such as the view state, which was encrypted by the server. This vulnerability can also be used for data tampering, which, if successfully exploited, could be used to decrypt and tamper with the data encrypted by the server.",
                            "Microsoft has released a set of patches on their website to mitigate this issue. The information required to fix this vulnerability can be inferred from this resource. https://docs.microsoft.com/en-us/security-updates/securitybulletins/2010/ms10-070"],
                    [45, "Any outdated web server may contain multiple vulnerabilities as their support would've been ended. An attacker may make use of such an opportunity to leverage attacks.",
                            "It is highly recommended to upgrade the web server to the available latest version."],
                    [46, "Hackers will be able to manipulate the URLs easily through a GET/POST request. They will be able to inject multiple attack vectors in the URL with ease and able to monitor the response as well",
                            "By ensuring proper sanitization techniques and employing secure coding practices it will be impossible for the attacker to penetrate through. The following resource gives a detailed insight on secure coding practices. https://wiki.sei.cmu.edu/confluence/display/seccode/Top+10+Secure+Coding+Practices"],
                    [47, "Since the attacker has knowledge about the particular type of backend the target is running, they will be able to launch a targetted exploit for the particular version. They may also try to authenticate with default credentials to get themselves through.",
                            "Timely security patches for the backend has to be installed. Default credentials has to be changed. If possible, the banner information can be changed to mislead the attacker. The following resource gives more information on how to secure your backend. http://kb.bodhost.com/secure-database-server/"],
                    [48, "Attackers may launch remote exploits to either crash the service or tools like ncrack to try brute-forcing the password on the target.",
                            "It is recommended to block the service to outside world and made the service accessible only through the a set of allowed IPs only really neccessary. The following resource provides insights on the risks and as well as the steps to block the service. https://www.perspectiverisk.com/remote-desktop-service-vulnerabilities/"],
                    [49, "Hackers will be able to read community strings through the service and enumerate quite a bit of information from the target. Also, there are multiple Remote Code Execution and Denial of Service vulnerabilities related to SNMP services.",
                            "Use a firewall to block the ports from the outside world. The following article gives wide insight on locking down SNMP service. https://www.techrepublic.com/article/lock-it-down-dont-allow-snmp-to-compromise-network-security/"],
                    [50, "Attackers will be able to find the logs and error information generated by the application. They will also be able to see the status codes that was generated on the application. By combining all these information, the attacker will be able to leverage an attack.",
                            "By restricting access to the logger application from the outside world will be more than enough to mitigate this weakness."],
                    [51, "Cyber Criminals mainly target this service as it is very easier for them to perform a remote attack by running exploits. WannaCry Ransomware is one such example.",
                            "Exposing SMB Service to the outside world is a bad idea, it is recommended to install latest patches for the service in order not to get compromised. The following resource provides a detailed information on SMB Hardening concepts. https://kb.iweb.com/hc/en-us/articles/115000274491-Securing-Windows-SMB-and-NetBios-NetBT-Services"]
            ]

# Tool Set
# Tool Set
if IS_WINDOWS:
    tools_precheck = [
        ["nmap"], ["curl"], ["nslookup"]
    ]
else:
    tools_precheck = [
                        ["wapiti"], ["whatweb"], ["nmap"], ["golismero"], ["host"], ["wget"], ["uniscan"], ["wafw00f"], ["dirb"], ["davtest"], ["theHarvester"], ["xsser"], ["dnsrecon"],["fierce"], ["dnswalk"], ["whois"], ["sslyze"], ["lbd"], ["golismero"], ["dnsenum"],["dmitry"], ["davtest"], ["nikto"], ["dnsmap"], ["amass"]
                     ]
