"""Simulates the TwaiKs patch pipeline against the pristine original mod.

Scenarios:
  enabled  - the feature switch is on: removals run, the new permits appear;
  disabled - the switch is off: the gate skips every operation, so the mod does
             not touch a single def;
  no-base  - HMC Nobility Expanded is not active: its LoadFolders entry is not
             loaded, so none of the feature files exist at all.
"""
import glob
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)          # the mod root, which is also the repository root
ROOT = os.path.dirname(MOD)          # the project folder, with mod/ next to the repository
SRC = MOD + r"\Source"
ORIG = (os.environ.get("TWAIKS_ORIG")
        or r"C:\Users\twai\Downloads\HMC.Nobility.Expanded (1)\HMC Nobility Expanded")

GATE_CLASS = "TwaiKs.PatchOperationFeatureGate"
EXT_CLASS = "TwaiKs.Nobility.ApparelSetExtension"
WORKER = "TwaiKs.Nobility.RoyalTitlePermitWorker_ChooseApparelSet"
SANGUOPHAGE_WORKER = "TwaiKs.Nobility.RoyalTitlePermitWorker_GrantSanguophage"
THRALL_WORKER = "TwaiKs.Nobility.RoyalTitlePermitWorker_DropVampireThralls"
THRALL_EXT_CLASS = "TwaiKs.Nobility.ThrallPermitExtension"
THRALL_HEDIFF = "TwaiKs_VampireThrallHypnosis"
THRALL_CONTAINS_KEY = "TwaiKsThrallsContains"
HYPNOSIS_WORKER = "TwaiKs.Nobility.RoyalTitlePermitWorker_SanguophageHypnosis"
HYPNOSIS_EXT_CLASS = "TwaiKs.Nobility.HypnosisPermitExtension"
HYPNOSIS_HEDIFF = "TwaiKs_CombatHypnosis"
HYPNOSIS_THOUGHT = "TwaiKs_CombatHypnosisThought"
HYPNOSIS_CONTAINS_KEY = "TwaiKsHypnosisContains"
# The autodoc capsule: a spawn-only cryptosleep casket with our ticking class and
# the permit that drops it. Requirements are copied from the medicine/food order.
AUTODOC_WORKER = "TwaiKs.Nobility.RoyalTitlePermitWorker_DropAutodoc"
AUTODOC_BUILDING = "TwaiKsAutodoc"
AUTODOC_BUILDING_CLASS = "TwaiKs.Nobility.Building_Autodoc"
AUTODOC_CONTAINS_KEY = "TwaiKsAutodocContains"
AUTODOC_VALUES = ("Knight", "1", "14", "7", "0", "10")
# The imperial cybernetic clinic: a medical shuttle and a permit that picks a
# standard body part, cures every disease and fits the matching bionic part.
CYBER_WORKER = "TwaiKs.Nobility.RoyalTitlePermitWorker_CyberClinic"
CYBER_SHUTTLE = "TwaiKsImperialCyberShuttle"
CYBER_SHUTTLE_CLASS = "TwaiKs.Nobility.Building_ImperialCyberShuttle"
CYBER_CONTAINS_KEY = "TwaiKsCyberClinicContains"
CYBER_VALUES = ("Count", "4", "45", "10", "1", "3")
# The base prosthetic drop of the same category shares the 4-point price.
CYBER_PROSTHETIC = "CyberneticProsthetic"
CYBER_PROSTHETIC_COST = "4"
# The shuttle wears the Trauma Team skin of the passenger shuttle and flies in and
# out with the vanilla skyfaller animation (the art is the "east" view, 5:3).
CYBER_INCOMING_SKYFALLER = "TwaiKsCyberShuttleIncoming"
CYBER_LEAVING_SKYFALLER = "TwaiKsCyberShuttleLeaving"
CYBER_SKYFALLER_CLASS = "TwaiKs.Nobility.Skyfaller_ImperialCyberShuttle"
CYBER_TEXTURE_PATH = "Things/Building/TwaiKsCyberShuttle/CyberShuttle"
CYBER_TEXTURE_FOLDER = "Features/NobilityExpanded/Textures/Things/Building/TwaiKsCyberShuttle"
CYBER_TEXTURE_FILE = "CyberShuttle.png"
SANGUOPHAGE_CATEGORY = "Sanguophages"
RANK_REQUIREMENT_CLASS = "TwaiKs.Nobility.SanguophageRankRequirement"
SANGUOPHAGE_MAIN_TAB = "TwaiKs.Nobility.MainTabWindow_SanguophageApproval"
SANGUOPHAGE_BUTTON_ICON = "UI/Icons/Genes/Gene_Bloodfeeder"
# Ideology sub-folder: the sanguophages' sacrifice
SANGUOPHAGE_RITUAL_PRECEPT = "TwaiKsPrecept_SanguophageSacrifice"
SANGUOPHAGE_RITUAL_PATTERN = "TwaiKsPattern_SanguophageSacrifice"
SANGUOPHAGE_RITUAL_BEHAVIOR = "TwaiKsRitualBehavior_SanguophageSacrifice"
SANGUOPHAGE_RITUAL_OUTCOME = "TwaiKsRitualOutcome_SanguophageSacrifice"
SANGUOPHAGE_RITUAL_WORKER = "TwaiKs.Nobility.RitualOutcomeEffectWorker_SanguophageSacrifice"
# Core patch: the one-off village and its site
VILLAGE_FACTION = "TwaiKsVillage"
VILLAGE_SITE = "TwaiKsVillageSite"
# (defName, minPoints, order) of the approval scale
SANGUOPHAGE_RANKS = (
    ("TwaiKsSanguophageInitiate", "1", "0"),
    ("TwaiKsSanguophageFollower", "20", "1"),
    ("TwaiKsSanguophageOneOfUs", "50", "2"),
)
FEATURE_ID = "nobility"
# feature folder -> feature id; every gated patch must name the id of its folder
FEATURE_FOLDERS = {
    "Features/NobilityExpanded": "nobility",
    "Features/Nightgrass": "nightgrass",
    "Features/Willowgill": "willowgill",
    "Features/RivenPlywood": "rivenplywood",
    "Features/CEAirburst": "ceairburst",
    "Features/CECluster": "cecluster",
    "Features/CEKnockoutShell": "ceknockout",
    "Features/MineSand": "minesand",
    "Features/NoDarkness": "nodarkness",
    "Features/VilePetrochemical": "vilepetrochemical",
    "Features/ShuttleSkins": "shuttleskins",
}
NIGHTGRASS_FOLDER = "Features/Nightgrass"
NIGHTGRASS_PATCH = "10_Nightgrass.xml"
NIGHTGRASS_FEATURE_ID = "nightgrass"
NIGHTGRASS_PLANT = "Plant_Nightgrass"
NIGHTGRASS_THING = "Hay"
NIGHTGRASS_YIELD = "3"
NIGHTGRASS_MIN_GROWTH = "0.51"
# Third feature: mass graves (Core SK). Harmony only, so the folder holds just an
# assembly; it patches CompRottable and SteadyEnvironmentEffects, not XML.
MASSGRAVE_FOLDER = "Features/MassGrave"
MASSGRAVE_FEATURE_ID = "massgrave"
MASSGRAVE_DLL = "TwaiKs.MassGrave.dll"
MASSGRAVE_REQUIRE = "skyarkhangel.HSK"
# Eighth feature: sand for the Core SK mine extractors. The switch lives in the comp
# TwaiKs.MineSand.CompMineExtractorSand (assembly inside the gated folder); the XML
# patch only appends that comp to the comps of Extractor and RareExtractor.
MINE_SAND_FOLDER = "Features/MineSand"
MINE_SAND_PATCH = "10_MineSand.xml"
MINE_SAND_FEATURE_ID = "minesand"
MINE_SAND_COMP = "TwaiKs.MineSand.CompMineExtractorSand"
MINE_SAND_DEFS = ("Extractor", "RareExtractor")
MINE_SAND_DLL = "TwaiKs.MineSand.dll"
# Ninth feature: the electric mine extractors stop provoking insect infestations
# (Harmony only: CompCreatesInfestations.CanCreateInfestationNow answers false).
NOINFEST_FOLDER = "Features/MineInfestation"
NOINFEST_FEATURE_ID = "noinfestation"
NOINFEST_DLL = "TwaiKs.NoInfestation.dll"
# Tenth feature: the darkness event of Darkest Night SK (the mod HSK ships). The
# IncidentDef stays in place and only loses its baseChance (0 is how Core SK itself
# silences RaidEnemyDesperate), and the assembly then refuses the worker at
# IncidentWorker.CanFireNow. The Anomaly darkness is a different event: untouched.
NODARK_FOLDER = "Features/NoDarkness"
NODARK_PATCH = "10_NoDarkness.xml"
NODARK_FEATURE_ID = "nodarkness"
NODARK_PACKAGE = "skyarkhangel.darkestnight"
NODARK_DLL = "TwaiKs.NoDarkness.dll"
NODARK_INCIDENT = "Darkness"
NODARK_WORKER = "Darkest_SK.IncidentWorker_BlackVoid"
NODARK_BASE_CHANCE = "3.5"
# Eleventh feature: the petrochemical refineries of Vile's Materials Science.
# Rimefeller's CompRefinery fills its buffer with ConsumeRate/60 chemfuel per
# tick and spends the whole buffer on one batch, so a unit costs
# BufferSize/StackSize: the high-modulus fibers are 120/2 = 60 chemfuel, while
# the base chemicals of the same family (ethylene, coke, butadiene, xylene,
# benzene, propylene) are 50/20 = 2.5. The feature puts the fibers on the very
# same 20 per 50 and gives the eight refineries that mod renames their Russian
# names - the vanilla ones still say "napalm refiner", "neutroamine refiner".
VILE_PETRO_FOLDER = "Features/VilePetrochemical"
VILE_PETRO_PATCH = "10_HMFibers.xml"
VILE_PETRO_FEATURE_ID = "vilepetrochemical"
VILE_MS_PACKAGE = "vitech.materialsscience"
VILE_RIMEFELLER_PACKAGE = "Dubwise.Rimefeller"
VILE_HM_REFINER = "SynthreadRefiner"
VILE_HM_PRODUCT = "HMFibers"
VILE_FIBER_STACK = "20"
VILE_FIBER_BUFFER = "50"
VILE_FIBER_COST = 2.5
VILE_BASE_REFINERS = ("PolymerRefiner", "NapalmRefiner", "NeutroamineRefiner",
                      "ParaffinRefiner", "SulphateRefiner", "SyntheticAmmoniaRefiner")
# Twelfth feature: the cooler thermostat. Harmony only (Building_Cooler.TickRare of the
# game itself plus one line appended to the description of the research), so the folder
# holds just an assembly and is gated by Core SK, which defines the project.
# Thirteenth feature: alternative looks of the Odyssey passenger shuttle. The look is
# the engine's own style mechanism, not a second shuttle def: the patch adds three
# ThingStyleDefs with their StyleCategoryDef and appends CompProperties_Styleable (the
# comp behind Thing.StyleDef, also what writes the pick to the save) plus our
# CompProperties_ShuttleSkin to the shuttle def. The art of the two source mods is
# copied into the gated folder at build time.
SHUTTLE_SKIN_FOLDER = "Features/ShuttleSkins"
SHUTTLE_SKIN_PATCH = "10_ShuttleSkins.xml"
SHUTTLE_SKIN_FEATURE_ID = "shuttleskins"
SHUTTLE_SKIN_PACKAGE = "Ludeon.RimWorld.Odyssey"
# The registry of the core assembly lists package ids in lower case, the way the
# game compares them; LoadFolders keeps the casing Ludeon documents.
SHUTTLE_SKIN_REQUIRE = "ludeon.rimworld.odyssey"
SHUTTLE_SKIN_DEF = "PassengerShuttle"
SHUTTLE_SKIN_COMP = "TwaiKs.ShuttleSkins.CompProperties_ShuttleSkin"
SHUTTLE_SKIN_DLL = "TwaiKs.ShuttleSkins.dll"
SHUTTLE_SKIN_CATEGORY = "TwaiKsShuttleSkins"
SHUTTLE_SKIN_TEX_ROOT = "Things/Building/TwaiKsShuttle"
SHUTTLE_SKIN_KEYS_EXPECTED = {"TwaiKsShuttleSkin", "TwaiKsShuttleSkinDesc",
                              "TwaiKsShuttleSkinVanilla"}
# defName -> (folder, texture file, Russian label, drawSize, silhouette of the
# south texture, silhouette of the east one). The silhouettes are the opaque part of
# the source art measured once (bbox of alpha > 128 as a fraction of the canvas), the
# same numbers the generator's drawSize is derived from: drawSize does not have to
# stay inside the DLC box, the visible picture does.
SHUTTLE_SKINS = {
    "TwaiKsShuttleSkinVertibird": ("Vertibird", "Vertibird", "пассажирский шаттл (вертибёрд)",
                                   (5.4, 5.4), (1.000, 0.820), (0.863, 0.777)),
    "TwaiKsShuttleSkinVertihawk": ("Vertihawk", "Vertihawk", "пассажирский шаттл (вертихок)",
                                   (6.37, 6.37), (0.848, 0.789), (0.837, 0.687)),
    "TwaiKsShuttleSkinTraumaTeam": ("TraumaTeam", "TT_Shuttle",
                                    "пассажирский шаттл (Trauma Team)",
                                    (3.0, 5.0), (1.000, 0.898), (0.947, 0.914)),
}
# The vanilla shuttle draws its own footprint: 3x5 cells. A near-square silhouette (both
# vertibird aircraft) cannot fill that rectangle without being stretched, so the skins are
# checked against the LENGTH of the pad instead: the visible craft has to cover most of it
# (4.2 of 5 cells) and may overhang the 3-cell sides with its rotor disc, but never past
# 6 cells, which would be a sprite twice the pad.
SHUTTLE_SKIN_VANILLA_BOX = (3.0, 5.0)
SHUTTLE_SKIN_MIN_VISIBLE_LENGTH = 4.2
SHUTTLE_SKIN_MAX_VISIBLE_SIDE = 6.0
ODYSSEY_BUILDINGS = (r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
                     r"\Data\Odyssey\Defs\ThingDefs_Buildings\Buildings_Misc.xml")
COOLER_FOLDER = "Features/CoolerThermostat"
COOLER_FEATURE_ID = "coolerthermostat"
COOLER_DLL = "TwaiKs.CoolerThermostat.dll"
COOLER_RESEARCH = "Temperature_control_C3"
COOLER_LINE_KEY = "TwaiKs_CoolerThermostat_ResearchLine"
VILE_REFINERY_RU = (
    ("PolymerRefiner", "переработчик этилена"),
    ("NapalmRefiner", "переработчик нефтяного кокса"),
    ("NeutroamineRefiner", "переработчик бутадиена"),
    ("ParaffinRefiner", "переработчик ксилола"),
    ("SulphateRefiner", "переработчик бензола"),
    ("SyntheticAmmoniaRefiner", "переработчик пропилена"),
    ("HyperweaveRefiner", "переработчик полимерных волокон"),
    ("SynthreadRefiner", "переработчик высокомодульных волокон"),
)
RIMEFELLER_RU_REFINERS = (r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
                          r"\Mods\Rimefeller_SK\Languages\Russian\DefInjected"
                          r"\ThingDef\BuildingsB_Refining.xml")
DARKEST_INCIDENTS = (r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
                     r"\Mods\DarkestNight_SK\Defs\IncidentDefs\Incidents_Darkest.xml")
HSK_MINE_DEFS = (r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
                 r"\Mods\Core_SK\Defs\ThingDefs_Buildings\Buildings_Production_Resources.xml")
# Fourth feature: willowgill (Odyssey mushroom) drops willow logs; the log itself
# is defined by Vile's Wood You Please, so the folder is gated by both.
WILLOWGILL_FOLDER = "Features/Willowgill"
WILLOWGILL_PATCH = "10_Willowgill.xml"
WILLOWGILL_FEATURE_ID = "willowgill"
WILLOWGILL_PLANT = "Plant_Willowgill"
WILLOWGILL_THING = "WillowLog"
WILLOW_TREE = "Plant_TreeWillow"
WYP_PACKAGE = "ViTech.HCSKWood"
WYP_RECIPES = (r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
               r"\Mods\Vile's Wood You Please\Defs\RecipesLumber.xml")
# Vile's own patch of the Rimefeller refineries: the pristine "before" state of
# the high-modulus fiber ratio, which the game export may already have overwritten
# with our values once the mod is deployed.
VILE_MATERIALS_PATCH = (r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
                        r"\Mods\Vile's Materials Science\Common\Patches\Petrochemical_Patch.xml")
UNIFIED_XML = (r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
               r"\Mods\Unified.xml")
# Fifth feature: riven boards -> plywood, cloned from the mod's own recipes.
RIVEN_FOLDER = "Features/RivenPlywood"
RIVEN_PATCH = "10_RivenPlywood.xml"
RIVEN_FEATURE_ID = "rivenplywood"
RIVEN_THING = "WoodLog"
PLYWOOD_THING = "WoodPlank"
PLYWOOD_CLONES = {
    "SawPlanks_Plywood_Planks": "TwaiKsSawPlywoodFromRivenBoards",
    "MillPlanks_Plywood_Planks": "TwaiKsMillPlywoodFromRivenBoards",
}
# Sixth feature: Combat Extended airburst shells. Their fuses burst high above
# the target (12 cells for the 155mm, 8 for the 81/120mm mortars), and a shard
# leaving such a point only crosses the column under it when it is nearly
# vertical - the centre is safe while the rim is shredded. Core SK also drops
# the 155mm cone, which sends the shards almost horizontally. The feature bursts
# the shells at 2.5 cells with a downward cone.
AIRBURST_FOLDER = "Features/CEAirburst"
AIRBURST_PATCH = "10_CEAirburst.xml"
AIRBURST_FEATURE_ID = "ceairburst"
CE_PACKAGE = "CETeam.CombatExtended"
CE_MOD = (r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
          r"\Mods\CombatExtended\Defs\Ammo\Shell")
# (defName, CE file, burst height we set, cone we set, CE's own height, CE's cone)
AIRBURST_SHELLS = (
    ("Bullet_155mmHowitzerShell_HE_HFuzed", CE_MOD + r"\155mmHowitzer.xml",
     "2.5", "-90~-10", "12", "-90~-40"),
    ("Bullet_81mmMortarShell_HE_HFuzed", CE_MOD + r"\81mmMortar.xml",
     "2.5", "-90~-20", "8", "-90~-48"),
    ("Bullet_120mmMortarShell_HE_HFuzed", CE_MOD + r"\120mmMortar.xml",
     "2.5", "-90~-20", "8", "-90~-48"),
)
# Seventh feature: our own 155mm cluster shell. CE itself has every part (the
# height fuse, the fragments comp, even an explosive Fragment_Bomblet), but Core
# SK deletes the bomblet def, so the feature defines its own. The shell is a
# child of CE's Base155mmHowitzerShell, which is what gives it the in-flight
# ambient loop and the 60-ticks-before-impact arrival sound for free; only
# soundExplode points at a SoundDef of ours, and its clip ships in the gated
# folder. The recipe copies the airburst one as Core SK patches it.
CLUSTER_FOLDER = "Features/CECluster"
CLUSTER_PATCH = "10_CECluster.xml"
CLUSTER_FEATURE_ID = "cecluster"
HSK_PACKAGE = "skyarkhangel.HSK"
CLUSTER_SET = "AmmoSet_155mmHowitzerShell"
CLUSTER_AMMO = "Ammo_155mmHowitzerShell_Cluster"
CLUSTER_PROJECTILE = "Bullet_155mmHowitzerShell_Cluster"
# ThingDef names may not end with a digit: the game rejects them outright.
CLUSTER_BOMBLET = "TwaiKs_ClusterBomblet"
# The reload menu of a turret is built per AmmoCategoryDef, so the cluster shell
# needs a category of its own; on GrenadeHE it never shows up as its own row.
CLUSTER_AMMO_CLASS = "TwaiKsClusterHE"
CLUSTER_SOUND = "TwaiKs_Cluster155_Explode"
CLUSTER_SOUND_FOLDER = "Weapon/Artillery/TwaiKsCluster155"
CLUSTER_RECIPE = "MakeAmmo_155mmHowitzerShell_Cluster"
CLUSTER_BOMBLETS = "26"
CLUSTER_BURST_HEIGHT = "5"
CLUSTER_ANGLE = "-90~-40"
CE_AMMO_DIR = (r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
               r"\Mods\CombatExtended\Defs\Ammo")
CE_155_FILE = CE_AMMO_DIR + r"\Shell\155mmHowitzer.xml"
CE_AMMO_BASES = CE_AMMO_DIR + r"\AmmoBases.xml"
CLUSTER_SOUNDS_DIR = MOD + r"\Features\CECluster\Sounds\Weapon\Artillery\TwaiKsCluster155"
# Fourteenth feature: a 155mm sleeping-gas shell. A plain CE howitzer shell whose
# damage type applies our non-lethal knockout hediff to everyone in a six-cell
# blast at once; the DamageWorker (assembly in the gated folder) skips pawns sealed
# in a complete vacuum suit, that is VacuumResistance 1.
KNOCKOUT_FOLDER = "Features/CEKnockoutShell"
KNOCKOUT_PATCH = "10_CEKnockout.xml"
KNOCKOUT_FEATURE_ID = "ceknockout"
KNOCKOUT_DLL = "TwaiKs.KnockoutShell.dll"
KNOCKOUT_WORKER = "TwaiKs.KnockoutShell.DamageWorker_SleepGas"
KNOCKOUT_DAMAGE = "TwaiKs_KnockoutGas"
KNOCKOUT_AMMO = "Ammo_155mmHowitzerShell_Sleep"
KNOCKOUT_PROJECTILE = "Bullet_155mmHowitzerShell_Sleep"
KNOCKOUT_AMMO_CLASS = "TwaiKsSleepGas"
KNOCKOUT_SET = "AmmoSet_155mmHowitzerShell"
KNOCKOUT_RADIUS = "6"
KNOCKOUT_SEVERITY = "27"
KNOCKOUT_PRICE = 100
KNOCKOUT_TRADE_TAG = "TwaiKs_SleepGas"
KNOCKOUT_TRADERS = (
    "Base_Outlander_Standard",
    "Visitor_Outlander_Standard",
    "Caravan_Outlander_CombatSupplier",
    "Caravan_Outlander_Exotic",
    "Orbital_CombatSupplier",
    "Orbital_Exotic",
    "Orbital_Rimatomics",
    "Base_Empire_Standard",
    "Empire_Caravan_TraderGeneral",
)
KNOCKOUT_SOURCE = SRC + r"\ceknockout\KnockoutShellFeature.cs"
ODYSSEY_PLANTS = (r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
                  r"\Data\Odyssey\Defs\ThingDefs_Plants\Plants_Wild.xml")
SEEDS_CONTAINS_KEY = "HMCSeedsContainsAll"
PACKAGE_ID = "twai.tweaks"
BASE_MOD = "pacas.nobility.expanded"

REMOVALS = [
    "WorkerPermitSmallTitle", "SimpleApparelPermitSmallTitle",
    "SmithOutfitDrop", "FarmerOutfitDrop", "ChefOutfitDrop", "MedicOutfitDrop",
    "MinerOutfitDrop", "ConstructorOutfitDrop", "SimpleOutfitDrop", "SlaveOutfitDrop",
    "RoyalOutfitDrop", "PsychicOutfitDrop", "HazmatOutfitDrop",
    "SeedsGrainsDrop", "SeedsVegesDrop", "SeedsShroomsDrop", "SeedsLuxDrop",
    "SeedsAddictiveDrop", "SeedsClothDrop", "SeedsHealDrop", "SeedsUtilDrop",
    "SeedsTreeDrop", "SeedsFruitDrop",
    "BabyClothesDrop",
    "BowDrop", "BowDropPlus", "PistolDrop", "PistolDropPlus",
    "SMGDrop", "SMGDropPlus", "ShotgunDrop", "ShotgunDropPlus",
    "RifleDrop", "RifleDropPlus", "SniperRifleDrop", "SniperRifleDropPlus",
    "MGDrop", "MGDropPlus", "LauncherDrop", "LauncherDropPlus",
    "BlasterDrop", "LasersDrop", "PlasmerDrop", "ChargeRailDrop",
]

# permit -> (weapon options, title, points, interval, honor, card override)
WEAPON_PERMITS = {
    "RangedEntertainmentDrop": (25, "Acolyte", "1", "8", "4", "HMCWeaponsEntertainmentContains"),
    "RangedHuntingDrop": (37, "Knight", "1", "16", "7", "HMCWeaponsHuntingContains"),
    "RangedWarDrop": (90, "Baron", "2", "30", "10", "HMCWeaponsWarContains"),
    "RangedFuturisticDrop": (26, "Count", "5", "75", "22", "HMCWeaponsFuturisticContains"),
}

# permit -> (category, row, parent, title, points, interval, honor, options, card override, prerequisite)
MERGED = {
    "TurretsMedievalSetDrop": ("Turrets", "1", "DropOutfitTitle", "Acolyte", "1", "15", "10", 2, "HMCTurretsMedievalContains", None),
    "TurretsStandardSetDrop": ("Turrets", "2", "DropOutfitTitle", "Praetor", "2", "30", "12", 6, "HMCTurretsStandardContains", None),
    "TurretsArtillerySetDrop": ("Turrets", "3", "DropOutfitTitle", "Baron", "4", "45", "14", 5, "HMCTurretsArtilleryContains", None),
    "TurretsAutoSetDrop": ("Turrets", "4", "DropOutfitTitle", "Baron", "4", "45", "20", 4, "HMCTurretsAutoContains", None),
    "TurretsAdvancedSetDrop": ("Turrets", "5", "DropOutfitTitle", "Count", "4", "60", "24", 3, "HMCTurretsAdvancedContains", None),
    "AmmoCivilianSetDrop": ("Ammunition", "1", "DropOutfitTitle", "Acolyte", "1", "30", "2", 20, "HMCAmmoCivilianContains", None),
    "AmmoMilitarySetDrop": ("Ammunition", "2", "DropOutfitTitle", "Knight", "1", "30", "3", 52, "HMCAmmoMilitaryContains", None),
    "AmmoExplosiveSetDrop": ("Ammunition", "3", "DropOutfitTitle", "Legatus", "1", "30", "4", 44, "HMCAmmoExplosiveContains", None),
    "AmmoAdvancedSetDrop": ("Ammunition", "4", "DropOutfitTitle", "Baron", "1", "30", "4", 11, "HMCAmmoAdvancedContains", None),
    "ColonistsSetDrop": ("Colonists", "1", "DropAnimals", "Praetor", "2", "30", "10", 12, "HMCColonistsRegularContains", None),
    "ColonistHighmateSetDrop": ("Colonists", "2", "DropAnimals", "Baron", "2", "30", "10", 2, "HMCColonistHighmateContains", None),
    "PetAnimalDrop": ("Animals", "1", "DropAnimals", "Acolyte", "1", "10", "4", 17, "HMCAnimalsPetsContains", None),
    "AnimalsRegularSetDrop": ("Animals", "2", "DropAnimals", "Acolyte", "2", "25", "4", 47, "HMCAnimalsRegularContains", None),
    "AnimalsEliteSetDrop": ("Animals", "3", "DropAnimals", "Baron", "2", "30", "14", 12, "HMCAnimalsEliteContains", None),
    "MeleeBasicSetDrop": ("Melee", "1", "DropOutfitTitle", "Acolyte", "1", "17", "2", 17, None, None),
    "MeleeAdvancedSetDrop": ("Melee", "2", "DropOutfitTitle", "Legatus", "3", "32", "12", 21, None, "MeleeBasicSetDrop"),
}

# resource permit -> (column, row, title, points, interval, honor, options, card override)
RESOURCE_MERGES = {
    "ResourcesMedicineFoodDrop": ("0", "4", "Acolyte", "1", "14", "7", 18, "HMCResourcesMedicineFoodContains"),
    "ResourcesConstructionDrop": ("1", "4", "Acolyte", "1", "14", "2", 22, "HMCResourcesConstructionContains"),
    "ResourcesTextilesDrop": ("0", "5", "Acolyte", "1", "30", "6", 23, "HMCResourcesTextilesContains"),
    "ResourcesProductionDrop": ("1", "5", "Praetor", "1", "14", "6", 24, "HMCResourcesProductionContains"),
    # precious ores and special metals are one order, priced like the ores
    "ResourcesPreciousDrop": ("1", "2", "Knight", "1", "30", "6", 15, None),
}

MERGED_REMOVALS = [
    # turrets: titles, subcategories and every permit
    "TurretsMannedPermitTitle", "AutoTurretsPermitTitle",
    "TurretsMedievalPermitSmallTitle", "TurretsMachinegunsPermitSmallTitle",
    "MortarsPermitSmallTitle", "RocketsPermitSmallTitle",
    "BallistaDrop", "CatapultDrop", "MG1LightTurretDrop", "MG1HeavyTurretDrop",
    "MG2LightTurretDrop", "MG2HeavyTurretDrop", "AGS17TurretDrop", "AGS30TurretDrop",
    "A81MortarDrop", "A90MortarDrop", "A120MortarDrop", "A155MortarDrop",
    "JavelinTurretDrop", "TOWTurretDrop", "MediumRKDrop", "HeavyRKDrop",
    "LightAutoTurretDrop", "HeavyAutoTurretDrop", "BigLightAutoTurretDrop",
    "BigHeavyAutoTurretDrop", "HighTechLightAutoTurretDrop", "HighTechHeavyAutoTurretDrop",
    # ammunition: subcategories and permits
    "AmmoConventionalPermitSmallTitle", "AmmoFuturisticPermitSmallTitle",
    "PistolAmmoDrop", "ShotgunAmmoDrop", "SmallRifleAmmoDrop", "MediumRifleAmmoDrop",
    "BigRifleAmmoDrop", "GiantRifleAmmoDrop", "GrenadesAmmoDrop", "RocketsAmmoDrop",
    "FuelAmmoDrop", "ShellsAmmoDrop", "ChargedAmmoDrop", "EnergyAmmoDrop",
    # colonists (Biotech highmates included)
    "ColonistShootingDrop", "ColonistMeleeDrop", "ColonistConstructionDrop",
    "ColonistMiningDrop", "ColonistCookingDrop", "ColonistPlantsDrop",
    "ColonistAnimalsDrop", "ColonistCraftingDrop", "ColonistMedicineDrop",
    "ColonistSocialDrop", "ColonistIntellectualDrop", "ColonistArtisticDrop",
    "ColonistRomanceFemaleDrop", "ColonistRomanceMaleDrop",
    # animals: subcategories and every old permit (PetAnimalDrop is rebuilt)
    "FunctionalAnimalsPermitSmallTitle", "SpecialAnimalsPermitSmallTitle",
    "MilkAnimalDrop", "MeatAnimalDrop", "EggAnimalDrop", "WoolAnimalDrop",
    "CaravanAnimalDrop", "BattleAnimalDrop", "ExoticAnimalDrop", "MythicalAnimalDrop",
    # resources merged pairs
    "FoodDrop", "GlitterMedDrop", "WoodDrop", "BlocksDrop", "ClothDrop", "WoolDrop",
    "ChemicalsDrop", "ComponentsDrop",
    # precious ores and special metals, folded into one order
    "SilverDrop", "PreciousMetalsDrop",
    # melee pairs
    "AgileMeleeDrop", "AgileMeleeDropPlus", "SharpMeleeDrop", "SharpMeleeDropPlus",
    "BluntMeleeDrop", "BluntMeleeDropPlus", "HeavyMeleeDrop", "HeavyMeleeDropPlus",
]

# base permit -> {thing: count} after our count patches
COUNT_CHANGES = {
    "SteelDrop": {"Anglesite": "400", "Nickel": "300", "Ilmenite": "200", "Wolframite": "200"},
    "IndustrialMetalsDrop": {"NickelBar": "200", "Cobalt": "200", "AlnicoAlloy": "200",
                             "Tungsten": "100", "Plasteel": "100", "PobediteAlloy": "100",
                             "StelliteAlloy": "100", "NitinolAlloy": "100", "Titanium": "100"},
    "AdvToolDrop": {"Tool_Multitool": "2"},
    "AdvToolDropPlus": {"Tool_Multitool": "2"},
}
# counts our merged precious-ore order must carry (the rest comes from the base
# permits unchanged); Silicon was our own addition to the old special metals
PRECIOUS_COUNTS = {"Silver": "1800", "Gold": "90", "Coldstone": "90", "Silicon": "200",
                   "AlphaPoly": "50", "BetaPoly": "35"
                   }
# the shuttle became a cheap short-cooldown call
SHUTTLE_VALUES = ("CallTransportShuttle", "1", "15")

# turret def -> ammo count it must come with
TURRET_AMMO = {
    "Turret_Mortar": "25",
    "Turret_AGSThirty": "100",
    "Turret_AGLGrenadeLauncher": "100",
    "NavalGunTurretGun": "120",
    "RLGun": "20",
}

# permit -> (title, points, interval, honor, prerequisite, [(thing, stuff)])
BALANCED_ARMOR = {
    "BalancedArmorDrop": ("Viscount", "4", "70", "16", None, [
        ("Helmet_Enviro", "Titanium"),
        ("Armor_Interstellar", "Hyperweave"),
        ("Gloves_Injector", "Hyperweave"),
        ("Boots_Speed", "Hyperweave"),
    ]),
    "BalancedArmorDropPlus": ("Count", "4", "135", "28", "BalancedArmorDrop", [
        ("Helmet_Enviro", "AlphaPoly"),
        ("Armor_Interstellar", "BetaPoly"),
        ("Gloves_Injector", "AlphaPoly"),
        ("Boots_Speed", "AlphaPoly"),
    ]),
}
# every ultra and balanced armor permit costs the same 4 points
ULTRA_ARMOR_PRICE = {"UltraArmorDrop": "4", "UltraArmorDropPlus": "4"}
# the two extra sets of the advanced apparel permit: (thing, stuff, MayRequire)
ADVANCED_APPAREL_SETS = {
    "AdvancedOutfit": [
        ("Apparel_VicScullery", "Flaxcloth", None),
        ("Apparel_BowlerHat", "Flaxcloth", None),
        ("CE_Apparel_Backpack", "Flaxcloth", None),
        ("Apparel_Sunshades", "Steel", None),
        ("Boots_Spurred", "Leather_Light", None),
        ("Gloves_Chef", "Flaxcloth", None),
    ],
    "WinterClothes": [
        ("Apparel_FurCoat", "Leather_Plain", None),
        ("Bottoms_Fancy", "Flaxcloth", None),
        ("Gloves_Worker", "Leather_Plain", None),
        ("Apparel_Tailcap", "Leather_Plain", "Ludeon.RimWorld.Ideology"),
        ("Apparel_CollarShirt", "Flaxcloth", "ViTech.MedievalOverhaul"),
    ],
}

failures = []


def check(condition, message):
    if condition:
        print("  ok   " + message)
    else:
        print("  FAIL " + message)
        failures.append(message)


def read(path):
    return open(path, encoding="utf-8-sig").read()


def load_children(root, path):
    for child in list(ET.parse(path).getroot()):
        root.append(child)


def node_of(root, def_name):
    for d in root.findall("RoyalTitlePermitDef"):
        if d.findtext("defName") == def_name:
            return d
    return None


def node_of_tag(root, tag, def_name):
    """Any def tag (HediffDef, ...) by defName; node_of is permits only."""
    for d in root.findall(tag):
        if d.findtext("defName") == def_name:
            return d
    return None


def extension_of(permit):
    if permit is None:
        return None
    extensions = permit.find("modExtensions")
    if extensions is None:
        return None
    for li in extensions.findall("li"):
        if li.get("Class") == EXT_CLASS:
            return li
    return None


def extension_class_of(permit, class_name):
    """Any mod extension of a permit by its Class attribute."""
    if permit is None:
        return None
    extensions = permit.find("modExtensions")
    if extensions is None:
        return None
    for li in extensions.findall("li"):
        if li.get("Class") == class_name:
            return li
    return None


def set_entries(permit):
    ext = extension_of(permit)
    if ext is None:
        return []
    sets = ext.find("sets")
    return sets.findall("li") if sets is not None else []


DEFNAME_IN_XPATH = re.compile(r'defName="([^"]+)"')


def apply_remove(root, xpath):
    match = DEFNAME_IN_XPATH.search(xpath)
    if not match:
        return False
    node = node_of(root, match.group(1))
    if node is None:
        return False
    root.remove(node)
    return True


def apply_add(root, xpath, value):
    entries = list(value)
    if xpath == "/Defs":
        for entry in entries:
            root.append(entry)
        return True
    if xpath.endswith("/sets"):
        match = DEFNAME_IN_XPATH.search(xpath)
        if not match:
            return False
        permit = node_of(root, match.group(1))
        ext = extension_of(permit)
        if ext is None:
            return False
        sets = ext.find("sets")
        if sets is None:
            return False
        for entry in entries:
            sets.append(entry)
        return True
    node = resolve(root, xpath)
    if node is None:
        return False
    for entry in entries:
        node.append(entry)
    return True


ANY_DEF_PATH = re.compile(r'^Defs/([A-Za-z0-9_.]+)\[defName="([^"]+)"\](.*)$')
TAG_STEP = re.compile(r'/([A-Za-z]+)(?:\[(?:@Class="([^"]+)"|([A-Za-z]+)="([^"]+)")\])?')


def resolve(root, xpath):
    """Only the shapes our own patches use: a def by defName + child tags."""
    match = ANY_DEF_PATH.match(xpath or "")
    if not match:
        return None
    node = node_of_tag(root, match.group(1), match.group(2))
    for tag, cls, child_tag, child_val in TAG_STEP.findall(match.group(3) or ""):
        if node is None:
            return None
        found = None
        for child in list(node):
            if child.tag != tag:
                continue
            if cls and child.get("Class") != cls:
                continue
            if child_tag and child.findtext(child_tag) != child_val:
                continue
            found = child
            break
        node = found
    return node



def apply_replace(root, xpath, value):
    node = resolve(root, xpath)
    entries = list(value) if value is not None else []
    if node is None or not entries:
        return False
    node.text = entries[0].text
    return True


def apply_conditional(root, op):
    found = resolve(root, op.findtext("xpath")) is not None
    target = op.find("match" if found else "nomatch")
    if target is None:
        return found
    return apply_operation(root, target)


def apply_operation(root, op):
    cls = op.get("Class") or ""
    if cls == "PatchOperationRemove":
        return apply_remove(root, op.findtext("xpath"))
    if cls == "PatchOperationAdd":
        return apply_add(root, op.findtext("xpath"), op.find("value"))
    if cls == "PatchOperationReplace":
        return apply_replace(root, op.findtext("xpath"), op.find("value"))
    if cls == "PatchOperationConditional":
        return apply_conditional(root, op)
    return False


def gate_operations(op):
    operations = op.find("operations")
    return operations.findall("li") if operations is not None else []


def application_order():
    """LoadFolders is reversed by the game; "<li>/</li>" has no patches."""
    root = ET.parse(MOD + r"\LoadFolders.xml").getroot()
    block = root.find("v1.7")
    folders = [li.text for li in block.findall("li") if li.text]
    return list(reversed(folders))


def patch_files(folder):
    folder_path = MOD if folder in ("/", "\\") else os.path.join(MOD, folder.replace("/", "\\"))
    return sorted(glob.glob(os.path.join(folder_path, "Patches", "*.xml")))


def base_document():
    root = ET.Element("Defs")
    for path in sorted(glob.glob(ORIG + r"\1.6\Defs\**\*.xml", recursive=True)):
        load_children(root, path)
    for path in sorted(glob.glob(ORIG + r"\Defs_OnDemand\**\*.xml", recursive=True)):
        load_children(root, path)
    return root


def keyed_keys(path):
    return {child.tag for child in ET.fromstring(read(path)) if child.tag}


def run_scenario(enabled, with_vfe=False):
    root = base_document()
    for folder in application_order():
        if folder in (NIGHTGRASS_FOLDER, WILLOWGILL_FOLDER, RIVEN_FOLDER, AIRBURST_FOLDER,
                      CLUSTER_FOLDER, KNOCKOUT_FOLDER, MINE_SAND_FOLDER, NODARK_FOLDER,
                      VILE_PETRO_FOLDER, SHUTTLE_SKIN_FOLDER,
                      "Features/NonLethal", "Features/NonLethalCE"):
            continue
        if not with_vfe and folder.endswith("VanillaFactionExpandedEmpire"):
            continue
        expected_feature = FEATURE_ID
        for prefix, feature in FEATURE_FOLDERS.items():
            if folder.startswith(prefix):
                expected_feature = feature
                break
        for path in patch_files(folder):
            name = os.path.basename(path)
            for op in ET.parse(path).getroot().findall("Operation"):
                if (op.get("Class") or "") != GATE_CLASS:
                    check(False, "%s: operation is not wrapped in a feature gate" % name)
                    continue
                if op.findtext("feature") != expected_feature:
                    check(False, "%s: unexpected feature id %s" % (name, op.findtext("feature")))
                if not enabled:
                    continue
                for nested in gate_operations(op):
                    if not apply_operation(root, nested):
                        check(False, "%s: nested %s failed" % (name, nested.get("Class")))
    return root


def nightgrass_document():
    """The real Plant_Nightgrass def from the installed Odyssey build."""
    root = ET.Element("Defs")
    for node in ET.parse(ODYSSEY_PLANTS).getroot().findall("ThingDef"):
        if node.findtext("defName") == NIGHTGRASS_PLANT:
            root.append(node)
            break
    return root


def run_nightgrass_scenario(enabled):
    root = nightgrass_document()
    patch = os.path.join(MOD, NIGHTGRASS_FOLDER.replace("/", "\\"),
                         "Patches", NIGHTGRASS_PATCH)
    for op in ET.parse(patch).getroot().findall("Operation"):
        if (op.get("Class") or "") != GATE_CLASS:
            check(False, "night grass patch is not wrapped in a feature gate")
            continue
        if op.findtext("feature") != NIGHTGRASS_FEATURE_ID:
            check(False, "night grass patch names feature %s" % op.findtext("feature"))
        if not enabled:
            continue
        for nested in gate_operations(op):
            if not apply_operation(root, nested):
                check(False, "night grass: nested %s failed" % nested.get("Class"))
    return root


def shuttle_document():
    """The real PassengerShuttle def of the installed Odyssey build."""
    root = ET.Element("Defs")
    for node in ET.parse(ODYSSEY_BUILDINGS).getroot().findall("ThingDef"):
        if node.findtext("defName") == SHUTTLE_SKIN_DEF:
            root.append(node)
            break
    return root


def run_shuttle_skin_scenario(enabled):
    return apply_feature_patch(shuttle_document(), SHUTTLE_SKIN_FOLDER,
                               SHUTTLE_SKIN_PATCH, SHUTTLE_SKIN_FEATURE_ID, enabled)


def parse_vector(text):
    '"(3, 5)" -> (3.0, 5.0).'
    numbers = re.findall(r"-?\d+(?:\.\d+)?", text or "")
    if len(numbers) != 2:
        return None
    return (float(numbers[0]), float(numbers[1]))


def png_size(path):
    """Width and height straight from the PNG header, so no image library is needed."""
    with open(path, "rb") as handle:
        head = handle.read(24)
    return struct.unpack(">II", head[16:24])


def comp_classes(def_node):
    comps = def_node.find("comps") if def_node is not None else None
    if comps is None:
        return []
    return [li.get("Class") or "" for li in comps.findall("li")]


def mine_sand_document():
    """The real Extractor and RareExtractor defs of the installed Core SK."""
    root = ET.Element("Defs")
    for node in ET.parse(HSK_MINE_DEFS).getroot().findall("ThingDef"):
        if node.findtext("defName") in MINE_SAND_DEFS:
            root.append(node)
    return root


def run_mine_sand_scenario(enabled):
    root = mine_sand_document()
    patch = os.path.join(MOD, MINE_SAND_FOLDER.replace("/", "\\"),
                         "Patches", MINE_SAND_PATCH)
    for op in ET.parse(patch).getroot().findall("Operation"):
        if (op.get("Class") or "") != GATE_CLASS:
            check(False, "mine sand patch is not wrapped in a feature gate")
            continue
        if op.findtext("feature") != MINE_SAND_FEATURE_ID:
            check(False, "mine sand patch names feature %s" % op.findtext("feature"))
        if not enabled:
            continue
        for nested in gate_operations(op):
            if not apply_operation(root, nested):
                check(False, "mine sand: nested %s failed" % nested.get("Class"))
    return root


def extractor_sand_comp(root, def_name):
    """The comp our patch appends to an extractor, or None."""
    extractor = node_of_tag(root, "ThingDef", def_name)
    comps = extractor.find("comps") if extractor is not None else None
    for li in (comps.findall("li") if comps is not None else []):
        if li.findtext("compClass") == MINE_SAND_COMP:
            return li
    return None


def darkness_document():
    """The real darkness incident of the installed Darkest Night SK."""
    root = ET.Element("Defs")
    for node in ET.parse(DARKEST_INCIDENTS).getroot().findall("IncidentDef"):
        if node.findtext("defName") == NODARK_INCIDENT:
            root.append(node)
    return root


def run_no_darkness_scenario(enabled):
    return apply_feature_patch(darkness_document(), NODARK_FOLDER,
                               NODARK_PATCH, NODARK_FEATURE_ID, enabled)


def refinery_comp(root, def_name):
    """The Rimefeller refinery comp of a building def, or None."""
    node = node_of_tag(root, "ThingDef", def_name)
    comps = node.find("comps") if node is not None else None
    for li in (comps.findall("li") if comps is not None else []):
        if li.findtext("Product"):
            return li
    return None


def refinery_document(*def_names):
    """The real refiner defs of the running game.

    Vile's Materials Science rewrites the refineries with a patch of its own, so
    the base files hold no high-modulus comp at all; the merged export of the
    patched defs (Mods\\Unified.xml) is what the game actually loads.
    """
    root = ET.Element("Defs")
    for name in def_names:
        body = thing_body(name)
        if body:
            # thing_body stops right before the closing tag: it is written for
            # regex lookups, so put the tag back before parsing.
            root.append(ET.fromstring(body + "</ThingDef>"))
    return root


def refinery_numbers(root, def_name):
    """(product, stackSize, bufferSize) of a refinery, or None."""
    comp = refinery_comp(root, def_name)
    if comp is None:
        return None
    return (comp.findtext("Product"), comp.findtext("StackSize"), comp.findtext("BufferSize"))


def refinery_before_numbers():
    """The ratio Vile's own patch puts in the refiner (the pristine 'before' state).

    The merged export Mods\\Unified.xml is written by the running game, so once
    this mod is deployed it already carries our 20/50 and the original ratio can
    no longer be observed there. Vile's patch file still has it.
    """
    if not os.path.isfile(VILE_MATERIALS_PATCH):
        return None
    try:
        root = ET.parse(VILE_MATERIALS_PATCH).getroot()
    except ET.ParseError as error:
        print("  Vile's refinery patch not readable:", error)
        return None
    for op in root.iter("li"):
        if VILE_HM_REFINER not in (op.findtext("xpath") or ""):
            continue
        value = op.find("value")
        if value is None:
            continue
        for comp in value.iter("li"):
            if comp.findtext("Product") == VILE_HM_PRODUCT:
                return (comp.findtext("Product"), comp.findtext("StackSize"),
                        comp.findtext("BufferSize"))
    return None


def run_vile_petro_scenario(enabled):
    return apply_feature_patch(
        refinery_document(VILE_HM_REFINER, "HyperweaveRefiner", *VILE_BASE_REFINERS),
        VILE_PETRO_FOLDER, VILE_PETRO_PATCH, VILE_PETRO_FEATURE_ID, enabled)


_UNIFIED_TEXT = None


def unified_text():
    """Merged def export of the running game, decoded once (UTF-16)."""
    global _UNIFIED_TEXT
    if _UNIFIED_TEXT is None:
        _UNIFIED_TEXT = ""
        try:
            with open(UNIFIED_XML, "rb") as handle:
                head = handle.read(2)
            encoding = "utf-16" if head in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
            _UNIFIED_TEXT = open(UNIFIED_XML, encoding=encoding, errors="ignore").read()
        except Exception as error:  # noqa: BLE001 - the export is optional
            print("  unified.xml not readable:", error)
    return _UNIFIED_TEXT


def thing_body(def_name):
    """The ThingDef of the export that declares def_name ('' when missing)."""
    text = unified_text()
    position = text.find("<defName>%s</defName>" % def_name)
    if position < 0:
        return ""
    start = text.rfind("<ThingDef", 0, position)
    end = text.find("</ThingDef>", position)
    return text[start:end] if start >= 0 and end >= 0 else ""


_WILLOW_YIELD = None


def willow_yield():
    """harvestYield a plain willow tree gives in the running game."""
    global _WILLOW_YIELD
    if _WILLOW_YIELD is None:
        found = re.search(r"<harvestYield>(\d+)</harvestYield>", thing_body(WILLOW_TREE))
        _WILLOW_YIELD = found.group(1) if found else "20"
    return _WILLOW_YIELD


def willowgill_document():
    """The real Plant_Willowgill def from the installed Odyssey build."""
    root = ET.Element("Defs")
    for node in ET.parse(ODYSSEY_PLANTS).getroot().findall("ThingDef"):
        if node.findtext("defName") == WILLOWGILL_PLANT:
            root.append(node)
            break
    return root


_WILLOW_TREE_FIELDS = None


def willow_tree_fields():
    """The harvest fields a plain willow tree carries in the running game."""
    global _WILLOW_TREE_FIELDS
    if _WILLOW_TREE_FIELDS is None:
        body = thing_body(WILLOW_TREE)
        result = {}
        for name in ("harvestedThingDef", "harvestYield", "harvestMinGrowth",
                     "harvestFailable", "harvestTag"):
            found = re.search(r"<%s>([^<]+)</%s>" % (name, name), body)
            result[name] = found.group(1) if found else None
        _WILLOW_TREE_FIELDS = result
    return _WILLOW_TREE_FIELDS


def apply_feature_patch(root, folder, patch_name, feature_id, enabled):
    """Apply one gated patch file to a document, the way the game does."""
    patch = os.path.join(MOD, folder.replace("/", "\\"), "Patches", patch_name)
    for op in ET.parse(patch).getroot().findall("Operation"):
        if (op.get("Class") or "") != GATE_CLASS:
            check(False, "%s: patch is not wrapped in a feature gate" % patch_name)
            continue
        if op.findtext("feature") != feature_id:
            check(False, "%s: names feature %s" % (patch_name, op.findtext("feature")))
        if not enabled:
            continue
        for nested in gate_operations(op):
            if not apply_operation(root, nested):
                check(False, "%s: nested %s failed" % (patch_name, nested.get("Class")))
    return root


def recipe_list(root, workbench):
    node = resolve(root, 'Defs/ThingDef[defName="%s"]/recipes' % workbench)
    return [li.text for li in node.findall("li")] if node is not None else []


def run_willowgill_scenario(enabled):
    return apply_feature_patch(willowgill_document(), WILLOWGILL_FOLDER,
                               WILLOWGILL_PATCH, WILLOWGILL_FEATURE_ID, enabled)


def workbench_document():
    """The real plywood workbenches (with their recipe lists) from the game export."""
    root = ET.Element("Defs")
    text = unified_text()
    for source in PLYWOOD_CLONES:
        for workbench in plywood_users(source):
            position = text.find("<defName>%s</defName>" % workbench)
            if position < 0:
                continue
            start = text.rfind("<ThingDef", 0, position)
            end = text.find("</ThingDef>", position)
            if start < 0 or end < 0:
                continue
            block = text[start:end + len("</ThingDef>")]
            wrapper = ET.fromstring("<Defs>%s</Defs>" % block)
            for node in list(wrapper):
                if node.findtext("defName") == workbench:
                    # The export is taken from a running game, so when TwaiKs is
                    # enabled our recipes are already sitting in the workbench's
                    # own list. Cut them out: the test compares against a clean
                    # workbench, otherwise "untouched when switched off" fails on
                    # its own leftovers.
                    recipes = node.find("recipes")
                    if recipes is not None:
                        for item in list(recipes):
                            if (item.text or "").strip().startswith("TwaiKs"):
                                recipes.remove(item)
                    root.append(node)
    return root


def run_riven_scenario(enabled):
    return apply_feature_patch(workbench_document(), RIVEN_FOLDER,
                               RIVEN_PATCH, RIVEN_FEATURE_ID, enabled)


def airburst_document(drop_angle=True):
    """The real CE airburst projectiles, as this pack ships them.

    The vanilla CE files carry the downward cones; Core SK replaces the whole
    fragments comp of the 155mm, so the merged def has none. With drop_angle the
    field is removed from every shell (the worst case), otherwise CE's own values
    stay. None when Combat Extended is not installed.
    """
    if not all(os.path.isfile(path) for _, path, _, _, _, _ in AIRBURST_SHELLS):
        return None
    root = ET.Element("Defs")
    for def_name, path, _, _, _, _ in AIRBURST_SHELLS:
        node = None
        for candidate in ET.parse(path).getroot().findall("ThingDef"):
            if candidate.findtext("defName") == def_name:
                node = candidate
                break
        if node is None:
            return None
        if drop_angle:
            comp = node.find('comps/li[@Class="CombatExtended.CompProperties_Fragments"]')
            if comp is None:
                return None
            angle = comp.find("fragAngleRange")
            if angle is not None:
                comp.remove(angle)
        root.append(node)
    return root


def run_airburst_scenario(enabled, drop_angle=True):
    root = airburst_document(drop_angle)
    if root is None:
        return None
    return apply_feature_patch(root, AIRBURST_FOLDER, AIRBURST_PATCH,
                               AIRBURST_FEATURE_ID, enabled)


def airburst_values(root, def_name):
    """(burst height, fragment cone) of one shell in the document."""
    if root is None:
        return None, None
    height = resolve(root, 'Defs/ThingDef[defName="%s"]/projectile/aimHeightOffset' % def_name)
    comp = resolve(root, 'Defs/ThingDef[defName="%s"]/comps/'
                         'li[@Class="CombatExtended.CompProperties_Fragments"]' % def_name)
    return (height.text if height is not None else None,
            comp.findtext("fragAngleRange") if comp is not None else None)


def cluster_document():
    """CE's 155mm defs plus the abstract bases the cluster shell leans on.

    None when Combat Extended is not installed. Inheritance itself is not
    resolved here: the checks look at what the patch adds and at the ammo set
    link, which is what the game's def loader does next.
    """
    if not (os.path.isfile(CE_155_FILE) and os.path.isfile(CE_AMMO_BASES)):
        return None
    root = ET.Element("Defs")
    load_children(root, CE_AMMO_BASES)
    load_children(root, CE_155_FILE)
    return root


def run_cluster_scenario(enabled):
    root = cluster_document()
    if root is None:
        return None
    return apply_feature_patch(root, CLUSTER_FOLDER, CLUSTER_PATCH,
                               CLUSTER_FEATURE_ID, enabled)


def plywood_source_recipes():
    """workAmount/count/product of the mod's own plywood-from-planks recipes."""
    result = {}
    try:
        root = ET.parse(WYP_RECIPES).getroot()
    except Exception as error:  # noqa: BLE001 - the mod may not be installed
        print("  %s not readable: %s" % (WYP_RECIPES, error))
        return result
    for node in root.findall("RecipeDef"):
        name = node.findtext("defName")
        if name not in PLYWOOD_CLONES:
            continue
        ingredients = node.find("ingredients")
        first = ingredients.find("li") if ingredients is not None else None
        products = node.find("products")
        result[name] = {
            "workAmount": node.findtext("workAmount"),
            "count": first.findtext("count") if first is not None else None,
            "output": products.findtext(PLYWOOD_THING) if products is not None else None,
        }
    return result


def plywood_users(source):
    """Workbenches whose recipe list carries the source recipe (merged export)."""
    text = unified_text()
    users = []
    for match in re.finditer(r"<li>%s</li>" % re.escape(source), text):
        position = match.start()
        start = text.rfind("<ThingDef", 0, position)
        end = text.find("</ThingDef>", position)
        body = text[start:end] if start >= 0 and end >= 0 else ""
        if "<recipes>" not in body:
            continue
        name = re.search(r"<defName>([^<]+)</defName>", body)
        if name and name.group(1) not in users:
            users.append(name.group(1))
    return users


def main():
    if not os.path.isdir(ORIG):
        print("original mod not found: " + ORIG)
        return 1

    print("[structure]")
    about = read(MOD + r"\About\About.xml")
    check("<packageId>%s</packageId>" % PACKAGE_ID in about, "packageId is " + PACKAGE_ID)
    check("<li>%s</li>" % BASE_MOD in about, "loadAfter lists the base mod (soft dependency)")
    check("brrainz.harmony" in about, "Harmony is a hard dependency")

    folders_xml = read(MOD + r"\LoadFolders.xml")
    check('IfModActiveAll="pacas.nobility.expanded,ludeon.rimworld.royalty">Features/NobilityExpanded<' in folders_xml,
          "feature folder is gated by the base mod")
    check('IfModActive="oskarpotocki.vfe.empire">Features/NobilityExpanded/VanillaFactionExpandedEmpire<' in folders_xml,
          "VFE title patch is gated by VFE Empire")
    check('IfModActive="Ludeon.RimWorld.Odyssey">Features/Nightgrass<' in folders_xml,
          "night grass patch is gated by the Odyssey DLC")
    check('IfModActiveAll="Ludeon.RimWorld.Odyssey,%s">%s<' % (WYP_PACKAGE, WILLOWGILL_FOLDER)
          in folders_xml,
          "willowgill patch is gated by both Odyssey and Vile's Wood You Please")
    check('IfModActive="%s">%s<' % (WYP_PACKAGE, RIVEN_FOLDER) in folders_xml,
          "riven board recipes are gated by Vile's Wood You Please")
    check('IfModActive="%s">%s<' % (CE_PACKAGE, AIRBURST_FOLDER) in folders_xml,
          "the airburst patch is gated by Combat Extended")
    check('IfModActiveAll="%s,%s">%s<' % (CE_PACKAGE, HSK_PACKAGE, CLUSTER_FOLDER)
          in folders_xml,
          "the cluster shell is gated by Combat Extended and Core SK")
    check('IfModActive="%s">%s<' % (MASSGRAVE_REQUIRE, MASSGRAVE_FOLDER) in folders_xml,
          "the mass grave assembly is gated by Core SK")
    check('IfModActive="%s">%s<' % (HSK_PACKAGE, MINE_SAND_FOLDER) in folders_xml,
          "the mine sand feature is gated by Core SK")
    check('IfModActive="%s">%s<' % (HSK_PACKAGE, NOINFEST_FOLDER) in folders_xml,
          "the no-infestation feature is gated by Core SK")
    check('IfModActive="%s">%s<' % (NODARK_PACKAGE, NODARK_FOLDER) in folders_xml,
          "the no-darkness feature is gated by Darkest Night SK")
    check('IfModActive="%s">%s<' % (HSK_PACKAGE, COOLER_FOLDER) in folders_xml,
          "the cooler thermostat is gated by Core SK")
    check('IfModActive="%s">%s<' % (SHUTTLE_SKIN_PACKAGE, SHUTTLE_SKIN_FOLDER) in folders_xml,
          "the shuttle skins are gated by the Odyssey DLC")
    check('IfModActiveAll="%s,%s">%s<' % (VILE_MS_PACKAGE, VILE_RIMEFELLER_PACKAGE,
                                          VILE_PETRO_FOLDER) in folders_xml,
          "the refinery feature is gated by Vile's Materials Science and Rimefeller")
    check('IfModActiveAll="Ludeon.RimWorld.Biotech,Ludeon.RimWorld.Ideology">'
          'Features/NobilityExpanded/Ideology<' in folders_xml,
          "the ritual folder is gated by Ideology and Biotech")
    check("<li>/</li>" in folders_xml, "root folder is loaded (core assembly)")

    order = application_order()
    check(order[0] == "Features/NobilityExpanded", "feature defs are applied before its sub-patches")
    check(order[-1] in ("/", "\\"), "root folder is applied last")

    feature_files = glob.glob(MOD + r"\Features\**\Patches\*.xml", recursive=True)
    # The two non-lethal folders are older than the feature registry: their defs and
    # patches are always on (just gated by CE in LoadFolders), so they are not
    # wrapped in TwaiKs.PatchOperationFeatureGate and are checked separately below.
    LEGACY_FOLDERS = ("Features\\NonLethal\\", "Features\\NonLethalCE\\")
    feature_files = [p for p in feature_files
                     if not any(legacy in p for legacy in LEGACY_FOLDERS)]
    check(len(feature_files) == 35, "thirty-five gated patch files (%d found)" % len(feature_files))
    for path in feature_files:
        operations = ET.parse(path).getroot().findall("Operation")
        gated = len(operations) == 1 and (operations[0].get("Class") or "") == GATE_CLASS
        check(gated, os.path.basename(path) + " is fully wrapped in the feature gate")
    check(not os.path.isdir(MOD + r"\Features\NobilityExpanded\Defs"),
          "no ungated Defs folder inside the feature")
    check(not os.path.isdir(MOD + r"\Features\Nightgrass\Defs"),
          "no ungated Defs folder inside the night grass feature")
    check(not os.path.isdir(MOD + r"\Features\Willowgill\Defs"),
          "no ungated Defs folder inside the willowgill feature")
    check(not os.path.isdir(MOD + r"\Features\RivenPlywood\Defs"),
          "no ungated Defs folder inside the riven board feature")
    check(not os.path.isdir(MOD + r"\Features\CEAirburst\Defs"),
          "no ungated Defs folder inside the airburst feature")
    check(not os.path.isdir(MOD + r"\Features\CECluster\Defs"),
          "no ungated Defs folder inside the cluster feature")
    check(not os.path.isdir(MOD + r"\Features\CEKnockoutShell\Defs"),
          "no ungated Defs folder inside the sleeping-gas feature")
    # The two non-lethal folders predate the feature registry: their defs are always
    # on (the club, the blunt arrows, the knockout hediff and its damage types), and
    # their small patches are plain PatchOperations, not gated ones. The sleeping-gas
    # shell reuses TwaiKs_BluntKnockout from here, so the folder must stay.
    nonlethal_def = MOD + r"\Features\NonLethal\Defs\TwaiKs_NonLethal.xml"
    check(os.path.isfile(nonlethal_def), "the non-lethal club def is in the mod")
    if os.path.isfile(nonlethal_def):
        text = read(nonlethal_def)
        check("<defName>TwaiKs_BluntKnockout</defName>" in text,
              "the shared knockout hediff is defined here")
        check("DamageWorker_AddGlobal" in text and "<harmsHealth>false</harmsHealth>" in text,
              "the knockout damage type never harms health")
    nonlethal_ce_def = MOD + r"\Features\NonLethalCE\Defs\TwaiKs_BluntArrows.xml"
    check(os.path.isfile(nonlethal_ce_def), "the blunt arrow def is in the mod")
    if os.path.isfile(nonlethal_ce_def):
        text = read(nonlethal_ce_def)
        check("TwaiKs_NonLethalBlunt" in text,
              "the blunt arrows use the non-lethal damage type")
    check('>Features/NonLethal<' in folders_xml,
          "the non-lethal club folder is loaded (vanilla only)")
    check('IfModActive="%s">Features/NonLethalCE<' % CE_PACKAGE in folders_xml,
          "the blunt arrow folder is gated by Combat Extended")
    nonlethal_order = [f for f in application_order()
                       if f in ("Features/NonLethal", "Features/NonLethalCE")]
    check(nonlethal_order == ["Features/NonLethal", "Features/NonLethalCE"],
          "the club is applied before the arrows that build on its damage type")
    check(not os.path.isdir(MOD + r"\Features\MineSand\Defs"),
          "no ungated Defs folder inside the mine sand feature")
    check(not os.path.isdir(MOD + r"\Features\NoDarkness\Defs"),
          "no ungated Defs folder inside the no-darkness feature")
    check(not os.path.isdir(MOD + r"\Features\VilePetrochemical\Defs"),
          "no ungated Defs folder inside the refinery feature")
    check(not os.path.isdir(MOD + r"\Features\ShuttleSkins\Defs"),
          "no ungated Defs folder inside the shuttle skin feature")
    check(os.path.isfile(os.path.join(MOD, CLUSTER_FOLDER.replace("/", "\\"),
                                      "Sounds", "Weapon", "Artillery",
                                      "TwaiKsCluster155", "TwaiKsCluster155.ogg")),
          "the cluster explosion clip lives in the gated folder's Sounds tree")

    print("\n[assemblies]")
    core_dll = MOD + r"\Assemblies\TwaiKs.Core.dll"
    feature_dll = MOD + r"\Features\NobilityExpanded\Assemblies\TwaiKs.Nobility.dll"
    check(os.path.isfile(core_dll), "TwaiKs.Core.dll exists")
    check(os.path.isfile(feature_dll), "TwaiKs.Nobility.dll exists")
    if os.path.isfile(core_dll):
        newest_core = max(os.path.getmtime(p) for p in glob.glob(SRC + r"\core\*.cs"))
        check(os.path.getmtime(core_dll) >= newest_core, "core assembly is fresh")
        features_src = read(SRC + r"\core\TwaiKsFeatures.cs")
        check("ActiveModsInLoadOrder" in features_src,
              "the dependency check walks the list of mods the game actually loads")
        check("GetActiveModWithIdentifier" not in features_src
              and "AllModsActiveNoSuffix" not in features_src,
              "no lookup that trusts ModMetaData.Active: a CamelCase id in ModsConfig makes it lie")
    if os.path.isfile(feature_dll):
        newest_feature = max(os.path.getmtime(p) for p in glob.glob(SRC + r"\nobility\*.cs"))
        check(os.path.getmtime(feature_dll) >= newest_feature, "feature assembly is fresh")

    massgrave_dll = os.path.join(MOD, MASSGRAVE_FOLDER.replace("/", "\\"),
                                 "Assemblies", MASSGRAVE_DLL)
    check(os.path.isfile(massgrave_dll), MASSGRAVE_DLL + " exists")
    if os.path.isfile(massgrave_dll):
        newest_massgrave = max(os.path.getmtime(p) for p in glob.glob(SRC + r"\massgrave\*.cs"))
        check(os.path.getmtime(massgrave_dll) >= newest_massgrave,
              "mass grave assembly is fresh")
    massgrave_src = read(SRC + r"\massgrave\MassGraveFeature.cs")
    check("using MassGraves" not in massgrave_src,
          "the mass grave assembly does not reference MassGraves.dll")
    check("MassGraves.Building_MassGrave" in massgrave_src,
          "the mass grave is recognised by its thingClass name")
    check("CompRottable" in massgrave_src and "TryDoDeteriorate" in massgrave_src,
          "rot and environment deterioration are both patched")
    features_src = read(SRC + r"\core\TwaiKsFeatures.cs")
    check('id = "%s"' % MASSGRAVE_FEATURE_ID in features_src and MASSGRAVE_REQUIRE in features_src,
          "the mass grave switch is registered with Core SK as its requirement")
    settings_src = read(SRC + r"\core\TwaiKsSettings.cs")
    check('case "%s":' % MASSGRAVE_FEATURE_ID in settings_src
          and 'ref massgrave, "%s"' % MASSGRAVE_FEATURE_ID in settings_src,
          "the mass grave switch is stored in the mod settings")
    check('id = "%s"' % AIRBURST_FEATURE_ID in features_src and CE_PACKAGE in features_src,
          "the airburst switch is registered with Combat Extended as its requirement")
    check('case "%s":' % AIRBURST_FEATURE_ID in settings_src
          and 'ref ceairburst, "%s"' % AIRBURST_FEATURE_ID in settings_src,
          "the airburst switch is stored in the mod settings")
    check('id = "%s"' % CLUSTER_FEATURE_ID in features_src
          and '%s' % HSK_PACKAGE in features_src,
          "the cluster shell switch is registered with Combat Extended and Core SK")
    check('case "%s":' % CLUSTER_FEATURE_ID in settings_src
          and 'ref cecluster, "%s"' % CLUSTER_FEATURE_ID in settings_src,
          "the cluster shell switch is stored in the mod settings")
    check('id = "%s"' % KNOCKOUT_FEATURE_ID in features_src
          and CE_PACKAGE in features_src and HSK_PACKAGE in features_src,
          "the sleeping-gas switch is registered with Combat Extended and Core SK")
    check('case "%s":' % KNOCKOUT_FEATURE_ID in settings_src
          and 'ref ceknockout, "%s"' % KNOCKOUT_FEATURE_ID in settings_src,
          "the sleeping-gas switch is stored in the mod settings")

    knockout_dll = os.path.join(MOD, KNOCKOUT_FOLDER.replace("/", "\\"),
                                "Assemblies", KNOCKOUT_DLL)
    check(os.path.isfile(knockout_dll), KNOCKOUT_DLL + " exists")
    if os.path.isfile(knockout_dll):
        newest_knockout = max(os.path.getmtime(p)
                              for p in glob.glob(SRC + r"\ceknockout\*.cs"))
        check(os.path.getmtime(knockout_dll) >= newest_knockout,
              "sleeping-gas assembly is fresh")
    knockout_src = read(KNOCKOUT_SOURCE)
    check("using CombatExtended" not in knockout_src,
          "the sleeping-gas assembly does not reference CombatExtended.dll")
    check("DamageWorker_AddGlobal" in knockout_src,
          "the sleeping-gas worker only adds the hediff and never touches health")
    check("StatDefOf.VacuumResistance" in knockout_src,
          "the worker tests the vacuum resistance stat instead of guessing at helmets")
    check("0.5f" in knockout_src,
          "vacuum protection above 0.5 counts as sealed, so any vacuum helmet is immune")

    knockout_patch = os.path.join(MOD, KNOCKOUT_FOLDER.replace("/", "\\"),
                                  "Patches", KNOCKOUT_PATCH)
    check(os.path.isfile(knockout_patch), KNOCKOUT_PATCH + " exists")
    if os.path.isfile(knockout_patch):
        root = ET.parse(knockout_patch).getroot()
        gate = root.find("Operation")
        check(gate is not None and gate.get("Class") == GATE_CLASS
              and gate.findtext("feature") == KNOCKOUT_FEATURE_ID,
              "the sleeping-gas patch is wrapped in its feature gate")
        text = read(knockout_patch)
        check(KNOCKOUT_WORKER in text and KNOCKOUT_DAMAGE in text,
              "the damage type points at our worker")
        check("TwaiKs_BluntKnockout" in text,
              "the shell applies the same knockout hediff as the club and the arrows")
        check("<damageAmountBase>%s</damageAmountBase>" % KNOCKOUT_SEVERITY in text,
              "the blast gives every cell the twelve-hour knockout severity")
        check("<explosionRadius>%s</explosionRadius>" % KNOCKOUT_RADIUS in text,
              "the blast covers six cells")
        check("<explosionDamageFalloff>false</explosionDamageFalloff>" in text,
              "no falloff: the outer cells sleep as long as the centre")
        check("<ammoClass>%s</ammoClass>" % KNOCKOUT_AMMO_CLASS in text
              and "<defName>%s</defName>" % KNOCKOUT_AMMO_CLASS in text,
              "the ammo has a category of its own for the turret reload menu")
        check("<RecipeDef" not in text,
              "there is no recipe at all: the shell cannot be crafted")
        check("<generateAllowChance>0</generateAllowChance>" in text,
              "the shell never spawns in loot or as a quest reward")
        check("<MarketValue>%d</MarketValue>" % KNOCKOUT_PRICE in text,
              "one shell costs exactly %d silver" % KNOCKOUT_PRICE)
        check("<techLevel>Industrial</techLevel>" in text,
              "the shell is Industrial tech, so only Industrial+ traders handle it")
        check("CE_AutoEnableCrafting" not in text,
              "no auto-crafting tag, so the CE injector does not look for a bench recipe")
        check("<tradeTag>%s</tradeTag>" % KNOCKOUT_TRADE_TAG in text
              and "<li>%s</li>" % KNOCKOUT_TRADE_TAG in text,
              "the shell has its own trade tag, so the CE_Ammo stock generators skip it")
        check(all('Defs/TraderKindDef[defName="%s"]/stockGenerators' % kind in text
                  for kind in KNOCKOUT_TRADERS),
              "every armory/exotic trader of Industrial+ tech gets the shell")
        check("Neolithic" not in text and "Medieval" not in text,
              "no tribal or medieval trader is patched")
        check('Defs/CombatExtended.AmmoSetDef[defName="%s"]/ammoTypes' % KNOCKOUT_SET in text
              and "<%s>%s</%s>" % (KNOCKOUT_AMMO, KNOCKOUT_PROJECTILE, KNOCKOUT_AMMO) in text,
              "the shell is added to the 155mm howitzer ammo set")
        check('ParentName="Base155mmHowitzerShell"' in text,
              "the projectile inherits the ordinary 155mm shell")
    mine_sand_dll = os.path.join(MOD, MINE_SAND_FOLDER.replace("/", "\\"),
                                 "Assemblies", MINE_SAND_DLL)
    check(os.path.isfile(mine_sand_dll), MINE_SAND_DLL + " exists")
    if os.path.isfile(mine_sand_dll):
        newest_mine_sand = max(os.path.getmtime(p)
                               for p in glob.glob(SRC + r"\minesand\*.cs"))
        check(os.path.getmtime(mine_sand_dll) >= newest_mine_sand,
              "mine sand assembly is fresh")
    mine_sand_src = read(SRC + r"\minesand\MineSandFeature.cs")
    mine_sand_comp_src = read(SRC + r"\minesand\CompMineExtractorSand.cs")
    check("using SK" not in mine_sand_src and "using SK" not in mine_sand_comp_src,
          "the mine sand assembly does not reference Core_SK.dll")
    check("AccessTools.TypeByName" in mine_sand_src
          and "SK.Building_Extractor" in mine_sand_src
          and "SK.Building_AdvancedExtractor" in mine_sand_src,
          "both extractors are found by their class name at startup")
    check("GetNextResource" in mine_sand_src and "TryProducePortion" in mine_sand_src
          and "CompAutoExtractorLimit" in mine_sand_src,
          "sand is dug through GetNextResource and TryProducePortion, the limit comp follows it")
    check("SandResource" in mine_sand_comp_src and "Scribe_Values.Look" in mine_sand_comp_src
          and "FloatMenu" in mine_sand_comp_src and "CompGetGizmosExtra" in mine_sand_comp_src,
          "the comp offers the ore/sand choice in a gizmo and stores it in the save")
    check("SandPerPortion = 200" in mine_sand_src
          and "RoundRandom(SandPerPortion * yieldPct)" in mine_sand_src,
          "a sand step gives 200, four times the portion of the deep drill")
    check("deepCountPerPortion" not in mine_sand_src,
          "the sand portion no longer comes from the def (the deep drill gives 50 that way)")
    check('id = "%s"' % MINE_SAND_FEATURE_ID in features_src and HSK_PACKAGE in features_src,
          "the mine sand switch is registered with Core SK as its requirement")
    check('case "%s":' % MINE_SAND_FEATURE_ID in settings_src
          and 'ref minesand, "%s"' % MINE_SAND_FEATURE_ID in settings_src,
          "the mine sand switch is stored in the mod settings")
    noinfest_dll = os.path.join(MOD, NOINFEST_FOLDER.replace("/", "\\"),
                                "Assemblies", NOINFEST_DLL)
    check(os.path.isfile(noinfest_dll), NOINFEST_DLL + " exists")
    if os.path.isfile(noinfest_dll):
        newest_noinfest = max(os.path.getmtime(p)
                              for p in glob.glob(SRC + r"\noinfestation\*.cs"))
        check(os.path.getmtime(noinfest_dll) >= newest_noinfest,
              "no-infestation assembly is fresh")
    noinfest_src = read(SRC + r"\noinfestation\NoInfestationFeature.cs")
    check("using SK" not in noinfest_src,
          "the no-infestation assembly does not reference Core_SK.dll")
    check("CompCreatesInfestations" in noinfest_src
          and "CanCreateInfestationNow" in noinfest_src
          and '"Extractor"' in noinfest_src and '"RareExtractor"' in noinfest_src,
          "the infestation block hooks CompCreatesInfestations for both extractor defNames")
    check('{ "Extractor", "RareExtractor" }' in noinfest_src,
          "only the two extractors are blocked, the deep drill keeps its infestations")
    check('id = "%s"' % NOINFEST_FEATURE_ID in features_src and HSK_PACKAGE in features_src,
          "the no-infestation switch is registered with Core SK as its requirement")
    check('case "%s":' % NOINFEST_FEATURE_ID in settings_src
          and 'ref noinfestation, "%s"' % NOINFEST_FEATURE_ID in settings_src,
          "the no-infestation switch is stored in the mod settings")
    nodark_dll = os.path.join(MOD, NODARK_FOLDER.replace("/", "\\"),
                              "Assemblies", NODARK_DLL)
    check(os.path.isfile(nodark_dll), NODARK_DLL + " exists")
    if os.path.isfile(nodark_dll):
        newest_nodark = max(os.path.getmtime(p)
                            for p in glob.glob(SRC + r"\nodarkness\*.cs"))
        check(os.path.getmtime(nodark_dll) >= newest_nodark,
              "no-darkness assembly is fresh")
    nodark_src = read(SRC + r"\nodarkness\NoDarknessFeature.cs")
    check("using Darkest_SK" not in nodark_src,
          "the no-darkness assembly does not reference Darkest_SK.dll")
    check("AccessTools.TypeByName" in nodark_src and NODARK_WORKER in nodark_src,
          "the darkness worker is found by its type name at startup")
    check("CanFireNow" in nodark_src and "IncidentWorker" in nodark_src,
          "the block sits on IncidentWorker.CanFireNow, so no comp can fire the event")
    check('id = "%s"' % NODARK_FEATURE_ID in features_src and NODARK_PACKAGE in features_src,
          "the no-darkness switch is registered with Darkest Night SK as its requirement")
    check('case "%s":' % NODARK_FEATURE_ID in settings_src
          and 'ref nodarkness, "%s"' % NODARK_FEATURE_ID in settings_src,
          "the no-darkness switch is stored in the mod settings")
    cooler_dll = os.path.join(MOD, COOLER_FOLDER.replace("/", "\\"),
                              "Assemblies", COOLER_DLL)
    check(os.path.isfile(cooler_dll), COOLER_DLL + " exists")
    if os.path.isfile(cooler_dll):
        newest_cooler = max(os.path.getmtime(p)
                            for p in glob.glob(SRC + r"\coolerthermostat\*.cs"))
        check(os.path.getmtime(cooler_dll) >= newest_cooler,
              "cooler thermostat assembly is fresh")
    cooler_src = read(SRC + r"\coolerthermostat\CoolerThermostatFeature.cs")
    check("using SK" not in cooler_src,
          "the cooler thermostat assembly does not reference Core_SK.dll")
    check(COOLER_RESEARCH in cooler_src,
          "the top temperature project is found by its defName")
    check("Building_Cooler" in cooler_src and "TickRare" in cooler_src,
          "the prefix sits on Building_Cooler.TickRare, the class every cooler uses")
    check("energyPerSecond >= 0f" in cooler_src,
          "the wall heater of HSK (positive energy, same class) is left to vanilla")
    check("IsFinished" in cooler_src,
          "heating appears only after the research is finished")
    check("room.Temperature += delta" in cooler_src
          and "GenTemperature.PushHeat" in cooler_src
          and "ControlTemperatureTempChange" in cooler_src,
          "heating moves the room temperature and pushes the cold out the exhaust side")
    check("compPowerTrader" in cooler_src and "operatingAtHighPower" in cooler_src,
          "power draw and the high/low power state follow the vanilla code")
    check(COOLER_LINE_KEY in cooler_src,
          "the line for the research description comes from a keyed string")
    check('id = "%s"' % COOLER_FEATURE_ID in features_src and HSK_PACKAGE in features_src,
          "the cooler thermostat switch is registered with Core SK as its requirement")
    check('case "%s":' % COOLER_FEATURE_ID in settings_src
          and 'ref coolerthermostat, "%s"' % COOLER_FEATURE_ID in settings_src,
          "the cooler thermostat switch is stored in the mod settings")
    shuttle_dll = os.path.join(MOD, SHUTTLE_SKIN_FOLDER.replace("/", "\\"),
                               "Assemblies", SHUTTLE_SKIN_DLL)
    check(os.path.isfile(shuttle_dll), SHUTTLE_SKIN_DLL + " exists")
    if os.path.isfile(shuttle_dll):
        newest_shuttle = max(os.path.getmtime(p)
                             for p in glob.glob(SRC + r"\shuttleskins\*.cs"))
        check(os.path.getmtime(shuttle_dll) >= newest_shuttle,
              "shuttle skin assembly is fresh")
    shuttle_src = read(SRC + r"\shuttleskins\CompShuttleSkin.cs")
    check("using SK" not in shuttle_src and "using HarmonyLib" not in shuttle_src,
          "the shuttle skin assembly references neither Core_SK nor Harmony")
    check("compStyleable" in shuttle_src,
          "the comp only adds a menu: it asks CompStyleable for the current style")
    check("CompGetGizmosExtra" in shuttle_src and "FloatMenu" in shuttle_src
          and "Command_Action" in shuttle_src,
          "the look is picked in a gizmo with a float menu")
    check("parent.StyleDef = skin" in shuttle_src and "Notify_ColorChanged" in shuttle_src,
          "picking a skin sets Thing.StyleDef and refreshes the graphic, so the new art shows at once")
    check("new CompProperties_Styleable" not in shuttle_src,
          "the style comp itself is added by the XML patch, the assembly never creates one")
    check('id = "%s"' % SHUTTLE_SKIN_FEATURE_ID in features_src
          and SHUTTLE_SKIN_REQUIRE in features_src,
          "the shuttle skin switch is registered with Odyssey as its requirement")
    check('case "%s":' % SHUTTLE_SKIN_FEATURE_ID in settings_src
          and 'ref shuttleskins, "%s"' % SHUTTLE_SKIN_FEATURE_ID in settings_src,
          "the shuttle skin switch is stored in the mod settings")
    check('id = "%s"' % VILE_PETRO_FEATURE_ID in features_src
          and VILE_MS_PACKAGE in features_src and VILE_RIMEFELLER_PACKAGE in features_src,
          "the refinery switch is registered with Vile's Materials Science and Rimefeller")
    check('case "%s":' % VILE_PETRO_FEATURE_ID in settings_src
          and 'ref vilepetrochemical, "%s"' % VILE_PETRO_FEATURE_ID in settings_src,
          "the refinery switch is stored in the mod settings")
    hardcore_src = read(SRC + r"\nobility\HardcoreBaseResourcePatch.cs")
    check("DropResourcesWithDialog" in hardcore_src
          and "BeginCallResourcesToCaravan" in hardcore_src
          and "ShouldRandomize" in hardcore_src
          and "baseBeginCallResources" not in hardcore_src,
          "the base choose-dialog worker is hooked for random drops")
    thrall_src = read(SRC + r"\nobility\RoyalTitlePermitWorker_DropVampireThralls.cs")
    check("GuestStatus.Slave" in thrall_src
          and "PawnKindDefOf.SanguophageThrall" in thrall_src
          and "XenotypeDefOf.Baseliner" in thrall_src
          and "SkillDefOf.Shooting" in thrall_src and "SkillDefOf.Melee" in thrall_src
          and "AddHediff" in thrall_src and "GetBrain" in thrall_src,
          "the thrall worker makes human slaves with combat skills and the brain hediff")
    rebellion_src = read(SRC + r"\nobility\ThrallRebellionPatch.cs")
    thrall_util_src = read(SRC + r"\nobility\ThrallUtility.cs")
    alerts_src = read(SRC + r"\nobility\ThrallAlertsPatch.cs")
    check("CanParticipateInSlaveRebellion" in rebellion_src
          and "ThrallUtility.IsThrall" in rebellion_src
          and "HasHediff" in thrall_util_src,
          "the slave rebellion system is blocked for hypnotised thralls")
    check("Alert_SlavesUnsuppressed" in alerts_src
          and "Alert_SlavesUnattended" in alerts_src
          and "RemoveAll" in alerts_src,
          "the slave escape alerts ignore hypnotised thralls")
    hypnosis_src = read(SRC + r"\nobility\RoyalTitlePermitWorker_SanguophageHypnosis.cs")
    check("GuestStatus.Slave" in hypnosis_src
          and "AddHediff" in hypnosis_src and "GetBrain" in hypnosis_src
          and "ThrallUtility.IsThrall" in hypnosis_src and "!pawn.Faction.Hidden" in hypnosis_src,
          "the hypnosis worker makes any human of another faction a slave")
    check("float range = RangeClamped" not in hypnosis_src
          and "float range = Range;" in hypnosis_src
          and "GenDraw.DrawRadiusRing" in hypnosis_src,
          "the hypnosis worker uses its own range instead of the -1 weather cap")
    check("Notify_MemberCaptured" in hypnosis_src
          and "MessageCapturingWillAngerFaction" in hypnosis_src
          and "AngersFaction" in hypnosis_src,
          "neutral and allied factions are warned and angered like a capture")
    comp_src = read(SRC + r"\nobility\HediffComp_CombatHypnosis.cs")
    check("CompShouldRemove" in comp_src and "GetCaravan" in comp_src
          and "SlaveFaction" in comp_src
          and "TryGainMemory" in comp_src and "RemoveMemory" in comp_src,
          "the combat hypnosis comp counts down and hands the pawn back")
    check("TryAffectGoodwillWith" not in comp_src
          and "ReturnToFaction" not in comp_src
          and comp_src.count("ReleaseFromColony();") == 1,
          "the hypnosis end never touches faction relations or a prisoner")
    autodoc_src = read(SRC + r"\nobility\Building_Autodoc.cs")
    check("Building_CryptosleepCasket" in autodoc_src
          and "HealthUtility.Cure" in autodoc_src
          and "Hediff_MissingPart" in autodoc_src
          and "GenDate.TicksPerHour * 3" in autodoc_src
          and "GenDate.TicksPerHour * 12" in autodoc_src,
          "the autodoc cures hediffs in three hours and lives for twelve")
    check("DestroyMode.Vanish" in autodoc_src
          and "PawnComponentsUtility.AddComponentsForSpawn" in autodoc_src
          and "CryptosleepSickness" not in autodoc_src,
          "the autodoc ejects without cryptosleep sickness and vanishes quietly")
    autodoc_worker_src = read(SRC + r"\nobility\RoyalTitlePermitWorker_DropAutodoc.cs")
    check("DropPodUtility.MakeDropPodAt" in autodoc_worker_src
          and "spawnWipeMode = WipeMode.Vanish" in autodoc_worker_src
          and "GenSpawn.CanSpawnAt" in autodoc_worker_src,
          "the autodoc permit drops the building itself in a supply pod")
    cyber_src = read(SRC + r"\nobility\CyberClinicUtility.cs")
    check("Hediff_MissingPart" in cyber_src and "HealthUtility.Cure" in cyber_src
          and "def.isBad" in cyber_src and "chronic" in cyber_src.lower()
          and "GenDate.TicksPerHour * 2" in cyber_src,
          "the cyber clinic cures everything but missing parts, chronic diseases included")
    check("Hediff_AddedPart" in cyber_src and "BionicArm" in cyber_src
          and "BionicHand" in cyber_src and "BionicKidney" in cyber_src,
          "the clinic offers real bionics, both sides, and skips parts this build lacks")
    shuttle_src = read(SRC + r"\nobility\Building_ImperialCyberShuttle.cs")
    check("Building_CryptosleepCasket" in shuttle_src
          and "JobDefOf.EnterCryptosleepCasket" in shuttle_src
          and "CryptosleepSickness" not in shuttle_src
          and "PawnComponentsUtility.AddComponentsForSpawn" not in shuttle_src,
          "the shuttle reuses the casket entry job and ejects without sickness")
    check("DestroyMode.Vanish" in shuttle_src
          and "Shuttle_PawnExit" in shuttle_src
          and "flightStarted" in shuttle_src
          and "CanOpen => false" in shuttle_src,
          "the shuttle takes off, cannot be opened by hand and vanishes when the flight is over")
    check("SkyfallerMaker.MakeSkyfaller" in shuttle_src
          and "LandWithAnimation" in shuttle_src
          and "LeaveWithAnimation" in shuttle_src
          and "TwaiKsCyberShuttleIncoming" in shuttle_src
          and "TwaiKsCyberShuttleLeaving" in shuttle_src,
          "the shuttle descends and climbs away inside skyfallers instead of popping in and out")
    check("TwaiKsCyberArrived" in shuttle_src and "!returning" in shuttle_src,
          "the landing itself is what announces the arrived shuttle")
    skyfaller_src = read(SRC + r"\nobility\Skyfaller_ImperialCyberShuttle.cs")
    check("public class Skyfaller_ImperialCyberShuttle : Skyfaller" in skyfaller_src
          and "SpawnThings" in skyfaller_src
          and "IsBlueprint" in skyfaller_src
          and "IActiveTransporter" not in skyfaller_src,
          "the incoming skyfaller drops the shuttle on the pad and claims no transporters")
    clinic_src = read(SRC + r"\nobility\ImperialCyberClinicMapComponent.cs")
    check("MapComponent" in clinic_src and "IThingHolder" in clinic_src
          and "Scribe_Deep.Look" in clinic_src
          and "TryTransferToContainer" in clinic_src
          and "CellFinder.TryFindRandomCellNear" in clinic_src
          and "ShuttleCanLandHere" in clinic_src
          and "LandWithAnimation" in clinic_src,
          "the clinic is a saved map component that brings the patient back by air")
    cyber_worker_src = read(SRC + r"\nobility\RoyalTitlePermitWorker_CyberClinic.cs")
    check("Dialog_ChooseCyberPart" in cyber_worker_src
          and "DrawShuttleGhost" in cyber_worker_src
          and "ShuttleCanLandHere" in cyber_worker_src
          and "LandWithAnimation" in cyber_worker_src
          and "TwaiKsCyberIncoming" in cyber_worker_src,
          "the clinic permit picks a part, previews the shuttle and calls it in")
    check("RoyalTitlePermitWorker_ChooseApparelSet.ShouldRandomize" in cyber_worker_src,
          "the clinic respects hardcore/mercy randomisation")
    ender_src = read(SRC + r"\nobility\CyberClinicGameEnderPatch.cs")
    check("GameEnder" in ender_src and "CheckOrUpdateGameOver" in ender_src
          and "AnyFreeColonistAway" in ender_src,
          "a colony whose only colonist is at the clinic does not count as dead")
    approval_src = read(SRC + r"\nobility\SanguophageApprovalComponent.cs")
    check("GameComponent" in approval_src and "Scribe_Values.Look" in approval_src
          and "Award" in approval_src and "Join" in approval_src
          and "RankAt" in approval_src and "invited" in approval_src,
          "the approval scale is a saved GameComponent with ranks and awarding")
    approval_patch_src = read(SRC + r"\nobility\SanguophageApprovalPatches.cs")
    check("AvailableForPawn" in approval_patch_src
          and "FormBasicPermitInfo" in approval_patch_src
          and "MainButtonVisiblePostfix" in approval_patch_src,
          "the approval scale gates permits, annotates the card and adds the bottom-bar button")
    check("NobilityFeature.Enabled" in approval_patch_src
          and "ModsConfig.BiotechActive" in approval_patch_src,
          "the approval patches obey the feature switch and Biotech")
    check("OnPostTitleChanged" in approval_patch_src and "Acolyte" in approval_patch_src
          and "SendInvitation" in approval_patch_src,
          "the first Acolyte title sends the invitation letter")
    butler_src = read(SRC + r"\nobility\ButlerCommentPatch.cs")
    check("TwaiKsButlerComment" in butler_src and "Sanguophages" in butler_src
          and "selectedPermit" in butler_src and '"DropComment"' in butler_src,
          "the butler of Archduke Corvinus Nightblood replaces the caterer on his cards")
    check("SetCategoryButton" in approval_patch_src,
          "the Sanguophages tab is hidden in the category menu until the colony joins")
    letter_src = read(SRC + r"\nobility\ChoiceLetter_SanguophageInvitation.cs")
    check("ChoiceLetter" in letter_src and "Join()" in letter_src
          and "ClearInvitation" in letter_src and "Option_Postpone" in letter_src,
          "the invitation is a choice letter that can be postponed or refused")


    print("\n[feature enabled]")
    root = run_scenario(True)
    for name in REMOVALS:
        check(node_of(root, name) is None, "removed " + name)
    for name in MERGED_REMOVALS:
        check(node_of(root, name) is None, "merged away " + name)
    for name, expected in (("ApparelBasicSetDrop", 5), ("ApparelAdvancedSetDrop", 7),
                           ("ApparelEliteSetDrop", 2), ("SeedsAllSetDrop", 53)):
        permit = node_of(root, name)
        if permit is None:
            check(False, name + " exists")
            continue
        check(len(set_entries(permit)) == expected,
              "%s: %d selectable sets (want %d)" % (name, len(set_entries(permit)), expected))
        check(permit.findtext("workerClass") == WORKER, name + " uses the feature worker")
        check(extension_of(permit) is not None, name + " carries " + EXT_CLASS)
    seeds = node_of(root, "SeedsAllSetDrop")
    check(extension_of(seeds) is not None
          and extension_of(seeds).findtext("containsOverride") == SEEDS_CONTAINS_KEY,
          "seeds permit carries the %s override" % SEEDS_CONTAINS_KEY)

    # The two extra sets of the advanced apparel permit. Every garment wears an
    # ordinary material of the pack (no Vile's stuff), and the two items that
    # belong to optional mods/DLC are guarded so the set still works without them.
    advanced_sets = {li.findtext("key"): li
                     for li in set_entries(node_of(root, "ApparelAdvancedSetDrop"))}
    for key, wanted in ADVANCED_APPAREL_SETS.items():
        set_li = advanced_sets.get(key)
        check(set_li is not None, "advanced apparel: the '%s' set exists" % key)
        if set_li is None:
            continue
        got = [(li.findtext("thing"), li.findtext("stuff"), li.get("MayRequire"))
               for li in set_li.findall("items/li")]
        check(got == wanted, "advanced apparel: '%s' is %s (got %s)" % (key, wanted, got))
        viles = {stuff for _, stuff, _ in wanted if stuff in
                 ("Synthread", "Hyperweave", "AlphaPoly", "BetaPoly")}
        check(not viles, "advanced apparel: '%s' uses no special material" % key)
        check(all(li.findtext("quality") == "Good" for li in set_li.findall("items/li")),
              "advanced apparel: '%s' is good quality" % key)

    for name, (count, title, points, cooldown, honor, override) in WEAPON_PERMITS.items():
        permit = node_of(root, name)
        if permit is None:
            check(False, name + " exists")
            continue
        check(permit.findtext("workerClass") == WORKER, name + " uses the feature worker")
        check(permit.findtext("minTitle") == title, "%s: title %s" % (name, title))
        check(permit.findtext("permitPointCost") == points,
              "%s: costs %s permit points" % (name, points))
        check(permit.findtext("cooldownDays") == cooldown,
              "%s: %s days between drops" % (name, cooldown))
        royal_aid = permit.find("royalAid")
        check(royal_aid is not None and royal_aid.findtext("favorCost") == honor,
              "%s: honor cost %s" % (name, honor))
        ext = extension_of(permit)
        check(ext is not None, name + " carries " + EXT_CLASS)
        check(ext is not None and ext.findtext("containsOverride") == override,
              "%s: card override is %s" % (name, override))
        sets = set_entries(permit)
        check(len(sets) == count, "%s: %d weapon options (want %d)" % (name, len(sets), count))
        things, bad = [], []
        for set_li in sets:
            items = set_li.find("items")
            entries = items.findall("li") if items is not None else []
            if len(entries) != 1:
                bad.append("a set is not a single weapon")
                continue
            item = entries[0]
            things.append(item.findtext("thing"))
            if item.findtext("quality") != "Good" or item.findtext("qualityType") != "Specific":
                bad.append(str(item.findtext("thing")))
            ammo = item.findtext("ammoCount")
            if not ammo or int(ammo) <= 0:
                bad.append(str(item.findtext("thing")) + " (no ammo)")
        check(not bad, name + ": every option is one Good weapon with ammo"
              + ("" if not bad else " (bad: %s)" % sorted(set(bad))[:5]))
        check(len(things) == len(set(things)), name + ": no duplicate weapons")
        check("at random" in (permit.findtext("description") or ""),
              name + ": the card says the weapon is rolled at random")
    check(node_of(root, "RangedPermitTitle") is not None,
          "the Ranged category header is kept")
    random_src = read(SRC + r"\nobility\RoyalTitlePermitWorker_ChooseApparelSet.cs")
    check('category == "Ranged" || category == "Turrets"' in random_src,
          "ranged weapons and turrets always roll their option, whatever the settings say")
    check("settings.hardcore" in random_src,
          "hardcore mode still randomises the remaining pickers")
    card_src = read(SRC + r"\nobility\PermitCardTextPatch.cs")
    check("ApparelSetExtension.CountOf" in card_src,
          "the card prints the real stack size of a single-item option")

    # The assembly centres every card in one column, so only the row separates
    # them: two permits on one row would be drawn on top of each other and the
    # lower one could not be clicked.
    for category in ("Apparel", "Ranged", "Turrets", "Ammunition", "Colonists", "Animals", "Melee"):
        rows = []
        for permit_def in root.findall("RoyalTitlePermitDef"):
            if extension_of(permit_def) is None:
                continue
            for li in permit_def.find("modExtensions").findall("li"):
                if (li.get("Class") == "NobilityExpanded.PermitExtensionList"
                        and li.findtext("category") == category):
                    rows.append(li.findtext("row"))
        check(len(rows) > 1 and len(rows) == len(set(rows)),
              "%s permits use separate rows %s" % (category, sorted(rows)))

    for name, (title, points, cooldown, honor, prerequisite, items) in BALANCED_ARMOR.items():
        permit = node_of(root, name)
        if permit is None:
            check(False, name + " exists")
            continue
        check(permit.get("ParentName") == "DropResourcesUpdated",
              name + ": drops with the base worker (no picker)")
        check(permit.find("workerClass") is None, name + ": worker is not overridden")
        check(permit.findtext("minTitle") == title, "%s: title %s" % (name, title))
        check(permit.findtext("permitPointCost") == points,
              "%s: costs %s permit points" % (name, points))
        check(permit.findtext("cooldownDays") == cooldown,
              "%s: %s days between drops" % (name, cooldown))
        royal_aid = permit.find("royalAid")
        check(royal_aid is not None and royal_aid.findtext("favorCost") == honor,
              "%s: honor cost %s" % (name, honor))
        check(permit.findtext("prerequisite") == prerequisite,
              "%s: prerequisite %s" % (name, prerequisite or "none"))
        ext = permit.find("modExtensions/li")
        check(ext is not None and ext.get("Class") == "NobilityExpanded.PermitExtensionList"
              and ext.findtext("category") == "Armor",
              name + ": Armor category extension")
        markers = [li for li in permit.find("modExtensions").findall("li")
                   if (li.get("Class") or "").endswith("PermitCardItemsExtension")]
        check(bool(markers), name + ": card text marker (shows the material)")
        data = ext.find("itemData") if ext is not None else None
        entries = data.findall("li") if data is not None else []
        pairs = [(i.findtext("thing"), i.findtext("stuff")) for i in entries]
        check(pairs == items, "%s: fixed pack %s" % (name, pairs))

    for def_name, price in ULTRA_ARMOR_PRICE.items():
        permit = node_of(root, def_name)
        check(permit is not None and permit.findtext("permitPointCost") == price,
              "%s: costs %s permit points" % (def_name, price))

    # ---- Sanguophage privilege (the patch itself lives in the Biotech sub-folder)
    permit = node_of(root, "SanguophageImplant")
    check(permit is not None, "SanguophageImplant exists")
    if permit is not None:
        check(permit.get("ParentName") == "DropResourcesUpdated",
              "SanguophageImplant: drop-permit parent")
        check(permit.findtext("workerClass") == SANGUOPHAGE_WORKER,
              "SanguophageImplant uses the sanguophage worker")
        check(permit.findtext("minTitle") == "Acolyte",
              "SanguophageImplant: title Acolyte, like conventional tools")
        check(permit.findtext("permitPointCost") == "0",
              "SanguophageImplant: costs no permit points, only approval")
        check(permit.findtext("cooldownDays") == "17",
              "SanguophageImplant: 17 days between uses, like conventional tools")
        royal_aid = permit.find("royalAid")
        check(royal_aid is not None and royal_aid.findtext("favorCost") == "2",
              "SanguophageImplant: honor cost 2, like conventional tools")
        check(permit.findtext("usableOnWorldMap") == "false",
              "SanguophageImplant: map only (a world pawn cannot be targeted)")
        pel = permit.find("modExtensions/li")
        check(pel is not None and pel.findtext("category") == SANGUOPHAGE_CATEGORY
              and pel.findtext("row") == "1" and pel.findtext("column") == "0",
              "SanguophageImplant: Sanguophages category cell (0, 1)")
        rank_req = extension_class_of(permit, RANK_REQUIREMENT_CLASS)
        check(rank_req is not None and rank_req.findtext("minRank") == "TwaiKsSanguophageInitiate",
              "SanguophageImplant: requires the initiate rank")
        markers = [li for li in permit.find("modExtensions").findall("li")
                   if (li.get("Class") or "").endswith("PermitCardItemsExtension")]
        check(len(markers) == 1
              and markers[0].findtext("containsOverride") == "HMCContainsSanguophage",
              "SanguophageImplant: card override is HMCContainsSanguophage")


    # ---- Sanguophage thralls (Biotech sub-folder): a pair of hypnotised slaves
    permit = node_of(root, "VampireThrallsDrop")
    check(permit is not None, "VampireThrallsDrop exists")
    if permit is not None:
        check(permit.get("ParentName") == "DropAnimals",
              "VampireThrallsDrop: drop-pod parent (map only)")
        check(permit.findtext("workerClass") == THRALL_WORKER,
              "VampireThrallsDrop uses the thrall worker")
        check(permit.findtext("minTitle") == "Praetor",
              "VampireThrallsDrop: title Praetor, like ordinary colonists")
        check(permit.findtext("permitPointCost") == "0",
              "VampireThrallsDrop: costs no permit points, only approval")
        check(permit.findtext("cooldownDays") == "30",
              "VampireThrallsDrop: 30 days between calls, like ordinary colonists")
        royal_aid = permit.find("royalAid")
        check(royal_aid is not None and royal_aid.findtext("favorCost") == "10",
              "VampireThrallsDrop: honor cost 10, like ordinary colonists")
        pel = extension_class_of(permit, "NobilityExpanded.PermitExtensionList")
        check(pel is not None and pel.findtext("type") == "Permit"
              and pel.findtext("category") == SANGUOPHAGE_CATEGORY
              and pel.findtext("row") == "3" and pel.findtext("column") == "0",
              "VampireThrallsDrop: Sanguophages cell (0, 3)")
        rank_req = extension_class_of(permit, RANK_REQUIREMENT_CLASS)
        check(rank_req is not None and rank_req.findtext("minRank") == "TwaiKsSanguophageFollower",
              "VampireThrallsDrop: requires the follower rank")
        thralls = extension_class_of(permit, THRALL_EXT_CLASS)
        check(thralls is not None
              and thralls.findtext("count") == "2"
              and thralls.findtext("minCombatSkill") == "10"
              and thralls.findtext("maxCombatSkill") == "20"
              and thralls.findtext("hediff") == THRALL_HEDIFF,
              "VampireThrallsDrop: two thralls, combat skills 10..20, hypnosis")
        card = extension_class_of(permit, "TwaiKs.Nobility.PermitCardItemsExtension")
        check(card is not None and card.findtext("containsOverride") == THRALL_CONTAINS_KEY,
              "VampireThrallsDrop: card override is " + THRALL_CONTAINS_KEY)
        check(extension_of(permit) is None,
              "VampireThrallsDrop is a plain drop, not a picker")

    hediff = node_of_tag(root, "HediffDef", THRALL_HEDIFF)
    check(hediff is not None, THRALL_HEDIFF + " exists")
    if hediff is not None:
        check(hediff.findtext("isBad") == "true", THRALL_HEDIFF + ": is a bad hediff")
        check(hediff.findtext("everCurableByItem") == "false",
              THRALL_HEDIFF + ": cannot be cured by items")
        check(hediff.findtext("keepOnBodyPartRestoration") == "true",
              THRALL_HEDIFF + ": survives body part restoration")
        work = hediff.find("stages/li/statFactors/WorkSpeedGlobal")
        check(work is not None and work.text == "0.3",
              THRALL_HEDIFF + ": WorkSpeedGlobal x0.3")
        combat = (hediff.findall("stages/li/statFactors/ShootingAccuracyPawn")
                  + hediff.findall("stages/li/statFactors/MeleeHitChance"))
        check(not combat, THRALL_HEDIFF + ": combat stats are untouched")

    # ---- Sanguophage combat hypnosis (Biotech sub-folder): one enemy -> thrall
    permit = node_of(root, "SanguophageHypnosis")
    check(permit is not None, "SanguophageHypnosis exists")
    if permit is not None:
        check(permit.get("ParentName") == "DropResourcesUpdated",
              "SanguophageHypnosis: targeted parent")
        check(permit.findtext("workerClass") == HYPNOSIS_WORKER,
              "SanguophageHypnosis uses the hypnosis worker")
        check(permit.findtext("minTitle") == "Knight",
              "SanguophageHypnosis: title Knight, like drone strike")
        check(permit.findtext("permitPointCost") == "0",
              "SanguophageHypnosis: costs no permit points, only approval")
        check(permit.findtext("cooldownDays") == "18",
              "SanguophageHypnosis: 18 days between calls, like drone strike")
        royal_aid = permit.find("royalAid")
        check(royal_aid is not None and royal_aid.findtext("favorCost") == "3",
              "SanguophageHypnosis: honor cost 3, like drone strike")
        check(royal_aid is not None and royal_aid.findtext("targetingRange") == "64.9",
              "SanguophageHypnosis: 64.9 tile range, like drone strike")
        pel = extension_class_of(permit, "NobilityExpanded.PermitExtensionList")
        check(pel is not None and pel.findtext("type") == "Permit"
              and pel.findtext("category") == SANGUOPHAGE_CATEGORY
              and pel.findtext("row") == "4" and pel.findtext("column") == "0",
              "SanguophageHypnosis: Sanguophages cell (0, 4)")
        rank_req = extension_class_of(permit, RANK_REQUIREMENT_CLASS)
        check(rank_req is not None and rank_req.findtext("minRank") == "TwaiKsSanguophageOneOfUs",
              "SanguophageHypnosis: requires the one-of-us rank")
        ext = extension_class_of(permit, HYPNOSIS_EXT_CLASS)
        check(ext is not None and ext.findtext("hediff") == HYPNOSIS_HEDIFF,
              "SanguophageHypnosis: carries " + HYPNOSIS_HEDIFF)
        card = extension_class_of(permit, "TwaiKs.Nobility.PermitCardItemsExtension")
        check(card is not None and card.findtext("containsOverride") == HYPNOSIS_CONTAINS_KEY,
              "SanguophageHypnosis: card override is " + HYPNOSIS_CONTAINS_KEY)
        check(extension_of(permit) is None,
              "SanguophageHypnosis is a targeted permit, not a picker")

    hediff = node_of_tag(root, "HediffDef", HYPNOSIS_HEDIFF)
    check(hediff is not None, HYPNOSIS_HEDIFF + " exists")
    if hediff is not None:
        check(hediff.findtext("isBad") == "true", HYPNOSIS_HEDIFF + ": is a bad hediff")
        check(hediff.findtext("hediffClass") == "HediffWithComps",
              HYPNOSIS_HEDIFF + ": uses the comp class")
        check(hediff.findtext("initialSeverity") == "0.5",
              HYPNOSIS_HEDIFF + ": starts in the hypnosis stage")
        check(hediff.findtext("everCurableByItem") == "false",
              HYPNOSIS_HEDIFF + ": cannot be cured by items")
        comp = hediff.find("comps/li")
        check(comp is not None
              and comp.get("Class") == "TwaiKs.Nobility.HediffCompProperties_CombatHypnosis"
              and comp.findtext("hypnosisDays") == "3"
              and comp.findtext("crashHours") == "12"
              and comp.findtext("thought") == HYPNOSIS_THOUGHT,
              HYPNOSIS_HEDIFF + ": 3 days of hypnosis, 12 h crash, mood thought")
        stages = hediff.findall("stages/li")
        check(len(stages) == 2
              and stages[0].findtext("painFactor") == "0.5"
              and stages[1].findtext("minSeverity") == "1"
              and stages[1].findtext("capMods/li/capacity") == "Consciousness"
              and stages[1].findtext("capMods/li/setMax") == "0.01",
              HYPNOSIS_HEDIFF + ": half pain, then unconsciousness")
        work = hediff.findall("stages/li/statFactors/WorkSpeedGlobal")
        check(not work, HYPNOSIS_HEDIFF + ": work speed is untouched")

    thought = node_of_tag(root, "ThoughtDef", HYPNOSIS_THOUGHT)
    check(thought is not None, HYPNOSIS_THOUGHT + " exists")
    if thought is not None:
        check(thought.findtext("thoughtClass") == "Thought_Memory",
              HYPNOSIS_THOUGHT + ": is a memory thought")
        check(thought.findtext("stages/li/baseMoodEffect") == "100",
              HYPNOSIS_THOUGHT + ": +100 mood")

    # ---- Autodoc capsule (core patch folder): a twelve-hour healing pod
    permit = node_of(root, "AutodocDrop")
    check(permit is not None, "AutodocDrop exists")
    title, points, cooldown, honor, column, row = AUTODOC_VALUES
    if permit is not None:
        check(permit.get("ParentName") == "DropResourcesUpdated",
              "AutodocDrop: targeted drop-permit parent")
        check(permit.findtext("workerClass") == AUTODOC_WORKER,
              "AutodocDrop uses the autodoc worker")
        check(permit.findtext("minTitle") == title,
              "AutodocDrop: title %s, like the medicine/food order" % title)
        check(permit.findtext("permitPointCost") == points,
              "AutodocDrop: costs %s permit point, like the medicine/food order" % points)
        check(permit.findtext("cooldownDays") == cooldown,
              "AutodocDrop: %s days between drops, like the medicine/food order" % cooldown)
        royal_aid = permit.find("royalAid")
        check(royal_aid is not None and royal_aid.findtext("favorCost") == honor,
              "AutodocDrop: honor cost %s, like the medicine/food order" % honor)
        check(royal_aid is not None and royal_aid.findtext("targetingRange") == "39.9",
              "AutodocDrop: 39.9 tile drop range")
        check(permit.findtext("usableOnWorldMap") == "false",
              "AutodocDrop: map only (a world pawn cannot be dropped at)")
        pel = extension_class_of(permit, "NobilityExpanded.PermitExtensionList")
        check(pel is not None and pel.findtext("type") == "Permit"
              and pel.findtext("category") == "Resources"
              and pel.findtext("row") == row and pel.findtext("column") == column,
              "AutodocDrop: Resources cell (%s, %s)" % (column, row))
        card = extension_class_of(permit, "TwaiKs.Nobility.PermitCardItemsExtension")
        check(card is not None and card.findtext("containsOverride") == AUTODOC_CONTAINS_KEY,
              "AutodocDrop: card override is " + AUTODOC_CONTAINS_KEY)
        check(extension_of(permit) is None,
              "AutodocDrop is a targeted permit, not a picker")

    capsule = node_of_tag(root, "ThingDef", AUTODOC_BUILDING)
    check(capsule is not None, AUTODOC_BUILDING + " exists")
    if capsule is not None:
        check(capsule.findtext("thingClass") == AUTODOC_BUILDING_CLASS,
              AUTODOC_BUILDING + ": uses our building class")
        check(capsule.findtext("tickerType") == "Normal",
              AUTODOC_BUILDING + ": ticks every frame (treatment and lifetime)")
        check(capsule.findtext("size") == "(1,2)"
              and capsule.findtext("defaultPlacingRot") == "North",
              AUTODOC_BUILDING + ": 1x2 capsule placed north, like the casket")
        check(capsule.findtext("hasInteractionCell") == "true"
              and capsule.findtext("interactionCellOffset") == "(1,0,0)",
              AUTODOC_BUILDING + ": pawns walk up to its side")
        check(capsule.findtext("building/isPlayerEjectable") == "true",
              AUTODOC_BUILDING + ": the enter job does not warn about a permanent casket")
        check(capsule.find("designationCategory") is None,
              AUTODOC_BUILDING + ": not buildable from the architect menu")
        check(capsule.findtext("graphicData/texPath")
              == "Things/Building/Ship/ShipCryptosleepCasket",
              AUTODOC_BUILDING + ": reuses the vanilla casket art")

    # ---- Imperial cybernetic clinic (Prosthetics): a part choice and a shuttle
    permit = node_of(root, "CyberClinic")
    check(permit is not None, "CyberClinic exists")
    title, points, cooldown, honor, column, row = CYBER_VALUES
    if permit is not None:
        check(permit.get("ParentName") == "DropResourcesUpdated",
              "CyberClinic: targeted drop-permit parent")
        check(permit.findtext("workerClass") == CYBER_WORKER,
              "CyberClinic uses the clinic worker")
        check(permit.findtext("minTitle") == title,
              "CyberClinic: title %s, like the cybernetic prosthetic drop" % title)
        check(permit.findtext("permitPointCost") == points,
              "CyberClinic: costs %s permit points" % points)
        check(permit.findtext("cooldownDays") == cooldown,
              "CyberClinic: %s days between flights" % cooldown)
        royal_aid = permit.find("royalAid")
        check(royal_aid is not None and royal_aid.findtext("favorCost") == honor,
              "CyberClinic: honor cost %s" % honor)
        check(royal_aid is not None and royal_aid.findtext("targetingRange") == "44.9",
              "CyberClinic: 44.9 tile landing range, like the vanilla shuttle")
        check(permit.findtext("usableOnWorldMap") == "false",
              "CyberClinic: map only (a shuttle cannot land on the world map)")
        pel = extension_class_of(permit, "NobilityExpanded.PermitExtensionList")
        check(pel is not None and pel.findtext("type") == "Permit"
              and pel.findtext("category") == "Prosthetics"
              and pel.findtext("row") == row and pel.findtext("column") == column,
              "CyberClinic: Prosthetics cell (%s, %s)" % (column, row))
        card = extension_class_of(permit, "TwaiKs.Nobility.PermitCardItemsExtension")
        check(card is not None and card.findtext("containsOverride") == CYBER_CONTAINS_KEY,
              "CyberClinic: card override is " + CYBER_CONTAINS_KEY)
        check(extension_of(permit) is None,
              "CyberClinic is a targeted permit, not a picker")

    prosthetic = node_of(root, CYBER_PROSTHETIC)
    check(prosthetic is not None
          and prosthetic.findtext("permitPointCost") == CYBER_PROSTHETIC_COST,
          "%s: costs %s permit points" % (CYBER_PROSTHETIC, CYBER_PROSTHETIC_COST))

    shuttle = node_of_tag(root, "ThingDef", CYBER_SHUTTLE)
    check(shuttle is not None, CYBER_SHUTTLE + " exists")
    if shuttle is not None:
        check(shuttle.findtext("thingClass") == CYBER_SHUTTLE_CLASS,
              CYBER_SHUTTLE + ": uses our shuttle class")
        check(shuttle.findtext("tickerType") == "Normal",
              CYBER_SHUTTLE + ": ticks every frame (boarding and returning)")
        check(shuttle.findtext("size") == "(5,3)"
              and shuttle.findtext("terrainAffordanceNeeded") == "Light",
              CYBER_SHUTTLE + ": 5x3, same footprint as the vanilla shuttle")
        check(shuttle.findtext("hasInteractionCell") == "true"
              and shuttle.findtext("interactionCellOffset") == "(0, 0, -2)",
              CYBER_SHUTTLE + ": pawns walk up to its side")
        check(shuttle.findtext("building/isPlayerEjectable") == "true",
              CYBER_SHUTTLE + ": the enter job does not warn about a permanent casket")
        check(shuttle.find("designationCategory") is None,
              CYBER_SHUTTLE + ": not buildable from the architect menu")
        check(shuttle.find("isCryptosleepCasket") is None,
              CYBER_SHUTTLE + ": pawns do not mistake it for a real cryptosleep casket")
        graphic = shuttle.find("graphicData")
        check(graphic is not None and graphic.findtext("texPath") == CYBER_TEXTURE_PATH,
              CYBER_SHUTTLE + ": wears the Trauma Team art of the clinic's own texture")
        check(graphic is not None and graphic.findtext("graphicClass") == "Graphic_Single"
              and graphic.findtext("drawSize") == "(5,3)"
              and graphic.find("color") is None,
              CYBER_SHUTTLE + ": drawn flat over the whole 5x3 pad and not tinted grey")
        texture = os.path.join(MOD, CYBER_TEXTURE_FOLDER.replace("/", "\\"),
                               CYBER_TEXTURE_FILE)
        check(os.path.isfile(texture),
              CYBER_SHUTTLE + ": the shuttle art is copied into the feature folder")
        if os.path.isfile(texture):
            width, height = png_size(texture)
            check(abs((width / float(height)) - (5.0 / 3.0)) < 0.02,
                  "%s: the art keeps the 5:3 of the pad, so it is not squashed (%dx%d)"
                  % (CYBER_SHUTTLE, width, height))

    # The descent and the ascent: the shuttle is carried by skyfallers instead of
    # popping onto the pad, and both of them draw the same Trauma Team art.
    for def_name, curves, class_name in (
            (CYBER_INCOMING_SKYFALLER, "landing", CYBER_SKYFALLER_CLASS),
            (CYBER_LEAVING_SKYFALLER, "take-off", "")):
        skyfaller = node_of_tag(root, "ThingDef", def_name)
        check(skyfaller is not None, def_name + " exists")
        if skyfaller is None:
            continue
        check(skyfaller.get("ParentName") == "ShuttleSkyfallerBase",
              def_name + ": inherits the vanilla shuttle skyfaller")
        check((skyfaller.findtext("thingClass") or "") == class_name,
              def_name + ": uses the skyfaller class it needs")
        check(skyfaller.findtext("size") == "(5,3)",
              def_name + ": covers the same 5x3 as the shuttle")
        check(skyfaller.findtext("graphicData/texPath") == CYBER_TEXTURE_PATH,
              def_name + ": the flying shuttle is the same Trauma Team art")
        fall = skyfaller.find("skyfaller")
        check(fall is not None, def_name + ": has skyfaller properties")
        if fall is None:
            continue
        if curves == "landing":
            check(fall.findtext("reversed") in (None, "false")
                  and fall.findtext("anticipationSound") == "Shuttle_Landing"
                  and fall.findtext("ticksToImpactRange") == "200~250"
                  and fall.find("rotationCurve") is not None,
                  def_name + ": comes down like the imperial shuttle, with its landing sound")
            check(fall.findtext("minimalRoofDestruction") == "true",
                  def_name + ": a roof over the pad does not stop it")
        else:
            check(fall.findtext("reversed") == "true"
                  and fall.findtext("anticipationSound") == "Shuttle_Leaving"
                  and fall.findtext("zPositionCurve") is not None,
                  def_name + ": climbs away with the vanilla take-off curves and sound")

    # ---- The sanguophages' approval scale (Biotech sub-folder)
    categories = resolve(root, 'Defs/NobilityExpanded.RoyaltyPermitCategoryTableDef'
                         '[defName="PermitCategoryTable"]/categories')
    category_names = [li.text for li in categories.findall("li")] if categories is not None else []
    check(SANGUOPHAGE_CATEGORY in category_names,
          "the Sanguophages category is listed in PermitCategoryTable")
    check("Prosthetics" in category_names,
          "the Prosthetics category is listed in PermitCategoryTable")
    for def_name, min_points, order in SANGUOPHAGE_RANKS:
        rank = node_of_tag(root, "TwaiKs.Nobility.SanguophageRankDef", def_name)
        check(rank is not None, def_name + " exists")
        if rank is not None:
            check(rank.findtext("minPoints") == min_points and rank.findtext("order") == order,
                  "%s: %s approval, order %s" % (def_name, min_points, order))

    button = node_of_tag(root, "MainButtonDef", "TwaiKsSanguophageApproval")
    check(button is not None, "the approval scale button exists")
    if button is not None:
        check(button.findtext("tabWindowClass") == SANGUOPHAGE_MAIN_TAB,
              "the button opens the approval scale tab")
        check(button.findtext("iconPath") == SANGUOPHAGE_BUTTON_ICON,
              "the button uses the bloodfeeder icon")
        check(button.findtext("minimized") == "true"
              and button.findtext("validWithoutMap") == "true",
              "the button is a compact icon available without a map")

    # ---- The sanguophages' sacrifice (Ideology sub-folder)
    for tag, def_name in (("RitualBehaviorDef", SANGUOPHAGE_RITUAL_BEHAVIOR),
                          ("RitualOutcomeEffectDef", SANGUOPHAGE_RITUAL_OUTCOME),
                          ("RitualPatternDef", SANGUOPHAGE_RITUAL_PATTERN),
                          ("PreceptDef", SANGUOPHAGE_RITUAL_PRECEPT)):
        check(node_of_tag(root, tag, def_name) is not None,
              "%s %s exists" % (tag, def_name))
    outcome = node_of_tag(root, "RitualOutcomeEffectDef", SANGUOPHAGE_RITUAL_OUTCOME)
    if outcome is not None:
        check(outcome.findtext("workerClass") == SANGUOPHAGE_RITUAL_WORKER,
              "the sacrifice pays approval through our outcome worker")
    behavior = node_of_tag(root, "RitualBehaviorDef", SANGUOPHAGE_RITUAL_BEHAVIOR)
    if behavior is not None:
        roles = {li.findtext("id") for li in behavior.findall("roles/li")}
        check("prisoner" in roles,
              "the sacrifice has the prisoner role (the cutter is inherited)")
        stages = behavior.findall("stages/li")
        check(len(stages) == 4,
              "the sacrifice has four stages (%d)" % len(stages))
        duties = {li.findtext("dutyDef") for li in behavior.findall("stages/li/roleBehaviors/li")}
        check("Sacrifice" in duties,
              "the sacrifice actually kills the prisoner (Sacrifice duty)")
    pattern = node_of_tag(root, "RitualPatternDef", SANGUOPHAGE_RITUAL_PATTERN)
    if pattern is not None:
        check(pattern.findtext("ritualBehavior") == SANGUOPHAGE_RITUAL_BEHAVIOR
              and pattern.findtext("ritualOutcomeEffect") == SANGUOPHAGE_RITUAL_OUTCOME,
              "the ritual pattern points at our behaviour and outcome")
    precept = node_of_tag(root, "PreceptDef", SANGUOPHAGE_RITUAL_PRECEPT)
    if precept is not None:
        check(precept.findtext("ritualPatternBase") == SANGUOPHAGE_RITUAL_PATTERN,
              "the precept uses the sacrifice pattern")
        check(precept.findtext("selectionWeight") == "0",
              "the precept is never generated on its own, only added by us")

    # ---- The village raid (Core patch)
    village_faction = node_of_tag(root, "FactionDef", VILLAGE_FACTION)
    check(village_faction is not None, "the one-off village faction exists")
    if village_faction is not None:
        check(village_faction.findtext("requiredCountAtGameStart") == "0"
              and village_faction.findtext("settlementGenerationWeight") == "0",
              "the village faction is never generated with the world")
    village_site = node_of_tag(root, "SitePartDef", VILLAGE_SITE)
    check(village_site is not None, "the village site part exists")
    if village_site is not None:
        check(village_site.findtext("minThreatPoints") == "40",
              "the village is small enough for two or three villagers")
    village_gen = node_of_tag(root, "GenStepDef", VILLAGE_SITE)
    check(village_gen is not None, "the village map generation step exists")
    if village_gen is not None:
        check(village_gen.findtext("linkWithSite") == VILLAGE_SITE
              and village_gen.find("genStep") is not None,
              "the village step is linked to its site part")
        size = village_gen.findtext("genStep/size")
        check(size is not None and int(size) >= 12,
              "the village rect is big enough for SymbolResolver_Settlement (%s)" % size)

    # Every Sanguophages card is centred by the assembly, so the rows must differ.
    approval_rows = []
    for permit_def in root.findall("RoyalTitlePermitDef"):
        pel = extension_class_of(permit_def, "NobilityExpanded.PermitExtensionList")
        if (pel is not None and pel.findtext("category") == SANGUOPHAGE_CATEGORY
                and pel.findtext("type") == "Permit"):
            approval_rows.append(pel.findtext("row"))
    check(sorted(approval_rows) == ["1", "2", "3", "4"],
          "Sanguophages permits use rows 1..4 (%s)" % sorted(approval_rows))

    # The dark plate above the cards, like ColonistsPermitTitle.
    header = node_of(root, "SanguophagesPermitTitle")
    check(header is not None, "the Sanguophages category plate exists")
    if header is not None:
        plate = extension_class_of(header, "NobilityExpanded.PermitExtensionList")
        check(plate is not None and plate.findtext("type") == "Title"
              and plate.findtext("category") == SANGUOPHAGE_CATEGORY
              and plate.findtext("row") == "0",
              "the Sanguophages plate is a Title on row 0")

    # The base mod's hemogen packs move into the tab and ask for the initiate
    # rank; their own requirements stay untouched.
    hemogen = node_of(root, "VampiresFoodDrop")
    check(hemogen is not None, "VampiresFoodDrop exists")
    if hemogen is not None:
        cell = extension_class_of(hemogen, "NobilityExpanded.PermitExtensionList")
        check(cell is not None and cell.findtext("category") == SANGUOPHAGE_CATEGORY
              and cell.findtext("row") == "2",
              "hemogen packs sit in the Sanguophages tab, row 2")
        check(hemogen.findtext("minTitle") == "Acolyte"
              and hemogen.findtext("permitPointCost") == "0"
              and hemogen.findtext("cooldownDays") == "10"
              and hemogen.find("royalAid") is not None
              and hemogen.find("royalAid").findtext("favorCost") == "6",
              "hemogen packs keep the base mod's requirements, without permit points")
        rank_req = extension_class_of(hemogen, RANK_REQUIREMENT_CLASS)
        check(rank_req is not None
              and rank_req.findtext("minRank") == "TwaiKsSanguophageInitiate",
              "hemogen packs require the initiate rank")

    # Every Colonists card is centred by the assembly, so the rows must differ.
    colonist_rows = []
    for permit_def in root.findall("RoyalTitlePermitDef"):
        pel = extension_class_of(permit_def, "NobilityExpanded.PermitExtensionList")
        if (pel is not None and pel.findtext("category") == "Colonists"
                and pel.findtext("type") == "Permit"):
            colonist_rows.append(pel.findtext("row"))
    check(len(colonist_rows) == len(set(colonist_rows)),
          "Colonists permits use separate rows %s" % sorted(colonist_rows))


    # This category keeps the base two-column grid (our picking permits are not
    # here, nothing is centred), so a reused cell would overlap just as badly.
    cells = []
    for permit_def in root.findall("RoyalTitlePermitDef"):
        extensions = permit_def.find("modExtensions")
        if extensions is None:
            continue
        for li in extensions.findall("li"):
            if (li.get("Class") == "NobilityExpanded.PermitExtensionList"
                    and li.findtext("category") == "Armor"):
                cells.append((li.findtext("row"), li.findtext("column")))
    check(len(cells) == len(set(cells)),
          "Armor permits use separate grid cells (%d cards)" % len(cells))

    armor_rows = {
        "BalancedArmorDrop": "6", "BalancedArmorDropPlus": "6",
        "AccessoriesPermitSmallTitle": "7",
        "SoldierAccessoriesAltDrop": "8", "SoldierAccessoriesDrop": "8",
        "ShieldBeltDrop": "9",
        "ShieldHeavyBeltDrop": "10",
        "ShieldRangedBeltDrop": "11", "ShieldQRBeltDrop": "11",
    }
    for name, row in armor_rows.items():
        permit = node_of(root, name)
        ext = permit.find("modExtensions/li") if permit is not None else None
        got = ext.findtext("row") if ext is not None else None
        check(got == row, "%s sits on row %s (got %s)" % (name, row, got))

    for name, spec in MERGED.items():
        category, row, parent, title, points, cooldown, honor, count, override, prerequisite = spec
        permit = node_of(root, name)
        if permit is None:
            check(False, name + " exists")
            continue
        check(permit.get("ParentName") == parent, "%s: parent %s" % (name, parent))
        check(permit.findtext("workerClass") == WORKER, name + " uses the feature worker")
        check(permit.findtext("minTitle") == title, "%s: title %s" % (name, title))
        check(permit.findtext("permitPointCost") == points,
              "%s: costs %s permit points" % (name, points))
        check(permit.findtext("cooldownDays") == cooldown,
              "%s: %s days between drops" % (name, cooldown))
        royal_aid = permit.find("royalAid")
        check(royal_aid is not None and royal_aid.findtext("favorCost") == honor,
              "%s: honor cost %s" % (name, honor))
        check(permit.findtext("prerequisite") == prerequisite,
              "%s: prerequisite %s" % (name, prerequisite or "none"))
        pel = permit.find("modExtensions/li")
        check(pel is not None and pel.findtext("category") == category
              and pel.findtext("row") == row,
              "%s: %s category, row %s" % (name, category, row))
        ext = extension_of(permit)
        if override:
            check(ext is not None and ext.findtext("containsOverride") == override,
                  "%s: card override is %s" % (name, override))
        else:
            check(ext is not None and ext.findtext("containsOverride") is None
                  and ext.findtext("listOptions") == "true",
                  name + ": card lists the options one per line")
        sets = set_entries(permit)
        check(len(sets) == count, "%s: %d options (want %d)" % (name, len(sets), count))
        bad, seen = [], []
        for set_li in sets:
            pawn = set_li.find("pawn")
            items_node = set_li.find("items")
            if pawn is not None:
                key = "%s:%s" % (pawn.findtext("pawn"), pawn.findtext("genderInfo") or "")
            elif items_node is not None:
                entries = items_node.findall("li")
                if len(entries) != 1:
                    bad.append("a set is not a single item")
                    continue
                key = entries[0].findtext("thing")
            else:
                bad.append("option has neither pawn nor items")
                continue
            if not key:
                bad.append("option without a def")
            elif key in seen:
                bad.append("duplicate " + str(key))
            seen.append(key)
        check(not bad, name + ": every option is one item or one pawn"
              + ("" if not bad else " (bad: %s)" % bad[:4]))

    turret_bad = []
    for name in ("TurretsMedievalSetDrop", "TurretsStandardSetDrop", "TurretsArtillerySetDrop",
                 "TurretsAutoSetDrop", "TurretsAdvancedSetDrop"):
        for li in set_entries(node_of(root, name)):
            item = li.find("items/li")
            if (item is None or item.findtext("isTurret") != "true"
                    or int(item.findtext("ammoCount") or 0) <= 0):
                turret_bad.append(name)
    check(not turret_bad, "turret options are minified turrets with ammo")

    standard_things = {li.findtext("items/li/thing")
                       for li in set_entries(node_of(root, "TurretsStandardSetDrop"))}
    check("LightMissileSystem" not in standard_things
          and "Turret_TOWLauncher" not in standard_things,
          "standard turrets no longer include the Javelin or the TOW")
    for name in ("TurretsMedievalSetDrop", "TurretsStandardSetDrop", "TurretsArtillerySetDrop",
                 "TurretsAutoSetDrop", "TurretsAdvancedSetDrop"):
        permit = node_of(root, name)
        check(permit is not None and "at random" in (permit.findtext("description") or ""),
              name + ": the card says the turret is rolled at random")
    standard_desc = node_of(root, "TurretsStandardSetDrop").findtext("description") or ""
    check("anti-tank" not in standard_desc,
          "standard turrets no longer promise an anti-tank system")

    header = node_of(root, "TurretsPermitTitle")
    header_pel = header.find("modExtensions/li") if header is not None else None
    check(header is not None and header_pel is not None
          and header_pel.findtext("type") == "Title"
          and header_pel.findtext("category") == "Turrets"
          and header_pel.findtext("row") == "0",
          "Turrets keeps its title plate at the top")
    found_ammo = {}
    for name in ("TurretsMedievalSetDrop", "TurretsStandardSetDrop", "TurretsArtillerySetDrop",
                 "TurretsAutoSetDrop", "TurretsAdvancedSetDrop"):
        for li in set_entries(node_of(root, name)):
            item = li.find("items/li")
            if item is not None:
                found_ammo[item.findtext("thing")] = item.findtext("ammoCount")
    for thing, ammo in TURRET_AMMO.items():
        check(found_ammo.get(thing) == ammo,
              "%s comes with %s rounds (got %s)" % (thing, ammo, found_ammo.get(thing)))

    civilian = {li.findtext("items/li/thing") for li in set_entries(node_of(root, "AmmoCivilianSetDrop"))}
    military = {li.findtext("items/li/thing") for li in set_entries(node_of(root, "AmmoMilitarySetDrop"))}
    british = {"Ammo_303British_FMJ", "Ammo_303British_AP", "Ammo_303British_HP"}
    check(british <= civilian, ".303 British moved into civilian calibers")
    check(not (british & military), ".303 British no longer in military calibers")

    regular_permit = node_of(root, "AnimalsRegularSetDrop")
    check(regular_permit is not None and regular_permit.findtext("label") == "basic animals",
          "animals permit is called basic animals")
    regular_desc = regular_permit.findtext("description") if regular_permit is not None else ""
    check("farm" not in regular_desc and "basic animal" in regular_desc,
          "basic animals description says basic, not farm")

    for name, (column, row, title, points, cooldown, honor, count, override) in RESOURCE_MERGES.items():
        permit = node_of(root, name)
        if permit is None:
            check(False, name + " exists")
            continue
        check(permit.get("ParentName") == "DropOutfitTitle",
              name + ": feature worker/parent")
        check(permit.findtext("workerClass") == WORKER, name + " uses the feature worker")
        check(permit.findtext("minTitle") == title, "%s: title %s" % (name, title))
        check(permit.findtext("permitPointCost") == points,
              "%s: costs %s permit points" % (name, points))
        check(permit.findtext("cooldownDays") == cooldown,
              "%s: %s days between drops" % (name, cooldown))
        royal_aid = permit.find("royalAid")
        check(royal_aid is not None and royal_aid.findtext("favorCost") == honor,
              "%s: honor cost %s" % (name, honor))
        pel = permit.find("modExtensions/li")
        check(pel is not None and pel.findtext("category") == "Resources"
              and pel.findtext("column") == column and pel.findtext("row") == row,
              "%s: Resources cell (%s, %s)" % (name, column, row))
        ext = extension_of(permit)
        if override:
            check(ext is not None and ext.findtext("containsOverride") == override,
                  "%s: card override is %s" % (name, override))
        else:
            check(ext is not None and ext.findtext("containsOverride") is None,
                  name + ": the card lists every item itself")
        sets = set_entries(permit)
        check(len(sets) == count, "%s: %d options (want %d)" % (name, len(sets), count))
        check(all(li.find("items") is not None for li in sets),
              name + ": every option carries items")

    precious = {li.findtext("items/li/thing"): li.findtext("items/li/count")
                for li in set_entries(node_of(root, "ResourcesPreciousDrop"))}
    for thing, count in PRECIOUS_COUNTS.items():
        check(precious.get(thing) == count,
              "precious ores: %s x%s (got %s)" % (thing, count, precious.get(thing)))
    check("SilverBar" in precious and "GoldBar" in precious,
          "precious ores: the smelted bars came along from the old special metals")
    shuttle_def, shuttle_points, shuttle_days = SHUTTLE_VALUES
    shuttle = node_of(root, shuttle_def)
    check(shuttle is not None
          and shuttle.findtext("permitPointCost") == shuttle_points
          and shuttle.findtext("cooldownDays") == shuttle_days,
          "the transport shuttle costs %s point and waits %s days"
          % (shuttle_points, shuttle_days))

    for def_name, changes in COUNT_CHANGES.items():
        permit = node_of(root, def_name)
        data = permit.find("modExtensions/li/itemData") if permit is not None else None
        found = {}
        if data is not None:
            for entry in data.findall("li"):
                found[entry.findtext("thing")] = entry.findtext("count")
        for thing, count in changes.items():
            check(found.get(thing) == count,
                  "%s: %s x%s (got %s)" % (def_name, thing, count, found.get(thing)))

    regular = {li.findtext("pawn/pawn"): li.findtext("pawn/count")
               for li in set_entries(node_of(root, "AnimalsRegularSetDrop"))}
    check(regular.get("Megasloth") == "1", "regular animals: one megasloth")
    check(regular.get("Megabadger") == "1", "regular animals: one megabadger")
    check("SmilodonPop" not in regular, "regular animals: no sabretooth tiger")
    check("Cow" in regular and "Chicken" in regular and "Bear_Grizzly" in regular,
          "regular animals: milk, egg and war beasts included")
    elite = {li.findtext("pawn/pawn"): li.findtext("pawn/count")
             for li in set_entries(node_of(root, "AnimalsEliteSetDrop"))}
    check(elite.get("SmilodonPop") == "2", "elite animals: a pair of sabretooth tigers")
    check("Thrumbo" in elite and "Terramorph" in elite, "elite animals: mythical and exotic")
    highmate = sorted(li.findtext("pawn/genderInfo")
                      for li in set_entries(node_of(root, "ColonistHighmateSetDrop")))
    check(highmate == ["Female", "Male"], "highmate options: female and male")
    colonist_keys = {li.findtext("key") for li in set_entries(node_of(root, "ColonistsSetDrop"))}
    check(None not in colonist_keys and len(colonist_keys) == 12,
          "colonist options carry keyed names (%d)" % len(colonist_keys))

    print("\n[vfe empire]")
    vfe_root = run_scenario(True, with_vfe=True)
    for name, title in (("BalancedArmorDrop", "Margrave"),
                        ("BalancedArmorDropPlus", "Consul")):
        permit = node_of(vfe_root, name)
        check(permit is not None and permit.findtext("minTitle") == title,
              "%s: title %s with VFE Empire" % (name, title))

    picker_patches = "".join(read(p) for p in feature_files
                             if os.path.basename(p) != "20_BalancedArmor.xml")
    check("<itemData>" not in picker_patches,
          "picker permits carry no itemData (the base mod would draw it twice)")
    all_defs = "".join(read(p) for p in feature_files)
    check("Contains:" not in all_defs, "descriptions do not repeat the card's Contains block")

    print("\n[feature disabled]")
    off_root = run_scenario(False)
    check(all(node_of(off_root, name) is not None for name in REMOVALS),
          "switched off: base permits are untouched")
    check(all(node_of(off_root, name) is not None for name in MERGED_REMOVALS),
          "switched off: merged base permits are untouched")
    check(all(node_of(off_root, name) is None
              for name in ["ApparelBasicSetDrop", "ApparelAdvancedSetDrop",
                           "ApparelEliteSetDrop", "SeedsAllSetDrop"]
              + list(WEAPON_PERMITS) + list(BALANCED_ARMOR)
              + [name for name in MERGED if name != "PetAnimalDrop"]  # exists in the base mod
              + list(RESOURCE_MERGES)
              + ["SanguophageImplant", "VampireThrallsDrop", "SanguophageHypnosis"]),
          "switched off: none of the TwaiKs permits are added")
    check(node_of_tag(off_root, "ThingDef", AUTODOC_BUILDING) is None,
          "switched off: no autodoc capsule is added")
    check(node_of(off_root, "AutodocDrop") is None,
          "switched off: no autodoc permit is added")
    check(node_of(off_root, "CyberClinic") is None,
          "switched off: no cyber clinic permit is added")
    check(node_of_tag(off_root, "ThingDef", CYBER_SHUTTLE) is None,
          "switched off: no imperial medical shuttle is added")
    check(node_of_tag(off_root, "ThingDef", CYBER_INCOMING_SKYFALLER) is None
          and node_of_tag(off_root, "ThingDef", CYBER_LEAVING_SKYFALLER) is None,
          "switched off: no shuttle skyfallers are added")
    check(node_of_tag(off_root, "HediffDef", THRALL_HEDIFF) is None,
          "switched off: the thrall hypnosis is not added")
    check(node_of_tag(off_root, "HediffDef", HYPNOSIS_HEDIFF) is None,
          "switched off: the combat hypnosis is not added")
    check(node_of_tag(off_root, "ThoughtDef", HYPNOSIS_THOUGHT) is None,
          "switched off: the combat hypnosis thought is not added")
    check(node_of_tag(off_root, "TwaiKs.Nobility.SanguophageRankDef",
                      "TwaiKsSanguophageInitiate") is None,
          "switched off: no approval ranks are added")
    check(node_of_tag(off_root, "MainButtonDef", "TwaiKsSanguophageApproval") is None,
          "switched off: no approval scale button is added")
    check(node_of_tag(off_root, "PreceptDef", SANGUOPHAGE_RITUAL_PRECEPT) is None,
          "switched off: no sacrifice ritual is added")
    check(node_of_tag(off_root, "SitePartDef", VILLAGE_SITE) is None
          and node_of_tag(off_root, "FactionDef", VILLAGE_FACTION) is None,
          "switched off: no village is added")
    off_categories = resolve(off_root, 'Defs/NobilityExpanded.RoyaltyPermitCategoryTableDef'
                              '[defName="PermitCategoryTable"]/categories')
    off_names = [li.text for li in off_categories.findall("li")] if off_categories is not None else []
    check(SANGUOPHAGE_CATEGORY not in off_names,
          "switched off: the category table is untouched")

    print("\n[night grass (odyssey)]")
    nightgrass_file = os.path.join(MOD, NIGHTGRASS_FOLDER.replace("/", "\\"),
                                   "Patches", NIGHTGRASS_PATCH)
    check(os.path.isfile(nightgrass_file), "night grass patch exists")
    if os.path.isfile(ODYSSEY_PLANTS):
        original = nightgrass_document()
        plant = node_of_tag(original, "ThingDef", NIGHTGRASS_PLANT)
        check(plant is not None, "Plant_Nightgrass is present in the installed Odyssey")
        plant_node = plant.find("plant") if plant is not None else None
        check(plant_node is not None and plant_node.find("harvestedThingDef") is None,
              "the DLC plant has no harvest fields (cutting it drops nothing)")
        on_plant = node_of_tag(run_nightgrass_scenario(True), "ThingDef",
                               NIGHTGRASS_PLANT).find("plant")
        check(on_plant.findtext("harvestedThingDef") == NIGHTGRASS_THING,
              "enabled: cutting night grass yields " + NIGHTGRASS_THING)
        check(on_plant.findtext("harvestYield") == NIGHTGRASS_YIELD,
              "enabled: %s per plant, same as ordinary grass" % NIGHTGRASS_YIELD)
        check(on_plant.findtext("harvestTag") == "Standard",
              "enabled: harvest tag Standard, like ordinary grass")
        check(on_plant.findtext("harvestMinGrowth") == NIGHTGRASS_MIN_GROWTH,
              "enabled: harvest from %s growth, like ordinary grass" % NIGHTGRASS_MIN_GROWTH)
        check(on_plant.findtext("harvestWork") == "40" and on_plant.findtext("growDays") == "5.0",
              "the DLC growth and harvest work stay untouched")
        off_plant = node_of_tag(run_nightgrass_scenario(False), "ThingDef",
                                NIGHTGRASS_PLANT).find("plant")
        check(off_plant.find("harvestedThingDef") is None,
              "switched off: night grass keeps the DLC values")
    else:
        print("  skip the Odyssey plant checks: " + ODYSSEY_PLANTS + " not found")

    print("\n[willowgill (odyssey + wood you please)]")
    willowgill_file = os.path.join(MOD, WILLOWGILL_FOLDER.replace("/", "\\"),
                                   "Patches", WILLOWGILL_PATCH)
    check(os.path.isfile(willowgill_file), "willowgill patch exists")
    if os.path.isfile(ODYSSEY_PLANTS):
        original = willowgill_document()
        plant = node_of_tag(original, "ThingDef", WILLOWGILL_PLANT)
        check(plant is not None, "Plant_Willowgill is present in the installed Odyssey")
        plant_node = plant.find("plant") if plant is not None else None
        check(plant_node is not None and plant_node.find("harvestedThingDef") is None,
              "the DLC mushroom has no harvest fields (cutting it drops nothing)")
        willow = willow_tree_fields()
        on_plant = node_of_tag(run_willowgill_scenario(True), "ThingDef",
                               WILLOWGILL_PLANT).find("plant")
        check(on_plant.findtext("harvestedThingDef") == (willow["harvestedThingDef"] or WILLOWGILL_THING),
              "enabled: chopping willowgill yields " + WILLOWGILL_THING)
        check(on_plant.findtext("harvestYield") == (willow["harvestYield"] or "20"),
              "enabled: %s logs, exactly what a plain willow tree gives"
              % on_plant.findtext("harvestYield"))
        check(on_plant.findtext("harvestTag") == (willow["harvestTag"] or "Wood"),
              "enabled: tag %s, so the chop-wood order designates it (IsTree)"
              % on_plant.findtext("harvestTag"))
        check(on_plant.findtext("harvestMinGrowth") == (willow["harvestMinGrowth"] or "0.4"),
              "enabled: grown from %s, same as the tree"
              % on_plant.findtext("harvestMinGrowth"))
        check(on_plant.findtext("harvestFailable") == (willow["harvestFailable"] or "false"),
              "enabled: harvest cannot fail, same as the tree")
        off_plant = node_of_tag(run_willowgill_scenario(False), "ThingDef",
                                WILLOWGILL_PLANT).find("plant")
        check(off_plant.find("harvestedThingDef") is None
              and off_plant.find("harvestTag") is None,
              "switched off: willowgill keeps the DLC values")
    else:
        print("  skip the Odyssey mushroom checks: " + ODYSSEY_PLANTS + " not found")

    print("\n[riven boards (wood you please)]")
    riven_file = os.path.join(MOD, RIVEN_FOLDER.replace("/", "\\"), "Patches", RIVEN_PATCH)
    check(os.path.isfile(riven_file), "riven board patch exists")
    sources = plywood_source_recipes()
    check(len(sources) == len(PLYWOOD_CLONES), "both plywood-from-planks recipes are in the mod")
    on_root = run_riven_scenario(True)
    off_root = run_riven_scenario(False)
    for source, def_name in PLYWOOD_CLONES.items():
        recipe = node_of_tag(on_root, "RecipeDef", def_name)
        check(recipe is not None, def_name + " exists when enabled")
        if recipe is None:
            continue
        source_values = sources.get(source, {})
        check(recipe.findtext("workAmount") == (source_values.get("workAmount") or "500"),
              "%s: %s work, the same as %s" % (def_name, recipe.findtext("workAmount"), source))
        check(recipe.findtext("ingredients/li/count") == (source_values.get("count") or "15"),
              "%s: %s riven boards per batch" % (def_name, recipe.findtext("ingredients/li/count")))
        check(recipe.findtext("ingredients/li/filter/thingDefs/li") == RIVEN_THING,
              def_name + ": only riven boards go in")
        output = recipe.findtext("products/%s" % PLYWOOD_THING)
        check(output == (source_values.get("output") or "15")
              and output == recipe.findtext("ingredients/li/count"),
              "%s: %s plywood out, one board for one sheet" % (def_name, output))
        check(recipe.find("recipeUsers") is None,
              def_name + ": no recipeUsers, the workbench recipe list is patched instead")
        users = plywood_users(source)
        check(bool(users), "%s: the export still lists the workbench of %s" % (def_name, source))
        for workbench in users:
            listed = recipe_list(on_root, workbench)
            check(def_name in listed, "%s: listed on %s" % (def_name, workbench))
            check(def_name not in recipe_list(off_root, workbench),
                  "%s: %s untouched when switched off" % (def_name, workbench))
        check(node_of_tag(off_root, "RecipeDef", def_name) is None,
              def_name + " is gone when switched off")

    print("\n[airburst]")
    on_root = run_airburst_scenario(True)
    if on_root is None:
        print("  Combat Extended airburst shells not found, section skipped")
    else:
        off_root = run_airburst_scenario(False)
        vanilla_root = run_airburst_scenario(True, drop_angle=False)
        for def_name, _, height, angle, ce_height, _ in AIRBURST_SHELLS:
            check(airburst_values(on_root, def_name) == (height, angle),
                  "%s: bursts at %s cells with the downward cone %s when enabled"
                  % (def_name, height, angle))
            check(airburst_values(vanilla_root, def_name) == (height, angle),
                  "%s: CE's own cone is replaced with the same values" % def_name)
            check(airburst_values(off_root, def_name) == (ce_height, None),
                  "%s: %s cells and no cone when switched off" % (def_name, ce_height))
        body = thing_body(AIRBURST_SHELLS[0][0])
        if body and "<aimHeightOffset>12</aimHeightOffset>" in body:
            print("  note: the running game's export still bursts the 155mm at 12 cells,")
            print("  so without the feature its centre stays safe")

    print("\n[cluster]")
    cluster_on = run_cluster_scenario(True)
    if cluster_on is None:
        print("  Combat Extended 155mm files not found, section skipped")
    else:
        cluster_off = run_cluster_scenario(False)
        ammo = node_of_tag(cluster_on, "ThingDef", CLUSTER_AMMO)
        check(ammo is not None, CLUSTER_AMMO + " is added when enabled")
        if ammo is not None:
            check(ammo.get("ParentName") == "155mmHowitzerShellBase",
                  "the cluster shell inherits the 155mm base, so every flight sound comes with it")
            check(ammo.findtext("ammoClass") == CLUSTER_AMMO_CLASS,
                  "the cluster shell has its own ammo category, so the reload menu lists it")
            check(ammo.findtext("detonateProjectile") == CLUSTER_PROJECTILE,
                  "a cooking-off cluster shell spawns the cluster projectile")
            check(ammo.findtext("statBases/MarketValue") == "150",
                  "the cluster shell is priced at 150 silver instead of the base 95")
            check(ammo.findtext("generateAllowChance") == "1",
                  "the cluster shell drops in generated loot")
            check(ammo.findtext("spawnAsSiegeAmmo") == "false",
                  "siege shelling does not stock cluster shells")
            tags = [li.text for li in ammo.findall("thingSetMakerTags/li")]
            check("RewardStandardCore" in tags, "the cluster shell can be a quest reward")

        projectile = node_of_tag(cluster_on, "ThingDef", CLUSTER_PROJECTILE)
        check(projectile is not None, CLUSTER_PROJECTILE + " is added when enabled")
        if projectile is not None:
            check(projectile.findtext("thingClass") == "CombatExtended.ProjectileCE_HeightFuse",
                  "the cluster shell bursts in the air")
            check(projectile.findtext("projectile/soundExplode") == CLUSTER_SOUND,
                  "the burst plays the cluster recording")
            check(projectile.findtext("projectile/soundImpactAnticipate") is None
                  and projectile.findtext("projectile/soundAmbient") is None,
                  "arrival and in-flight sounds are inherited from the base, not re-declared")
            check(projectile.findtext("projectile/aimHeightOffset") == CLUSTER_BURST_HEIGHT,
                  "the burst happens %s cells above the target" % CLUSTER_BURST_HEIGHT)
            comp = projectile.find('comps/li[@Class="CombatExtended.CompProperties_Fragments"]')
            check(comp is not None, "the burst throws fragments")
            if comp is not None:
                check(comp.findtext("fragments/%s" % CLUSTER_BOMBLET) == CLUSTER_BOMBLETS,
                      "%s bomblets come out of the burst" % CLUSTER_BOMBLETS)
                check(comp.findtext("fragAngleRange") == CLUSTER_ANGLE,
                      "the bomblets are thrown downwards (%s)" % CLUSTER_ANGLE)

        bomblet = node_of_tag(cluster_on, "ThingDef", CLUSTER_BOMBLET)
        check(bomblet is not None, CLUSTER_BOMBLET + " is added when enabled")
        if bomblet is not None:
            check(bomblet.findtext("thingClass") == "CombatExtended.ProjectileCE_Explosive",
                  "every bomblet detonates on impact")
            check(bomblet.find('comps/li[@Class="CombatExtended.CompProperties_ExplosiveCE"]')
                  is not None, "the bomblet carries its own small explosion")
            check(bomblet.findtext("projectile/soundExplode") is None,
                  "bomblets stay silent: the cluster recording already has the sub-blasts")

        category = node_of_tag(cluster_on, "CombatExtended.AmmoCategoryDef", CLUSTER_AMMO_CLASS)
        check(category is not None, CLUSTER_AMMO_CLASS + " is added when enabled")
        if category is not None:
            check(category.findtext("label") == "cluster"
                  and category.findtext("labelShort") == "Cluster",
                  "the category shows up as 'Cluster' in the reload menu")

        sound = node_of_tag(cluster_on, "SoundDef", CLUSTER_SOUND)
        check(sound is not None, CLUSTER_SOUND + " is added when enabled")
        if sound is not None:
            check(sound.findtext("subSounds/li/grains/li/clipFolderPath") == CLUSTER_SOUND_FOLDER,
                  "the explosion sound points at the shipped clip folder")
            check(sound.findtext("maxSimultaneous") == "1", "one cluster roar at a time")
            check(sound.findtext("subSounds/li/distRange") is not None,
                  "the cluster sound has its own distance falloff")
        clips = glob.glob(os.path.join(CLUSTER_SOUNDS_DIR, "*.ogg"))
        check(bool(clips) and all(os.path.getsize(p) > 10000 for p in clips),
              "the cluster clip is shipped in the gated folder (%d file(s))" % len(clips))

        ammo_set = node_of_tag(cluster_on, "CombatExtended.AmmoSetDef", CLUSTER_SET)
        types = ammo_set.find("ammoTypes") if ammo_set is not None else None
        link = types.find(CLUSTER_AMMO) if types is not None else None
        check(link is not None and (link.text or "").strip() == CLUSTER_PROJECTILE,
              "the 155mm ammo set offers the cluster shell")

        recipe = node_of_tag(cluster_on, "RecipeDef", CLUSTER_RECIPE)
        check(recipe is not None, CLUSTER_RECIPE + " is added when enabled")
        if recipe is not None:
            check(recipe.get("ParentName") == "ArtilleryAmmoRecipeBase",
                  "the recipe leans on CE's artillery ammo base, as the airburst one does")
            check(recipe.findtext("products/%s" % CLUSTER_AMMO) == "1",
                  "the recipe makes one cluster shell")
            check(recipe.findtext("workAmount") == "2000",
                  "same work as the airburst recipe")
            check([li.text for li in recipe.findall("researchPrerequisites/li")] == ["Artillery_C2"],
                  "same research as the airburst recipe")
            check([li.text for li in recipe.findall("ingredients/li/filter/categories/li")]
                  == ["SLDBar", "USLDBar"],
                  "the recipe asks for solid and ultrasolid bars")
            check([li.text for li in recipe.findall("ingredients/li/filter/thingDefs/li")]
                  == ["FSX", "ElectronicComponents", "Electronics"],
                  "the recipe asks for FSX, electronic components and integrated circuits")
            check([li.findtext("count") for li in recipe.findall("ingredients/li")]
                  == ["60", "15", "4", "2", "1"],
                  "60 solid, 15 ultrasolid, 4 FSX, 2 components, 1 circuit set")
            fix = recipe.find("fixedIngredientFilter")
            check(fix is not None
                  and [li.text for li in fix.findall("thingDefs/li")]
                  == ["FSX", "ElectronicComponents", "Electronics"]
                  and [li.text for li in fix.findall("categories/li")] == ["SLDBar", "USLDBar"],
                  "the crafting filter offers exactly those ingredients")

        check(all(node_of_tag(cluster_off, tag, name) is None
                  for tag, name in (("ThingDef", CLUSTER_AMMO),
                                    ("ThingDef", CLUSTER_PROJECTILE),
                                    ("ThingDef", CLUSTER_BOMBLET),
                                    ("SoundDef", CLUSTER_SOUND),
                                    ("CombatExtended.AmmoCategoryDef", CLUSTER_AMMO_CLASS),
                                    ("RecipeDef", CLUSTER_RECIPE))),
              "shell, projectile, bomblet, sound and recipe are gone when switched off")
        off_set = node_of_tag(cluster_off, "CombatExtended.AmmoSetDef", CLUSTER_SET)
        off_types = off_set.find("ammoTypes") if off_set is not None else None
        check(off_types is not None and off_types.find(CLUSTER_AMMO) is None,
              "the 155mm ammo set keeps its vanilla contents when switched off")

    print("\n[mine extractors (core sk)]")
    mine_sand_file = os.path.join(MOD, MINE_SAND_FOLDER.replace("/", "\\"),
                                  "Patches", MINE_SAND_PATCH)
    check(os.path.isfile(mine_sand_file), "mine sand patch exists")
    if os.path.isfile(HSK_MINE_DEFS):
        original = mine_sand_document()
        for def_name in MINE_SAND_DEFS:
            check(node_of_tag(original, "ThingDef", def_name) is not None,
                  "%s is present in the installed Core SK" % def_name)
            check(extractor_sand_comp(original, def_name) is None,
                  "%s has no sand switch before our patch" % def_name)
            extractor = node_of_tag(original, "ThingDef", def_name)
            comps = extractor.find("comps") if extractor is not None else None
            check(comps is not None
                  and any(li.get("Class") == "CompProperties_CreatesInfestations"
                          for li in comps.findall("li")),
                  "%s carries CompProperties_CreatesInfestations in Core SK "
                  "(the reason for the no-infestation feature)" % def_name)
        sand_on = run_mine_sand_scenario(True)
        sand_off = run_mine_sand_scenario(False)
        for def_name in MINE_SAND_DEFS:
            comp = extractor_sand_comp(sand_on, def_name)
            check(comp is not None and comp.findtext("compClass") == MINE_SAND_COMP,
                  "enabled: %s gets the sand comp %s" % (def_name, MINE_SAND_COMP))
            check(extractor_sand_comp(sand_off, def_name) is None,
                  "switched off: %s keeps only the Core SK comps" % def_name)
            original_def = node_of_tag(original, "ThingDef", def_name)
            patched_def = node_of_tag(sand_on, "ThingDef", def_name)
            original_comps = (original_def.find("comps").findall("li")
                              if original_def is not None and original_def.find("comps") is not None
                              else [])
            patched_comps = (patched_def.find("comps").findall("li")
                             if patched_def is not None and patched_def.find("comps") is not None
                             else [])
            check(len(patched_comps) == len(original_comps) + 1,
                  "%s: exactly one comp added, the Core SK comps stay" % def_name)
            check([li.get("Class") for li in original_comps]
                  == [li.get("Class") for li in patched_comps
                      if li.findtext("compClass") != MINE_SAND_COMP],
                  "%s: the existing comps are untouched (order and classes)" % def_name)
        check(not glob.glob(os.path.join(MOD, NOINFEST_FOLDER.replace("/", "\\"),
                                         "**", "*.xml"), recursive=True),
              "the no-infestation feature has no XML, only its assembly")
    else:
        print("  skip the Core SK extractor checks: " + HSK_MINE_DEFS + " not found")

    print("\n[darkness (darkest night sk)]")
    nodark_file = os.path.join(MOD, NODARK_FOLDER.replace("/", "\\"),
                               "Patches", NODARK_PATCH)
    check(os.path.isfile(nodark_file), "no-darkness patch exists")
    if os.path.isfile(DARKEST_INCIDENTS):
        original = darkness_document()
        incident = node_of_tag(original, "IncidentDef", NODARK_INCIDENT)
        check(incident is not None,
              "the %s incident is present in the installed Darkest Night SK"
              % NODARK_INCIDENT)
        check(incident is not None and incident.findtext("workerClass") == NODARK_WORKER,
              "it is the BlackVoid worker: the event that darkens the map and spawns shadows")
        check(incident is not None and incident.findtext("baseChance") == NODARK_BASE_CHANCE,
              "before our patch it carries the usual weight %s" % NODARK_BASE_CHANCE)
        off = run_no_darkness_scenario(False)
        on = run_no_darkness_scenario(True)
        off_incident = node_of_tag(off, "IncidentDef", NODARK_INCIDENT)
        check(off_incident is not None
              and off_incident.findtext("baseChance") == NODARK_BASE_CHANCE,
              "switched off: the incident keeps its weight")
        patched = node_of_tag(on, "IncidentDef", NODARK_INCIDENT)
        check(patched is not None and patched.findtext("baseChance") == "0",
              "enabled: the incident gets baseChance 0, so the storyteller never weighs it")
        check(patched is not None and patched.findtext("workerClass") == NODARK_WORKER
              and patched.findtext("category") == "ThreatBig"
              and patched.findtext("earliestDay") == "60",
              "enabled: the def stays complete (worker, category, earliestDay), nothing is removed")
    else:
        print("  skip the Darkest Night SK checks: " + DARKEST_INCIDENTS + " not found")

    print("\n[refiners (vile materials science)]")
    vile_patch = os.path.join(MOD, VILE_PETRO_FOLDER.replace("/", "\\"),
                              "Patches", VILE_PETRO_PATCH)
    check(os.path.isfile(vile_patch), "the high-modulus fiber patch exists")
    if thing_body(VILE_HM_REFINER):
        original = refinery_document(VILE_HM_REFINER, "HyperweaveRefiner",
                                     *VILE_BASE_REFINERS)
        fibers = refinery_numbers(original, VILE_HM_REFINER)
        check(fibers is not None and fibers[0] == VILE_HM_PRODUCT,
              "the %s of the running game makes %s"
              % (VILE_HM_REFINER, VILE_HM_PRODUCT))
        if fibers is not None and fibers[1:3] == (VILE_FIBER_STACK, VILE_FIBER_BUFFER):
            # The game was started with this mod installed, so its export already
            # carries our numbers; Vile's patch file is the pristine before state.
            print("  note: the export already carries the patched ratio, "
                  "the base ratio comes from Vile's own patch file")
            before = refinery_before_numbers()
            check(before is not None and before[1:3] == ("2", "120"),
                  "Vile's own patch makes a fiber batch 2 fibers for 120 chemfuel "
                  "(60 per fiber)")
        else:
            check(fibers is not None and fibers[1:3] == ("2", "120"),
                  "before our patch a fiber batch is 2 fibers for 120 chemfuel (60 per fiber)")
        for def_name in VILE_BASE_REFINERS:
            base = refinery_numbers(original, def_name)
            check(base is not None and base[1] == VILE_FIBER_STACK
                  and base[2] == VILE_FIBER_BUFFER,
                  "%s: the base ratio of the family is %s products per %s chemfuel"
                  % (def_name, VILE_FIBER_STACK, VILE_FIBER_BUFFER))
        off = run_vile_petro_scenario(False)
        check(refinery_numbers(off, VILE_HM_REFINER) == fibers,
              "switched off: the refiner keeps its own numbers")
        on = run_vile_petro_scenario(True)
        patched = refinery_numbers(on, VILE_HM_REFINER)
        check(patched is not None and patched[1] == VILE_FIBER_STACK
              and patched[2] == VILE_FIBER_BUFFER,
              "enabled: %s fibers per %s chemfuel" % (VILE_FIBER_STACK, VILE_FIBER_BUFFER))
        check(patched is not None
              and abs(float(patched[2]) / float(patched[1]) - VILE_FIBER_COST) < 1e-9,
              "enabled: one fiber costs %s chemfuel, the same as a base chemical"
              % VILE_FIBER_COST)
        comp = refinery_comp(on, VILE_HM_REFINER)
        check(comp is not None and comp.findtext("Product") == VILE_HM_PRODUCT
              and comp.findtext("ConsumeRate") == "1.5",
              "enabled: the product and the consume rate are untouched")
        check(refinery_numbers(on, "HyperweaveRefiner")
              == refinery_numbers(original, "HyperweaveRefiner"),
              "the polymer fiber refiner (SyntheticFibers) keeps its own numbers")
        for def_name in VILE_BASE_REFINERS:
            check(refinery_numbers(on, def_name) == refinery_numbers(original, def_name),
                  "%s: the base refineries are untouched" % def_name)
    else:
        print("  skip the refinery checks: the export has no " + VILE_HM_REFINER)

    print("\n[shuttle skins (odyssey)]")
    shuttle_patch_file = os.path.join(MOD, SHUTTLE_SKIN_FOLDER.replace("/", "\\"),
                                      "Patches", SHUTTLE_SKIN_PATCH)
    check(os.path.isfile(shuttle_patch_file), "shuttle skin patch exists")
    if os.path.isfile(ODYSSEY_BUILDINGS):
        shuttle_def = node_of_tag(shuttle_document(), "ThingDef", SHUTTLE_SKIN_DEF)
        check(shuttle_def is not None,
              "PassengerShuttle is present in the installed Odyssey")
        vanilla_comps = comp_classes(shuttle_def)
        check("CompProperties_Styleable" not in vanilla_comps
              and SHUTTLE_SKIN_COMP not in vanilla_comps,
              "the vanilla shuttle has neither the style comp nor ours")
        check(parse_vector(shuttle_def.findtext("size")) == SHUTTLE_SKIN_VANILLA_BOX,
              "the vanilla shuttle keeps its 3x5 footprint")

        root = run_shuttle_skin_scenario(True)
        for def_name, (folder, texture, _ru, draw, south, east) in sorted(SHUTTLE_SKINS.items()):
            style = node_of_tag(root, "ThingStyleDef", def_name)
            check(style is not None, "enabled: the style %s is added" % def_name)
            if style is None:
                continue
            graphic = style.find("graphicData")
            check(graphic is not None and graphic.findtext("texPath")
                  == "%s/%s/%s" % (SHUTTLE_SKIN_TEX_ROOT, folder, texture),
                  "enabled: %s draws the art copied into the gated folder" % def_name)
            check(graphic.findtext("graphicClass") == "Graphic_Multi"
                  and graphic.findtext("shaderType") == "CutoutComplex",
                  "enabled: %s is a masked four-way graphic, like the DLC shuttle" % def_name)
            check(graphic.find("shadowData") is not None,
                  "enabled: %s keeps a ground shadow" % def_name)
            size = parse_vector(graphic.findtext("drawSize"))
            check(size == draw, "enabled: %s draws at %s" % (def_name, draw))
            if size is not None:
                visible = (size[0] * south[0], size[1] * south[1])
                check(visible[1] >= SHUTTLE_SKIN_MIN_VISIBLE_LENGTH,
                      "enabled: %s covers the length of the pad: %.2f of %.1f cells"
                      % (def_name, visible[1], SHUTTLE_SKIN_VANILLA_BOX[1]))
                check(visible[0] <= SHUTTLE_SKIN_MAX_VISIBLE_SIDE + 0.01,
                      "enabled: %s overhangs the pad sides but not past %.1f cells: %.2f"
                      % (def_name, SHUTTLE_SKIN_MAX_VISIBLE_SIDE, visible[0]))
                visible_east = (size[1] * east[0], size[0] * east[1])
                check(visible_east[0] >= SHUTTLE_SKIN_MIN_VISIBLE_LENGTH
                      and max(visible_east) <= SHUTTLE_SKIN_MAX_VISIBLE_SIDE + 0.01,
                      "enabled: %s turned sideways is as long and no wider: %.2f x %.2f cells"
                      % (def_name, visible_east[0], visible_east[1]))
            for rotation in ("north", "south", "east"):
                path = os.path.join(MOD, SHUTTLE_SKIN_FOLDER.replace("/", "\\"), "Textures",
                                    SHUTTLE_SKIN_TEX_ROOT.replace("/", "\\"), folder,
                                    "%s_%s.png" % (texture, rotation))
                mask = path[:-4] + "m.png"
                check(os.path.isfile(path) and os.path.isfile(mask),
                      "%s: %s_%s.png comes with its paint mask" % (def_name, texture, rotation))
                if not (os.path.isfile(path) and size is not None):
                    continue
                width, height = png_size(path)
                expected = size if rotation in ("north", "south") else (size[1], size[0])
                check(abs((width / float(height)) - (expected[0] / expected[1])) < 0.02,
                      "%s: %s_%s keeps its aspect, the picture is not squashed"
                      % (def_name, texture, rotation))

        patched_shuttle = node_of_tag(root, "ThingDef", SHUTTLE_SKIN_DEF)
        patched_comps = comp_classes(patched_shuttle)
        check("CompProperties_Styleable" in patched_comps,
              "enabled: the shuttle gets the engine's own style comp")
        check(SHUTTLE_SKIN_COMP in patched_comps,
              "enabled: the shuttle gets our menu comp")
        skin_list = patched_shuttle.find("comps").find(
            'li[@Class="%s"]/skins' % SHUTTLE_SKIN_COMP)
        offered = [li.text for li in skin_list.findall("li")] if skin_list is not None else []
        check(sorted(offered) == sorted(SHUTTLE_SKINS),
              "enabled: the menu offers exactly the three skins (%d)" % len(offered))
        check(patched_shuttle.find("graphicData").findtext("texPath")
              == "Things/Building/PassengerShuttle/PassengerShuttle",
              "enabled: the def keeps the vanilla art, only the style swaps it")
        check(parse_vector(patched_shuttle.findtext("size")) == SHUTTLE_SKIN_VANILLA_BOX
              and patched_shuttle.findtext("costList/Plasteel")
              == shuttle_def.findtext("costList/Plasteel"),
              "enabled: footprint and cost of the shuttle are untouched")

        category = node_of_tag(root, "StyleCategoryDef", SHUTTLE_SKIN_CATEGORY)
        check(category is not None, "enabled: the styles belong to a style category")
        if category is not None:
            entries = category.find("thingDefStyles").findall("li")
            check(len(entries) == len(SHUTTLE_SKINS)
                  and all(entry.findtext("thingDef") == SHUTTLE_SKIN_DEF
                          for entry in entries),
                  "enabled: every style is registered for the shuttle, so a new blueprint "
                  "offers the vanilla Change style button too")

        off_root = run_shuttle_skin_scenario(False)
        check(node_of_tag(off_root, "ThingStyleDef", "TwaiKsShuttleSkinVertibird") is None
              and node_of_tag(off_root, "StyleCategoryDef", SHUTTLE_SKIN_CATEGORY) is None,
              "switched off: no style and no category is added")
        check(comp_classes(node_of_tag(off_root, "ThingDef", SHUTTLE_SKIN_DEF))
              == vanilla_comps,
              "switched off: the shuttle keeps its vanilla comps")
    else:
        print("  skip the shuttle checks: " + ODYSSEY_BUILDINGS + " not found")

    print("\n[no base mod]")
    check(feature_files and all("\\Features\\" in p for p in feature_files),
          "every feature patch lives in a LoadFolders-gated feature folder")
    print("  the feature DLL sits in the same gated folder, so with the base mod absent")
    print("  neither the XML nor the assembly is loaded")

    print("\n[translations]")
    for lang in ("English", "Russian"):
        keys = keyed_keys(MOD + r"\Languages\%s\Keyed\TwaiKs.xml" % lang)
        check({"TwaiKs_Settings_Header", "TwaiKs_Feature_Nobility_Label",
               "TwaiKs_Feature_Nightgrass_Label", "TwaiKs_Feature_Nightgrass_Desc",
               "TwaiKs_Feature_MassGrave_Label", "TwaiKs_Feature_MassGrave_Desc",
               "TwaiKs_Feature_Willowgill_Label", "TwaiKs_Feature_Willowgill_Desc",
               "TwaiKs_Feature_RivenPlywood_Label", "TwaiKs_Feature_RivenPlywood_Desc",
               "TwaiKs_Feature_CEAirburst_Label", "TwaiKs_Feature_CEAirburst_Desc",
               "TwaiKs_Feature_CECluster_Label", "TwaiKs_Feature_CECluster_Desc",
               "TwaiKs_Feature_CEKnockout_Label", "TwaiKs_Feature_CEKnockout_Desc",
               "TwaiKs_Feature_MineSand_Label", "TwaiKs_Feature_MineSand_Desc",
               "TwaiKs_Feature_NoInfestation_Label", "TwaiKs_Feature_NoInfestation_Desc",
               "TwaiKs_Feature_NoDarkness_Label", "TwaiKs_Feature_NoDarkness_Desc",
               "TwaiKs_Feature_VilePetrochemical_Label",
               "TwaiKs_Feature_VilePetrochemical_Desc",
               "TwaiKs_Feature_CoolerThermostat_Label",
               "TwaiKs_Feature_CoolerThermostat_Desc",
               "TwaiKs_Feature_ShuttleSkins_Label",
               "TwaiKs_Feature_ShuttleSkins_Desc",
               "TwaiKs_CoolerThermostat_ResearchLine",
               "TwaiKsMineResourceMode", "TwaiKsMineResourceMinerals",
               "TwaiKsMineResourceModeDesc",
               "TwaiKs_SaveWarning", "TwaiKs_RestartHint",
               "TwaiKs_Settings_Hardcore", "TwaiKs_Settings_Hardcore_Desc",
               "TwaiKs_Settings_Mercy", "TwaiKs_Settings_Mercy_Desc",
               "TwaiKsAutodocContains", "TwaiKsEnterAutodoc",
               "TwaiKsAutodocHealedMessage", "TwaiKsAutodocShutdownMessage",
               "TwaiKsAutodocShuttingDown", "TwaiKsAutodocLifetime",
               "TwaiKsAutodocTreating", "TwaiKsAutodocMissing",
               "TwaiKsAutodocNoRoom", "TwaiKsAutodocOccupied",
               "TwaiKsCyberClinicContains", "TwaiKsCyberChoosePart",
               "TwaiKsCyberNoParts", "TwaiKsCyberPartDescription",
               "TwaiKsCyberPartLabel", "TwaiKsCyberSideLeft", "TwaiKsCyberSideRight",
               "TwaiKsCyberPartArm", "TwaiKsCyberPartLeg", "TwaiKsCyberPartHand",
               "TwaiKsCyberPartFoot", "TwaiKsCyberPartEye", "TwaiKsCyberPartEar",
               "TwaiKsCyberPartSpine", "TwaiKsCyberPartStomach",
               "TwaiKsCyberPartHeart", "TwaiKsCyberPartLung", "TwaiKsCyberPartKidney",
               "TwaiKsCyberPartLiver", "TwaiKsCyberPartJaw", "TwaiKsCyberPartTongue",
               "TwaiKsCyberHomeOnly", "TwaiKsCyberMissing", "TwaiKsCyberNoPartChosen",
               "TwaiKsCyberOutOfRange", "TwaiKsCyberArrived", "TwaiKsCyberIncoming",
               "TwaiKsCyberEnter",
               "TwaiKsCyberOccupied", "TwaiKsCyberReturning", "TwaiKsCyberColonistOnly",
               "TwaiKsCyberUnconscious", "TwaiKsCyberInMentalState", "TwaiKsCyberIncapacitated", "TwaiKsCyberNoSuchPart",
               "TwaiKsCyberAlreadyImplanted", "TwaiKsCyberParentMissing",
               "TwaiKsCyberCovered", "TwaiKsCyberPromised", "TwaiKsCyberWaiting",
               "TwaiKsCyberDeparting", "TwaiKsCyberAway", "TwaiKsCyberDurationHours",
               "TwaiKsCyberDurationDays", "TwaiKsCyberDeparted", "TwaiKsCyberReturned",
               "TwaiKsCyberReturnedCured"} <= keys,
              lang + ": core settings strings and autodoc/cyber clinic strings")
        sand_text = {"English": "200 per step", "Russian": "200 за шаг"}[lang]
        check(sand_text in read(MOD + r"\Languages\%s\Keyed\TwaiKs.xml" % lang),
              lang + ": the mine sand switch promises 200 per step")
        feature_keys = keyed_keys(MOD + r"\Features\NobilityExpanded\Languages\%s\Keyed\Rebalanced.xml" % lang)
        check(SEEDS_CONTAINS_KEY in feature_keys, lang + ": " + SEEDS_CONTAINS_KEY)
        card_keys = {spec[5] for spec in WEAPON_PERMITS.values()}
        comment_keys = {"DropComment_" + name for name in WEAPON_PERMITS}
        comment_keys |= {"DropComment_" + name for name in BALANCED_ARMOR}
        check(card_keys <= feature_keys, lang + ": weapon card overrides")
        check(comment_keys <= feature_keys, lang + ": weapon and armor courtier comments")
        check({"HMCPickSet", "HMCPickAmmo"} <= feature_keys, lang + ": picker strings")
        check({"HMCContainsSanguophage", "TwaiKsSanguophageMessage"} <= feature_keys,
              lang + ": sanguophage card override and message")
        check(THRALL_CONTAINS_KEY in feature_keys, lang + ": " + THRALL_CONTAINS_KEY)
        check({HYPNOSIS_CONTAINS_KEY, "TwaiKsHypnosisMessage", "TwaiKsHypnosisCrash",
               "TwaiKsHypnosisInvalidTarget"} <= feature_keys,
              lang + ": hypnosis card override and messages")
        check({"PermitCategory_Sanguophages", "TwaiKsSanguophageJoined",
               "TwaiKsButlerComment", "DropComment_VampiresFoodDrop",
               "TwaiKsSanguophageRankUp", "TwaiKsSanguophageRankRequirement",
               "TwaiKsSanguophageApprovalTitle", "TwaiKsSanguophageApprovalNotJoined",
               "TwaiKsSanguophageApprovalRank",
               "TwaiKsSanguophageApprovalNoRank", "TwaiKsSanguophageApprovalPoints",
               "TwaiKsSanguophageApprovalNext", "TwaiKsSanguophageApprovalMaxRank",
               "TwaiKsSanguophageApprovalRanks", "TwaiKsSanguophageApprovalRankCurrent",
               "TwaiKsSanguophageInvitationLabel", "TwaiKsSanguophageInvitationTitle",
               "TwaiKsSanguophageInvitationText", "TwaiKsSanguophageInvitationAccept",
               "TwaiKsSanguophageInvitationRefuse", "TwaiKsSanguophageApprovalNoPawn"}
              <= feature_keys, lang + ": approval scale and invitation strings")
        check({"TwaiKsSanguophageRitualAdded", "TwaiKsSanguophageRitualNotAdded",
               "TwaiKsSanguophageRitualSelectTarget", "TwaiKsSanguophageAltarAdded",
               "TwaiKsSanguophageAltarNotAdded",
               "TwaiKsSanguophageSacrificeOutcome",
               "TwaiKsVillageRaidAlreadyRunning", "TwaiKsVillageRaidQuestName",
               "TwaiKsVillageRaidQuestDesc",
               "TwaiKsVillageRaidSpawnedLabel", "TwaiKsVillageRaidSpawnedText",
               "TwaiKsVillageRaidDoneLabel", "TwaiKsVillageRaidDoneText",
               "TwaiKsVillageRaidNoSpot"} <= feature_keys,
              lang + ": sacrifice and village raid strings")

        merged_overrides = {spec[8] for spec in MERGED.values() if spec[8]}
        merged_overrides |= {spec[7] for spec in RESOURCE_MERGES.values() if spec[7]}
        merged_comments = {"DropComment_" + name for name in list(MERGED) + list(RESOURCE_MERGES)}
        merged_comments.discard("DropComment_PetAnimalDrop")  # the base mod already has it
        check(merged_overrides <= feature_keys, lang + ": merged card overrides")
        rebalanced = read(MOD + r"\Features\NobilityExpanded\Languages\%s\Keyed\Rebalanced.xml" % lang)
        for key, bullets_wanted in (("HMCAmmoCivilianContains", 5), ("HMCAmmoMilitaryContains", 16),
                                    ("HMCAmmoExplosiveContains", 13), ("HMCAmmoAdvancedContains", 6)):
            found = re.search(r"<%s>(.*?)</%s>" % (key, key), rebalanced, re.S)
            value = found.group(1) if found else ""
            bullets = [line for line in value.splitlines() if line.strip()]
            check(len(bullets) == bullets_wanted,
                  "%s: %s lists %d calibers on their own lines (got %d)"
                  % (lang, key, bullets_wanted, len(bullets)))
        check("HMCMeleeBasicContains" not in rebalanced and "HMCMeleeAdvancedContains" not in rebalanced,
              lang + ": no melee override, the card lists the weapons itself")
        check(merged_comments <= feature_keys, lang + ": merged courtier comments")
        set_keys = set()
        for name in list(MERGED) + ["ApparelBasicSetDrop", "ApparelAdvancedSetDrop",
                                    "ApparelEliteSetDrop"]:
            permit = node_of(root, name)
            if permit is None:
                continue
            for set_li in set_entries(permit):
                key = set_li.findtext("key")
                if key:
                    set_keys.add(key)
        missing = sorted(key for key in set_keys if ("HMCSet_%s_Label" % key) not in feature_keys)
        check(not missing, lang + ": every set name present" + ("" if not missing else " (missing %s)" % missing))

    hediff_ru = (MOD + r"\Features\NobilityExpanded\Biotech\Languages\Russian"
                 r"\DefInjected\HediffDef\TwaiKs.xml")
    check(os.path.isfile(hediff_ru),
          "the Russian thrall hediff translation lives in the Biotech-gated folder")
    if os.path.isfile(hediff_ru):
        check(THRALL_HEDIFF + ".label" in keyed_keys(hediff_ru),
              "Russian label for " + THRALL_HEDIFF)
        check(HYPNOSIS_HEDIFF + ".label" in keyed_keys(hediff_ru)
              and HYPNOSIS_HEDIFF + ".stages.1.label" in keyed_keys(hediff_ru),
              "Russian labels for " + HYPNOSIS_HEDIFF + " and its crash stage")
    thought_ru = (MOD + r"\Features\NobilityExpanded\Biotech\Languages\Russian"
                  r"\DefInjected\ThoughtDef\TwaiKs.xml")
    check(os.path.isfile(thought_ru),
          "the Russian mood thought translation lives in the Biotech-gated folder")
    if os.path.isfile(thought_ru):
        check(HYPNOSIS_THOUGHT + ".stages.0.label" in keyed_keys(thought_ru),
              "Russian stage label for " + HYPNOSIS_THOUGHT)
    rank_ru = (MOD + r"\Features\NobilityExpanded\Biotech\Languages\Russian"
               r"\DefInjected\SanguophageRankDef\TwaiKs.xml")
    check(os.path.isfile(rank_ru),
          "the Russian rank translations live in the Biotech-gated folder")
    if os.path.isfile(rank_ru):
        rank_keys = keyed_keys(rank_ru)
        for def_name, _, _ in SANGUOPHAGE_RANKS:
            check(def_name + ".label" in rank_keys and def_name + ".description" in rank_keys,
                  "Russian rank text for " + def_name)
    button_ru = (MOD + r"\Features\NobilityExpanded\Biotech\Languages\Russian"
                 r"\DefInjected\MainButtonDef\TwaiKs.xml")
    check(os.path.isfile(button_ru),
          "the Russian bottom-bar button translation lives in the Biotech-gated folder")
    if os.path.isfile(button_ru):
        check("TwaiKsSanguophageApproval.label" in keyed_keys(button_ru)
              and "TwaiKsSanguophageApproval.description" in keyed_keys(button_ru),
              "Russian label and tooltip for the approval scale button")

    ritual_ru = (MOD + r"\Features\NobilityExpanded\Ideology\Languages\Russian\DefInjected")
    for tag, def_name, wanted in (
            ("RitualBehaviorDef", SANGUOPHAGE_RITUAL_BEHAVIOR, ("label", "letterTitle")),
            ("RitualOutcomeEffectDef", SANGUOPHAGE_RITUAL_OUTCOME, ("description",)),
            ("RitualPatternDef", SANGUOPHAGE_RITUAL_PATTERN,
             ("shortDescOverride", "descOverride")),
            ("PreceptDef", SANGUOPHAGE_RITUAL_PRECEPT, ("label", "description"))):
        path = ritual_ru + "\\" + tag + r"\TwaiKs.xml"
        check(os.path.isfile(path),
              "Russian text of %s lives in the Ideology-gated folder" % tag)
        if os.path.isfile(path):
            keys = keyed_keys(path)
            check(all("%s.%s" % (def_name, field) in keys for field in wanted),
                  "Russian %s text for %s" % (tag, def_name))
    village_ru = MOD + r"\Features\NobilityExpanded\Languages\Russian\DefInjected"
    for tag, def_name in (("FactionDef", VILLAGE_FACTION), ("SitePartDef", VILLAGE_SITE)):
        path = village_ru + "\\" + tag + r"\TwaiKs.xml"
        check(os.path.isfile(path), "Russian text of %s lives in the feature folder" % tag)
        if os.path.isfile(path):
            keys = keyed_keys(path)
            check("%s.label" % def_name in keys and "%s.description" % def_name in keys,
                  "Russian %s text for %s" % (tag, def_name))

    permit_ru = (MOD + r"\Features\NobilityExpanded\Languages\Russian\DefInjected"
                 r"\RoyalTitlePermitDef\Rebalanced.xml")
    check(os.path.isfile(permit_ru), "the Russian autodoc permit text lives in the feature folder")
    if os.path.isfile(permit_ru):
        permit_keys = keyed_keys(permit_ru)
        check("AutodocDrop.label" in permit_keys and "AutodocDrop.description" in permit_keys,
              "Russian label and description of the autodoc permit")
        check("CyberClinic.label" in permit_keys and "CyberClinic.description" in permit_keys,
              "Russian label and description of the cyber clinic permit")
    thing_ru = (MOD + r"\Features\NobilityExpanded\Languages\Russian\DefInjected"
                r"\ThingDef\TwaiKs.xml")
    check(os.path.isfile(thing_ru), "the Russian autodoc capsule text lives in the feature folder")
    if os.path.isfile(thing_ru):
        thing_keys = keyed_keys(thing_ru)
        check(AUTODOC_BUILDING + ".label" in thing_keys
              and AUTODOC_BUILDING + ".description" in thing_keys,
              "Russian label and description of the autodoc capsule")
        check(CYBER_SHUTTLE + ".label" in thing_keys
              and CYBER_SHUTTLE + ".description" in thing_keys,
              "Russian label and description of the imperial medical shuttle")

    riven_ru = (MOD + r"\Features\RivenPlywood\Languages\Russian\DefInjected"
                r"\RecipeDef\TwaiKs.xml")
    check(os.path.isfile(riven_ru),
          "the Russian riven board text lives in the Wood You Please-gated folder")
    if os.path.isfile(riven_ru):
        keys = keyed_keys(riven_ru)
        check(all("%s.%s" % (def_name, field) in keys
                  for def_name in PLYWOOD_CLONES.values()
                  for field in ("label", "description", "jobString")),
              "Russian label, description and job string for both riven board recipes")

    cluster_ru = (MOD + r"\Features\CECluster\Languages\Russian\DefInjected")
    cluster_thing_ru = cluster_ru + r"\ThingDef\TwaiKs.xml"
    cluster_recipe_ru = cluster_ru + r"\RecipeDef\TwaiKs.xml"
    check(os.path.isfile(cluster_thing_ru),
          "the Russian cluster shell text lives in the gated feature folder")
    if os.path.isfile(cluster_thing_ru):
        keys = keyed_keys(cluster_thing_ru)
        check({CLUSTER_AMMO + ".label", CLUSTER_AMMO + ".description",
               CLUSTER_PROJECTILE + ".label", CLUSTER_BOMBLET + ".label"} <= keys,
              "Russian labels and description of the cluster shell, its projectile and bomblet")
    check(os.path.isfile(cluster_recipe_ru),
          "the Russian cluster recipe text lives in the gated feature folder")
    if os.path.isfile(cluster_recipe_ru):
        keys = keyed_keys(cluster_recipe_ru)
        check({CLUSTER_RECIPE + ".label", CLUSTER_RECIPE + ".description",
               CLUSTER_RECIPE + ".jobString"} <= keys,
              "Russian label, description and job string of the cluster recipe")

    knockout_ru = (MOD + r"\Features\CEKnockoutShell\Languages\Russian\DefInjected")
    knockout_thing_ru = knockout_ru + r"\ThingDef\TwaiKs.xml"
    check(os.path.isfile(knockout_thing_ru),
          "the Russian sleeping-gas shell text lives in the gated feature folder")
    if os.path.isfile(knockout_thing_ru):
        keys = keyed_keys(knockout_thing_ru)
        check({KNOCKOUT_AMMO + ".label", KNOCKOUT_AMMO + ".description",
               KNOCKOUT_PROJECTILE + ".label"} <= keys,
              "Russian label and description of the sleeping-gas shell and its projectile")
    check(not os.path.isfile(knockout_ru + r"\RecipeDef\TwaiKs.xml"),
          "no Russian recipe text: the shell has no recipe at all")
    knockout_category_ru = knockout_ru + r"\AmmoCategoryDef\TwaiKs.xml"
    check(os.path.isfile(knockout_category_ru),
          "the Russian name of the sleeping-gas ammo category lives in the gated folder")
    if os.path.isfile(knockout_category_ru):
        keys = keyed_keys(knockout_category_ru)
        check({KNOCKOUT_AMMO_CLASS + ".label", KNOCKOUT_AMMO_CLASS + ".labelShort",
               KNOCKOUT_AMMO_CLASS + ".description"} <= keys,
              "Russian label, short label and description of the ammo category")
    knockout_damage_ru = knockout_ru + r"\DamageDef\TwaiKs.xml"
    check(os.path.isfile(knockout_damage_ru),
          "the Russian name of the sleeping-gas damage type lives in the gated folder")
    if os.path.isfile(knockout_damage_ru):
        check(KNOCKOUT_DAMAGE + ".label" in keyed_keys(knockout_damage_ru),
              "Russian label of the sleeping-gas damage type")

    refiners_ru = (MOD + "\\" + VILE_PETRO_FOLDER.replace("/", "\\")
                   + r"\Languages\Russian\DefInjected\ThingDef\Refiners.xml")
    check(os.path.isfile(refiners_ru),
          "the Russian refiner names live in the Vile's Materials Science-gated folder")
    if os.path.isfile(refiners_ru):
        keys = keyed_keys(refiners_ru)
        data = ET.parse(refiners_ru).getroot()
        for def_name, label in VILE_REFINERY_RU:
            check(def_name + ".label" in keys and def_name + ".description" in keys,
                  "%s has a Russian name and a description" % def_name)
            check(def_name + "_Blueprint.label" in keys and def_name + "_Frame.label" in keys,
                  "%s: its blueprint and its frame are renamed too" % def_name)
            check(data.findtext(def_name + ".label") == label,
                  "%s is called '%s', not after the product Rimefeller had there"
                  % (def_name, label))
        if os.path.isfile(RIMEFELLER_RU_REFINERS):
            rimefeller = ET.parse(RIMEFELLER_RU_REFINERS).getroot()
            for def_name, label in VILE_REFINERY_RU:
                check(rimefeller.findtext(def_name + ".label") != label,
                      "%s: Rimefeller's own Russian name is what we replace" % def_name)
        else:
            print("  skip the Rimefeller Russian comparison: "
                  + RIMEFELLER_RU_REFINERS + " not found")

    cluster_category_ru = cluster_ru + r"\AmmoCategoryDef\TwaiKs.xml"
    check(os.path.isfile(cluster_category_ru),
          "the Russian ammo category text lives in the gated feature folder")
    if os.path.isfile(cluster_category_ru):
        keys = keyed_keys(cluster_category_ru)
        check({CLUSTER_AMMO_CLASS + ".label", CLUSTER_AMMO_CLASS + ".labelShort",
               CLUSTER_AMMO_CLASS + ".description"} <= keys,
              "Russian label of the cluster ammo category")

    shuttle_ru = MOD + "\\" + SHUTTLE_SKIN_FOLDER.replace("/", "\\") + r"\Languages"
    shuttle_styles_ru = shuttle_ru + r"\Russian\DefInjected\ThingStyleDef\TwaiKs.xml"
    check(os.path.isfile(shuttle_styles_ru),
          "the Russian skin names live in the Odyssey-gated folder")
    if os.path.isfile(shuttle_styles_ru):
        keys = keyed_keys(shuttle_styles_ru)
        data = ET.fromstring(read(shuttle_styles_ru))
        for def_name, (_folder, _texture, ru_label, _draw, _south, _east) in SHUTTLE_SKINS.items():
            check(def_name + ".label" in keys, "%s has a Russian name" % def_name)
            check(data.findtext(def_name + ".label") == ru_label,
                  "%s is called '%s' in Russian" % (def_name, ru_label))
    shuttle_category_ru = shuttle_ru + r"\Russian\DefInjected\StyleCategoryDef\TwaiKs.xml"
    check(os.path.isfile(shuttle_category_ru),
          "the style category has a Russian name, so a blueprint does not print it in English")
    if os.path.isfile(shuttle_category_ru):
        check(SHUTTLE_SKIN_CATEGORY + ".label" in keyed_keys(shuttle_category_ru),
              "the Russian label of the style category is there")
    for lang in ("English", "Russian"):
        path = shuttle_ru + r"\%s\Keyed\TwaiKsShuttleSkins.xml" % lang
        check(os.path.isfile(path),
              "the %s gizmo strings live in the Odyssey-gated folder" % lang)
        if os.path.isfile(path):
            keys = keyed_keys(path)
            check(SHUTTLE_SKIN_KEYS_EXPECTED <= keys,
                  "the %s gizmo label, its description and the vanilla entry" % lang)

    print("\nFAILURES:", len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

