# Builds the three TwaiKs assemblies with the Roslyn compiler that ships inside the
# installed .NET SDK, against the installed RimWorld 1.7 build. Run it from Tools/.
#
#   TwaiKs.Core.dll      always loaded; no references to optional mods
#   TwaiKs.Nobility.dll  loads only when HMC Nobility Expanded is active
#   TwaiKs.MassGrave.dll loads only when Core SK (HMC Hardcore SK) is active; it
#                        patches by name, so it needs no reference to MassGraves.dll
#
# HMC Nobility Expanded (the base mod) is only a compile-time reference. By default
# the script looks for it in ..\mod\1.6\Assemblies\HMC_NobilityExpanded.dll (the
# development tree, next to the repository); pass -BaseModPath to use another copy.
#
# RimWorld 1.7 runs on .NET 10 (Waylith CLR), so the game folder is used as the
# reference set instead of a classic .NET Framework targeting pack.
param(
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\RimWorld',
    [string]$ProjectRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$BaseModPath = ''
)

$ErrorActionPreference = 'Stop'

if (-not $BaseModPath) {
    $BaseModPath = Join-Path (Split-Path -Parent $ProjectRoot) 'mod\1.6\Assemblies\HMC_NobilityExpanded.dll'
}

$csc = Get-ChildItem 'C:\Program Files\dotnet\sdk\*\Roslyn\bincore\csc.dll' -ErrorAction SilentlyContinue |
    Sort-Object FullName -Descending |
    Select-Object -First 1
if (-not $csc) { throw 'csc.dll not found in C:\Program Files\dotnet\sdk' }

$baseModDll = $BaseModPath
$harmonyDll = Join-Path $GamePath 'Mods\Harmony\Assemblies\0Harmony.dll'
$gameDll = Join-Path $GamePath 'Assembly-CSharp.dll'
$unityDll = Join-Path $GamePath 'UnityStubs.dll'
foreach ($required in @($baseModDll, $harmonyDll, $gameDll, $unityDll)) {
    if (-not (Test-Path -LiteralPath $required)) { throw "Missing reference: $required" }
}

$bcl = @(
    'System.Runtime.dll',
    'System.Private.CoreLib.dll',
    'mscorlib.dll',
    'netstandard.dll',
    'System.Collections.dll',
    'System.Core.dll',
    'System.Linq.dll',
    'System.Runtime.Extensions.dll',
    'System.Xml.ReaderWriter.dll',
    'System.Private.Xml.dll',
    'System.Xml.dll',
    'System.Threading.dll',
    'System.Threading.Thread.dll',
    'System.ObjectModel.dll'
) | ForEach-Object { Join-Path $GamePath $_ } |
    Where-Object { Test-Path -LiteralPath $_ }

$gameRefs = @($gameDll, $unityDll) + $bcl

$outCore = Join-Path $ProjectRoot 'Assemblies\TwaiKs.Core.dll'
$outFeature = Join-Path $ProjectRoot 'Features\NobilityExpanded\Assemblies\TwaiKs.Nobility.dll'
$outMassGrave = Join-Path $ProjectRoot 'Features\MassGrave\Assemblies\TwaiKs.MassGrave.dll'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outCore) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outFeature) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outMassGrave) | Out-Null

function Invoke-Csc([string]$out, [string[]]$refs, [string[]]$sources) {
    $refArgs = $refs | ForEach-Object { '-r:' + $_ }
    & dotnet exec $csc.FullName -nologo -target:library -optimize+ -langversion:latest -nostdlib+ -out:$out $refArgs $sources
    if ($LASTEXITCODE -ne 0) { throw "csc failed with exit code $LASTEXITCODE for $out" }
}

$coreSources = Get-ChildItem (Join-Path $ProjectRoot 'Source\core') -Filter '*.cs' | Select-Object -ExpandProperty FullName
Invoke-Csc $outCore $gameRefs $coreSources

$featureSources = Get-ChildItem (Join-Path $ProjectRoot 'Source\nobility') -Filter '*.cs' | Select-Object -ExpandProperty FullName
Invoke-Csc $outFeature ($gameRefs + @($outCore, $baseModDll, $harmonyDll)) $featureSources

# Harmony only: the feature assembly patches mass graves by name, so neither
# MassGraves.dll nor Core_SK.dll is a compile-time reference.
$massGraveSources = Get-ChildItem (Join-Path $ProjectRoot 'Source\massgrave') -Filter '*.cs' | Select-Object -ExpandProperty FullName
Invoke-Csc $outMassGrave ($gameRefs + @($outCore, $harmonyDll)) $massGraveSources

Write-Host ("Built: {0} ({1} bytes)" -f $outCore, (Get-Item -LiteralPath $outCore).Length)
Write-Host ("Built: {0} ({1} bytes)" -f $outFeature, (Get-Item -LiteralPath $outFeature).Length)
Write-Host ("Built: {0} ({1} bytes)" -f $outMassGrave, (Get-Item -LiteralPath $outMassGrave).Length)
