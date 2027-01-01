# Builds the three TwaiKs assemblies with the Roslyn compiler that ships inside the
# installed .NET SDK, against the installed RimWorld 1.7 build. Run it from Tools/.
#
#   TwaiKs.Core.dll      always loaded; no references to optional mods
#   TwaiKs.Nobility.dll  loads only when HMC Nobility Expanded is active
#   TwaiKs.MassGrave.dll loads only when Core SK (HMC Hardcore SK) is active; it
#                        patches by name, so it needs no reference to MassGraves.dll
#   TwaiKs.MineSand.dll  loads only when Core SK is active (sand for the extractors)
#   TwaiKs.NoInfestation.dll  loads only when Core SK is active (no bugs from them)
#   TwaiKs.NoDarkness.dll loads only when Darkest Night SK is active (no darkness
#                        incident); it patches IncidentWorker by name, so it needs no
#                        reference to Darkest_SK.dll
#   TwaiKs.CoolerThermostat.dll loads only when Core SK is active (air conditioners
#                        heat after Temperature control V); it patches Building_Cooler
#                        of the game itself, so it needs no reference to Core_SK.dll
#   TwaiKs.ShuttleSkins.dll loads only when Odyssey is active (the passenger shuttle
#                        gets a menu of alternative looks); it is a plain ThingComp
#                        plus CompProperties, referenced by class name from the gated
#                        XML patch, so it needs neither Harmony nor TwaiKs.Core
#   TwaiKs.KnockoutShell.dll loads only with Combat Extended and Core SK (the 155mm
#                        sleeping-gas shell); it is a DamageWorker referenced by class
#                        name from the damage type of the gated XML patch, so it needs
#                        neither Harmony nor CombatExtended.dll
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
$outMineSand = Join-Path $ProjectRoot 'Features\MineSand\Assemblies\TwaiKs.MineSand.dll'
$outNoInfestation = Join-Path $ProjectRoot 'Features\MineInfestation\Assemblies\TwaiKs.NoInfestation.dll'
$outNoDarkness = Join-Path $ProjectRoot 'Features\NoDarkness\Assemblies\TwaiKs.NoDarkness.dll'
$outCooler = Join-Path $ProjectRoot 'Features\CoolerThermostat\Assemblies\TwaiKs.CoolerThermostat.dll'
$outShuttleSkins = Join-Path $ProjectRoot 'Features\ShuttleSkins\Assemblies\TwaiKs.ShuttleSkins.dll'
$outKnockout = Join-Path $ProjectRoot 'Features\CEKnockoutShell\Assemblies\TwaiKs.KnockoutShell.dll'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outCore) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outFeature) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outMassGrave) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outMineSand) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outNoInfestation) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outNoDarkness) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outCooler) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outShuttleSkins) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $outKnockout) | Out-Null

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

# Same rule for the two Core SK extractor features: the extractor classes and
# SK.CompAutoExtractorLimit are found by name at startup, so Core_SK.dll and
# Core_SK_MasakiModule.dll stay out of the reference set.
$mineSandSources = Get-ChildItem (Join-Path $ProjectRoot 'Source\minesand') -Filter '*.cs' | Select-Object -ExpandProperty FullName
Invoke-Csc $outMineSand ($gameRefs + @($outCore, $harmonyDll)) $mineSandSources

$noInfestationSources = Get-ChildItem (Join-Path $ProjectRoot 'Source\noinfestation') -Filter '*.cs' | Select-Object -ExpandProperty FullName
Invoke-Csc $outNoInfestation ($gameRefs + @($outCore, $harmonyDll)) $noInfestationSources

# Same rule for the darkness event of Darkest Night SK: the incident worker is
# found by name at startup, so Darkest_SK.dll stays out of the reference set.
$noDarknessSources = Get-ChildItem (Join-Path $ProjectRoot 'Source\nodarkness') -Filter '*.cs' | Select-Object -ExpandProperty FullName
Invoke-Csc $outNoDarkness ($gameRefs + @($outCore, $harmonyDll)) $noDarknessSources

# Same rule for the cooler thermostat: the research project and Building_Cooler are
# found in the game's own assembly and by defName at startup, so Core_SK.dll stays out
# of the reference set.
$coolerSources = Get-ChildItem (Join-Path $ProjectRoot 'Source\coolerthermostat') -Filter '*.cs' | Select-Object -ExpandProperty FullName
Invoke-Csc $outCooler ($gameRefs + @($outCore, $harmonyDll)) $coolerSources

# The shuttle skin assembly is only a ThingComp with its CompProperties and one
# gizmo; the gated XML patch points at both classes by name. No Harmony patch and
# no optional-mod reference is involved, so the game references are enough.
$shuttleSkinSources = Get-ChildItem (Join-Path $ProjectRoot 'Source\shuttleskins') -Filter '*.cs' | Select-Object -ExpandProperty FullName
Invoke-Csc $outShuttleSkins $gameRefs $shuttleSkinSources

# The sleeping-gas shell assembly is one DamageWorker: the damage type of the gated
# XML patch points at it by class name, so the game references are enough. Combat
# Extended stays out of the reference set on purpose - the worker touches no CE type.
$knockoutSources = Get-ChildItem (Join-Path $ProjectRoot 'Source\ceknockout') -Filter '*.cs' | Select-Object -ExpandProperty FullName
Invoke-Csc $outKnockout $gameRefs $knockoutSources

Write-Host ("Built: {0} ({1} bytes)" -f $outCore, (Get-Item -LiteralPath $outCore).Length)
Write-Host ("Built: {0} ({1} bytes)" -f $outFeature, (Get-Item -LiteralPath $outFeature).Length)
Write-Host ("Built: {0} ({1} bytes)" -f $outMassGrave, (Get-Item -LiteralPath $outMassGrave).Length)
Write-Host ("Built: {0} ({1} bytes)" -f $outMineSand, (Get-Item -LiteralPath $outMineSand).Length)
Write-Host ("Built: {0} ({1} bytes)" -f $outNoInfestation, (Get-Item -LiteralPath $outNoInfestation).Length)
Write-Host ("Built: {0} ({1} bytes)" -f $outNoDarkness, (Get-Item -LiteralPath $outNoDarkness).Length)
Write-Host ("Built: {0} ({1} bytes)" -f $outCooler, (Get-Item -LiteralPath $outCooler).Length)
Write-Host ("Built: {0} ({1} bytes)" -f $outShuttleSkins, (Get-Item -LiteralPath $outShuttleSkins).Length)
Write-Host ("Built: {0} ({1} bytes)" -f $outKnockout, (Get-Item -LiteralPath $outKnockout).Length)
