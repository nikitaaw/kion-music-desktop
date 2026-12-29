# build_windows.ps1 - build KionMusic.exe (portable) with PyInstaller.
# Requirements: Python 3.9+ (py launcher or python in PATH), internet access for pip.
# Version is taken from APP_VERSION in app.py.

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

# ────── Version from app.py ──────
$appPy = Join-Path $root 'app.py'
$m = Select-String -LiteralPath $appPy -Pattern '^APP_VERSION\s*=\s*"([^"]+)"' | Select-Object -First 1
if (-not $m) { throw 'APP_VERSION not found in app.py' }
$version = $m.Matches[0].Groups[1].Value

# ────── Windows version resource ──────
$verParts = @($version.Split('.'))
while ($verParts.Count -lt 4) { $verParts += '0' }
$verTuple = '(' + ($verParts[0..3] -join ', ') + ')'
$buildDir = Join-Path $root 'build'
New-Item -ItemType Directory -Force -Path $buildDir | Out-Null
$versionFile = Join-Path $buildDir 'version_info.txt'
$versionInfo = @"
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=$verTuple,
    prodvers=$verTuple,
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'nikitaaw'),
      StringStruct('FileDescription', 'KION Music desktop client'),
      StringStruct('FileVersion', '$version'),
      StringStruct('InternalName', 'KionMusic'),
      StringStruct('LegalCopyright', 'MIT License'),
      StringStruct('OriginalFilename', 'KionMusic.exe'),
      StringStruct('ProductName', 'KION Music'),
      StringStruct('ProductVersion', '$version')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"@
[System.IO.File]::WriteAllText($versionFile, $versionInfo, (New-Object System.Text.UTF8Encoding($false)))

$icon = Join-Path $root 'assets\kion-music.ico'
$args = @(
    '-m', 'PyInstaller',
    '--noconfirm', '--clean',
    '--onefile', '--windowed',
    '--name', 'KionMusic',
    '--icon', $icon,
    '--version-file', $versionFile,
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

# ────── Portable zip = exe + short readme ──────
$stage = Join-Path $root 'dist\KionMusic-portable'
New-Item -ItemType Directory -Force -Path $stage | Out-Null
Copy-Item -LiteralPath $exe -Destination $stage -Force
$readme = Join-Path $stage 'README.txt'
$text = @"
KION Music $version (unofficial desktop client for Windows)
=========================================================

Run KionMusic.exe. Requires Microsoft Edge WebView2 Runtime
(preinstalled on Windows 11; on Windows 10 it comes with Microsoft Edge).

Login popups open in a separate app window (shared profile).
Downloads are saved automatically to your Downloads folder with unique names.

Hotkeys: F11 - fullscreen, Ctrl+R / F5 - reload, Alt+Left / Alt+Right - back/forward,
Alt+Home - home, Ctrl+Shift+O - open in browser, Ctrl+Q - quit.

Environment variables: KION_URL, KION_UA, KION_DEBUG=1 (WebView2 devtools).
Profile (cookies, login): %LOCALAPPDATA%\KionMusic
"@
Set-Content -LiteralPath $readme -Value $text -Encoding ASCII

$zip = Join-Path $root ("dist\KionMusic-{0}-win64.zip" -f $version)
if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $zip -Force

Write-Output ("Version: {0}" -f $version)
Write-Output ("Built: {0}" -f $exe)
Write-Output ("Size: {0} bytes" -f (Get-Item -LiteralPath $exe).Length)
Write-Output ("Zip: {0}" -f $zip)
