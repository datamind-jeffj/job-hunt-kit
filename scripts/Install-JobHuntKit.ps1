#Requires -Version 5.1
<#
.SYNOPSIS
  Download job-hunt-kit and run a clean local setup.

.DESCRIPTION
  SAMPLE TEST ONLY. This is not the real job-folder setup.
  Clones the public repository into a folder on this PC, checks for
  Python 3.10 or newer, and runs the fictional fresh-bot sequence.
  For a real search, use scripts/Start-JobHunt.ps1 and the coach prompt.
  The script does not read a mailbox, calendar, or vault.

  From a PC that does not have the kit yet:

    irm https://raw.githubusercontent.com/datamind-jeffj/job-hunt-kit/main/scripts/Install-JobHuntKit.ps1 -OutFile $env:TEMP\Install-JobHuntKit.ps1
    powershell -ExecutionPolicy Bypass -File $env:TEMP\Install-JobHuntKit.ps1

.PARAMETER RepositoryUrl
  Git URL to clone. Defaults to the public GitHub repository.

.PARAMETER Destination
  Folder that will hold the checkout. Defaults to %USERPROFILE%\job-hunt-kit.

.PARAMETER Sequence
  fresh runs the empty-context setup. demo builds the fictional showcase.
  both runs fresh first, then the showcase.

.PARAMETER SkipBrowser
  Do not open the dashboard when the sequence finishes.
#>
[CmdletBinding()]
param(
    [string]$RepositoryUrl = "https://github.com/datamind-jeffj/job-hunt-kit.git",
    [string]$Destination = $(Join-Path $env:USERPROFILE "job-hunt-kit"),
    [ValidateSet("fresh", "demo", "both")]
    [string]$Sequence = "fresh",
    [switch]$SkipBrowser
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "STEP $Message"
}

function Test-Windows {
    return $env:OS -eq "Windows_NT"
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
    throw "Python 3.10 or newer was not found. Install it from https://www.python.org/downloads/ and rerun this script."
}

function Invoke-KitPython {
    param(
        [hashtable]$Python,
        [string]$WorkingDirectory,
        [string[]]$Arguments
    )
    Push-Location $WorkingDirectory
    try {
        & $Python.Exe @($Python.Prefix + $Arguments)
        if ($LASTEXITCODE -ne 0) {
            throw "Python exited with code $LASTEXITCODE`: $($Arguments -join ' ')"
        }
    }
    finally {
        Pop-Location
    }
}

function Get-ZipUrl {
    param([string]$Url)
    $trimmed = $Url.TrimEnd("/")
    if ($trimmed.EndsWith(".git")) {
        $trimmed = $trimmed.Substring(0, $trimmed.Length - 4)
    }
    return ($trimmed + "/archive/refs/heads/main.zip")
}

function Expand-RepoZip {
    param(
        [string]$Url,
        [string]$Folder
    )
    $zipUrl = Get-ZipUrl $Url
    $tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("job-hunt-kit-" + [guid]::NewGuid().ToString("N"))
    $zipPath = Join-Path $tempRoot "main.zip"
    New-Item -ItemType Directory -Path $tempRoot | Out-Null
    try {
        Write-Step "downloading $zipUrl"
        Invoke-WebRequest -Uri $zipUrl -OutFile $zipPath -UseBasicParsing
        Expand-Archive -Path $zipPath -DestinationPath $tempRoot -Force
        $extracted = Get-ChildItem -Path $tempRoot -Directory | Where-Object { $_.Name -ne "" } | Select-Object -First 1
        if (-not $extracted) {
            throw "The downloaded archive did not contain a repository folder."
        }
        New-Item -ItemType Directory -Path (Split-Path -Parent $Folder) -Force | Out-Null
        Move-Item -Path $extracted.FullName -Destination $Folder
    }
    finally {
        if (Test-Path $tempRoot) {
            Remove-Item -Path $tempRoot -Recurse -Force
        }
    }
}

function Ensure-Repository {
    param(
        [string]$Url,
        [string]$Folder
    )
    $installPy = Join-Path $Folder "install.py"
    if (Test-Path (Join-Path $Folder ".git")) {
        $git = Get-Command git -ErrorAction SilentlyContinue
        if ($git) {
            Write-Step "updating the checkout at $Folder"
            & git -C $Folder pull --ff-only
            if ($LASTEXITCODE -ne 0) {
                throw "git pull failed in $Folder"
            }
        }
        elseif (-not (Test-Path $installPy)) {
            throw "git is not installed and $Folder is not a complete checkout."
        }
        return
    }
    if (Test-Path $Folder) {
        $existing = Get-ChildItem -Force $Folder -ErrorAction SilentlyContinue
        if ($existing) {
            throw "$Folder already exists and is not a git checkout. Choose another -Destination."
        }
    }
    $git = Get-Command git -ErrorAction SilentlyContinue
    if ($git) {
        Write-Step "cloning $Url"
        $previous = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        & git clone --branch main --single-branch $Url $Folder 2>&1 | ForEach-Object { Write-Host "$_" }
        $cloneExit = $LASTEXITCODE
        $ErrorActionPreference = $previous
        if ($cloneExit -ne 0) {
            throw "git clone failed. Confirm that $Url exists and that this PC can reach it."
        }
        return
    }
    Write-Step "git was not found; downloading a zip of main instead"
    Expand-RepoZip -Url $Url -Folder $Folder
}

function Open-Dashboard {
    param([string]$Path)
    if ($SkipBrowser) { return }
    if (-not (Test-Path $Path)) { return }
    if (Test-Windows) {
        Start-Process $Path
        return
    }
    Write-Host "Dashboard: $Path"
}

Write-Host "SAMPLE TEST ONLY. This run builds the fictional Casey Nguyen workspace."
Write-Host "For a real job folder, use scripts/Start-JobHunt.ps1."
$python = Find-Python
Write-Step "using $($python.Exe) $($python.Prefix -join ' ')"
Ensure-Repository -Url $RepositoryUrl -Folder $Destination

$freshDashboard = Join-Path $Destination "examples\fresh-bot\workspace\dashboard\index.html"
$demoDashboard = Join-Path $Destination "examples\demo-recent-grad\dashboard.html"

if ($Sequence -eq "fresh" -or $Sequence -eq "both") {
    Write-Step "running the fresh-bot setup sequence"
    $freshWorkspace = Join-Path $Destination "examples\fresh-bot\workspace"
    Invoke-KitPython -Python $python -WorkingDirectory $Destination -Arguments @(
        "examples/fresh-bot/run_fresh.py",
        "--workspace",
        $freshWorkspace
    )
    Open-Dashboard $freshDashboard
}

if ($Sequence -eq "demo" -or $Sequence -eq "both") {
    Write-Step "building the fictional sample dashboard"
    Invoke-KitPython -Python $python -WorkingDirectory $Destination -Arguments @(
        "examples/demo-recent-grad/run_demo.py"
    )
    if ($Sequence -eq "demo") {
        Open-Dashboard $demoDashboard
    }
}

Write-Host "LOCAL_OK"
Write-Host "Checkout: $Destination"
if ($Sequence -eq "fresh" -or $Sequence -eq "both") {
    Write-Host "Fresh dashboard: $freshDashboard"
}
if ($Sequence -eq "demo" -or $Sequence -eq "both") {
    Write-Host "Sample dashboard: $demoDashboard"
}
