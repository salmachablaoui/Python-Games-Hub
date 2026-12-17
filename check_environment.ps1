# check_environment.ps1 - Python Games Hub
# Read-only: installs nothing, changes nothing.
# Exit code: 0 = ready, 1 = a critical requirement is missing.

$ErrorActionPreference = 'Continue'
$rows = New-Object System.Collections.Generic.List[object]
$script:critical = $false

function Add-Row($Component, $Status, $Version, $Action) {
    $rows.Add([pscustomobject]@{
        Component = $Component; Status = $Status; Version = $Version; Action = $Action
    })
}

# Runs a native command and returns its exit code and output
function Invoke-Tool($Exe, [string[]]$Arguments) {
    try {
        $out = & $Exe @Arguments 2>&1 | ForEach-Object { "$_" }
        return @{ Ok = ($LASTEXITCODE -eq 0); Text = (($out -join "`n").Trim()) }
    } catch {
        return @{ Ok = $false; Text = $_.Exception.Message }
    }
}

# Looks in PATH first, then in usual install folders
function Find-Tool($Name, [string[]]$Fallbacks) {
    $cmd = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($cmd) { return @{ Path = $cmd.Source; InPath = $true } }
    foreach ($pattern in $Fallbacks) {
        $hit = Get-Item $pattern -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($hit) { return @{ Path = $hit.FullName; InPath = $false } }
    }
    return $null
}

function Test-Tool($Label, $Name, $Fallbacks, $Url, [bool]$Critical) {
    $tool = Find-Tool $Name $Fallbacks
    if (-not $tool) {
        Add-Row $Label 'MISSING' '-' "Install: $Url"
        if ($Critical) { $script:critical = $true }
        return $null
    }
    $r = Invoke-Tool $tool.Path @('--version')
    $version = ($r.Text -split "`n")[0]
    if (-not $r.Ok) { Add-Row $Label 'ERROR' $version "Check $($tool.Path)" }
    elseif ($tool.InPath) { Add-Row $Label 'OK' $version '-' }
    else { Add-Row $Label 'NOT IN PATH' $version "Add to PATH: $(Split-Path $tool.Path)" }
    return $tool.Path
}

Write-Host "Checking environment..." -ForegroundColor Cyan

# 1. Windows and PowerShell
$os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
Add-Row 'Windows' 'OK' "$($os.Caption) $($os.Version)" '-'
Add-Row 'PowerShell' 'OK' "$($PSVersionTable.PSVersion)" '-'

# 2-3. Python: try python, then py (the Microsoft Store alias fails this test)
$python = $null
foreach ($candidate in @(@{Exe='python'; Pre=@()}, @{Exe='py'; Pre=@('-3')})) {
    if (-not (Get-Command $candidate.Exe -ErrorAction SilentlyContinue)) { continue }
    $r = Invoke-Tool $candidate.Exe ($candidate.Pre + @('-c', 'import sys; print(sys.version.split()[0]); print(sys.executable)'))
    if ($r.Ok) {
        $lines = $r.Text -split "`n"
        $python = $lines[1].Trim()
        Add-Row "Python ($($candidate.Exe))" 'OK' $lines[0].Trim() '-'
        Add-Row 'Python path' 'OK' $python '-'
        break
    }
}

if (-not $python) {
    $script:critical = $true
    $found = Find-Tool 'python-not-in-path' @("$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe")
    if ($found) { Add-Row 'Python' 'NOT IN PATH' $found.Path 'Add its folder to PATH' }
    else { Add-Row 'Python' 'MISSING' '-' 'Install: https://www.python.org/downloads/windows/' }
} else {
    # 4. pip
    $r = Invoke-Tool $python @('-m', 'pip', '--version')
    if ($r.Ok) { Add-Row 'pip' 'OK' (($r.Text -split ' ')[1]) '-' }
    else { Add-Row 'pip' 'MISSING' '-' "Run: & '$python' -m ensurepip"; $script:critical = $true }

    # 10. Tkinter (import only, no window)
    $r = Invoke-Tool $python @('-c', 'import tkinter; print(tkinter.TkVersion)')
    if ($r.Ok) { Add-Row 'Tkinter' 'OK' $r.Text '-' }
    else { Add-Row 'Tkinter' 'MISSING' '-' 'Modify the Python install: enable tcl/tk'; $script:critical = $true }

    # venv module
    $r = Invoke-Tool $python @('-c', 'import venv, ensurepip')
    if ($r.Ok) { Add-Row 'venv' 'OK' '-' '-' }
    else { Add-Row 'venv' 'MISSING' '-' 'Repair the Python install'; $script:critical = $true }

    # 11. Libraries: not critical, they go into .venv later
    foreach ($lib in 'pandas', 'numpy', 'matplotlib') {
        $r = Invoke-Tool $python @('-c', "import $lib; print($lib.__version__)")
        if ($r.Ok) { Add-Row $lib 'OK (global)' $r.Text 'None (setup.ps1 will use .venv)' }
        else { Add-Row $lib 'Not installed' '-' 'None (setup.ps1 will install it in .venv)' }
    }
}

# 5. VS Code
$null = Test-Tool 'VS Code' 'code' @("$env:LOCALAPPDATA\Programs\Microsoft VS Code\bin\code.cmd", "$env:ProgramFiles\Microsoft VS Code\bin\code.cmd") 'https://code.visualstudio.com/download' $false

# 6-7. Git and its configuration (values are not displayed)
$git = Test-Tool 'Git' 'git' @("$env:ProgramFiles\Git\cmd\git.exe", "$env:LOCALAPPDATA\Programs\Git\cmd\git.exe") 'https://git-scm.com/download/win' $true
if ($git) {
    foreach ($key in 'user.name', 'user.email') {
        $r = Invoke-Tool $git @('config', '--get', $key)
        if ($r.Ok -and $r.Text) { Add-Row "git $key" 'OK' 'set (hidden)' '-' }
        else { Add-Row "git $key" 'NOT SET' '-' "Run: git config --global $key `"...`"" }
    }
}

# 8-9. GitHub CLI and authentication (no token or account shown)
$gh = Test-Tool 'GitHub CLI' 'gh' @("$env:ProgramFiles\GitHub CLI\gh.exe") 'https://cli.github.com/' $false
if ($gh) {
    $r = Invoke-Tool $gh @('auth', 'status', '--hostname', 'github.com')
    if ($r.Ok) { Add-Row 'GitHub auth' 'OK' 'authenticated' '-' }
    else { Add-Row 'GitHub auth' 'NOT LOGGED IN' '-' 'Run: gh auth login' }
}

# Report
$rows | Format-Table -AutoSize -Wrap | Out-String -Width 160 | Write-Host

if ($script:critical) {
    Write-Host "Critical requirements are missing (see table)." -ForegroundColor Yellow
    exit 1
}
Write-Host "Critical requirements are present." -ForegroundColor Green
exit 0
