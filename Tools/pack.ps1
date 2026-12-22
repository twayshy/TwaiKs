# Packs the player-facing mod into dist\TwaiKs.zip with the folder TwaiKs/ at the
# archive root, so the player only unpacks it into the game's Mods folder:
#   Mods\TwaiKs\About\About.xml
# RimWorld scans the first-level folders of Mods and recognises a mod by About.xml
# and packageId, so the folder name itself does not matter; packing it anyway keeps
# the installed folder stable across downloads.
#
# Source/ and Tools/ are development folders and stay out of the archive.
param(
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$OutDir = ''
)

$ErrorActionPreference = 'Stop'

if (-not $OutDir) {
    $OutDir = Join-Path (Split-Path -Parent $ProjectRoot) 'dist'
}

$items = @('About', 'Assemblies', 'Features', 'Languages', 'LoadFolders.xml',
           'README.md', 'LICENSE')
foreach ($item in $items) {
    $path = Join-Path $ProjectRoot $item
    if (-not (Test-Path -LiteralPath $path)) { throw "Missing mod item: $path" }
}

$stage = Join-Path ([System.IO.Path]::GetTempPath()) ('twaiks-pack-' + [guid]::NewGuid().ToString('N'))
$mod = Join-Path $stage 'TwaiKs'
New-Item -ItemType Directory -Force -Path $mod | Out-Null
foreach ($item in $items) {
    Copy-Item -LiteralPath (Join-Path $ProjectRoot $item) -Destination $mod -Recurse -Force
}
$count = (Get-ChildItem -LiteralPath $mod -Recurse -File).Count

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$zip = Join-Path $OutDir 'TwaiKs.zip'
if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory($stage, $zip)
Remove-Item -LiteralPath $stage -Recurse -Force

Write-Host ("Packed: {0} ({1} files under TwaiKs/, {2} bytes)" -f $zip, $count, (Get-Item -LiteralPath $zip).Length)
