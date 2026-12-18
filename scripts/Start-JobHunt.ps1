#Requires -Version 5.1
<#
.SYNOPSIS
  Download job-hunt-kit and get this PC ready for the coach setup.

.DESCRIPTION
  Installs Python 3.10 or newer when it is missing, downloads the public
  kit as a zip, and stops before creating the user's job folder. The coach
  asks for that folder next. This script does not read mail or a vault.

  Download this file, then run it. Git is not required.
#>
[CmdletBinding()]
param(
    [string]$KitFolder = $(Join-Path $env:USERPROFILE "job-hunt-kit-app"),
    [string]$ZipUrl = "https://github.com/datamind-jeffj/job-hunt-kit/archive/refs/heads/main.zip"
)

$ErrorActionPreference = "Stop"

function Refresh-Path {
    $machine = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [System.Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machine;$user"
}

function Find-Python {
    $candidates = @(
        @{ Exe = "py"; Prefix = @("-3") },
        @{ Exe = "python"; Prefix = @() },
        @{ Exe = "python3"; Prefix = @() }
    )
    foreach ($item in $candidates) {
        $cmd = Get-Command $item.Exe -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        $version = & $item.Exe @($item.Prefix) -c "import sys; print('%d.%d' % sys.version_info[:2])"
        if ($LASTEXITCODE -ne 0 -or -not $version) { continue }
        $parts = $version.Trim().Split(".")
        if ($parts.Length -lt 2) { continue }
        $major = [int]$parts[0]
        $minor = [int]$parts[1]
        if ($major -gt 3 -or ($major -eq 3 -and $minor -ge 10)) {
            return $item
        }
    }
    return $null
}

function Install-Python {
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $winget) {
        throw "Python 3.10 or newer is missing, and winget is not available. Install Python from https://www.python.org/downloads/ and run this file again."
    }
    Write-Host "STEP installing Python"
    foreach ($id in @("Python.Python.3.12", "Python.Python.3.13")) {
        & winget install --id $id -e --source winget --accept-package-agreements --accept-source-agreements
        Refresh-Path
        $found = Find-Python
        if ($found) { return $found }
    }
    throw "Python was installed, but this window still cannot see it. Close PowerShell, open it again, and run this file again."
}

function Get-Kit {
    param([string]$Folder, [string]$Url)
    $installPy = Join-Path $Folder "install.py"
    if (Test-Path $installPy) {
        Write-Host "STEP kit already present at $Folder"
        return
    }
    if (Test-Path $Folder) {
        $existing = Get-ChildItem -Force $Folder -ErrorAction SilentlyContinue
        if ($existing) {
            throw "$Folder exists and is not the kit. Choose another folder."
        }
    }
    $tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("job-hunt-kit-" + [guid]::NewGuid().ToString("N"))
    $zipPath = Join-Path $tempRoot "main.zip"
    New-Item -ItemType Directory -Path $tempRoot | Out-Null
    try {
        Write-Host "STEP downloading the kit"
        Invoke-WebRequest -Uri $Url -OutFile $zipPath -UseBasicParsing
        Expand-Archive -Path $zipPath -DestinationPath $tempRoot -Force
        $extracted = Get-ChildItem -Path $tempRoot -Directory | Select-Object -First 1
        if (-not $extracted) {
            throw "The download did not contain the kit."
        }
        $parent = Split-Path -Parent $Folder
        if ($parent -and -not (Test-Path $parent)) {
            New-Item -ItemType Directory -Path $parent | Out-Null
        }
        Move-Item -Path $extracted.FullName -Destination $Folder
    }
    finally {
        if (Test-Path $tempRoot) {
            Remove-Item -Path $tempRoot -Recurse -Force
        }
    }
    if (-not (Test-Path $installPy)) {
        throw "install.py is missing after the download."
    }
}

Refresh-Path
$python = Find-Python
if (-not $python) {
    $python = Install-Python
}
Write-Host "STEP python $($python.Exe)"
Get-Kit -Folder $KitFolder -Url $ZipUrl

Push-Location $KitFolder
try {
    & $python.Exe @($python.Prefix + @("scripts/coach_setup.py", "check"))
    if ($LASTEXITCODE -ne 0) {
        throw "The kit check failed."
    }
}
finally {
    Pop-Location
}

Write-Host "KIT_READY"
Write-Host "Kit: $KitFolder"
Write-Host "Next: create your job folder, then tell the coach that path."
