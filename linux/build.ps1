# build.ps1 - build kion-music_<version>_all.deb on Windows without dpkg-deb.
# Creates: debian-binary, control.tar.gz, data.tar.gz and packs them into ar archive.

param([string]$Version = "")

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $root

$pkg = Join-Path $root 'pkg'
$controlPath = Join-Path $pkg 'DEBIAN\control'

# ────── 1. Normalize line endings of text files (LF, UTF-8 without BOM) ──────

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$textExt = @('.py', '.sh', '.desktop')
$files = Get-ChildItem -LiteralPath $pkg -Recurse -Force -File
foreach ($f in $files) {
    $rel = $f.FullName.Substring($pkg.Length + 1).Replace('\', '/')
    $isDebian = $rel.StartsWith('DEBIAN/')
    $isText = $isDebian -or ($textExt -contains $f.Extension.ToLower()) -or ($rel -eq 'usr/bin/kion-music')
    if ($isText) {
        $text = [System.IO.File]::ReadAllText($f.FullName, [System.Text.Encoding]::UTF8)
        $text = $text -replace "`r`n", "`n" -replace "`r", "`n"
        [System.IO.File]::WriteAllText($f.FullName, $text, $utf8NoBom)
    }
}

# ────── 2. Version and md5sums ──────

$controlText = [System.IO.File]::ReadAllText($controlPath, [System.Text.Encoding]::UTF8)
if ([string]::IsNullOrWhiteSpace($Version)) {
    $m = [regex]::Match($controlText, '(?m)^Version:\s*(\S+)')
    if (-not $m.Success) { throw 'Version not found in DEBIAN/control' }
    $Version = $m.Groups[1].Value
} else {
    $controlText = [regex]::Replace($controlText, '(?m)^Version:.*$', "Version: $Version")
    [System.IO.File]::WriteAllText($controlPath, ($controlText -replace "`r`n", "`n"), $utf8NoBom)
}

function Get-Md5Hex([string]$path) {
    $md5 = [System.Security.Cryptography.MD5]::Create()
    try {
        return ([BitConverter]::ToString($md5.ComputeHash([System.IO.File]::ReadAllBytes($path))) -replace '-', '').ToLowerInvariant()
    } finally {
        $md5.Dispose()
    }
}

$usrRoot = Join-Path $pkg 'usr'
$usrItems = Get-ChildItem -LiteralPath $usrRoot -Recurse -Force | Sort-Object FullName
$md5Lines = New-Object System.Collections.Generic.List[string]
foreach ($f in ($usrItems | Where-Object { -not $_.PSIsContainer })) {
    $rel = $f.FullName.Substring($pkg.Length + 1).Replace('\', '/')
    $md5Lines.Add((Get-Md5Hex $f.FullName) + '  ' + $rel)
}
[System.IO.File]::WriteAllText((Join-Path $pkg 'DEBIAN\md5sums'), (($md5Lines -join "`n") + "`n"), $utf8NoBom)

# ────── 3. USTAR tar writers ──────

function Add-Ascii([byte[]]$buf, [int]$offset, [string]$text) {
    $bytes = [System.Text.Encoding]::ASCII.GetBytes($text)
    [Array]::Copy($bytes, 0, $buf, $offset, $bytes.Length)
}

function Add-Octal([byte[]]$buf, [int]$offset, [int]$length, [long]$value) {
    $oct = ([Convert]::ToString($value, 8)).PadLeft($length - 1, '0')
    $bytes = [System.Text.Encoding]::ASCII.GetBytes($oct)
    [Array]::Copy($bytes, 0, $buf, $offset, $bytes.Length)
    $buf[$offset + $length - 1] = 0
}

function Write-TarEntry([System.IO.MemoryStream]$ms, [byte[]]$data, [string]$name, [string]$mode, [bool]$isDir) {
    if ($name.Length -gt 100) { throw "tar path too long: $name" }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $hdr = New-Object byte[] 512
    Add-Ascii $hdr 0 $name
    Add-Ascii $hdr 100 $mode
    Add-Octal $hdr 108 8 0
    Add-Octal $hdr 116 8 0
    $size = 0
    if ($null -ne $data) { $size = $data.Length }
    Add-Octal $hdr 124 12 $size
    Add-Octal $hdr 136 12 $now
    for ($i = 148; $i -lt 156; $i++) { $hdr[$i] = 32 }
    if ($isDir) { $hdr[156] = [byte][char]'5' } else { $hdr[156] = [byte][char]'0' }
    Add-Ascii $hdr 257 'ustar'
    $hdr[262] = 0
    Add-Ascii $hdr 263 '00'
    Add-Ascii $hdr 265 'root'
    Add-Ascii $hdr 297 'root'
    Add-Octal $hdr 329 8 0
    Add-Octal $hdr 337 8 0
    $sum = 0
    foreach ($b in $hdr) { $sum += [int]$b }
    $chk = ([Convert]::ToString($sum, 8)).PadLeft(6, '0') + "`0 "
    $chkBytes = [System.Text.Encoding]::ASCII.GetBytes($chk)
    [Array]::Copy($chkBytes, 0, $hdr, 148, 8)
    $ms.Write($hdr, 0, 512)
    if ($null -ne $data -and $data.Length -gt 0) {
        $ms.Write($data, 0, $data.Length)
        $rem = $data.Length % 512
        if ($rem -ne 0) {
            $pad = New-Object byte[] (512 - $rem)
            $ms.Write($pad, 0, $pad.Length)
        }
    }
}

function Get-TarGzBytes([object[]]$entries) {
    # entries: @{ Name; Mode; Dir; Disk }
    $ms = New-Object System.IO.MemoryStream
    foreach ($e in $entries) {
        $data = $null
        if (-not $e.Dir) { $data = [System.IO.File]::ReadAllBytes($e.Disk) }
        Write-TarEntry $ms $data $e.Name $e.Mode ([bool]$e.Dir)
    }
    $zero = New-Object byte[] 1024
    $ms.Write($zero, 0, 1024)
    $raw = $ms.ToArray()

    $out = New-Object System.IO.MemoryStream
    $gz = New-Object System.IO.Compression.GZipStream($out, [System.IO.Compression.CompressionMode]::Compress, $true)
    try {
        $gz.Write($raw, 0, $raw.Length)
    } finally {
        $gz.Dispose()
    }
    return $out.ToArray()
}

# ────── 4. Control archive ──────

$controlEntries = @(
    @{ Name = './control'; Mode = '0000644'; Dir = $false; Disk = (Join-Path $pkg 'DEBIAN\control') },
    @{ Name = './postinst'; Mode = '0000755'; Dir = $false; Disk = (Join-Path $pkg 'DEBIAN\postinst') },
    @{ Name = './postrm'; Mode = '0000755'; Dir = $false; Disk = (Join-Path $pkg 'DEBIAN\postrm') },
    @{ Name = './md5sums'; Mode = '0000644'; Dir = $false; Disk = (Join-Path $pkg 'DEBIAN\md5sums') }
)
$controlTarGz = Get-TarGzBytes $controlEntries

# ────── 5. Data archive ──────

$dataEntries = New-Object System.Collections.Generic.List[object]
$dataEntries.Add(@{ Name = './'; Mode = '0000755'; Dir = $true; Disk = $null })
$dataEntries.Add(@{ Name = 'usr/'; Mode = '0000755'; Dir = $true; Disk = $null })

foreach ($d in ($usrItems | Where-Object { $_.PSIsContainer })) {
    $rel = $d.FullName.Substring($pkg.Length + 1).Replace('\', '/').TrimEnd('/') + '/'
    $dataEntries.Add(@{ Name = $rel; Mode = '0000755'; Dir = $true; Disk = $null })
}

$execRel = @('usr/bin/kion-music')
foreach ($f in ($usrItems | Where-Object { -not $_.PSIsContainer })) {
    $rel = $f.FullName.Substring($pkg.Length + 1).Replace('\', '/')
    if ($execRel -contains $rel) {
        $mode = '0000755'
    } else {
        $mode = '0000644'
    }
    $dataEntries.Add(@{ Name = $rel; Mode = $mode; Dir = $false; Disk = $f.FullName })
}
$dataTarGz = Get-TarGzBytes $dataEntries.ToArray()

# ────── 6. ar archive (.deb) ──────

$members = @(
    @{ Name = 'debian-binary'; Data = [System.Text.Encoding]::ASCII.GetBytes("2.0`n") },
    @{ Name = 'control.tar.gz'; Data = $controlTarGz },
    @{ Name = 'data.tar.gz'; Data = $dataTarGz }
)

$outFile = Join-Path $root ("kion-music_{0}_all.deb" -f $Version)
$fs = [System.IO.File]::Create($outFile)
try {
    $magic = [System.Text.Encoding]::ASCII.GetBytes("!<arch>`n")
    $fs.Write($magic, 0, 8)
    foreach ($m in $members) {
        $nameField = ($m.Name + '/').PadRight(16, ' ')
        $mtime = ([DateTimeOffset]::UtcNow.ToUnixTimeSeconds().ToString()).PadRight(12, ' ')
        $uid = '0'.PadRight(6, ' ')
        $gid = '0'.PadRight(6, ' ')
        $mode = '100644'.PadRight(8, ' ')
        $size = ($m.Data.Length.ToString()).PadRight(10, ' ')
        $hdr = $nameField + $mtime + $uid + $gid + $mode + $size + [string][char]96 + [string][char]10
        $hb = [System.Text.Encoding]::ASCII.GetBytes($hdr)
        if ($hb.Length -ne 60) { throw "bad ar header length: $($hb.Length)" }
        $fs.Write($hb, 0, 60)
        $fs.Write($m.Data, 0, $m.Data.Length)
        if ($m.Data.Length % 2 -ne 0) { $fs.WriteByte(10) }
    }
} finally {
    $fs.Dispose()
}

$sha = (Get-FileHash -LiteralPath $outFile -Algorithm SHA256).Hash.ToLowerInvariant()
Write-Output ("Built: {0}" -f $outFile)
Write-Output ("Size: {0} bytes" -f (Get-Item -LiteralPath $outFile).Length)
Write-Output ("SHA256: {0}" -f $sha)
