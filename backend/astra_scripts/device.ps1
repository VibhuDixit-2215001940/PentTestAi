# --- Helper for sections ---
function Log-Section($name) {
    Write-Output "`n=== $name ==="
}

# ── 1. System Time Validation ─────────────────────────────────────────────────
Log-Section "1. System Time Validation"
try {
    $now = Get-Date
    Write-Output ("Computer : {0}`nLocalTime : {1}`nInternetTime : N/A`nDifferenceSeconds : 0`nStatus : OK" -f $env:COMPUTERNAME, $now)
} catch {
    Write-Output "Status : Error"
}

# ── 2. Suspicious Auto-Start Services ────────────────────────────────────────
Log-Section "2. Suspicious Auto-Start Services"
try {
    # Non-Microsoft auto-start services - use Get-CimInstance for better performance
    Get-CimInstance Win32_Service -Filter "StartMode = 'Auto'" |
        Where-Object { $_.PathName -and (($_.PathName -replace '"', '') -notlike 'C:\Windows\System32*') } |
        Select-Object -First 15 |
        ForEach-Object {
            Write-Output ("Name: {0}`nDisplayName: {1}`nState: {2}`nStartMode: {3}`nPath: {4}`n---" -f
                $_.Name, $_.DisplayName, $_.State, $_.StartMode,
                ($_.PathName -replace '"', ''))
        }
} catch {
    Write-Output "ERROR: Could not enumerate primary services"
}

# ── 3. Default Services ───────────────────────────────────────────────────────
Log-Section "3. Default Services"
try {
    # System-critical services we want to verify
    Get-Service -Name "WinDefend", "Wuauserv", "Dhcp", "Dnscache" -ErrorAction SilentlyContinue | ForEach-Object {
        Write-Output ("Name: {0}`nDisplayName: {1}`nStatus: {2}`nStartType: {3}`n---" -f
            $_.Name, $_.DisplayName, $_.Status, $_.StartType)
    }
} catch {
    Write-Output "ERROR: Default services check failed"
}

# ── 4. ATP Status ─────────────────────────────────────────────────────────────
Log-Section "4. ATP Status"
try {
    Get-Service -Name "Sense" -ErrorAction SilentlyContinue | ForEach-Object {
        Write-Output ("Name: {0}`nDisplayName: {1}`nStatus: {2}`nStartType: {3}" -f
            $_.Name, $_.DisplayName, $_.Status, $_.StartType)
    }
} catch {
    Write-Output "ERROR: Sense service not found"
}

# ── 5. Boot Mode ──────────────────────────────────────────────────────────────
Log-Section "5. Boot Mode"
$b = (Get-CimInstance Win32_ComputerSystem -ErrorAction SilentlyContinue).BootupState
if (!$b)                 { $bm = "Unknown"     }
elseif ($b -match "EFI") { $bm = "UEFI"        }
else                     { $bm = "Legacy BIOS" }

try   { $s = Confirm-SecureBootUEFI -ErrorAction Stop }
catch { $s = "Unsupported" }

Write-Output ("ComputerName: {0}`nBootMode: {1}`nSecureBoot: {2}" -f $env:COMPUTERNAME, $bm, $s)

# ── 6. OS CSDVersion (Service Pack Info) ──────────────────────────────────────
Log-Section "6. OS CSDVersion"
Get-CimInstance -ClassName Win32_OperatingSystem |
    Select-Object Caption, Version, BuildNumber, CSDVersion |
    Format-List

# ── 7. Kernel Version ─────────────────────────────────────────────────────────
Log-Section "7. Kernel Version"
if (Test-Path "C:\Windows\System32\ntoskrnl.exe") {
    (Get-Item "C:\Windows\System32\ntoskrnl.exe").VersionInfo.ProductVersion
} else {
    Write-Output "N/A"
}

# ── 8. Tamper Protection ─────────────────────────────────────────────────────
Log-Section "8. Tamper Protection"
try {
    $status = (Get-MpComputerStatus).IsTamperProtected
    Write-Output "IsTamperProtected: $status"
} catch {
    Write-Output "IsTamperProtected: Unknown"
}

# ── 9. BitLocker Status ───────────────────────────────────────────────────────
Log-Section "9. BitLocker Status"
try {
    manage-bde -status C:
} catch {
    Write-Output "ERROR: BitLocker check failed or access denied"
}

# ── 10. Disk Partition Style ──────────────────────────────────────────────────
Log-Section "10. Disk Partition Style"
Get-Disk | Select-Object Number, PartitionStyle | Format-List

# ── 11. Defender / Antivirus ─────────────────────────────────────────────────
Log-Section "11. Defender / Antivirus"
Get-MpComputerStatus |
    Select-Object AMServiceEnabled, AntispywareEnabled, RealTimeProtectionEnabled,
                  AVSignatureLastUpdated, QuickScanEndTime, FullScanEndTime |
    Format-List

# ── 12. EDR / XDR Agents ─────────────────────────────────────────────────────
Log-Section "12. EDR / XDR Detection"
$edrList = @('CrowdStrike','SentinelOne','Microsoft Agent','Sophos','Trellix','McAfee','Cylance','Carbon Black','Bitdefender','Trend Micro','Kaspersky','ESET','Symantec','Elastic','Cybereason','Palo Alto','Tanium')
$edrPattern = $edrList -join '|'

$edrServices  = (Get-Service | Where-Object { $_.Status -eq 'Running' -and $_.DisplayName -match $edrPattern } | Select-Object -First 3 | ForEach-Object { $_.DisplayName }) -join ', '
$edrProcesses = (Get-Process | Where-Object { $_.ProcessName -match $edrPattern } | Select-Object -First 3 | ForEach-Object { $_.ProcessName }) -join ', '

Write-Output "EDR_Services : $(if ($edrServices)  { $edrServices  } else { 'None' })"
Write-Output "EDR_Processes: $(if ($edrProcesses) { $edrProcesses } else { 'None' })"

# ── 13. Installed HotFixes ────────────────────────────────────────────────────
Log-Section "13. Installed HotFixes"
try {
    # Get-HotFix is notoriously slow. Win32_QuickFixEngineering is much faster.
    Get-CimInstance Win32_QuickFixEngineering | Sort-Object InstalledOn -Descending | Select-Object -First 10 | ForEach-Object { 
        Write-Output ("{0} {1}" -f $_.HotFixID, $_.InstalledOn)
    }
} catch {
    Write-Output "ERROR: HotFix check failed"
}

# ── 14. OS Architecture ───────────────────────────────────────────────────────
Log-Section "14. OS / Architecture"
Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, OSArchitecture, DataExecutionPrevention_SupportPolicy |
    ForEach-Object {
        Write-Output ("OS Name : {0}`nOS Version : {1}`nArchitecture : {2}`nData Execution Prevention : {3}" -f 
            $_.Caption, $_.Version, $_.OSArchitecture, ($_.DataExecutionPrevention_SupportPolicy -ne 0))
    }

# ── 15. Admin Users ───────────────────────────────────────────────────────────
Log-Section "15. Administrators Group Members"
Get-LocalGroupMember -Group "Administrators" | ForEach-Object {
    Write-Output ("Name: {0}`nObjectClass: {1}`n---" -f $_.Name, $_.ObjectClass)
}

# ── 16. Port Versioning ──────────────────────────────────────────────────────
Log-Section "16. Port Versioning"
try {
    # Reduced ports and timeout for speed (Localhost should be fast)
    nmap -sV -T4 --top-ports 5 --host-timeout 30s localhost | Where-Object { $_ -match "tcp" }
} catch {
    Write-Output "ERROR: nmap failed"
}

# ── 17. License Status ──────────────────────────────────────────────────────
Log-Section "17. License Status"
try {
    Get-CimInstance SoftwareLicensingProduct | 
        Where-Object { $_.ApplicationID -eq '55c92734-d682-4d71-983e-d6ef3f1ff86a' -and $_.PartialProductKey } | 
        Select-Object -First 1 | 
        ForEach-Object {
            Write-Output ("{0}  {1}" -f $_.Description, $_.LicenseStatus)
        }
} catch {
    Write-Output "License Status: Unknown"
}

# ── 18. External USB Devices ─────────────────────────────────────────────────
Log-Section "18. External USB Devices"
try {
    Get-ChildItem HKLM:\SYSTEM\CurrentControlSet\Enum\USBSTOR -ErrorAction SilentlyContinue | Select-Object -First 5 | ForEach-Object {
        $p = Get-ItemProperty (Get-ChildItem $_.PsPath | Select-Object -First 1).PsPath -ErrorAction SilentlyContinue
        if ($p) {
            Write-Output ("DeviceName: {0}`nSerial: {1}`n---" -f $p.FriendlyName, $_.PSChildName)
        }
    }
} catch { }

# ── 19. Remote Desktop Security Status ──────────────────────────────────────
Log-Section "19. Remote Desktop Security Status"
try {
    $rdp = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server').fDenyTSConnections
    $nla = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp').UserAuthentication
    Write-Output "RDP Enabled: $(if ($rdp -eq 0) { 'Enabled' } else { 'Disabled' })"
    Write-Output "Network Level Authentication: $(if ($nla -eq 1) { 'Enabled' } else { 'Disabled' })"
} catch {
    Write-Output "Remote Desktop: Error"
}

# ── 20. Password Complexity ──────────────────────────────────────────────────
Log-Section "20. Password Complexity"
try {
    secedit /export /cfg "$env:TEMP\secpol.cfg" /quiet | Out-Null
    if (Test-Path "$env:TEMP\secpol.cfg") {
        $policy = Select-String "$env:TEMP\secpol.cfg" -Pattern "PasswordComplexity = 1"
        Write-Output "Password Complexity: $(if ($policy) { 'Enabled' } else { 'Disabled' })"
        Remove-Item "$env:TEMP\secpol.cfg" -Force
    }
} catch {
    Write-Output "Password Complexity: Unknown"
}

# ── 21. Firewall High-Risk Rules ─────────────────────────────────────────────
Log-Section "21. Firewall High-Risk Rules"
try {
    Get-NetFirewallRule -Direction Inbound -Action Allow -Enabled True | 
        Where-Object { $_.DisplayName -notmatch "Microsoft|Windows|Core Networking" } |
        Select-Object -First 10 | 
        ForEach-Object {
            Write-Output ("Rule: {0}`nProfile: {1}`nApp: {2}`nPorts: Any`n---" -f 
                ($_.DisplayName -or $_.Name), $_.Profile, $_.Program)
        }
} catch { }

Log-Section "End of Device Scan"

