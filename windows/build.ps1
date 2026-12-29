# build_windows.ps1 - build KionMusic.exe (portable) with PyInstaller.
# Requirements: Python 3.9+ (py launcher or python in PATH), internet access for pip.

param(
    [string]$Python = "",
    [switch]$SkipInstaller
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $root

if (-not $Python) {
    $py = Get-Command 'python' -ErrorAction SilentlyContinue
    if (-not $py) { $py = Get-Command 'py' -ErrorAction SilentlyContinue }
    if (-not $py) { throw 'Python not found. Install Python 3.9+ or pass -Python <path>' }
    $Python = $py.Source
}

$venv = Join-Path $root '.venv'
$venvPy = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $venvPy)) {
    & $Python -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'Failed to create virtual environment' }
}

if (-not $SkipInstaller) {
    & $venvPy -m pip install --upgrade pip --quiet
    & $venvPy -m pip install pywebview pyinstaller --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Failed to install build dependencies' }
}

$icon = Join-Path $root 'assets\kion-music.ico'
$args = @(
    '-m', 'PyInstaller',
    '--noconfirm', '--clean',
    '--onefile', '--windowed',
    '--name', 'KionMusic',
    '--icon', $icon,
    '--collect-all', 'webview',
    '--collect-all', 'clr_loader',
    '--collect-all', 'pythonnet',
    '--hidden-import', 'clr',
    'app.py'
)
& $venvPy @args
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed' }

$exe = Join-Path $root 'dist\KionMusic.exe'
if (-not (Test-Path -LiteralPath $exe)) { throw 'KionMusic.exe not found after build' }

# Portable zip = exe + short readme
$stage = Join-Path $root 'dist\KionMusic-portable'
New-Item -ItemType Directory -Force -Path $stage | Out-Null
Copy-Item -LiteralPath $exe -Destination $stage -Force
$readme = Join-Path $stage 'README.txt'
$text = @"
KION Music (unoffical desktop client for Windows)
=================================================

Run KionMusic.exe. Requires Microsoft Edge WebView2 Runtime
(preinstalled on Windows 11; on Windows 10 it comes with Microsoft Edge).

Hotkeys: F11 - fullscreen, Ctrl+R / F5 - reload, Alt+Left / Alt+Right - back/forward,
Alt+Home - home, Ctrl+Shift+O - open in browser, Ctrl+Q - quit.

Environment variables: KION_URL, KION_UA, KION_DEBUG=1 (WebView2 devtools).
Profile (cookies, login): %LOCALAPPDATA%\KionMusic
"@
Set-Content -LiteralPath $readme -Value $text -Encoding ASCII

$version = '1.0.0'
$zip = Join-Path $root ("dist\KionMusic-{0}-win64.zip" -f $version)
if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $zip -Force

Write-Output ("Built: {0}" -f $exe)
Write-Output ("Size: {0} bytes" -f (Get-Item -LiteralPath $exe).Length)
Write-Output ("Zip: {0}" -f $zip)
