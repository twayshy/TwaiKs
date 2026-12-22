# Deploys the TwaiKs mod folder into the game's Mods folder.
#
# The old standalone patch mod (HMC Nobility Expanded - Rebalanced) packed the
# same defNames; if it stays installed and enabled, both mods fight over the
# permits, so its folder is removed. Use -KeepOldMod to keep it.
param(
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\RimWorld',
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [switch]$KeepOldMod,
    [switch]$UpdateModsConfig
)

$ErrorActionPreference = 'Stop'

# The mod folder is the repository root, so the source is the project root itself;
# Source/ and Tools/ are development folders and are not part of the deployed copy.
$source = $ProjectRoot
$target = Join-Path $GamePath 'Mods\TwaiKs'
$legacyTarget = Join-Path $GamePath 'Mods\HMC Nobility Expanded - Rebalanced'
$packageId = 'twai.tweaks'
$legacyPackageId = 'pacas.nobility.expanded.rebalanced'

if (-not (Test-Path -LiteralPath (Join-Path $source 'About\About.xml'))) {
    throw "TwaiKs source not found: $source"
}
$coreDll = Join-Path $source 'Assemblies\TwaiKs.Core.dll'
if (-not (Test-Path -LiteralPath $coreDll)) {
    throw "Core assembly missing, run src\build.ps1 first: $coreDll"
}

if (Test-Path -LiteralPath $target) {
    Remove-Item -LiteralPath $target -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $target | Out-Null
foreach ($item in @('About', 'Assemblies', 'Features', 'Languages', 'LoadFolders.xml')) {
    Copy-Item -LiteralPath (Join-Path $source $item) -Destination $target -Recurse -Force
}
Write-Host ("Deployed: {0} ({1} files)" -f $target, (Get-ChildItem -LiteralPath $target -Recurse -File).Count)

if (-not $KeepOldMod -and (Test-Path -LiteralPath $legacyTarget)) {
    Remove-Item -LiteralPath $legacyTarget -Recurse -Force
    Write-Host ("Removed old mod folder: {0}" -f $legacyTarget)
}

if ($UpdateModsConfig) {
    $cfg = Join-Path $env:USERPROFILE 'AppData\LocalLow\Ludeon Studios\RimWorld by Ludeon Studios\Config\ModsConfig.xml'
    if (-not (Test-Path -LiteralPath $cfg)) {
        throw "ModsConfig.xml not found: $cfg"
    }
    Copy-Item -LiteralPath $cfg -Destination ($cfg + '.bak-twaiks') -Force
    $lines = [System.IO.File]::ReadAllLines($cfg)
    $kept = New-Object 'System.Collections.Generic.List[string]'
    $removedLegacy = $false
    foreach ($line in $lines) {
        $trim = $line.Trim()
        if ($trim -eq ('<li>' + $legacyPackageId + '</li>')) {
            $removedLegacy = $true
            continue
        }
        if ($trim -eq ('<li>' + $packageId + '</li>')) {
            continue
        }
        $kept.Add($line)
    }
    $out = New-Object 'System.Collections.Generic.List[string]'
    $inserted = $false
    foreach ($line in $kept) {
        $trim = $line.Trim()
        if (-not $inserted -and $trim -eq '<li>pacas.nobility.expanded</li>') {
            $out.Add($line)
            $out.Add('    <li>' + $packageId + '</li>')
            $inserted = $true
            continue
        }
        if (-not $inserted -and $trim -eq '</activeMods>') {
            $out.Add('    <li>' + $packageId + '</li>')
            $inserted = $true
        }
        $out.Add($line)
    }
    [System.IO.File]::WriteAllLines($cfg, $out.ToArray(), (New-Object System.Text.UTF8Encoding($false)))
    Write-Host ("ModsConfig.xml: {0} '{1}', {2} '{3}' (backup: {4}.bak-twaiks)" -f
        ($(if ($inserted) { 'added' } else { 'kept' })), $packageId,
        ($(if ($removedLegacy) { 'removed' } else { 'absent' })), $legacyPackageId, $cfg)
}
