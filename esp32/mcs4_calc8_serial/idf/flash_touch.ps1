# MCS4-Twin - flashes the touch firmware onto the ESP32-S3-Touch-LCD-2.8B (Windows, PowerShell)
# Version: P1V1R42 | Magic: MCS4TWIN-P1V1R42-20261210 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Finds the board by itself: the port of the Espressif USB device (vendor ID 303A), whatever COM number
# Windows gave it this time - the number can change after the board slept. No other serial device is
# touched. Checks the image against its .sha256 file before writing.
#
#   .\flash_touch.ps1                         newest mcs4_touch_28b_*.bin here or in Downloads
#   .\flash_touch.ps1 -Bin mcs4_touch_28b_P1V1R42.bin
#   .\flash_touch.ps1 -Backup                 first read the whole flash into a dated file
#   .\flash_touch.ps1 -Port COM9              a port of your choice instead of the search
#
# Needs esptool: in a virtual environment ($HOME\venv-esp, as in docs/ESP32_S3_TOUCH_28B.md), on the
# PATH, or as a Python module. If PowerShell refuses to run scripts: powershell -ExecutionPolicy Bypass -File .\flash_touch.ps1
param(
    [string]$Bin = "",
    [string]$Port = "",
    [switch]$Backup
)
$ErrorActionPreference = "Stop"

function Fail($msg) {
    Write-Host "ERROR: $msg" -ForegroundColor Red
    exit 1
}

# ---- the image ---------------------------------------------------------------------------------
if (-not $Bin) {
    $dirs = @((Get-Location).Path, $PSScriptRoot, (Join-Path $HOME "Downloads")) | Where-Object { $_ } | Select-Object -Unique
    $found = foreach ($d in $dirs) { Get-ChildItem -Path $d -Filter "mcs4_touch_28b_*.bin" -File -ErrorAction SilentlyContinue }
    $newest = $found | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $newest) { Fail "no mcs4_touch_28b_*.bin found in: $($dirs -join ', ')" }
    $Bin = $newest.FullName
}
if (-not (Test-Path $Bin)) { Fail "image not found: $Bin" }
$Bin = (Resolve-Path $Bin).Path
Write-Host "Image: $Bin"

$shaFile = "$Bin.sha256"
$actual = (Get-FileHash $Bin -Algorithm SHA256).Hash.ToLower()
if (Test-Path $shaFile) {
    $expected = ((Get-Content $shaFile -TotalCount 1) -split '\s+')[0].ToLower()
    if ($actual -ne $expected) { Fail "SHA-256 does not match: is $actual, expected $expected" }
    Write-Host "SHA-256 OK  $actual" -ForegroundColor Green
} else {
    Write-Host "No $shaFile - SHA-256 is $actual, not checked" -ForegroundColor Yellow
}

# ---- esptool -----------------------------------------------------------------------------------
$venv = Join-Path $HOME "venv-esp\Scripts\esptool.exe"
$esptool = $null
$esptoolArgs = @()
if (Test-Path $venv) {
    $esptool = $venv
} elseif (Get-Command esptool -ErrorAction SilentlyContinue) {
    $esptool = (Get-Command esptool).Source
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    & py -m esptool version *> $null
    if ($LASTEXITCODE -eq 0) { $esptool = "py"; $esptoolArgs = @("-m", "esptool") }
}
if (-not $esptool) {
    Fail "esptool not found. Install it once: py -m venv `$HOME\venv-esp; & `$HOME\venv-esp\Scripts\pip.exe install esptool"
}

# ---- the board's port --------------------------------------------------------------------------
function Find-EspPort {
    $devs = Get-CimInstance Win32_PnPEntity | Where-Object { $_.DeviceID -match 'VID_303A' -and $_.Name -match '\((COM\d+)\)' }
    return @($devs | ForEach-Object { if ($_.Name -match '\((COM\d+)\)') { [pscustomobject]@{ Port = $Matches[1]; Name = $_.Name } } })
}
if (-not $Port) {
    $ports = @()
    for ($try = 0; $try -lt 10 -and $ports.Count -eq 0; $try++) {
        $ports = @(Find-EspPort)
        if ($ports.Count -eq 0) {
            if ($try -eq 0) { Write-Host "Looking for the board (Espressif USB, VID 303A) ..." }
            Start-Sleep -Milliseconds 500
        }
    }
    if ($ports.Count -eq 0) {
        Fail ("no Espressif USB device found. Touch the screen if the board sleeps, check that the cable " +
              "carries data, or hold BOOT, press RESET, release BOOT and run the script again.")
    }
    if ($ports.Count -gt 1) {
        Write-Host "More than one Espressif device:"
        for ($i = 0; $i -lt $ports.Count; $i++) { Write-Host ("  [{0}] {1}" -f $i, $ports[$i].Name) }
        $pick = Read-Host "Number of the board"
        if ($pick -notmatch '^\d+$' -or [int]$pick -ge $ports.Count) { Fail "no valid choice" }
        $Port = $ports[[int]$pick].Port
    } else {
        $Port = $ports[0].Port
        Write-Host "Board found: $($ports[0].Name)"
    }
}
Write-Host "Port: $Port"

# ---- backup, flash -----------------------------------------------------------------------------
if ($Backup) {
    $b = Join-Path (Split-Path $Bin) ("ESP32-S3-Touch-LCD-2.8B_backup_{0}.bin" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
    & $esptool @esptoolArgs --chip esp32s3 -p $Port -b 921600 read-flash 0 0x1000000 $b
    if ($LASTEXITCODE -ne 0) { Fail "backup failed" }
    (Get-FileHash $b -Algorithm SHA256).Hash.ToLower() + "  " + (Split-Path $b -Leaf) | Set-Content "$b.sha256"
    Write-Host "Backup: $b" -ForegroundColor Green
}
& $esptool @esptoolArgs --chip esp32s3 -p $Port -b 921600 write-flash 0x0 $Bin
if ($LASTEXITCODE -ne 0) { Fail "flashing failed (port $Port)" }
Write-Host "Done: $(Split-Path $Bin -Leaf) on $Port. The board restarts." -ForegroundColor Green
Write-Host "(C) 2026 Thomas Walloschke, secon trust consult"
