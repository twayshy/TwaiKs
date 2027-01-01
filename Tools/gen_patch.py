"""Builds the TwaiKs mod tree in the repository root (Tools/ and Source/ sit inside it).

TwaiKs is one mod with toggleable features. A feature lives in its own folder
under Features/, which LoadFolders loads only when its requirements are active;
everything it changes is wrapped into TwaiKs.PatchOperationFeatureGate, so the
switch in Options - Mod options can disable it without touching the XML.

Assemblies are compiled by Tools/build.ps1:
  Assemblies/TwaiKs.Core.dll                          always loaded
  Features/NobilityExpanded/Assemblies/TwaiKs.Nobility.dll   gated folder
  Features/MassGrave/Assemblies/TwaiKs.MassGrave.dll        gated folder
  Features/MineSand/Assemblies/TwaiKs.MineSand.dll          gated folder
  Features/MineInfestation/Assemblies/TwaiKs.NoInfestation.dll  gated folder
  Features/NoDarkness/Assemblies/TwaiKs.NoDarkness.dll      gated folder

Data is read from the legacy fork in mod/ (edited defs + keyed translations).
"""
import os
import re
import shutil
import xml.etree.ElementTree as ET

# The mod folder is the repository root: Source/ and Tools/ live inside it, and
# RimWorld ignores folders it does not know. mod/ (the legacy fork the defs are
# read from) stays one level up, next to the repository.
_HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(_HERE)
ROOT = os.path.dirname(OUT)
MOD = ROOT + r"\mod"

PERMIT_DIR = MOD + r"\1.6\Defs\RoyalPermitDefs"
APPAREL_SRC = PERMIT_DIR + r"\RoyalPermits_Apparel.xml"
RANGED_SRC = PERMIT_DIR + r"\RoyalPermits_Weapons_Ranged.xml"
ARMOR_SRC = PERMIT_DIR + r"\RoyalPermits_Armor.xml"
TURRET_SRC = PERMIT_DIR + r"\RoyalPermits_Turrets.xml"
AMMO_SRC = PERMIT_DIR + r"\RoyalPermits_Ammo.xml"
COLONIST_SRC = PERMIT_DIR + r"\RoyalPermits_Colonists.xml"
ANIMAL_SRC = PERMIT_DIR + r"\RoyalPermits_Animals.xml"
TOOLS_SRC = PERMIT_DIR + r"\RoyalPermits_Tools.xml"
RESOURCE_SRC = PERMIT_DIR + r"\RoyalPermits_Resources.xml"
MELEE_SRC = PERMIT_DIR + r"\RoyalPermits_Weapons_Melee.xml"
BIOTECH_SRC = MOD + r"\Defs_OnDemand\ludeon.rimworld.biotech\RoyalPermitDefs\RoyalPermits_Biotech.xml"
# Merged def list of the running game (Unified XML Export mod); used to drop
# references to defs that no mod in this install defines.
UNIFIED_XML = r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld\Mods\Unified.xml"
SEEDS_SRC = MOD + r"\Rebalanced_Seeds\Patches\Rebalanced_Seeds.xml"
SEEDS_BIOMES = MOD + r"\Rebalanced_Seeds_Biomes\Patches\Rebalanced_Seeds_Biomes.xml"
SEEDS_IDEOLOGY = MOD + r"\Rebalanced_Seeds_Ideology\Patches\Rebalanced_Seeds_Ideology.xml"
BABY_SRC = MOD + r"\Rebalanced_Biotech\Patches\Rebalanced_BabyClothesSet.xml"
KEYED_EN = MOD + r"\Common\Languages\English\Keyed\Rebalanced.xml"
KEYED_RU = MOD + r"\Common\Languages\Russian\Keyed\Rebalanced.xml"

PACKAGE_ID = "twai.tweaks"
FEATURE_ROOT = "Features/NobilityExpanded"
FEATURE_ID = "nobility"
# Second feature: night grass (Odyssey, Glowforest). The plant is a grass-like
# fungus with no harvest fields at all, so cutting it gives nothing. The patch
# adds the very same fields ordinary grass carries, and the feature folder is
# gated by the DLC, so a mod list without Odyssey never loads it.
NIGHTGRASS_ROOT = "Features/Nightgrass"
NIGHTGRASS_FEATURE_ID = "nightgrass"
NIGHTGRASS_PLANT = "Plant_Nightgrass"
NIGHTGRASS_THING = "Hay"
NIGHTGRASS_TAG = "Standard"
NIGHTGRASS_YIELD = 3
# Same threshold as the grass of this pack (Unified.xml: harvestMinGrowth 0.51).
NIGHTGRASS_MIN_GROWTH = "0.51"
# Fourth feature: willowgill (Odyssey Glowforest mushroom). It has no harvest
# fields at all, so cutting it drops nothing; the feature gives it the very same
# willow logs a plain willow tree drops. WillowLog only exists with Vile's Wood
# You Please, so the folder is gated by both mods.
WILLOWGILL_ROOT = "Features/Willowgill"
WILLOWGILL_FEATURE_ID = "willowgill"
WILLOWGILL_PLANT = "Plant_Willowgill"
WILLOWGILL_THING = "WillowLog"
WILLOW_TREE = "Plant_TreeWillow"
# Fifth feature: riven boards -> plywood. That mod renames the vanilla WoodLog to
# "riven boards" and WoodPlank to "plywood", so the two "make plywood from
# planks" recipes are cloned 1:1 for the vanilla log: same work amount, same
# counts, same user workbenches.
RIVEN_ROOT = "Features/RivenPlywood"
RIVEN_FEATURE_ID = "rivenplywood"
WYP_PACKAGE = "ViTech.HCSKWood"
WYP_MOD = (r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
           r"\Mods\Vile's Wood You Please")
WYP_RECIPES = WYP_MOD + r"\Defs\RecipesLumber.xml"
RIVEN_THING = "WoodLog"
PLYWOOD_THING = "WoodPlank"
# source recipe -> our clone. The clone copies the source's label ("planks" ->
# "riven boards"), work amount, ingredient count and product count.
PLYWOOD_SOURCES = {
    "SawPlanks_Plywood_Planks": "TwaiKsSawPlywoodFromRivenBoards",
    "MillPlanks_Plywood_Planks": "TwaiKsMillPlywoodFromRivenBoards",
}
# Used only when the merged export cannot be read: the hand sawmill and the
# electric one, the two workbenches the mod puts the recipes on.
PLYWOOD_USERS_FALLBACK = {
    "SawPlanks_Plywood_Planks": ["TableSawmillHand"],
    "MillPlanks_Plywood_Planks": ["TableSawmillElectric"],
}
RIVEN_DESC_EN = ("Cut riven boards into thin sheets and glue them into plywood, one board for "
                 "one sheet. Exactly as much work as making plywood from planks.")
# Sixth feature: Combat Extended airburst shells. Their fuses burst high above
# the target (12 cells for the 155mm, 8 for the 81/120mm mortars) and CE spreads
# the shards from that single point. Geometry: a shard launched downward only
# passes through the column under the burst if it is almost vertical, so with a
# 12-cell burst only ~0.2% of the shards can hit a pawn standing right under it -
# the centre is safe while the rim is shredded. Core SK also drops the 155mm
# fragment cone, which makes the shards leave almost horizontally and land
# 97-130 cells away. The feature bursts the shells just above head height
# (2.5 cells = 4.4 m, still above CE's 2-cell walls) and points the cone down:
# the shards then cover the ground under the burst instead of flying over it.
AIRBURST_ROOT = "Features/CEAirburst"
AIRBURST_FEATURE_ID = "ceairburst"
CE_PACKAGE = "CETeam.CombatExtended"
# (defName, burst height in cells, fragment cone in degrees). The height is the
# key number: the centre coverage falls as the square of the burst height.
AIRBURST_SHELLS = (
    ("Bullet_155mmHowitzerShell_HE_HFuzed", "2.5", "-90~-10"),
    ("Bullet_81mmMortarShell_HE_HFuzed", "2.5", "-90~-20"),
    ("Bullet_120mmMortarShell_HE_HFuzed", "2.5", "-90~-20"),
)
# Seventh feature: a 155mm cluster shell of our own. Combat Extended ships the
# fuse (ProjectileCE_HeightFuse) and the fragments comp, but Core SK deletes
# CE's own Fragment_Bomblet, so the bomblet def is ours. The shell bursts at 5
# cells above the target and throws the bomblets downwards (cone -90~-40), so
# the ground under the burst is covered instead of a ring around it. Everything
# a normal 155mm shell already does - the launch, the in-flight ambient loop and
# the one-second-before-impact arrival sound - is inherited from CE's
# Base155mmHowitzerShell through ParentName; only the explosion gets a sound of
# its own, and it is the cluster recording. The recipe is a copy of the airburst
# one as Core SK patches it (Artillery_C2, bars, powder, components), which is
# why the feature asks for Core SK as well as Combat Extended.
CLUSTER_ROOT = "Features/CECluster"
CLUSTER_FEATURE_ID = "cecluster"
HSK_PACKAGE = "skyarkhangel.HSK"
# Fourteenth feature: a 155mm sleeping-gas shell. It is a plain Combat Extended
# howitzer shell (ProjectileCE_Explosive, six-cell blast) whose damage type is our
# own and applies the very hediff the slaver's club and the blunt arrows use -
# TwaiKs_BluntKnockout - to everyone in the blast at once. The hediff loses 30
# points a day and the "knocked out" stage starts at 12, so 27 points means
# exactly twelve hours unconscious; the last three hours are the "reeling" stage,
# where the pawn is already awake and unsteady.
# The damage worker (TwaiKs.KnockoutShell.DamageWorker_SleepGas, assembly in the
# gated folder) skips sealed pawns: Odyssey's VacuumResistance stat above 0.5
# counts as sealed, and a vacuum helmet alone already gives 0.65-0.69 (a suit adds
# 0.32-0.33, the breathless gene adds 1), so any vacuum helmet keeps the gas out
# while bare-headed pawns and ordinary headgear breathe it.
# The recipe is the cluster one (Core SK bars, FSX, components, Artillery_C2),
# which is why the feature asks for Core SK as well as Combat Extended.
KNOCKOUT_ROOT = "Features/CEKnockoutShell"
KNOCKOUT_FEATURE_ID = "ceknockout"
KNOCKOUT_WORKER = "TwaiKs.KnockoutShell.DamageWorker_SleepGas"
KNOCKOUT_DAMAGE = "TwaiKs_KnockoutGas"
KNOCKOUT_AMMO = "Ammo_155mmHowitzerShell_Sleep"
KNOCKOUT_PROJECTILE = "Bullet_155mmHowitzerShell_Sleep"
KNOCKOUT_AMMO_CLASS = "TwaiKsSleepGas"
KNOCKOUT_SET = "AmmoSet_155mmHowitzerShell"
KNOCKOUT_RADIUS = "6"
# Twelve hours of unconsciousness: the hediff stage starts at 12 severity and one
# hour removes 1.25, so 12 + 12 * 1.25 = 27.
KNOCKOUT_SEVERITY = "27"
KNOCKOUT_SLEEP_HOURS = 12
KNOCKOUT_AMMO_TEXTURE = "Things/Ammo/Cannon/TwaiKs/Sleep155"
KNOCKOUT_PROJECTILE_TEXTURE = "Things/Projectile/Cannon/TwaiKs/Sleep155"
# The shell is bought, never made: no RecipeDef at all, and the ammo carries no
# CE_AutoEnableCrafting_* tag, so CE's ammo injector has nothing to hang on a bench
# (with such a tag and no recipe it logs an error). It is not in the loot tables
# either - generateAllowChance 0 - so the only way to get one is to buy it.
# Its own trade tag keeps it out of the stock generators that already sell CE_Ammo
# and CE_HeavyAmmo: those sit on Base_Neolithic_Standard as well, so a tribal
# trader would sell it too. Instead the tag is added to the armory/exotic traders
# below, every one of which is used only by Industrial, Spacer or Ultra factions.
KNOCKOUT_TRADE_TAG = "TwaiKs_SleepGas"
KNOCKOUT_TRADERS = (
    "Base_Outlander_Standard",          # settlements and caravans, Industrial+
    "Visitor_Outlander_Standard",      # visiting trader, Industrial+
    "Caravan_Outlander_CombatSupplier",  # combat supplier, Industrial+
    "Caravan_Outlander_Exotic",        # exotic goods trader, Industrial+
    "Orbital_CombatSupplier",          # combat supplier, Spacer
    "Orbital_Exotic",                  # exotic goods trader, Spacer
    "Orbital_Rimatomics",              # military industrial trader
    "Base_Empire_Standard",            # imperial settlements, Ultra
    "Empire_Caravan_TraderGeneral",    # imperial trader, Ultra
)
KNOCKOUT_TRADER_COUNT = ("0", "3")
# Eighth feature: sand for the Core SK mine extractors. The regular and the advanced
# extractor dig through Building_Extractor.GetNextResource / Building_AdvancedExtractor.
# GetNextResource, which reads the deep resource grid under them (or falls back to the
# rock of the map). The switch itself lives in a comp of our assembly that the patch
# below appends to both defs; the comp's gizmo picks ore or sand, and Harmony patches
# (TwaiKs.MineSand.dll) make the mine produce 50 sand per portion when sand is picked.
MINE_SAND_ROOT = "Features/MineSand"
MINE_SAND_FEATURE_ID = "minesand"
MINE_SAND_COMP = "TwaiKs.MineSand.CompMineExtractorSand"
MINE_SAND_DEFS = ("Extractor", "RareExtractor")
# Ninth feature: no insect infestations from the extractors. Pure Harmony
# (TwaiKs.NoInfestation.dll in Features/MineInfestation): CompCreatesInfestations.
# CanCreateInfestationNow answers false for the two extractor defNames, so
# DeepDrillInfestationIncidentUtility.GetUsableDeepDrills skips them. No XML.
NOINFEST_FEATURE_ID = "noinfestation"
# Tenth feature: the darkness event of Darkest Night SK, the mod HSK ships as
# Mods\DarkestNight_SK. Its IncidentDef "Darkness" fires one of three variants -
# passive, looming or aggressive - and every one of them darkens the whole map,
# drops the temperature and spawns shadows that hunt colonists. The feature takes
# the incident out of the pool: baseChance drops to 0 (the way Core SK itself
# silences RaidEnemyDesperate) and the worker is blocked in Harmony, so neither a
# storyteller comp nor a leftover mod setting can fire it. The Anomaly "unnatural
# darkness" (UnnaturalDarkness) is a different, long-lasting event and stays.
NODARK_ROOT = "Features/NoDarkness"
NODARK_FEATURE_ID = "nodarkness"
NODARK_PACKAGE = "skyarkhangel.darkestnight"
NODARK_INCIDENT = "Darkness"
# Eleventh feature: the petrochemical refineries of Vile's Materials Science.
# That mod rewrites what every Rimefeller refinery makes (ethylene, coke,
# butadiene, xylene, benzene, propylene, polymer fibers and high-modulus
# fibers), but the refineries kept Rimefeller's fuel ratio: Rimefeller's
# CompRefinery fills its buffer with ConsumeRate/60 chemfuel per tick and spends
# the whole buffer on one batch, so the fuel cost of a unit is simply
# BufferSize/StackSize. A batch of high-modulus fibers is 2 fibers for 120
# chemfuel - 60 chemfuel per fiber - while every base chemical of the same
# family (Polymers, Coke, Butadiene, Xylene, Sulphates, Propylene) is 20 for 50,
# that is 2.5 per unit. The feature brings the fibers to that same pair (20 per
# 50) and gives the eight renamed refineries their Russian names, because the
# vanilla Russian labels still say "napalm refiner", "neutroamine refiner" and
# so on after the mod changed what they produce. The folder is gated by both
# Vile's Materials Science (only it rewrites the products) and Rimefeller (the
# buildings and the comp are its).
VILE_PETRO_ROOT = "Features/VilePetrochemical"
VILE_PETRO_FEATURE_ID = "vilepetrochemical"
VILE_MS_PACKAGE = "vitech.materialsscience"
VILE_RIMEFELLER_PACKAGE = "Dubwise.Rimefeller"
# Vile's patch keeps the defName of the vanilla refiner that used to make
# Synthread and turns it into the high-modulus fiber refinery.
VILE_HM_REFINER = "SynthreadRefiner"
VILE_HM_PRODUCT = "HMFibers"
VILE_FIBER_STACK = 20
VILE_FIBER_BUFFER = 50
# (defName, Russian label, Russian description) of every refinery that mod
# renames: the text says what the building actually produces now.
VILE_REFINERY_RU = (
    ("PolymerRefiner", "переработчик этилена",
     "Перерабатывает химтопливо в этилен — самый эффективно производимый нефтехимикат."),
    ("NapalmRefiner", "переработчик нефтяного кокса",
     "Перерабатывает химтопливо в нефтяной кокс."),
    ("NeutroamineRefiner", "переработчик бутадиена",
     "Перерабатывает химтопливо в бутадиен."),
    ("ParaffinRefiner", "переработчик ксилола",
     "Перерабатывает химтопливо в ксилол."),
    ("SulphateRefiner", "переработчик бензола",
     "Перерабатывает химтопливо в бензол. Производство энергоэффективно."),
    ("SyntheticAmmoniaRefiner", "переработчик пропилена",
     "Перерабатывает химтопливо в пропилен."),
    ("HyperweaveRefiner", "переработчик полимерных волокон",
     "Перерабатывает химтопливо в синтетические полимерные волокна."),
    ("SynthreadRefiner", "переработчик высокомодульных волокон",
     "Перерабатывает химтопливо в высокопрочные полимерные волокна."),
)
CLUSTER_AMMO = "Ammo_155mmHowitzerShell_Cluster"
CLUSTER_PROJECTILE = "Bullet_155mmHowitzerShell_Cluster"
# A ThingDef defName must not end with a digit (the game rejects it with
# "ends with a numerical digit, which is not allowed on ThingDefs"), so the
# bomblet is not TwaiKs_Bomblet155.
CLUSTER_BOMBLET = "TwaiKs_ClusterBomblet"
# Its own ammo category, not GrenadeHE: the turret's right-click reload menu is
# built per AmmoCategoryDef (Command_Reload.BuildAmmoOptions) and merges every
# ammo of one class into a single row, so sharing GrenadeHE would hide the
# cluster shell inside "High-explosive".
CLUSTER_AMMO_CLASS = "TwaiKsClusterHE"
CLUSTER_SOUND = "TwaiKs_Cluster155_Explode"
CLUSTER_SOUND_FOLDER = "Weapon/Artillery/TwaiKsCluster155"
CLUSTER_RECIPE = "MakeAmmo_155mmHowitzerShell_Cluster"
CLUSTER_BOMBLETS = 26
CLUSTER_BURST_HEIGHT = "5"
CLUSTER_ANGLE = "-90~-40"
CLUSTER_SOUND_VOLUME = "85~95"
# Thirteenth feature: skins of the Odyssey passenger shuttle. Odyssey gives the
# player one buildable shuttle (PassengerShuttle, footprint 3x5), and this feature
# brings the art of two other mods - Vertibird Transport (two aircraft) and Trauma
# Team Missions (the Zetatech Atlus) - as its alternative looks. Neither mod is
# needed: the textures are copied into the gated folder, reduced to the vanilla
# 3x5 box without squashing them.
#
# The look itself is the engine's own style mechanism, not a second shuttle def:
# the patch appends CompProperties_Styleable (the comp behind Thing.StyleDef) and
# our CompProperties_ShuttleSkin to the shuttle, Thing.Graphic then draws
# styleDef.graphicData whenever a style is set, and CompStyleable writes that def
# reference to the save. Our comp only offers the menu - one gizmo, one float menu
# with the vanilla look plus the three skins.
SHUTTLE_SKIN_ROOT = "Features/ShuttleSkins"
SHUTTLE_SKIN_FEATURE_ID = "shuttleskins"
SHUTTLE_SKIN_DEF = "PassengerShuttle"
SHUTTLE_SKIN_PACKAGE = "Ludeon.RimWorld.Odyssey"
SHUTTLE_SKIN_COMP = "TwaiKs.ShuttleSkins.CompProperties_ShuttleSkin"
SHUTTLE_SKIN_ASSEMBLY = "TwaiKs.ShuttleSkins.dll"
SHUTTLE_SKIN_CATEGORY = "TwaiKsShuttleSkins"
# Blueprint_Build prints "Style: <category>" on a blueprint that carries a style,
# so the category needs a Russian name as well.
SHUTTLE_SKIN_CATEGORY_RU = "облики шаттла"
SHUTTLE_SKIN_TEX_ROOT = "Things/Building/TwaiKsShuttle"
# The art lives next to this generator (Tools is not deployed); it is copied into
# the feature folder, and those PNGs are the only thing the game reads.
SHUTTLE_SKIN_SOURCE = "skins"
# (defName, folder, source folder, texture file, EN label, RU label, drawSize,
# shadow volume).
#
# The vanilla shuttle draws exactly its own footprint: drawSize (3,5) with a
# 320x192 texture for east and 192x320 for north/south, that is the texture
# aspect is the drawSize aspect. Every skin keeps that rule - the aspect of the
# drawSize matches the texture, so no picture is stretched - and the size is
# picked so the aircraft fill the pad the way the shuttle does:
#   * the trauma team shuttle was drawn for a 5x9 building with textures of
#     exactly the 3:5 aspect, so it lands on the vanilla (3,5) one to one and its
#     visible 3.00 x 4.49 cells fill the pad by themselves;
#   * the two vertibird aircraft are drawn on square 722x722 canvases with the
#     rotor disc spanning the whole width, so their silhouette is nearly square
#     (Vertibird 1.000 x 0.820 of the canvas, Vertihawk 0.848 x 0.789). A square
#     silhouette cannot fill a 3x5 rectangle without being stretched, so the size
#     is set by the LENGTH of the pad instead: the visible craft is ~4.4 cells long
#     (Vertibird) and ~5.0 (Vertihawk), that is it covers the pad end to end like
#     the shuttle does, and the rotor disc overhangs the 3-cell sides - ~1.2 cells
#     each way, which is what a helicopter on a helipad looks like. Asking for the
#     same length as vanilla (5) would make the rotors 6.1 cells across, so 5.4 is
#     the last sane step.
# Shadow volume follows the visible size, the way the DLC does it (3x5 craft ->
# volume 1.8 x 1.0 x 4.1).
SHUTTLE_SKINS = (
    ("TwaiKsShuttleSkinVertibird", "Vertibird", "vertibird", "Vertibird",
     "passenger shuttle (Vertibird)", "пассажирский шаттл (вертибёрд)",
     "(5.4, 5.4)", "(3.2, 1.0, 3.6)"),
    ("TwaiKsShuttleSkinVertihawk", "Vertihawk", "vertibird", "Vertihawk",
     "passenger shuttle (Vertihawk)", "пассажирский шаттл (вертихок)",
     "(6.37, 6.37)", "(3.2, 1.0, 4.1)"),
    ("TwaiKsShuttleSkinTraumaTeam", "TraumaTeam", "trauma", "TT_Shuttle",
     "passenger shuttle (Trauma Team)", "пассажирский шаттл (Trauma Team)",
     "(3, 5)", "(1.8, 1.0, 4.1)"),
)
# Gizmo and menu strings of the feature; they live in the gated folder, like the
# cluster shell texts, because the folder is only there with Odyssey.
SHUTTLE_SKIN_KEYS = {
    "English": [
        ("TwaiKsShuttleSkin", "Shuttle look: {0}"),
        ("TwaiKsShuttleSkinDesc",
         "Picks how this shuttle looks. The footprint, the cost, the fuel, the "
         "transporter and everything else stay exactly as they are."),
        ("TwaiKsShuttleSkinVanilla", "factory look"),
    ],
    "Russian": [
        ("TwaiKsShuttleSkin", "Облик шаттла: {0}"),
        ("TwaiKsShuttleSkinDesc",
         "Выбирает, как выглядит этот шаттл. Габарит, цена, топливо, транспортёр "
         "и всё остальное остаются прежними."),
        ("TwaiKsShuttleSkinVanilla", "заводской вид"),
    ],
}
WORKER_CLASS = "TwaiKs.Nobility.RoyalTitlePermitWorker_ChooseApparelSet"
# One-shot privilege: turns a chosen pawn into a Biotech sanguophage. Lives in
# the Biotech sub-folder, so without the DLC the permit (and cross-refs to the
# xenotype) never load.
SANGUOPHAGE_WORKER = "TwaiKs.Nobility.RoyalTitlePermitWorker_GrantSanguophage"
# Sanguophage thralls: a drop permit that delivers a pair of hypnotised slave
# fighters. Also Biotech-only, so it lives in the same gated sub-folder.
THRALL_WORKER = "TwaiKs.Nobility.RoyalTitlePermitWorker_DropVampireThralls"
THRALL_EXT_CLASS = "TwaiKs.Nobility.ThrallPermitExtension"
THRALL_HEDIFF = "TwaiKs_VampireThrallHypnosis"
THRALL_COUNT = 2
THRALL_MIN_SKILL = 10
THRALL_MAX_SKILL = 20
THRALL_CONTAINS_KEY = "TwaiKsThrallsContains"
THRALL_HEDIFF_TEXT = (
    "sanguophage hypnosis",
    "A sanguophage's command sits in this person's mind like a splinter. The thrall obeys "
    "without thinking, works at a third of the usual speed and never even considers running away.",
    "гипноз сангвофага",
    "Приказ сангвофага сидит в голове этого человека занозой. Трэлл подчиняется не "
    "раздумывая, работает втрое медленнее и даже не помышляет о побеге.",
)

# Sanguophage combat hypnosis: a targeted permit that turns one hostile human
# into a thrall for three days. When the timer runs out the pawn drops
# unconscious for twelve hours and then goes back to its own faction, hostile.
HYPNOSIS_WORKER = "TwaiKs.Nobility.RoyalTitlePermitWorker_SanguophageHypnosis"
HYPNOSIS_EXT_CLASS = "TwaiKs.Nobility.HypnosisPermitExtension"
HYPNOSIS_HEDIFF = "TwaiKs_CombatHypnosis"
HYPNOSIS_THOUGHT = "TwaiKs_CombatHypnosisThought"
HYPNOSIS_CONTAINS_KEY = "TwaiKsHypnosisContains"
HYPNOSIS_DAYS = 3
HYPNOSIS_CRASH_HOURS = 12
HYPNOSIS_STAGE_LABELS_RU = ("загипнотизирован", "гипнотический сон")
HYPNOSIS_HEDIFF_TEXT = (
    "combat hypnosis",
    "A sanguophage's command burns in this mind. The thrall feels only a shadow of pain, is "
    "blissfully happy to serve and cannot even think about rebelling. When the command burns "
    "out the body gives up for a while, and then the pawn goes back to where it came from.",
    "боевой гипноз",
    "Приказ сангвофага горит в этом сознании. Трэлл чувствует лишь тень боли, блаженно "
    "счастлив служить и даже не думает о бунте. Когда приказ догорает, тело на время "
    "отказывает, а затем пешка возвращается туда, откуда пришла.",
)
HYPNOSIS_THOUGHT_TEXT = (
    "combat hypnosis",
    "Every thought drowns in a warm, commanding voice. There is nothing to worry about - only "
    "orders to follow.",
    "боевой гипноз",
    "Каждая мысль тонет в тёплом властном голосе. Тревожиться не о чем — есть только "
    "приказы, которые нужно выполнять.",
)
EXT_CLASS = "TwaiKs.Nobility.ApparelSetExtension"
CARD_ITEMS_CLASS = "TwaiKs.Nobility.PermitCardItemsExtension"
# The autodoc: a one-use healing capsule dropped through a supply pod. It stays
# for twelve hours, a pawn ordered inside is cured in three hours and let out,
# and the capsule destroys itself quietly once empty. The def lives in the core
# patch folder: neither the capsule nor its permit needs a DLC.
AUTODOC_WORKER = "TwaiKs.Nobility.RoyalTitlePermitWorker_DropAutodoc"
AUTODOC_BUILDING = "TwaiKsAutodoc"
AUTODOC_CONTAINS_KEY = "TwaiKsAutodocContains"
# Requirements copied from the medicine/food resource order: Knight, 1 permit
# point, 14 days between drops, 7 honor. The layout cell is (0, 10), the free
# row under the base mod's resource permits (row 9 is the vampiric food pack,
# which we move to the Sanguophages tab with Biotech).
AUTODOC_VALUES = ("Knight", "1", "14", "7", "0", "10")
AUTODOC_THEME = "Resources"
AUTODOC_BUILDING_TEXT = (
    "autodoc capsule",
    "An imperial field autodoc: a single-use capsule that heals wounds and cures diseases, "
    "even serious ones, in three hours. It cannot regrow a lost limb or a destroyed organ. "
    "Order a colonist inside through its right-click menu; the capsule lets them out cured "
    "and shuts itself down twelve hours after the drop.",
    "капсула автодока",
    "Имперский полевой автодок: одноразовая капсула, которая за три часа залечивает раны и "
    "убирает болезни, даже серьёзные. Потерянную конечность или разрушенный орган она не "
    "восстанавливает. Отправьте поселенца внутрь через контекстное меню капсулы; она "
    "выпустит его излеченным и отключится через двенадцать часов после сброса.",
)

# The imperial cybernetic clinic: a medical shuttle takes one colonist away,
# cures every disease (chronic ones included) and fits a bionic prosthesis in
# the body part chosen before the flight; lost parts other than that one stay
# lost. The shuttle is a spawn-only building from the Prosthetics category, so
# the permit lives next to the base mod's prosthetic orders.
CYBER_CLINIC_WORKER = "TwaiKs.Nobility.RoyalTitlePermitWorker_CyberClinic"
CYBER_CLINIC_SHUTTLE = "TwaiKsImperialCyberShuttle"
CYBER_CLINIC_CONTAINS_KEY = "TwaiKsCyberClinicContains"
# Requirements copied from the base mod's CyberneticProsthetic drop (Count,
# 45 days, 10 honor) except for the price: both that drop and the clinic were
# cut to 4 permit points. The free cell is (column 1, row 3), right under the
# cybernetic drop and above the Combat category title.
CYBER_CLINIC_VALUES = ("Count", "4", "45", "10", "1", "3")
# The base prosthetic drop is not rebuilt by us, so its price is patched.
CYBER_PROSTHETIC_DEF = "CyberneticProsthetic"
CYBER_PROSTHETIC_COST = "4"
CYBER_CLINIC_THEME = "Prosthetics"
# Development duration: two hours. Release duration: two days.
CYBER_CLINIC_AWAY_EN = "two hours"
CYBER_CLINIC_AWAY_RU = "два часа"
CYBER_CLINIC_TEXT = (
    "imperial cybernetic clinic",
    "Request an imperial medical shuttle. Choose a standard body part to be replaced by a "
    "cybernetic prosthesis, then send one colonist aboard. The clinic cures every disease, "
    "chronic ones included, and fits the prosthesis, restoring that part if it was lost; "
    "other missing parts stay missing. The colonist is away for " + CYBER_CLINIC_AWAY_EN + ".",
    "имперская кибернетическая клиника",
    "Запрос имперского медицинского челнока. Выберите стандартную часть тела, которую заменит "
    "кибернетический протез, затем отправьте на челноке одного поселенца. Клиника лечит все "
    "болезни, включая хронические, и устанавливает протез, восстанавливая эту часть, если она "
    "была потеряна; остальные потерянные части остаются потерянными. Поселенец отсутствует "
    + CYBER_CLINIC_AWAY_RU + ".",
)
CYBER_CLINIC_BUILDING_TEXT = (
    "imperial medical shuttle",
    "An imperial shuttle of the cybernetic clinic. Order one colonist aboard through its "
    "right-click menu: the clinic will cure them of every disease, chronic ones included, "
    "and fit the promised cybernetic prosthesis, and the shuttle will bring them home.",
    "имперский медицинский челнок",
    "Имперский челнок кибернетической клиники. Отправьте на него одного поселенца через "
    "контекстное меню: клиника вылечит его от всех болезней, включая хронические, установит "
    "обещанный кибернетический протез, а челнок вернёт его домой.",
)

# The clinic's shuttle is not spawned out of thin air and it is not painted in the
# imperial grey of the vanilla shuttle either: it lands inside a skyfaller (the
# same descent the imperial shuttle permit uses) and both the building and its
# two skyfallers draw the Trauma Team art the passenger shuttle can wear as a
# skin. The art is the "east" view of that skin, 640x384 - exactly the 5:3 of the
# 5x3 pad - so a Graphic_Single with drawSize (5,3) shows it without squashing.
# It is copied out of Tools/skins into the feature folder: the nobility feature
# does not need Odyssey (where the skins live), so it cannot borrow their PNGs.
CYBER_CLINIC_TEXTURE_PATH = "Things/Building/TwaiKsCyberShuttle/CyberShuttle"
CYBER_CLINIC_TEXTURE_ROOT = "Features/NobilityExpanded/Textures/Things/Building/TwaiKsCyberShuttle"
CYBER_CLINIC_TEXTURE_FILE = "CyberShuttle.png"
# Source: the skin the passenger shuttle offers as "Trauma Team".
CYBER_CLINIC_TEXTURE_SOURCE = ("trauma", "TT_Shuttle_east.png")
CYBER_CLINIC_INCOMING_SKYFALLER = "TwaiKsCyberShuttleIncoming"
CYBER_CLINIC_LEAVING_SKYFALLER = "TwaiKsCyberShuttleLeaving"
CYBER_CLINIC_SKYFALLER_CLASS = "TwaiKs.Nobility.Skyfaller_ImperialCyberShuttle"
# Descent curves of the vanilla imperial shuttle (Royalty's ShuttleIncoming) and
# the ascent of ShuttleLeaving; the skyfaller draws our shuttle, so only the
# timing and the sound are borrowed.
CYBER_CLINIC_LANDING_CURVES = (
    "<anticipationSound>Shuttle_Landing</anticipationSound>",
    "<anticipationSoundTicks>250</anticipationSoundTicks>",
    "<ticksToImpactRange>200~250</ticksToImpactRange>",
    "<minimalRoofDestruction>true</minimalRoofDestruction>",
    "<angleCurve>",
    "    <points>",
    "        <li>(0,-60)</li>",
    "        <li>(1,-90)</li>",
    "    </points>",
    "</angleCurve>",
    "<rotationCurve>",
    "    <points>",
    "        <li>(0,30)</li>",
    "        <li>(0.5,5)</li>",
    "        <li>(0.9,-5)</li>",
    "        <li>(0.95,0)</li>",
    "    </points>",
    "</rotationCurve>",
    "<zPositionCurve>",
    "    <points>",
    "        <li>(0.95,2.5)</li>",
    "        <li>(1,0)</li>",
    "    </points>",
    "</zPositionCurve>",
    "<speedCurve>",
    "    <points>",
    "        <li>(0.6,0.6)</li>",
    "        <li>(0.95,0.1)</li>",
    "    </points>",
    "</speedCurve>",
)
CYBER_CLINIC_TAKEOFF_CURVES = (
    "<reversed>true</reversed>",
    "<anticipationSound>Shuttle_Leaving</anticipationSound>",
    "<anticipationSoundTicks>-10</anticipationSoundTicks>",
    "<ticksToImpactRange>-40~-15</ticksToImpactRange>",
    "<moteSpawnTime>0.05</moteSpawnTime>",
    "<angleCurve>",
    "    <points>",
    "        <li>(0,90)</li>",
    "        <li>(1,70)</li>",
    "    </points>",
    "</angleCurve>",
    "<rotationCurve>",
    "    <points>",
    "        <li>(0,0)</li>",
    "        <li>(0.15,10)</li>",
    "        <li>(0.5,-5)</li>",
    "    </points>",
    "</rotationCurve>",
    "<zPositionCurve>",
    "    <points>",
    "        <li>(0,0)</li>",
    "        <li>(0.08,2)</li>",
    "    </points>",
    "</zPositionCurve>",
    "<speedCurve>",
    "    <points>",
    "        <li>(0,0.2)</li>",
    "        <li>(0.4,0.7)</li>",
    "    </points>",
    "</speedCurve>",
)

# The sanguophages' approval scale. Ranks work like imperial titles: the def
# carries the approval it needs (minPoints) and its position (order). A permit
# may require one of them in addition to its imperial minTitle.
SANGUOPHAGE_CATEGORY = "Sanguophages"
RANK_REQUIREMENT_CLASS = "TwaiKs.Nobility.SanguophageRankRequirement"
# The scale is colony-wide, so it gets a compact button in the bottom bar
# (MainButtonDef) instead of a gizmo on a pawn that can die. The button is
# filtered out by MainButtonWorker.Visible until the colony joins.
SANGUOPHAGE_MAIN_TAB = "TwaiKs.Nobility.MainTabWindow_SanguophageApproval"
SANGUOPHAGE_MAIN_BUTTON = {
    "defName": "TwaiKsSanguophageApproval",
    "label_en": "sanguophages",
    "label_ru": "сангвофаги",
    "description_en": "The hidden sanguophages' approval of the colony: the current rank, "
                      "the progress and what each rank unlocks.",
    "description_ru": "Одобрение колонии тайными сангвофагами: текущее звание, прогресс "
                      "и что открывает каждое звание.",
    "icon": "UI/Icons/Genes/Gene_Bloodfeeder",
    "order": 95,
}
# The sanguophages' own sacrifice: a copy of the Ideology prisoner sacrifice
# (same roles, stages and letter) whose outcome also feeds the approval scale.
# Everything lives in the Ideology sub-folder, so a mod list without the DLC
# never loads Ritual*/PreceptDef elements it cannot parse.
SANGUOPHAGE_RITUAL = {
    "precept": "TwaiKsPrecept_SanguophageSacrifice",
    "pattern": "TwaiKsPattern_SanguophageSacrifice",
    "behavior": "TwaiKsRitualBehavior_SanguophageSacrifice",
    "outcome": "TwaiKsRitualOutcome_SanguophageSacrifice",
    "worker": "TwaiKs.Nobility.RitualOutcomeEffectWorker_SanguophageSacrifice",
}
# The village raid quest: its own one-off faction (never generated with the
# world, so the raid cannot anger the Empire or the tribes) and a small outpost
# site part that spawns two or three tribal villagers with primitive weapons.
VILLAGE_FACTION = "TwaiKsVillage"
VILLAGE_SITE = "TwaiKsVillageSite"
# (defName, English label, Russian label, English description, Russian
# description, minPoints, order). The first rank already needs one point of
# approval, so the first privilege cannot be bought for free. Ranks climb 1 ->
# 20 -> 50: a raid and a good sacrifice are worth a rank on their own.
SANGUOPHAGE_RANKS = (
    ("TwaiKsSanguophageInitiate", "initiate", "посвящённый",
     "The first step into the circle. The sanguophages know your name and are willing to listen.",
     "Первый шаг в круг. Сангвофаги знают ваше имя и готовы слушать.",
     1, 0),
    ("TwaiKsSanguophageFollower", "follower", "последователь",
     "A trusted hand. The circle shares work that never reaches the Emperor's ears.",
     "Доверенная рука. Круг делится работой, о которой не узнает сам Император.",
     20, 1),
    ("TwaiKsSanguophageOneOfUs", "one of us", "один из нас",
     "Blood of the circle. What the sanguophages keep for their own, they now open for you.",
     "Кровь круга. То, что сангвофаги берегут для своих, теперь открыто для вас.",
     50, 2),
)


# The base mod's own VFEE patch (VanillaFactionExpanded_Empire/Patches/Permits/
# HMC_Permit_Changes.xml) raises these ultra armor titles when VFE Empire is on;
# our balanced pair must follow, so it gets a VFE-gated patch of its own.
VFE_ULTRA_TITLES = {"UltraArmorDrop": "Margrave", "UltraArmorDropPlus": "Consul"}
# The whole ultra/balanced armor family is priced on the same 4 permit points.
ARMOR_SET_COST = "4"
SEEDS_CONTAINS_KEY = "HMCSeedsContainsAll"

# label / description per permit. The "Quality" and "Contains" blocks of the
# card are built by the assembly from the set data; do not repeat them here.
PERMIT_TEXT = {
    "ApparelBasicSetDrop": (
        "basic apparel",
        "Request a drop of basic working apparel. Choose the set when calling aid.",
        "базовая одежда",
        "Запрос доставки базовой рабочей одежды. Комплект выбирается при вызове.",
    ),
    "ApparelAdvancedSetDrop": (
        "advanced apparel",
        "Request a drop of advanced working apparel. Choose the set when calling aid.",
        "продвинутая одежда",
        "Запрос доставки продвинутой рабочей одежды. Комплект выбирается при вызове.",
    ),
    "ApparelEliteSetDrop": (
        "elite apparel",
        "Request a drop of elite apparel. Choose the set when calling aid.",
        "элитная одежда",
        "Запрос доставки элитной одежды. Комплект выбирается при вызове.",
    ),
    "SeedsAllSetDrop": (
        "seeds",
        "Call for a drop of seeds. Choose the exact seed when calling aid.",
        "семена",
        "Запрос доставки семян. Вид семян выбирается при вызове.",
    ),
    "RangedEntertainmentDrop": (
        "weapons for entertainment",
        "Request a drop of a bow, crossbow or pistol. One of them is handed out at random.",
        "оружие для развлечения",
        "Запрос доставки лука, арбалета или пистолета. Одно из них выдаётся случайно.",
    ),
    "RangedHuntingDrop": (
        "weapons for hunting and self-defense",
        "Request a drop of an SMG, shotgun or Lee-Enfield rifle. One of them is handed out at random.",
        "оружие для охоты и самообороны",
        "Запрос доставки ПП, дробовика или винтовки Ли-Энфилда. Одно из них выдаётся случайно.",
    ),
    "RangedWarDrop": (
        "weapons for war",
        "Request a drop of a rifle, sniper rifle, machine gun or grenade launcher. One of them is handed out at random.",
        "оружие для войны",
        "Запрос доставки винтовки, снайперской винтовки, пулемёта или гранатомёта. "
        "Одно из них выдаётся случайно.",
    ),
    "RangedFuturisticDrop": (
        "futuristic weapons",
        "Request a drop of a blaster, laser rifle, plasmer or charge rifle. One of them is handed out at random.",
        "футуристическое оружие",
        "Запрос доставки бластера, лазерной винтовки, плазмера или зарядной винтовки. "
        "Одно из них выдаётся случайно.",
    ),
    "BalancedArmorDrop": (
        "balanced armor",
        "Request a drop of balanced armor pack.",
        "сбалансированная броня",
        "Запрос доставки комплекта сбалансированной брони.",
    ),
    "BalancedArmorDropPlus": (
        "balanced armor +",
        "Request a drop of balanced armor pack.",
        "сбалансированная броня +",
        "Запрос доставки комплекта сбалансированной брони.",
    ),
    "SanguophageImplant": (
        "sanguophage xenogerm",
        "The Archduke's old blood, one vial, for one pawn. Choose the pawn when calling aid: "
        "it falls into a xenogermination coma for a few days, then wakes up an immortal "
        "bloodfeeder. The butler asks that you do not spill any on the carpet.",
        "ксеногерм сангвофага",
        "Кровь его светлости, один флакон, на одну пешку. Пешка выбирается при вызове: она "
        "впадает в ксеногермную кому на несколько дней, а затем просыпается бессмертным "
        "кровопийцей. Дворецкий просит не ронять капли на ковёр.",
    ),
    "VampireThrallsDrop": (
        "sanguophage thralls",
        "Two thralls for the household: humans a sanguophage has hypnotised, delivered as "
        "slaves of the colony. They fight like veterans (both combat skills start at 10 or "
        "higher), the hypnosis slows every job down badly, and they can neither rebel nor run "
        "away. The collars have already been picked out.",
        "рабы-трэллы сангвофага",
        "Двое трэллов для вашего дома: люди, загипнотизированные сангвофагом, прибывают "
        "рабами колонии. Сражаются как ветераны (оба боевых навыка не ниже 10), но гипноз "
        "сильно замедляет любую работу и полностью лишает их возможности бунтовать и бежать. "
        "Ошейники уже подобраны.",
    ),
    "SanguophageHypnosis": (
        "sanguophage combat hypnosis",
        "One quiet word in the right ear. Choose a human of another faction within range when "
        "calling aid: for three days the pawn is a slave of the colony, fights almost without "
        "pain, is blissfully happy and cannot rebel. Then the pawn drops unconscious for twelve "
        "hours - long enough to put it in a cell - and goes back to its own faction. Hypnotising "
        "a pawn of a neutral or allied faction angers that faction exactly like capturing one of "
        "its members.",
        "боевой гипноз сангвофага",
        "Одно тихое слово в нужное ухо. При вызове выбирается гуманоид другой фракции в "
        "пределах дальности: три дня пешка остаётся рабом колонии, сражается, почти не "
        "чувствуя боли, пребывает в блаженстве и не может бунтовать. Затем пешка на двенадцать "
        "часов теряет сознание — этого хватает, чтобы посадить её в камеру, — и возвращается "
        "в свою фракцию. Гипноз пешки нейтральной или союзной фракции злит эту фракцию так же, "
        "как захват её члена.",
    ),
    # The base mod's own hemogen-pack permit: it stays where it is in the def
    # database and is patched into the Sanguophages tab, so its label, worker,
    # cooldown and honor cost remain the base mod's.
    "VampiresFoodDrop": (
        "hemogen packs",
        "Ten hemogen packs, signed out of the household stores without a single question. The "
        "butler asks only that you mind where you spill them.",
        "гемоген-пакеты",
        "Десять гемоген-пакетов, выписанных из хозяйских запасов без единого вопроса. "
        "Дворецкий просит лишь не разливать их где попало.",
    ),
    # The dark plate above the Sanguophages cards, like ColonistsPermitTitle.
    "SanguophagesPermitTitle": (
        "sanguophages",
        "The hidden circle's privileges. They are paid for in blood and approval, not in titles.",
        "сангвофаги",
        "Привилегии тайного круга. За них платят кровью и одобрением, а не титулами.",
    ),
    "TurretsPermitTitle": (
        "Turrets",
        "Request a drop of turrets and mortars.",
        "Турели",
        "Запрос доставки турелей и миномётов.",
    ),
    "TurretsMedievalSetDrop": (
        "medieval turrets",
        "Request a drop of a ballista or a catapult, picked at random. It comes with its ammo.",
        "средневековые турели",
        "Запрос доставки баллисты или катапульты, выбранной случайно. Идёт вместе с боеприпасами.",
    ),
    "TurretsStandardSetDrop": (
        "standard turrets",
        "Request a drop of one machine gun, picked at random. It comes with its ammo.",
        "стандартные турели",
        "Запрос доставки одного пулемёта, выбранного случайно. Идёт вместе с боеприпасами.",
    ),
    "TurretsArtillerySetDrop": (
        "artillery",
        "Request a drop of a mortar or an artillery piece, picked at random. It comes with its ammo.",
        "артиллерия",
        "Запрос доставки миномёта или артиллерийского орудия, выбранного случайно. "
        "Идёт вместе с боеприпасами.",
    ),
    "TurretsAutoSetDrop": (
        "autoturrets",
        "Request a drop of an automatic turret, picked at random. It comes with its ammo.",
        "автотурели",
        "Запрос доставки автоматической турели, выбранной случайно. Идёт вместе с боеприпасами.",
    ),
    "TurretsAdvancedSetDrop": (
        "advanced turrets",
        "Request a drop of a heavy missile system or a high-tech turret, picked at random. "
        "It comes with its ammo.",
        "продвинутые турели",
        "Запрос доставки тяжёлой ракетной системы или высокотехнологичной турели, "
        "выбранной случайно. Идёт вместе с боеприпасами.",
    ),
    "AmmoCivilianSetDrop": (
        "civilian calibers",
        "Request a drop of pistol or shotgun ammunition. Choose the exact caliber when calling aid.",
        "гражданские калибры",
        "Запрос доставки пистолетных или дробовых патронов. Конкретный калибр выбирается при вызове.",
    ),
    "AmmoMilitarySetDrop": (
        "military calibers",
        "Request a drop of rifle ammunition. Choose the exact caliber when calling aid.",
        "военные калибры",
        "Запрос доставки винтовочных патронов. Конкретный калибр выбирается при вызове.",
    ),
    "AmmoExplosiveSetDrop": (
        "explosives",
        "Request a drop of grenades, rockets, fuel or shells. Choose the exact ammunition when calling aid.",
        "взрывчатка",
        "Запрос доставки гранат, ракет, топлива или снарядов. Конкретный боеприпас выбирается при вызове.",
    ),
    "AmmoAdvancedSetDrop": (
        "advanced ammunition",
        "Request a drop of charged or energy ammunition. Choose the exact type when calling aid.",
        "продвинутая аммуниция",
        "Запрос доставки заряженных или энергетических боеприпасов. Конкретный тип выбирается при вызове.",
    ),
    "ColonistsSetDrop": (
        "ordinary colonists",
        "Call for a colonist of the craft you need. Choose the specialist when calling aid.",
        "обычные колонисты",
        "Вызов колониста нужной специальности. Специалист выбирается при вызове.",
    ),
    "ColonistHighmateSetDrop": (
        "highmate",
        "Call for a highmate, male or female. Choose when calling aid.",
        "хаймейт",
        "Вызов хаймейта, мужчину или женщину. Выбор делается при вызове.",
    ),
    "PetAnimalDrop": (
        "pets",
        "Request a drop of a pet. Choose the animal when calling aid.",
        "питомцы",
        "Запрос доставки питомца. Животное выбирается при вызове.",
    ),
    "AnimalsRegularSetDrop": (
        "basic animals",
        "Request a drop of a basic animal. Any beast for the household, except the most expensive and rare ones.",
        "базовые животные",
        "Запрос доставки базового животного. Зверь на любой вкус, кроме самых дорогих и редких.",
    ),
    "AnimalsEliteSetDrop": (
        "elite animals",
        "Request a drop of an exotic or mythical beast. Choose the animal when calling aid.",
        "элитные животные",
        "Запрос доставки экзотического или мифического зверя. Животное выбирается при вызове.",
    ),
    "ResourcesMedicineFoodDrop": (
        "medicine & food",
        "Request a drop of food or medicine. Choose the exact package when calling aid.",
        "медицина / еда",
        "Запрос доставки еды или медикаментов. Конкретный набор выбирается при вызове.",
    ),
    "ResourcesConstructionDrop": (
        "construction materials",
        "Request a drop of wood or building blocks. Choose the exact material when calling aid.",
        "строительное",
        "Запрос доставки древесины или строительных блоков. Конкретный материал выбирается при вызове.",
    ),
    "ResourcesTextilesDrop": (
        "textiles & leather",
        "Request a drop of cloth, wool or leather. Choose the exact material when calling aid.",
        "швейные материалы",
        "Запрос доставки ткани, шерсти или кожи. Конкретный материал выбирается при вызове.",
    ),
    "ResourcesProductionDrop": (
        "production materials",
        "Request a drop of chemicals or components. Choose the exact material when calling aid.",
        "производственные материалы",
        "Запрос доставки химии или компонентов. Конкретный материал выбирается при вызове.",
    ),
    # Precious ores and the special metals smelted from them are one privilege:
    # the ores, the bars, the alloys and the two polymorphs come in a single
    # picker, so the card lists every one of them under "Contains".
    "ResourcesPreciousDrop": (
        "precious ores & special metals",
        "Request a drop of precious ores or of the rare metals and materials made from them. "
        "Choose the exact one when calling aid.",
        "драгоценные руды и особые металлы",
        "Запрос доставки драгоценных руд или выплавляемых из них редких металлов и материалов. "
        "Нужное выбирается при вызове.",
    ),
    "MeleeBasicSetDrop": (
        "basic melee weapons",
        "Request a drop of a melee weapon. Choose the exact weapon when calling aid.",
        "базовое холодное оружие",
        "Запрос доставки холодного оружия. Конкретное оружие выбирается при вызове.",
    ),
    "MeleeAdvancedSetDrop": (
        "advanced melee weapons",
        "Request a drop of an advanced melee weapon. Choose the exact weapon when calling aid.",
        "продвинутое холодное оружие",
        "Запрос доставки продвинутого холодного оружия. Конкретное оружие выбирается при вызове.",
    ),
    "AutodocDrop": (
        "autodoc capsule",
        "Request a single-use autodoc capsule. It is dropped from orbit, works for twelve hours "
        "and then quietly shuts down and dissolves; a colonist ordered inside is cured of wounds "
        "and diseases in three hours and let out. Lost limbs and destroyed organs are not "
        "restored. Order the pawn inside by right-clicking the capsule.",
        "капсула автодока",
        "Запрос одноразовой капсулы автодока. Она сбрасывается с орбиты, работает двенадцать "
        "часов, а затем тихо отключается и растворяется; поселенец внутри за три часа "
        "излечивается от ран и болезней и выходит сам. Потерянные конечности и разрушенные "
        "органы не восстанавливаются. Отправьте поселенца внутрь через контекстное меню капсулы.",
    ),
    "CyberClinic": CYBER_CLINIC_TEXT,
}

CORE_KEYS = {
    "English": [
        ("TwaiKs_Settings_Header", "Features"),
        ("TwaiKs_Feature_Nobility_Label", "Nobility Expanded: grouped permits"),
        ("TwaiKs_Feature_Nobility_Desc",
         "Replaces the twelve apparel permits with three grouped ones (basic, advanced, elite), "
         "the twenty random ranged weapon permits with four grouped ones that hand out a single "
         "weapon at random and folds the ten seed permits into one; adds a balanced armor pair to "
         "the Armor sets, plus sanguophage, thrall and combat-hypnosis privileges with Biotech. "
         "Requires HMC Nobility Expanded and Royalty."),
        ("TwaiKs_Unavailable", "unavailable"),
        ("TwaiKs_MissingDeps", "Requires active mods: {0}"),
        ("TwaiKs_RestartHint", "Changes take effect only after the game restarts."),
        ("TwaiKs_SaveWarning",
         "Warning: turning this off after the colony has started can remove permits that colonists "
         "already hold, which breaks the save. Do it only on a new game."),
        ("TwaiKs_Settings_RandomHeader", "Random drops"),
        ("TwaiKs_Settings_Hardcore", "Hardcore mode"),
        ("TwaiKs_Settings_Hardcore_Desc",
         "Instead of choosing, melee weapons, colonists, animals and apparel hand out a random "
         "option from their list. Ranged weapon and turret permits always roll their option, with "
         "or without this switch. Takes effect immediately, no restart."),
        ("TwaiKs_Settings_Mercy", "Lord have mercy"),
        ("TwaiKs_Settings_Mercy_Desc",
         "Randomises every remaining permit that still asks you to choose: ammunition, seeds, "
         "resources, prosthetics and the other drops with a pick list. Takes effect immediately."),
        ("TwaiKs_Feature_Nightgrass_Label", "Night grass: cutting yields hay"),
        ("TwaiKs_Feature_Nightgrass_Desc",
         "Night grass of the Glowforest (Odyssey) can be cut for hay, exactly like ordinary grass: "
         "3 hay per fully grown plant. Requires Odyssey."),
        ("TwaiKs_Feature_MassGrave_Label", "Mass graves: bodies do not rot"),
        ("TwaiKs_Feature_MassGrave_Desc",
         "Bodies dropped into a mass grave (Core SK) stop rotting and the apparel they wear stops "
         "deteriorating. Requires Core SK / Hardcore SK."),
        ("TwaiKs_Feature_Willowgill_Label", "Willowgill: willow logs"),
        ("TwaiKs_Feature_Willowgill_Desc",
         "Cutting willowgill, the Glowforest mushroom (Odyssey), gives willow logs: exactly as many "
         "as a plain willow tree gives. Requires Odyssey and Vile's Wood You Please."),
        ("TwaiKs_Feature_RivenPlywood_Label", "Riven boards: plywood 1:1"),
        ("TwaiKs_Feature_RivenPlywood_Desc",
         "Adds a recipe turning riven boards into plywood one for one, on every workbench that has "
         "the mod's make-plywood-from-planks recipe: same work and same counts, 15 to 15 by hand and "
         "30 to 30 at the sawmill. Requires Vile's Wood You Please."),
        ("TwaiKs_Feature_CEAirburst_Label", "Combat Extended: airburst shells hit the ground"),
        ("TwaiKs_Feature_CEAirburst_Desc",
         "Airburst shells of the 155mm howitzer and of the 81mm and 120mm mortars burst high above "
         "the target, so the shards passed over everything under the burst and the centre stayed "
         "safe. This bursts them just above head height (2.5 cells) with a downward fragment cone: "
         "the shards now cover the ground under and around the burst. Requires Combat Extended."),
        ("TwaiKs_Feature_CECluster_Label", "Combat Extended: 155mm cluster shell"),
        ("TwaiKs_Feature_CECluster_Desc",
         "Adds a 155mm cluster howitzer shell: it bursts five cells above the target and throws "
         "26 bomblets downwards, so the ground under the burst is covered instead of a ring "
         "around it. Craft it at the machining table with the same recipe as the airburst shell, "
         "and it also turns up in loot and in trade. The launch, the in-flight loop and the "
         "one-second-before-impact arrival sound are inherited from the ordinary 155mm shell; "
         "only the explosion has a sound of its own. Requires Combat Extended and Core SK."),
        ("TwaiKs_Feature_CEKnockout_Label", "Combat Extended: 155mm sleeping-gas shell"),
        ("TwaiKs_Feature_CEKnockout_Desc",
         "Adds a 155mm sleeping-gas howitzer shell: the burst puts everyone in a six-cell area "
         "to sleep for about twelve hours at once, with the same knockout the slaver's club "
         "and the blunt arrows cause - no wounds, no bleeding, nobody dies. Any helmet with "
         "vacuum protection keeps the gas out: a pawn skips the shell when VacuumResistance is "
         "above 0.5, which a vacuum helmet (0.65-0.69) already gives, as do a full suit or the "
         "breathless gene; bare-headed pawns and ordinary headgear breathe it. It is never "
         "crafted and never turns up in loot: only weapon and exotic goods traders of "
         "Industrial tech level and above stock it, at about 100 silver a shell. Requires "
         "Combat Extended and Core SK."),
        ("TwaiKs_Feature_MineSand_Label", "Mine extractors: sand"),
        ("TwaiKs_Feature_MineSand_Desc",
         "The electric mine extractors of Core SK (the regular and the advanced one) get a "
         "switch in their gizmo bar: dig the minerals under them as before, or dig plain sand. "
         "Sand comes out in bigger portions than the deep drill gives - 200 per step "
         "instead of 50. "
         "Requires Core SK / Hardcore SK."),
        ("TwaiKs_Feature_NoInfestation_Label", "Mine extractors: no insect infestations"),
        ("TwaiKs_Feature_NoInfestation_Desc",
         "The electric mine extractors of Core SK no longer provoke insect infestations next "
         "to themselves: the deep-drill infestation event ignores them, so the bugs tunnel up "
         "only around a deep drill worked by a colonist. Requires Core SK / Hardcore SK."),
        ("TwaiKs_Feature_NoDarkness_Label", "HSK: no darkness event"),
        ("TwaiKs_Feature_NoDarkness_Desc",
         "The darkness event of Darkest Night SK (bundled with Hardcore SK) no longer reaches "
         "the list of possible events: the storyteller never picks any of its three variants - "
         "the passive, the approaching or the ordinary darkness - so the map does not go dark "
         "and no shadows come for the colony. The Anomaly 'unnatural darkness' is a different "
         "event and stays. Requires Darkest Night SK."),
        ("TwaiKs_Feature_VilePetrochemical_Label",
         "Vile's refineries: cheap high-modulus fibers"),
        ("TwaiKs_Feature_VilePetrochemical_Desc",
         "Vile's Materials Science rewrites what the Rimefeller refineries produce, but the "
         "refineries kept Rimefeller's fuel ratio: a batch of high-modulus fibers was 2 "
         "fibers for 120 chemfuel, while the base chemicals of the same family (ethylene, "
         "coke, butadiene, xylene, benzene, propylene) are 20 for 50. The fibers now cost "
         "the same 2.5 chemfuel per unit, and in Russian the eight refineries are named "
         "after what they actually give. Requires Vile's Materials Science and Rimefeller "
         "/ Hardcore SK."),
        ("TwaiKs_Feature_CoolerThermostat_Label",
         "Air conditioners: heating after Temperature control V"),
        ("TwaiKs_Feature_CoolerThermostat_Desc",
         "Finishing the top temperature research of Core SK (Temperature control V) turns "
         "every air conditioner into a unit that both cools and heats: set the target "
         "temperature above the room temperature and it works as a heater, dumping its "
         "cold exhaust out the back the same way it dumps heat there when cooling. "
         "Capacity, power draw and the exhaust side stay as they are - only the "
         "direction changes - and the description of the research says so as well. "
         "Requires Core SK / Hardcore SK."),
        ("TwaiKs_CoolerThermostat_ResearchLine",
         "Air conditioners can now heat as well as cool: with the target temperature "
         "above the temperature of the room, the device works as a heater and dumps its "
         "cold exhaust out the back. Capacity, power draw and the exhaust side stay the "
         "same - only the direction changes."),
        ("TwaiKs_Feature_ShuttleSkins_Label", "Odyssey shuttles: alternative looks"),
        ("TwaiKs_Feature_ShuttleSkins_Desc",
         "The passenger shuttle of Odyssey can be built as it is, as the XVB-02 Vertibird, as "
         "the XVH-01 Vertihawk, or as the Zetatech Atlus of Trauma Team; the artwork of those two "
         "mods is bundled, so neither is needed. One button on the shuttle switches the look and "
         "the choice is saved with the shuttle. Footprint, cost, research, fuel, cargo and launch "
         "stay vanilla, and the art is scaled to the vanilla 3x5 box without stretching. Requires "
         "Odyssey."),
        ("TwaiKsMineResourceMode", "Mine resource: {0}"),
        ("TwaiKsMineResourceMinerals", "minerals"),
        ("TwaiKsMineResourceModeDesc",
         "Choose whether this extractor digs the minerals under it or plain sand."),
        ("TwaiKsAutodocContains", "autodoc capsule x1"),
        ("TwaiKsEnterAutodoc", "Enter the autodoc"),
        ("TwaiKsAutodocHealedMessage", "{0} leaves the autodoc: wounds closed, diseases gone."),
        ("TwaiKsAutodocShutdownMessage", "The autodoc capsule has shut down and dissolved."),
        ("TwaiKsAutodocShuttingDown", "the capsule is already shutting down"),
        ("TwaiKsAutodocLifetime", "Shuts down in {0} h"),
        ("TwaiKsAutodocTreating", "Treating {0}: {1} h left"),
        ("TwaiKsAutodocMissing", "the autodoc capsule definition is missing"),
        ("TwaiKsAutodocNoRoom", "the capsule cannot land here: the cell is blocked"),
        ("TwaiKsAutodocOccupied", "a patient is already inside"),
        ("TwaiKsCyberClinicContains", "imperial clinic flight x1"),
        ("TwaiKsCyberChoosePart", "Which body part should the clinic replace?"),
        ("TwaiKsCyberNoParts", "No cybernetic prosthesis is available in this build"),
        ("TwaiKsCyberPartDescription",
         "Installs {1} in the selected part ({0}). If that part was lost, the prosthesis restores "
         "it; other lost parts stay lost."),
        ("TwaiKsCyberPartLabel", "{1} {0}"),
        ("TwaiKsCyberSideLeft", "left"),
        ("TwaiKsCyberSideRight", "right"),
        ("TwaiKsCyberPartArm", "arm"),
        ("TwaiKsCyberPartLeg", "leg"),
        ("TwaiKsCyberPartHand", "hand"),
        ("TwaiKsCyberPartFoot", "foot"),
        ("TwaiKsCyberPartEye", "eye"),
        ("TwaiKsCyberPartEar", "ear"),
        ("TwaiKsCyberPartSpine", "spine"),
        ("TwaiKsCyberPartStomach", "stomach"),
        ("TwaiKsCyberPartHeart", "heart"),
        ("TwaiKsCyberPartLung", "lung"),
        ("TwaiKsCyberPartKidney", "kidney"),
        ("TwaiKsCyberPartLiver", "liver"),
        ("TwaiKsCyberPartJaw", "jaw"),
        ("TwaiKsCyberPartTongue", "tongue"),
        ("TwaiKsCyberHomeOnly", "the shuttle only flies to your colony"),
        ("TwaiKsCyberMissing", "the imperial medical shuttle definition is missing"),
        ("TwaiKsCyberNoPartChosen", "no body part was chosen"),
        ("TwaiKsCyberOutOfRange", "the shuttle cannot land that far away"),
        ("TwaiKsCyberIncoming",
         "An imperial medical shuttle is on its way to the marked spot."),
        ("TwaiKsCyberArrived",
         "An imperial medical shuttle has landed. Send one colonist aboard through its right-click menu."),
        ("TwaiKsCyberEnter", "Send aboard the imperial medical shuttle"),
        ("TwaiKsCyberOccupied", "a patient is already aboard"),
        ("TwaiKsCyberReturning", "this shuttle is bringing a patient home"),
        ("TwaiKsCyberColonistOnly", "only a colonist of the colony may be sent"),
        ("TwaiKsCyberUnconscious", "the colonist is dead"),
        ("TwaiKsCyberInMentalState", "the colonist is in a mental state"),
        ("TwaiKsCyberIncapacitated",
         "the colonist cannot walk; order someone to carry them aboard"),
        ("TwaiKsCyberNoSuchPart", "this pawn has no such body part"),
        ("TwaiKsCyberAlreadyImplanted", "this part already has {0}"),
        ("TwaiKsCyberParentMissing", "the parent part ({0}) is missing"),
        ("TwaiKsCyberCovered", "a cybernetic implant higher in this limb already covers {0}"),
        ("TwaiKsCyberPromised", "Promised: {0} ({1})"),
        ("TwaiKsCyberWaiting", "waiting for a colonist"),
        ("TwaiKsCyberDeparting", "departing in {0} s"),
        ("TwaiKsCyberAway", "away at the imperial clinic"),
        ("TwaiKsCyberDurationHours", "{0} h"),
        ("TwaiKsCyberDurationDays", "{0} d"),
        ("TwaiKsCyberDeparted",
         "{0} leaves for the imperial clinic. The shuttle will return in {1}."),
        ("TwaiKsCyberReturned", "{0} returns from the imperial clinic, fitted with {1}."),
        ("TwaiKsCyberReturnedCured", "{0} returns from the imperial clinic, cured."),
    ],
    "Russian": [
        ("TwaiKs_Settings_Header", "Функции"),
        ("TwaiKs_Feature_Nobility_Label", "Nobility Expanded: сгруппированные привилегии"),
        ("TwaiKs_Feature_Nobility_Desc",
         "Заменяет двенадцать привилегий одежды тремя группами (базовая, продвинутая, элитная), "
         "двадцать привилегий случайного стрелкового оружия — четырьмя группами, которые выдают "
         "одно оружие случайно, и сворачивает десять привилегий семян в одну; добавляет пару "
         "«сбалансированная броня» в наборы брони, а с Biotech — привилегии сангвофага, трэллов "
         "и боевого гипноза. Требует HMC Nobility Expanded и Royalty."),
        ("TwaiKs_Unavailable", "недоступно"),
        ("TwaiKs_MissingDeps", "Нужны активные моды: {0}"),
        ("TwaiKs_RestartHint", "Изменения применяются только после перезапуска игры."),
        ("TwaiKs_SaveWarning",
         "Внимание: если выключить это в уже начавшейся колонии, могут исчезнуть привилегии, "
         "которые у пешек уже есть, и сейв сломается. Делайте это только на новой игре."),
        ("TwaiKs_Settings_RandomHeader", "Случайные выпадения"),
        ("TwaiKs_Settings_Hardcore", "Хардкорный режим"),
        ("TwaiKs_Settings_Hardcore_Desc",
         "Вместо выбора холодное оружие, колонисты, животные и одежда выдают случайный пункт из "
         "списка. Привилегии стрелкового оружия и турелей всегда выбрасывают случайный вариант, "
         "независимо от этой галочки. Действует сразу, перезапуск не нужен."),
        ("TwaiKs_Settings_Mercy", "Господи помилуй"),
        ("TwaiKs_Settings_Mercy_Desc",
         "Делает случайными все оставшиеся привилегии, где ещё нужно выбирать: боеприпасы, семена, "
         "ресурсы, протезы и прочие выдачи со списком. Действует сразу."),
        ("TwaiKs_Feature_Nightgrass_Label", "Ночная трава: срезка даёт сено"),
        ("TwaiKs_Feature_Nightgrass_Desc",
         "Ночную траву из Светолесья (Odyssey) можно срезать на сено, как обычную траву: "
         "3 сена с полностью выросшего куста. Требует Odyssey."),
        ("TwaiKs_Feature_MassGrave_Label", "Большие захоронения: трупы не гниют"),
        ("TwaiKs_Feature_MassGrave_Desc",
         "Тела, сброшенные в большое захоронение (Core SK), перестают гнить, а одежда на них "
         "не изнашивается. Требует Core SK / Hardcore SK."),
        ("TwaiKs_Feature_Willowgill_Label", "Виллоугилл: ивовые брёвна"),
        ("TwaiKs_Feature_Willowgill_Desc",
         "Срезка виллоугилла — гриба Светолесья (Odyssey) — даёт ивовые брёвна: ровно столько же, "
         "сколько даёт обычная ива. Требует Odyssey и Vile's Wood You Please."),
        ("TwaiKs_Feature_RivenPlywood_Label", "Колотые доски: фанера 1 к 1"),
        ("TwaiKs_Feature_RivenPlywood_Desc",
         "Добавляет рецепт, превращающий колотые доски в фанеру один к одному, на каждом верстаке, "
         "где есть рецепт мода «фанера из досок»: та же работа и те же количества — 15 к 15 вручную "
         "и 30 к 30 на пилораме. Требует Vile's Wood You Please."),
        ("TwaiKs_Feature_CEAirburst_Label", "Combat Extended: авиабурст бьёт по земле"),
        ("TwaiKs_Feature_CEAirburst_Desc",
         "Снаряды с воздушным подрывом — 155-мм гаубичный и 81/120-мм миномётные — срабатывали "
         "высоко над целью, и осколки уходили поверх всего, что под точкой подрыва: центр оставался "
         "безопасным. Теперь они взрываются чуть выше головы (2.5 клетки) с конусом осколков вниз: "
         "земля под подрывом и вокруг него накрывается. Требует Combat Extended."),
        ("TwaiKs_Feature_CECluster_Label", "Combat Extended: 155-мм кассетный снаряд"),
        ("TwaiKs_Feature_CECluster_Desc",
         "Добавляет 155-мм кассетный гаубичный снаряд: он подрывается в пяти клетках над целью "
         "и разбрасывает 26 суббоеприпасов вниз, поэтому накрывается земля под точкой подрыва, "
         "а не кольцо вокруг неё. Крафтится на станке с тем же рецептом, что и авиабурст, "
         "а также встречается в луте и в торговле. Выстрел, петля полёта и звук прилёта за "
         "секунду до удара наследуются от обычного 155-мм снаряда; свой звук только у взрыва. "
         "Требует Combat Extended и Core SK."),
        ("TwaiKs_Feature_CEKnockout_Label", "Combat Extended: 155-мм усыпляющий снаряд"),
        ("TwaiKs_Feature_CEKnockout_Desc",
         "Добавляет 155-мм гаубичный снаряд со снотворным газом: подрыв сразу усыпляет всех "
         "в области шести клеток примерно на двенадцать часов — тем же оглушением, что дают "
         "дубина работорговца и тупые стрелы: без ран, без крови и без смертей. Газ не "
         "пропускает любого, у кого вакуумная защита выше 0.5: снаряд не действует на пешек "
         "в вакуумном шлеме (он сам даёт 0.65–0.69), в полном скафандре или с геном "
         "«не дышит»; без шлема и в обычном головном уборе газ действует. Не крафтится и в "
         "луте не попадается: его возят только торговцы оружием и экзотикой индустриального "
         "уровня и выше, около 100 серебра за снаряд. Требует Combat Extended и Core SK."),
        ("TwaiKs_Feature_MineSand_Label", "Добывающие установки: песок"),
        ("TwaiKs_Feature_MineSand_Desc",
         "У электрических добывающих установок Core SK (обычной и продвинутой) в панели "
         "появляется выбор: добывать минералы под собой, как раньше, или обычный песок. "
         "Песок выдаётся порциями крупнее, чем у буровой установки: 200 за шаг вместо 50. "
         "Требует Core SK / Hardcore SK."),
        ("TwaiKs_Feature_NoInfestation_Label", "Добывающие установки: без насекомых"),
        ("TwaiKs_Feature_NoInfestation_Desc",
         "Электрические добывающие установки Core SK больше не провоцируют нашествия "
         "насекомых рядом с собой: событие «слишком глубокая буровая» их не учитывает, "
         "и насекомые приходят только к буровой установке, за которой работает поселенец. "
         "Требует Core SK / Hardcore SK."),
        ("TwaiKs_Feature_NoDarkness_Label", "HSK: событие «Тьма» отключено"),
        ("TwaiKs_Feature_NoDarkness_Desc",
         "Событие «Тьма» из Darkest Night SK (входит в HSK) больше не попадает в список "
         "возможных событий: рассказчик не выбирает ни один из трёх его вариантов — "
         "пассивную, надвигающуюся или обычную тьму, — поэтому карта не темнеет и тени "
         "не приходят за колонией. «Неестественная тьма» из Anomaly — другое событие, "
         "её это не касается. Требует Darkest Night SK."),
        ("TwaiKs_Feature_VilePetrochemical_Label",
         "Переработчики Vile: дешёвые высокомодульные волокна"),
        ("TwaiKs_Feature_VilePetrochemical_Desc",
         "Vile's Materials Science переписывает, что дают переработчики Rimefeller, но "
         "расход топлива остался ванильным: партия высокомодульных волокон — это 2 волокна "
         "за 120 химтоплива, тогда как базовые химикаты того же семейства (этилен, кокс, "
         "бутадиен, ксилол, бензол, пропилен) — 20 за 50. Теперь волокно стоит те же 2.5 "
         "химтоплива, а восемь переработчиков на русском названы по тому, что они реально "
         "дают. Требует Vile's Materials Science и Rimefeller / Hardcore SK."),
        ("TwaiKs_Feature_CoolerThermostat_Label",
         "Кондиционеры: обогрев после «Управления температурой V»"),
        ("TwaiKs_Feature_CoolerThermostat_Desc",
         "После верхней температурной технологии Core SK («Управление температурой V») "
         "любой кондиционер работает в обе стороны: если целевая температура выше "
         "температуры в комнате, он греет, а холод выбрасывает наружу — так же, как при "
         "охлаждении выбрасывает туда тепло. Мощность, расход энергии и сторона выхлопа "
         "не меняются, меняется только направление; об этом же дописано в описании "
         "исследования. Требует Core SK / Hardcore SK."),
        ("TwaiKs_CoolerThermostat_ResearchLine",
         "Кондиционеры теперь умеют и обогревать: если целевая температура выше "
         "температуры в комнате, устройство работает как обогреватель, а холод "
         "выбрасывает наружу. Мощность, расход энергии и сторона выхлопа остаются "
         "прежними — меняется только направление."),
        ("TwaiKs_Feature_ShuttleSkins_Label", "Шаттлы Odyssey: другие облики"),
        ("TwaiKs_Feature_ShuttleSkins_Desc",
         "Пассажирский шаттл Odyssey можно построить как есть, как XVB-02 «Вертибёрд», как "
         "XVH-01 «Вертихок» или как Zetatech Atlus из Trauma Team; картинки этих двух модов "
         "вложены в мод, так что сами моды не нужны. Облик переключается одной кнопкой на "
         "шаттле и сохраняется вместе с ним. Габарит, цена, исследование, топливо, груз и "
         "полёт остаются ванильными, а картинки уменьшены до ванильных 3x5 без растяжения. "
         "Требует Odyssey."),
        ("TwaiKsMineResourceMode", "Ресурс для добычи: {0}"),
        ("TwaiKsMineResourceMinerals", "минералы"),
        ("TwaiKsMineResourceModeDesc",
         "Выберите, добывает ли эта установка минералы под собой или обычный песок."),
        ("TwaiKsAutodocContains", "капсула автодока x1"),
        ("TwaiKsEnterAutodoc", "Войти в автодок"),
        ("TwaiKsAutodocHealedMessage", "{0} выходит из автодока: раны закрыты, болезни ушли."),
        ("TwaiKsAutodocShutdownMessage", "Капсула автодока отключилась и растворилась."),
        ("TwaiKsAutodocShuttingDown", "капсула уже отключается"),
        ("TwaiKsAutodocLifetime", "Отключится через {0} ч"),
        ("TwaiKsAutodocTreating", "Лечение {0}: осталось {1} ч"),
        ("TwaiKsAutodocMissing", "описание капсулы автодока отсутствует"),
        ("TwaiKsAutodocNoRoom", "капсула не может приземлиться: клетка занята"),
        ("TwaiKsAutodocOccupied", "внутри уже есть пациент"),
        ("TwaiKsCyberClinicContains", "имперский клинический рейс x1"),
        ("TwaiKsCyberChoosePart", "Какую часть тела должна заменить клиника?"),
        ("TwaiKsCyberNoParts", "В этой сборке нет доступных кибернетических протезов"),
        ("TwaiKsCyberPartDescription",
         "Устанавливает {1} в выбранную часть ({0}). Если эта часть была потеряна, протез "
         "восстанавливает её; остальные потерянные части остаются потерянными."),
        ("TwaiKsCyberPartLabel", "{0} ({1})"),
        ("TwaiKsCyberSideLeft", "слева"),
        ("TwaiKsCyberSideRight", "справа"),
        ("TwaiKsCyberPartArm", "рука"),
        ("TwaiKsCyberPartLeg", "нога"),
        ("TwaiKsCyberPartHand", "кисть"),
        ("TwaiKsCyberPartFoot", "стопа"),
        ("TwaiKsCyberPartEye", "глаз"),
        ("TwaiKsCyberPartEar", "ухо"),
        ("TwaiKsCyberPartSpine", "позвоночник"),
        ("TwaiKsCyberPartStomach", "желудок"),
        ("TwaiKsCyberPartHeart", "сердце"),
        ("TwaiKsCyberPartLung", "легкое"),
        ("TwaiKsCyberPartKidney", "почка"),
        ("TwaiKsCyberPartLiver", "печень"),
        ("TwaiKsCyberPartJaw", "челюсть"),
        ("TwaiKsCyberPartTongue", "язык"),
        ("TwaiKsCyberHomeOnly", "челнок летает только в вашу колонию"),
        ("TwaiKsCyberMissing", "описание имперского медицинского челнока отсутствует"),
        ("TwaiKsCyberNoPartChosen", "часть тела не выбрана"),
        ("TwaiKsCyberOutOfRange", "челнок не может приземлиться так далеко"),
        ("TwaiKsCyberIncoming",
         "Имперский медицинский челнок летит к указанному месту."),
        ("TwaiKsCyberArrived",
         "Имперский медицинский челнок приземлился. Отправьте на него одного поселенца "
         "через контекстное меню."),
        ("TwaiKsCyberEnter", "Отправить на имперском медицинском челноке"),
        ("TwaiKsCyberOccupied", "на борту уже есть пациент"),
        ("TwaiKsCyberReturning", "этот челнок возвращает пациента домой"),
        ("TwaiKsCyberColonistOnly", "можно отправить только поселенца колонии"),
        ("TwaiKsCyberUnconscious", "поселенец мертв"),
        ("TwaiKsCyberInMentalState", "поселенец в состоянии психического срыва"),
        ("TwaiKsCyberIncapacitated",
         "поселенец не может идти сам; прикажите кого-нибудь донести его на борту"),
        ("TwaiKsCyberNoSuchPart", "у этой пешки нет такой части тела"),
        ("TwaiKsCyberAlreadyImplanted", "в этой части уже установлен {0}"),
        ("TwaiKsCyberParentMissing", "родительская часть ({0}) отсутствует"),
        ("TwaiKsCyberCovered", "кибернетический протез выше в этой конечности уже закрывает {0}"),
        ("TwaiKsCyberPromised", "Обещано: {0} ({1})"),
        ("TwaiKsCyberWaiting", "ждёт поселенца"),
        ("TwaiKsCyberDeparting", "отправление через {0} с"),
        ("TwaiKsCyberAway", "находится в имперской клинике"),
        ("TwaiKsCyberDurationHours", "{0} ч"),
        ("TwaiKsCyberDurationDays", "{0} д"),
        ("TwaiKsCyberDeparted",
         "{0} отправляется в имперскую клинику. Челнок вернётся через {1}."),
        ("TwaiKsCyberReturned",
         "{0} возвращается из имперской клиники с установленным протезом: {1}."),
        ("TwaiKsCyberReturnedCured", "{0} возвращается из имперской клиники излеченным."),
    ],
}

# Leftovers of the old standalone patch mod.
STALE = (
    r"\About",
    r"\Languages",
    r"\Features\NobilityExpanded\Patches",
    r"\Features\NobilityExpanded\Languages",
    r"\Features\NobilityExpanded\Textures",
    r"\Features\NobilityExpanded\SeedsPlease",
    r"\Features\NobilityExpanded\SeedsPleaseBiomes",
    r"\Features\NobilityExpanded\SeedsPleaseIdeology",
    r"\Features\NobilityExpanded\Biotech",
    r"\Features\NobilityExpanded\Ideology",
    r"\Features\NobilityExpanded\VanillaFactionExpandedEmpire",
    r"\Features\Nightgrass",
    r"\Features\Willowgill",
    r"\Features\RivenPlywood",
    r"\Features\VilePetrochemical",
    r"\Features\CEAirburst",
    r"\Features\CEKnockoutShell\Patches",
    r"\Features\CEKnockoutShell\Languages",
    r"\Features\MineSand\Patches",
    r"\Features\NoDarkness\Patches",
    # The shuttle skin folder keeps its Assemblies (build.ps1 writes them), so only
    # the generated halves are wiped - the same way the mine sand feature is handled.
    r"\Features\ShuttleSkins\Patches",
    r"\Features\ShuttleSkins\Languages",
    r"\Features\ShuttleSkins\Textures",
)


def read(path):
    return open(path, encoding="utf-8-sig").read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8-sig", newline="\n").write(text)


def indent_lines(lines, spaces):
    pad = " " * spaces
    return [(pad + line) if line.strip() else line for line in lines]


def field_of(node, name):
    if node is None:
        return None
    child = node.find(name)
    return child.text if child is not None else None


def esc(text):
    """Escape the few characters our texts may contain; labels use '&'."""
    return (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

ITEM_FIELDS = ("thing", "count", "ammoCount", "isTurret", "stuff", "quality", "qualityType")

# The weapon permits deliver exactly what the original random drops did, but
# with a fixed quality and the weapon picked by hand in the dialog.
WEAPON_QUALITY = "Good"
WEAPON_QUALITY_TYPE = "Specific"


def parse_items(items_node):
    return [dict({f: field_of(i, f) for f in ITEM_FIELDS}, mayRequire=i.get("MayRequire"))
            for i in items_node.findall("li")]


def parse_permit_items():
    """defName -> item list of every permit in the ranged weapons file."""
    root = ET.fromstring(read(RANGED_SRC))
    result = {}
    for node in root.findall("RoyalTitlePermitDef"):
        name = field_of(node, "defName")
        if not name:
            continue
        items = []
        for li in node.iter("li"):
            if li.get("Class") != "NobilityExpanded.PermitExtensionList":
                continue
            data = li.find("itemData")
            if data is not None:
                items = parse_items(data)
            break
        result[name] = items
    return result


def parse_armor_requirements():
    """Ultra armor values; the balanced pair follows whatever the base mod uses."""
    root = ET.fromstring(read(ARMOR_SRC))
    result = {}
    for node in root.findall("RoyalTitlePermitDef"):
        name = field_of(node, "defName")
        if name not in ("UltraArmorDrop", "UltraArmorDropPlus"):
            continue
        result[name] = {
            "minTitle": field_of(node, "minTitle"),
            "cost": field_of(node, "permitPointCost"),
            "cooldown": field_of(node, "cooldownDays"),
            "favor": field_of(node.find("royalAid"), "favorCost"),
        }
    return result


def parse_pawns(node):
    out = []
    for li in node.findall("li"):
        out.append({
            "pawn": field_of(li, "pawn"),
            "count": field_of(li, "count"),
            "genderInfo": field_of(li, "genderInfo"),
            "mayRequire": li.get("MayRequire"),
        })
    return out


def parse_permits(path):
    """defName -> everything the generator needs about a base permit."""
    root = ET.fromstring(read(path))
    out = {}
    for node in root.findall("RoyalTitlePermitDef"):
        name = field_of(node, "defName")
        if not name:
            continue
        pel = None
        for li in node.iter("li"):
            if li.get("Class") == "NobilityExpanded.PermitExtensionList":
                pel = li
                break
        data = pel.find("itemData") if pel is not None else None
        pawns = pel.find("pawnData") if pel is not None else None
        out[name] = {
            "label": field_of(node, "label"),
            "parent": node.get("ParentName"),
            "minTitle": field_of(node, "minTitle"),
            "cooldown": field_of(node, "cooldownDays"),
            "cost": field_of(node, "permitPointCost"),
            "favor": field_of(node.find("royalAid"), "favorCost"),
            "prerequisite": field_of(node, "prerequisite"),
            "category": field_of(pel, "category"),
            "type": field_of(pel, "type"),
            "row": field_of(pel, "row"),
            "column": field_of(pel, "column"),
            "items": parse_items(data) if data is not None else [],
            "pawns": parse_pawns(pawns) if pawns is not None else [],
        }
    return out


_LOADED_DEFS = None


def loaded_defs():
    """defNames of the active game (merged export), or an empty set if unavailable."""
    global _LOADED_DEFS
    if _LOADED_DEFS is None:
        _LOADED_DEFS = set()
        try:
            with open(UNIFIED_XML, "rb") as handle:
                head = handle.read(2)
            encoding = "utf-16" if head == b"\xff\xfe" else "utf-8-sig"
            text = open(UNIFIED_XML, encoding=encoding, errors="ignore").read()
            _LOADED_DEFS = set(re.findall(r"<defName>([^<]+)</defName>", text))
        except Exception as error:  # noqa: BLE001 - the export is optional
            print("  unified.xml not readable, keeping every reference:", error)
    return _LOADED_DEFS


def drop_missing(entries, key="thing"):
    """Drop unguarded entries whose def does not exist in the active game.

    Items guarded by MayRequire stay in the XML: the engine skips them when the
    mod is missing, so they start working as soon as that mod is installed.
    """
    loaded = loaded_defs()
    if not loaded:
        return entries
    kept, skipped = [], []
    for entry in entries:
        if entry.get("mayRequire") or entry.get(key) in loaded:
            kept.append(entry)
        else:
            skipped.append(entry.get(key))
    if skipped:
        print("  skipped (no such def):", ", ".join(str(name) for name in skipped))
    return kept


def parse_apparel():
    """defName -> minTitle/cost/cooldown/favor + sets [{key, items}]"""
    root = ET.fromstring(read(APPAREL_SRC))
    result = {}
    for node in root.findall("RoyalTitlePermitDef"):
        name = field_of(node, "defName")
        if name not in PERMIT_TEXT:
            continue
        sets = []
        for li in node.iter("li"):
            if li.get("Class") != "HMC.NobilityRebalanced.ApparelSetExtension":
                continue
            for set_node in li.find("sets").findall("li"):
                sets.append({"key": field_of(set_node, "key"),
                             "items": parse_items(set_node.find("items"))})
            break
        result[name] = {
            "minTitle": field_of(node, "minTitle"),
            "cost": field_of(node, "permitPointCost"),
            "cooldown": field_of(node, "cooldownDays"),
            "favor": field_of(node.find("royalAid"), "favorCost"),
            "sets": sets,
        }
    return result


def parse_set_file(path):
    """Sets stored in a generated apparel-style patch (baby clothes)."""
    root = ET.fromstring(read(path))
    sets = []
    for value_li in root.iter("li"):
        key = field_of(value_li, "key")
        items_node = value_li.find("items")
        if key and items_node is not None:
            sets.append({"key": key, "items": parse_items(items_node)})
    return sets


def parse_seeds(path):
    root = ET.fromstring(read(path))
    out = []
    for items_node in root.iter("items"):
        for i in items_node.findall("li"):
            thing, count = field_of(i, "thing"), field_of(i, "count")
            if thing:
                out.append((thing, count))
    return out


OLD_APPAREL = [
    "WorkerPermitSmallTitle", "SimpleApparelPermitSmallTitle",
    "SmithOutfitDrop", "FarmerOutfitDrop", "ChefOutfitDrop", "MedicOutfitDrop",
    "MinerOutfitDrop", "ConstructorOutfitDrop", "SimpleOutfitDrop", "SlaveOutfitDrop",
    "RoyalOutfitDrop", "PsychicOutfitDrop", "HazmatOutfitDrop",
]

OLD_SEEDS = [
    "SeedsGrainsDrop", "SeedsVegesDrop", "SeedsShroomsDrop", "SeedsLuxDrop",
    "SeedsAddictiveDrop", "SeedsClothDrop", "SeedsHealDrop", "SeedsUtilDrop",
    "SeedsTreeDrop", "SeedsFruitDrop",
]

OLD_RANGED = [
    "BowDrop", "BowDropPlus", "PistolDrop", "PistolDropPlus",
    "SMGDrop", "SMGDropPlus", "ShotgunDrop", "ShotgunDropPlus",
    "RifleDrop", "RifleDropPlus", "SniperRifleDrop", "SniperRifleDropPlus",
    "MGDrop", "MGDropPlus", "LauncherDrop", "LauncherDropPlus",
    "BlasterDrop", "LasersDrop", "PlasmerDrop", "ChargeRailDrop",
]

# permit -> (title, points, cooldown, honor, source permits, cherry-picked
# things, things to leave out, card override key). Sources are merged into a
# single list of hand-picked weapons; duplicates collapse into one entry.
RANGED_GROUPS = {
    "RangedEntertainmentDrop": (
        "Acolyte", 1, 8, 4,
        ["BowDrop", "BowDropPlus", "PistolDrop", "PistolDropPlus"],
        [], [], "HMCWeaponsEntertainmentContains",
    ),
    "RangedHuntingDrop": (
        "Knight", 1, 16, 7,
        ["SMGDrop", "SMGDropPlus", "ShotgunDrop", "ShotgunDropPlus"],
        [("RifleDrop", "Gun_BoltActionRifle")], [], "HMCWeaponsHuntingContains",
    ),
    "RangedWarDrop": (
        "Baron", 2, 30, 10,
        ["RifleDrop", "RifleDropPlus", "SniperRifleDrop", "SniperRifleDropPlus",
         "MGDrop", "MGDropPlus", "LauncherDrop", "LauncherDropPlus"],
        [], ["Gun_BoltActionRifle"], "HMCWeaponsWarContains",
    ),
    "RangedFuturisticDrop": (
        "Count", 5, 75, 22,
        ["BlasterDrop", "LasersDrop", "PlasmerDrop", "ChargeRailDrop"],
        [], [], "HMCWeaponsFuturisticContains",
    ),
}


def weapon_options(items):
    """One option per weapon; duplicates collapse into one entry.

    The permit no longer shows a picker: the worker rolls one of these options
    at random every time, so the list is the pool the weapon is drawn from.
    """
    unique = {}
    for source in items:
        if not source.get("thing"):
            continue
        item = dict(source)
        item["quality"] = WEAPON_QUALITY
        item["qualityType"] = WEAPON_QUALITY_TYPE
        current = unique.get(item["thing"])
        if current is None:
            unique[item["thing"]] = item
            continue
        merged = dict(current)
        if item.get("stuff"):
            merged["stuff"] = item["stuff"]
        if int(item.get("ammoCount") or 0) > int(merged.get("ammoCount") or 0):
            merged["ammoCount"] = item["ammoCount"]
        if not merged.get("mayRequire") and item.get("mayRequire"):
            merged["mayRequire"] = item["mayRequire"]
        unique[item["thing"]] = merged
    return [{"key": None, "items": [item]} for item in unique.values()]


# Balanced armor is a fixed pack, not a picker: the base DropResourcesUpdated
# worker drops everything listed in itemData when randomItem is off (default).
# Interstellar armor only accepts HF stuff, so the normal version uses hyperweave
# for it (titanium is metallic and would not be a legal material).
BALANCED_ARMOR = {
    "BalancedArmorDrop": [
        ("Helmet_Enviro", "Titanium"),
        ("Armor_Interstellar", "Hyperweave"),
        ("Gloves_Injector", "Hyperweave"),
        ("Boots_Speed", "Hyperweave"),
    ],
    "BalancedArmorDropPlus": [
        ("Helmet_Enviro", "AlphaPoly"),
        ("Armor_Interstellar", "BetaPoly"),
        ("Gloves_Injector", "AlphaPoly"),
        ("Boots_Speed", "AlphaPoly"),
    ],
}


# The two extra sets of the advanced apparel permit. Everything they wear is the
# ordinary material of the pack (Core SK linen, stock and light leather) plus
# plain steel for the shades, so no garment leans on Vile's mods:
#   * spurred boots, the leather gloves, the tailcap and the long coat only
#     accept leather (Leathery), so they get the plain grades of it;
#   * sunshades only accept strong metal (StrongMetallic), which steel is;
#   * everything else takes ordinary cloth (Flaxcloth, the pack's linen).
# The button-down shirt is defined by Vile's Pre-Industrial Overhaul and the
# tailcap by Ideology, so those two are guarded and simply drop out of the set
# when that mod or DLC is absent (MayRequire on a list item).
VILE_MEDIEVAL_PACKAGE = "ViTech.MedievalOverhaul"
ADVANCED_APPAREL_SETS = [
    {
        "key": "AdvancedOutfit",
        "items": [
            {"thing": "Apparel_VicScullery", "count": "1", "stuff": "Flaxcloth", "quality": "Good"},
            {"thing": "Apparel_BowlerHat", "count": "1", "stuff": "Flaxcloth", "quality": "Good"},
            {"thing": "CE_Apparel_Backpack", "count": "1", "stuff": "Flaxcloth", "quality": "Good"},
            {"thing": "Apparel_Sunshades", "count": "1", "stuff": "Steel", "quality": "Good"},
            {"thing": "Boots_Spurred", "count": "1", "stuff": "Leather_Light", "quality": "Good"},
            {"thing": "Gloves_Chef", "count": "1", "stuff": "Flaxcloth", "quality": "Good"},
        ],
    },
    {
        "key": "WinterClothes",
        "items": [
            {"thing": "Apparel_FurCoat", "count": "1", "stuff": "Leather_Plain", "quality": "Good"},
            {"thing": "Bottoms_Fancy", "count": "1", "stuff": "Flaxcloth", "quality": "Good"},
            {"thing": "Gloves_Worker", "count": "1", "stuff": "Leather_Plain", "quality": "Good"},
            {"thing": "Apparel_Tailcap", "count": "1", "stuff": "Leather_Plain", "quality": "Good",
             "mayRequire": "Ludeon.RimWorld.Ideology"},
            {"thing": "Apparel_CollarShirt", "count": "1", "stuff": "Flaxcloth", "quality": "Good",
             "mayRequire": VILE_MEDIEVAL_PACKAGE},
        ],
    },
]
# defName of the permit each extra set is appended to.
EXTRA_APPAREL = {"ApparelAdvancedSetDrop": ADVANCED_APPAREL_SETS}


def render_item(item, indent):
    pad = " " * indent
    inner = " " * (indent + 4)
    may_require = item.get("mayRequire")
    open_tag = pad + ('<li MayRequire="%s">' % may_require if may_require else "<li>")
    lines = [open_tag]
    for f in ITEM_FIELDS:
        if item.get(f):
            lines.append("%s<%s>%s</%s>" % (inner, f, item[f], f))
    lines.append(pad + "</li>")
    return "\n".join(lines)


def render_set(set_, indent):
    """<li> with the option's key (if any) and the garment or pawn it delivers."""
    pad = " " * indent
    inner = " " * (indent + 4)
    lines = [pad + "<li>"]
    if set_.get("key"):
        lines.append(inner + "<key>%s</key>" % set_["key"])
    pawn = set_.get("pawn")
    if pawn is not None:
        lines += [
            inner + "<pawn>",
            inner + "    <pawn>%s</pawn>" % pawn["pawn"],
            inner + "    <count>%s</count>" % (pawn.get("count") or 1),
        ]
        if pawn.get("genderInfo"):
            lines.append(inner + "    <genderInfo>%s</genderInfo>" % pawn["genderInfo"])
        lines.append(inner + "</pawn>")
    else:
        lines.append(inner + "<items>")
        for item in set_["items"]:
            lines.extend(render_item(item, indent + 8).split("\n"))
        lines.append(inner + "</items>")
    lines.append(pad + "</li>")
    return "\n".join(lines)


def seed_set(thing, count):
    """One picker option per seed: an unnamed set holding a single stack."""
    return {"key": None, "items": [{"thing": thing, "count": count}]}



def permit_lines(def_name, category, column, row, title, cost, cooldown, favor,
                 sets, contains_override=None, parent="DropOutfitTitle", prerequisite=None,
                 list_options=False):
    label_en, desc_en, _, _ = [esc(v) for v in PERMIT_TEXT[def_name]]
    lines = [
        '<RoyalTitlePermitDef ParentName="%s">' % parent,
        "    <defName>%s</defName>" % def_name,
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <workerClass>%s</workerClass>" % WORKER_CLASS,
        "    <minTitle>%s</minTitle>" % title,
    ]
    if prerequisite:
        lines.append("    <prerequisite>%s</prerequisite>" % prerequisite)
    lines += [
        "    <permitPointCost>%s</permitPointCost>" % cost,
        "    <cooldownDays>%s</cooldownDays>" % cooldown,
        "    <royalAid>",
        "        <favorCost>%s</favorCost>" % favor,
        "    </royalAid>",
        "    <modExtensions>",
        '        <li Class="NobilityExpanded.PermitExtensionList">',
        "            <type>Permit</type>",
        "            <category>%s</category>" % category,
        "            <chooseTag>true</chooseTag>",
        "            <column>%s</column>" % column,
        "            <row>%s</row>" % row,
        "        </li>",
        '        <li Class="%s">' % EXT_CLASS,
    ]
    if contains_override:
        lines.append("            <containsOverride>%s</containsOverride>" % contains_override)
    if list_options:
        lines.append("            <listOptions>true</listOptions>")
    lines.append("            <sets>")
    for s in sets:
        lines.extend(render_set(s, 12).split("\n"))
    lines.append("            </sets>")
    lines += [
        "        </li>",
        "    </modExtensions>",
        "</RoyalTitlePermitDef>",
    ]
    return lines


def header_lines(def_name, category, column, row):
    """Category title: the dark plate above the permits."""
    label_en, desc_en, _, _ = [esc(v) for v in PERMIT_TEXT[def_name]]
    return [
        '<RoyalTitlePermitDef ParentName="DropResourcesTitle">',
        "    <defName>%s</defName>" % def_name,
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <modExtensions>",
        '        <li Class="NobilityExpanded.PermitExtensionList">',
        "            <type>Title</type>",
        "            <category>%s</category>" % category,
        "            <column>%s</column>" % column,
        "            <row>%s</row>" % row,
        "        </li>",
        "    </modExtensions>",
        "</RoyalTitlePermitDef>",
    ]


def rank_requirement_lines(rank_def_name, indent=8):
    """modExtensions entry that makes a permit ask for a sanguophage rank."""
    pad = " " * indent
    inner = " " * (indent + 4)
    return [
        pad + '<li Class="%s">' % RANK_REQUIREMENT_CLASS,
        inner + "<minRank>%s</minRank>" % rank_def_name,
        pad + "</li>",
    ]


def sanguophage_rank_lines():
    """The three defs of the approval scale (Biotech-gated folder)."""
    lines = []
    for def_name, label_en, _, desc_en, _, min_points, order in SANGUOPHAGE_RANKS:
        lines += [
            "<TwaiKs.Nobility.SanguophageRankDef>",
            "    <defName>%s</defName>" % def_name,
            "    <label>%s</label>" % esc(label_en),
            "    <description>%s</description>" % esc(desc_en),
            "    <minPoints>%d</minPoints>" % min_points,
            "    <order>%d</order>" % order,
            "</TwaiKs.Nobility.SanguophageRankDef>",
        ]
    return lines


def sanguophage_category_op():
    """Adds the Sanguophages tab to the base mod's category table."""
    pad = " " * 12
    return [
        pad + '<li Class="PatchOperationAdd">',
        pad + '    <xpath>Defs/NobilityExpanded.RoyaltyPermitCategoryTableDef'
              '[defName="PermitCategoryTable"]/categories</xpath>',
        pad + "    <value>",
        pad + "        <li>%s</li>" % SANGUOPHAGE_CATEGORY,
        pad + "    </value>",
        pad + "</li>",
    ]


def vampire_food_ops(indent=12):
    """Moves the base hemogen-pack permit into the Sanguophages tab.

    The permit belongs to the base mod (Resources, row 9): only the category,
    the row, the description and the price are replaced (the sanguophages' tab
    charges no permit points, only approval), and the approval requirement is
    appended. Label, worker, cooldown, honor cost and the item list stay the
    base mod's, so the card looks and costs exactly as it did before.
    """
    pad = " " * indent
    _, desc_en, _, _ = [esc(v) for v in PERMIT_TEXT["VampiresFoodDrop"]]
    permit = 'Defs/RoyalTitlePermitDef[defName="VampiresFoodDrop"]'
    ext = permit + ('/modExtensions/li[@Class="NobilityExpanded.PermitExtensionList"]')

    def replace(xpath, field, value):
        return [
            pad + '<li Class="PatchOperationReplace">',
            pad + "    <xpath>%s</xpath>" % xpath,
            pad + "    <value>",
            pad + "        <%s>%s</%s>" % (field, value, field),
            pad + "    </value>",
            pad + "</li>",
        ]

    out = replace(ext + "/category", "category", SANGUOPHAGE_CATEGORY)
    out += replace(ext + "/row", "row", "2")
    out += replace(permit + "/description", "description", desc_en)
    out += replace(permit + "/permitPointCost", "permitPointCost", "0")
    out += [
        pad + '<li Class="PatchOperationAdd">',
        pad + "    <xpath>%s/modExtensions</xpath>" % permit,
        pad + "    <value>",
    ]
    out += rank_requirement_lines("TwaiKsSanguophageInitiate", indent + 8)
    out += [pad + "    </value>", pad + "</li>"]
    return out


def sanguophage_main_button_lines():
    """The bottom-bar button that opens the approval scale window."""
    button = SANGUOPHAGE_MAIN_BUTTON
    return [
        "<MainButtonDef>",
        "    <defName>%s</defName>" % button["defName"],
        "    <label>%s</label>" % esc(button["label_en"]),
        "    <description>%s</description>" % esc(button["description_en"]),
        "    <tabWindowClass>%s</tabWindowClass>" % SANGUOPHAGE_MAIN_TAB,
        "    <order>%d</order>" % button["order"],
        "    <validWithoutMap>true</validWithoutMap>",
        "    <minimized>true</minimized>",
        "    <iconPath>%s</iconPath>" % button["icon"],
        "</MainButtonDef>",
    ]


def sanguophage_ritual_lines():
    """The sacrificial ritual: behaviour, outcome, pattern and precept."""
    ritual = SANGUOPHAGE_RITUAL
    return [
        "<RitualBehaviorDef ParentName=\"SacrificeBehaviorBase\">",
        "    <defName>%s</defName>" % ritual["behavior"],
        "    <workerClass>RitualBehaviorWorker_PrisonerSacrifice</workerClass>",
        "    <label>sanguophage sacrifice</label>",
        "    <letterTitle>The sanguophages' sacrifice</letterTitle>",
        "    <letterText>The circle gathers around the prisoner. {ORGANIZER_labelShort} "
        "speaks the old words, and the blood that follows is not spilled for gods "
        "or for the Empire - it is a gift to those who never sleep.</letterText>",
        # Vanilla keeps the prisoner role and the killing stages in the
        # SacrificePrisoner def itself, not in SacrificeBehaviorBase, so they
        # have to be copied: without them the ritual is a harmless gathering.
        "    <roles>",
        "        <li Class=\"RitualRolePrisoner\">",
        "            <label>sacrifice</label>",
        "            <missingDesc>a prisoner</missingDesc>",
        "            <id>prisoner</id>",
        "            <maxCount>1</maxCount>",
        "            <required>True</required>",
        "            <countsAsParticipant>False</countsAsParticipant>",
        "            <ignoreBleeding>true</ignoreBleeding>",
        "            <allowDowned>true</allowDowned>",
        "            <removeFromAssignmentsOnDeath>false</removeFromAssignmentsOnDeath>",
        "        </li>",
        "    </roles>",
        "    <stages Inherit=\"False\">",
        "        <li Class=\"RitualStage_InteractWithPrisoner\">",
        "            <defaultDuty>Spectate</defaultDuty>",
        "            <endTriggers>",
        "                <li Class=\"StageEndTrigger_PawnDeliveredOrNotValid\"/>",
        "            </endTriggers>",
        "            <failTriggers>",
        "                <li Class=\"StageFailTrigger_TargetPawnUnreachable\">",
        "                    <takerId>moralist</takerId>",
        "                    <takeeId>prisoner</takeeId>",
        "                    <desc>Prisoner is not reachable.</desc>",
        "                </li>",
        "                <li Class=\"StageFailTrigger_PawnAsleep\">",
        "                    <desc>escort asleep</desc>",
        "                    <pawnId>moralist</pawnId>",
        "                </li>",
        "            </failTriggers>",
        "            <roleBehaviors>",
        "                <li>",
        "                    <roleId>moralist</roleId>",
        "                    <dutyDef>DeliverPawnToAltar</dutyDef>",
        "                </li>",
        "                <li>",
        "                    <roleId>prisoner</roleId>",
        "                    <dutyDef>Idle</dutyDef>",
        "                </li>",
        "            </roleBehaviors>",
        "        </li>",
        "        <li>",
        "            <defaultDuty>Spectate</defaultDuty>",
        "            <endTriggers>",
        "                <li Class=\"StageEndTrigger_DurationPercentage\">",
        "                    <percentage>0.4</percentage>",
        "                </li>",
        "            </endTriggers>",
        "            <roleBehaviors>",
        "                <li>",
        "                    <roleId>moralist</roleId>",
        "                    <dutyDef>SpeakOnCellFacingSpectators</dutyDef>",
        "                    <speakerInteraction>Speech_Sacrifice</speakerInteraction>",
        "                    <customPositions>",
        "                        <li Class=\"RitualPosition_Lectern\">",
        "                            <maxDistanceToFocus>5</maxDistanceToFocus>",
        "                        </li>",
        "                        <li Class=\"RitualPosition_OnInteractionCell\" />",
        "                    </customPositions>",
        "                </li>",
        "                <li>",
        "                    <roleId>prisoner</roleId>",
        "                    <dutyDef>LayDownAwake</dutyDef>",
        "                </li>",
        "            </roleBehaviors>",
        "        </li>",
        "        <li Class=\"RitualStage_InteractWithPrisoner\">",
        "            <defaultDuty>Spectate</defaultDuty>",
        "            <essential>True</essential>",
        "            <endTriggers>",
        "                <li Class=\"StageEndTrigger_PawnDead\">",
        "                    <roleId>prisoner</roleId>",
        "                </li>",
        "            </endTriggers>",
        "            <roleBehaviors>",
        "                <li>",
        "                    <roleId>moralist</roleId>",
        "                    <dutyDef>Sacrifice</dutyDef>",
        "                    <customPositions>",
        "                        <li Class=\"RitualPosition_OnInteractionCell\" />",
        "                    </customPositions>",
        "                </li>",
        "                <li>",
        "                    <roleId>prisoner</roleId>",
        "                    <dutyDef>LayDownAwake</dutyDef>",
        "                </li>",
        "            </roleBehaviors>",
        "            <visualEffectDef>SacrificePrisoner</visualEffectDef>",
        "        </li>",
        "        <li>",
        "            <defaultDuty>Spectate</defaultDuty>",
        "            <endTriggers>",
        "                <li Class=\"StageEndTrigger_DurationPercentage\">",
        "                    <percentage>0.6</percentage>",
        "                </li>",
        "            </endTriggers>",
        "            <failTriggers>",
        "                <li Class=\"StageFailTrigger_PawnAlive\">",
        "                    <pawnId>prisoner</pawnId>",
        "                    <desc>sacrifice no longer dead</desc>",
        "                </li>",
        "            </failTriggers>",
        "            <roleBehaviors>",
        "                <li>",
        "                    <roleId>moralist</roleId>",
        "                    <dutyDef>SpeakOnCellFacingSpectators</dutyDef>",
        "                    <speakerInteraction>Speech_Sacrifice</speakerInteraction>",
        "                    <customPositions>",
        "                        <li Class=\"RitualPosition_OnInteractionCell\" />",
        "                    </customPositions>",
        "                </li>",
        "            </roleBehaviors>",
        "        </li>",
        "    </stages>",
        "</RitualBehaviorDef>",
        "",
        # The outcome cannot inherit the vanilla Sacrifice node: ParentName only
        # resolves XML Name attributes, and Sacrifice carries only a defName.
        # So the components and the four outcome chances are repeated here.
        "<RitualOutcomeEffectDef>",
        "    <defName>%s</defName>" % ritual["outcome"],
        "    <workerClass>%s</workerClass>" % ritual["worker"],
        "    <allowAttachableOutcome>false</allowAttachableOutcome>",
        "    <description>The blood does not feed the ideoligion alone: the hidden "
        "sanguophages count it as well. Depending on ritual quality, the colony "
        "gains 8 to 20 points of their approval.</description>",
        "    <extraPredictedOutcomeDescriptions>",
        "        <li>If the sacrifice is satisfying, one of the participants might "
        "gain an inspiration, and the circle will pay 8 to 20 points of approval.</li>",
        "    </extraPredictedOutcomeDescriptions>",
        "    <comps>",
        "        <li Class=\"RitualOutcomeComp_BuildingOfDefUsed\">",
        "            <def>Lectern</def>",
        "            <qualityOffset>0.15</qualityOffset>",
        "            <maxHorDistFromTarget>5</maxHorDistFromTarget>",
        "        </li>",
        "        <li Class=\"RitualOutcomeComp_RitualSeatPresent\">",
        "            <qualityOffset>0.15</qualityOffset>",
        "        </li>",
        "        <li Class=\"RitualOutcomeComp_RolePresentNotSubstituted\">",
        "            <roleId>moralist</roleId>",
        "            <label>moral guide present</label>",
        "            <qualityOffset>0.25</qualityOffset>",
        "        </li>",
        "        <li Class=\"RitualOutcomeComp_ParticipantCount\">",
        "            <label>participant count</label>",
        "            <curve>",
        "                <points>",
        "                    <li>(1,  0.0)</li>",
        "                    <li>(5,  0.18)</li>",
        "                    <li>(10, 0.25)</li>",
        "                </points>",
        "            </curve>",
        "        </li>",
        "        <li Class=\"RitualOutcomeComp_RitualTargetDefs\">",
        "            <allowAltars>true</allowAltars>",
        "            <label>started at altar</label>",
        "            <qualityOffset>0.2</qualityOffset>",
        "            <expectedThingLabelTip>an altar</expectedThingLabelTip>",
        "        </li>",
        "    </comps>",
        "    <outcomeChances>",
        "        <li>",
        "            <label>Terrible</label>",
        "            <chance>0.05</chance>",
        "            <memory>TerribleSacrifice</memory>",
        "            <description>The {0} was terrible! The speech was stuttering and "
        "incoherent, and the killing technique was botched. The victim took far too "
        "long to die - everyone was waiting for it to end.</description>",
        "            <positivityIndex>-2</positivityIndex>",
        "        </li>",
        "        <li>",
        "            <label>Boring</label>",
        "            <chance>0.15</chance>",
        "            <memory>BoringSacrifice</memory>",
        "            <description>The {0} was boring. The speech was repetitive and the "
        "killing technique was noticeably flawed. It just didn't feel dignified.</description>",
        "            <positivityIndex>-1</positivityIndex>",
        "        </li>",
        "        <li>",
        "            <label>Satisfying</label>",
        "            <chance>0.6</chance>",
        "            <memory>SatisfyingSacrifice</memory>",
        "            <description>The {0} was satisfying. The speech felt meaningful, and "
        "the killing technique was precise and dignified.</description>",
        "            <potentialExtraOutcomeDesc>There's a 5% chance that a random "
        "participant gets an inspiration.</potentialExtraOutcomeDesc>",
        "            <positivityIndex>1</positivityIndex>",
        "        </li>",
        "        <li>",
        "            <label>Spectacular</label>",
        "            <chance>0.2</chance>",
        "            <memory>SpectacularSacrifice</memory>",
        "            <description>The {0} was spectacular! The speech brought everyone to "
        "the edge of a frenzy just as the blade came down perfectly, and the spurting "
        "blood was like cleansing waters for the spirit.</description>",
        "            <potentialExtraOutcomeDesc>There's a 10% chance that a random "
        "participant gets an inspiration.</potentialExtraOutcomeDesc>",
        "            <positivityIndex>2</positivityIndex>",
        "        </li>",
        "    </outcomeChances>",
        "</RitualOutcomeEffectDef>",
        "",
        "<RitualPatternDef ParentName=\"SacrificeBase\">",
        "    <defName>%s</defName>" % ritual["pattern"],
        "    <ritualBehavior>%s</ritualBehavior>" % ritual["behavior"],
        "    <ritualOutcomeEffect>%s</ritualOutcomeEffect>" % ritual["outcome"],
        "    <shortDescOverride>sanguophage sacrifice</shortDescOverride>",
        "    <descOverride>A prisoner is sacrificed to the hidden circle. The "
        "sanguophages accept the blood as a sign of loyalty and pay in approval.</descOverride>",
        "    <iconPathOverride>UI/Icons/Rituals/RitualPrisonerSacrifice</iconPathOverride>",
        "    <patternGroupTag/>",
        # SacrificeBase has canStartAnytime, which is a coin toss between an
        # anytime ritual and a date ritual. The circle does not wait for a date.
        "    <alwaysStartAnytime>true</alwaysStartAnytime>",
        "</RitualPatternDef>",
        "",
        "<PreceptDef ParentName=\"FestivalBase\">",
        "    <defName>%s</defName>" % ritual["precept"],
        "    <label>sanguophage sacrifice</label>",
        "    <description>A prisoner is sacrificed to the hidden circle. The "
        "sanguophages accept the blood as a sign of loyalty and pay in approval.</description>",
        "    <ritualPatternBase>%s</ritualPatternBase>" % ritual["pattern"],
        "    <iconPath>UI/Icons/Rituals/RitualPrisonerSacrifice</iconPath>",
        "    <selectionWeight>0</selectionWeight>",
        "    <allowDuplicates>true</allowDuplicates>",
        "    <countsTowardsPreceptLimit>false</countsTowardsPreceptLimit>",
        "    <displayOrderInImpact>120</displayOrderInImpact>",
        "</PreceptDef>",
    ]


def sanguophage_village_lines():
    """The one-off village faction, its site part and the map generation step."""
    return [
        "<FactionDef ParentName=\"TribeBase\">",
        "    <defName>%s</defName>" % VILLAGE_FACTION,
        "    <label>isolated villagers</label>",
        "    <description>A handful of tribals who settled far from any tribe. "
        "They owe nothing to the Empire and nothing to their neighbours, which "
        "is exactly why the sanguophages point at them.</description>",
        "    <pawnSingular>villager</pawnSingular>",
        "    <pawnsPlural>villagers</pawnsPlural>",
        "    <requiredCountAtGameStart>0</requiredCountAtGameStart>",
        "    <settlementGenerationWeight>0</settlementGenerationWeight>",
        "    <maxConfigurableAtWorldCreation>0</maxConfigurableAtWorldCreation>",
        "    <canStageAttacks>false</canStageAttacks>",
        "    <canSiege>false</canSiege>",
        "    <categoryTag>Tribal</categoryTag>",
        "</FactionDef>",
        "",
        "<SitePartDef ParentName=\"Outpost\">",
        "    <defName>%s</defName>" % VILLAGE_SITE,
        "    <label>isolated village</label>",
        "    <description>A village of tribals who answer to nobody. The "
        "sanguophages want it gone.</description>",
        "    <minThreatPoints>40</minThreatPoints>",
        "    <arrivedLetter>An isolated village of people who belong to no "
        "faction. The sanguophages are waiting.</arrivedLetter>",
        "    <arrivedLetterDef>NegativeEvent</arrivedLetterDef>",
        "</SitePartDef>",
        "",
        "<GenStepDef>",
        "    <defName>%s</defName>" % VILLAGE_SITE,
        "    <linkWithSite>%s</linkWithSite>" % VILLAGE_SITE,
        "    <order>400</order>",
        "    <genStep Class=\"GenStep_Outpost\">",
        "        <size>12</size>",
        "        <allowGeneratingThronerooms>false</allowGeneratingThronerooms>",
        "        <allowGeneratingFarms>true</allowGeneratingFarms>",
        "        <generateLoot>true</generateLoot>",
        "    </genStep>",
        "</GenStepDef>",
    ]


def sanguophage_permit_lines():
    """The one-shot sanguophage privilege.

    It is not a picker (the worker targets a pawn, not a drop cell), so the def
    is written by hand instead of permit_lines(): the parent's base worker is
    replaced with ours and the card gets a single "Contains" line. The
    requirements are the base mod's conventional tools (ToolDrop): Acolyte, 17
    days, honor 2, but no permit points at all: the circle is paid in approval,
    not in points.
    """
    label_en, desc_en, _, _ = [esc(v) for v in PERMIT_TEXT["SanguophageImplant"]]
    return [
        '<RoyalTitlePermitDef ParentName="DropResourcesUpdated">',
        "    <defName>SanguophageImplant</defName>",
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <workerClass>%s</workerClass>" % SANGUOPHAGE_WORKER,
        "    <minTitle>Acolyte</minTitle>",
        "    <permitPointCost>0</permitPointCost>",
        "    <cooldownDays>17</cooldownDays>",
        "    <royalAid>",
        "        <favorCost>2</favorCost>",
        "    </royalAid>",
        "    <usableOnWorldMap>false</usableOnWorldMap>",
        "    <modExtensions>",
        '        <li Class="NobilityExpanded.PermitExtensionList">',
        "            <type>Permit</type>",
        "            <category>Sanguophages</category>",
        "            <column>0</column>",
        "            <row>1</row>",
        "        </li>",
        '        <li Class="TwaiKs.Nobility.SanguophageRankRequirement">',
        "            <minRank>TwaiKsSanguophageInitiate</minRank>",
        "        </li>",
        '        <li Class="%s">' % CARD_ITEMS_CLASS,
        "            <containsOverride>HMCContainsSanguophage</containsOverride>",
        "        </li>",
        "    </modExtensions>",
        "</RoyalTitlePermitDef>",
    ]


def vampire_thralls_permit_lines():
    """The pair-of-thralls privilege.

    A plain drop permit (no picker): the worker targets a cell, generates the
    thralls and gives them the hypnosis. The card is a single "Contains" line,
    so the def carries PermitCardItemsExtension like the fixed armor packs. The
    requirements are the base mod's ordinary colonists (ColonistsSetDrop):
    Praetor, 30 days, honor 10, and no permit points: the circle is paid in
    approval.
    """
    label_en, desc_en, _, _ = [esc(v) for v in PERMIT_TEXT["VampireThrallsDrop"]]
    return [
        '<RoyalTitlePermitDef ParentName="DropAnimals">',
        "    <defName>VampireThrallsDrop</defName>",
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <workerClass>%s</workerClass>" % THRALL_WORKER,
        "    <minTitle>Praetor</minTitle>",
        "    <permitPointCost>0</permitPointCost>",
        "    <cooldownDays>30</cooldownDays>",
        "    <royalAid>",
        "        <favorCost>10</favorCost>",
        "    </royalAid>",
        "    <modExtensions>",
        '        <li Class="NobilityExpanded.PermitExtensionList">',
        "            <type>Permit</type>",
        "            <category>Sanguophages</category>",
        "            <column>0</column>",
        "            <row>3</row>",
        "        </li>",
        '        <li Class="TwaiKs.Nobility.SanguophageRankRequirement">',
        "            <minRank>TwaiKsSanguophageFollower</minRank>",
        "        </li>",
        '        <li Class="%s">' % THRALL_EXT_CLASS,
        "            <count>%d</count>" % THRALL_COUNT,
        "            <minCombatSkill>%d</minCombatSkill>" % THRALL_MIN_SKILL,
        "            <maxCombatSkill>%d</maxCombatSkill>" % THRALL_MAX_SKILL,
        "            <hediff>%s</hediff>" % THRALL_HEDIFF,
        "        </li>",
        '        <li Class="%s">' % CARD_ITEMS_CLASS,
        "            <containsOverride>%s</containsOverride>" % THRALL_CONTAINS_KEY,
        "        </li>",
        "    </modExtensions>",
        "</RoyalTitlePermitDef>",
    ]


def thrall_hediff_lines():
    """The permanent hypnosis: slower work, no cure, no way to remove it.

    WorkSpeedGlobal is the stat every work speed stat is built on, so a single
    factor slows every job down while combat stats stay untouched. The stat has
    a minValue of 0.3, so 0.3 is the strongest penalty the game allows.
    """
    label_en, desc_en, _, _ = [esc(v) for v in THRALL_HEDIFF_TEXT]
    return [
        "<HediffDef>",
        "    <defName>%s</defName>" % THRALL_HEDIFF,
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <isBad>true</isBad>",
        "    <everCurableByItem>false</everCurableByItem>",
        "    <keepOnBodyPartRestoration>true</keepOnBodyPartRestoration>",
        "    <makesAlert>false</makesAlert>",
        "    <stages>",
        "        <li>",
        "            <statFactors>",
        "                <WorkSpeedGlobal>0.3</WorkSpeedGlobal>",
        "            </statFactors>",
        "        </li>",
        "    </stages>",
        "</HediffDef>",
    ]


def sanguophage_hypnosis_permit_lines():
    """The targeted combat hypnosis privilege.

    Not a picker: the worker targets a hostile pawn, so the def is written by
    hand like the sanguophage one. The requirements are the base mod's drone
    strike (CallOrbitalStrike): Knight, 18 days, honor 3 and the same 64.9 tile
    range, but no permit points at all: the circle is paid in approval.
    """
    label_en, desc_en, _, _ = [esc(v) for v in PERMIT_TEXT["SanguophageHypnosis"]]
    return [
        '<RoyalTitlePermitDef ParentName="DropResourcesUpdated">',
        "    <defName>SanguophageHypnosis</defName>",
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <workerClass>%s</workerClass>" % HYPNOSIS_WORKER,
        "    <minTitle>Knight</minTitle>",
        "    <permitPointCost>0</permitPointCost>",
        "    <cooldownDays>18</cooldownDays>",
        "    <royalAid>",
        "        <favorCost>3</favorCost>",
        "        <targetingRange>64.9</targetingRange>",
        "    </royalAid>",
        "    <usableOnWorldMap>false</usableOnWorldMap>",
        "    <modExtensions>",
        '        <li Class="NobilityExpanded.PermitExtensionList">',
        "            <type>Permit</type>",
        "            <category>Sanguophages</category>",
        "            <column>0</column>",
        "            <row>4</row>",
        "        </li>",
        '        <li Class="TwaiKs.Nobility.SanguophageRankRequirement">',
        "            <minRank>TwaiKsSanguophageOneOfUs</minRank>",
        "        </li>",
        '        <li Class="%s">' % HYPNOSIS_EXT_CLASS,
        "            <hediff>%s</hediff>" % HYPNOSIS_HEDIFF,
        "        </li>",
        '        <li Class="%s">' % CARD_ITEMS_CLASS,
        "            <containsOverride>%s</containsOverride>" % HYPNOSIS_CONTAINS_KEY,
        "        </li>",
        "    </modExtensions>",
        "</RoyalTitlePermitDef>",
    ]


def combat_hypnosis_hediff_lines():
    """The two-phase combat hypnosis.

    Stage 0 is the hypnosis itself (half pain; the mood comes from the thought).
    Stage 1 is the crash: capping Consciousness the way vanilla anesthesia does
    drops the pawn unconscious. Severity starts at 0.5, the comp raises it to 1
    the moment the three days are over, and removes the hediff after the crash.
    """
    label_en, desc_en, _, _ = [esc(v) for v in HYPNOSIS_HEDIFF_TEXT]
    return [
        "<HediffDef>",
        "    <defName>%s</defName>" % HYPNOSIS_HEDIFF,
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <isBad>true</isBad>",
        "    <hediffClass>HediffWithComps</hediffClass>",
        "    <initialSeverity>0.5</initialSeverity>",
        "    <everCurableByItem>false</everCurableByItem>",
        "    <keepOnBodyPartRestoration>true</keepOnBodyPartRestoration>",
        "    <makesAlert>false</makesAlert>",
        "    <comps>",
        '        <li Class="TwaiKs.Nobility.HediffCompProperties_CombatHypnosis">',
        "            <hypnosisDays>%d</hypnosisDays>" % HYPNOSIS_DAYS,
        "            <crashHours>%d</crashHours>" % HYPNOSIS_CRASH_HOURS,
        "            <crashSeverity>1</crashSeverity>",
        "            <thought>%s</thought>" % HYPNOSIS_THOUGHT,
        "        </li>",
        "    </comps>",
        "    <stages>",
        "        <li>",
        "            <label>hypnotised</label>",
        "            <painFactor>0.5</painFactor>",
        "        </li>",
        "        <li>",
        "            <minSeverity>1</minSeverity>",
        "            <label>hypnosis crash</label>",
        "            <painFactor>0.5</painFactor>",
        "            <capMods>",
        "                <li>",
        "                    <capacity>Consciousness</capacity>",
        "                    <setMax>0.01</setMax>",
        "                </li>",
        "            </capMods>",
        "        </li>",
        "    </stages>",
        "</HediffDef>",
    ]


def combat_hypnosis_thought_lines():
    """The +100 mood memory the hypnosis keeps on the pawn.

    A thought is the only additive way to move mood: there is no Mood stat in
    1.7, and the hediff stage's overrideMoodBase would replace the base instead
    of adding to it. The comp keeps the memory permanent and removes it when the
    hypnosis ends.
    """
    label_en, desc_en, _, _ = [esc(v) for v in HYPNOSIS_THOUGHT_TEXT]
    return [
        "<ThoughtDef>",
        "    <defName>%s</defName>" % HYPNOSIS_THOUGHT,
        "    <thoughtClass>Thought_Memory</thoughtClass>",
        "    <durationDays>%d</durationDays>" % HYPNOSIS_DAYS,
        "    <stackLimit>1</stackLimit>",
        "    <stages>",
        "        <li>",
        "            <label>%s</label>" % label_en,
        "            <description>%s</description>" % desc_en,
        "            <baseMoodEffect>100</baseMoodEffect>",
        "        </li>",
        "    </stages>",
        "</ThoughtDef>",
    ]


def autodoc_permit_lines():
    """The autodoc privilege: a targeted permit that drops one capsule.

    Not a picker (the worker targets a cell), so the def is written by hand.
    The requirements are copied from the medicine/food resource order; the
    capsule lives in Resources so it sits next to that order, and the cell is
    its own because every card in the category keeps the base two-column grid.
    """
    label_en, desc_en, _, _ = [esc(v) for v in PERMIT_TEXT["AutodocDrop"]]
    title, cost, cooldown, favor, column, row = AUTODOC_VALUES
    return [
        '<RoyalTitlePermitDef ParentName="DropResourcesUpdated">',
        "    <defName>AutodocDrop</defName>",
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <workerClass>%s</workerClass>" % AUTODOC_WORKER,
        "    <minTitle>%s</minTitle>" % title,
        "    <permitPointCost>%s</permitPointCost>" % cost,
        "    <cooldownDays>%s</cooldownDays>" % cooldown,
        "    <royalAid>",
        "        <favorCost>%s</favorCost>" % favor,
        "        <targetingRange>39.9</targetingRange>",
        "    </royalAid>",
        "    <usableOnWorldMap>false</usableOnWorldMap>",
        "    <modExtensions>",
        '        <li Class="NobilityExpanded.PermitExtensionList">',
        "            <type>Permit</type>",
        "            <category>%s</category>" % AUTODOC_THEME,
        "            <column>%s</column>" % column,
        "            <row>%s</row>" % row,
        "        </li>",
        '        <li Class="%s">' % CARD_ITEMS_CLASS,
        "            <containsOverride>%s</containsOverride>" % AUTODOC_CONTAINS_KEY,
        "        </li>",
        "    </modExtensions>",
        "</RoyalTitlePermitDef>",
    ]


def autodoc_building_lines():
    """The capsule itself: a spawn-only cryptosleep casket with our class.

    The vanilla casket texture, size and interaction cell are reused. The def
    has no designation category, so it never appears in the architect menu;
    isPlayerEjectable suppresses the vanilla "you will never get the pawn out"
    confirmation in the enter job (the capsule ejects the pawn itself).
    """
    label_en, desc_en, _, _ = [esc(v) for v in AUTODOC_BUILDING_TEXT]
    return [
        '<ThingDef ParentName="BuildingBase">',
        "    <defName>%s</defName>" % AUTODOC_BUILDING,
        "    <thingClass>TwaiKs.Nobility.Building_Autodoc</thingClass>",
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <graphicData>",
        "        <texPath>Things/Building/Ship/ShipCryptosleepCasket</texPath>",
        "        <graphicClass>Graphic_Multi</graphicClass>",
        "        <drawSize>(1.5,3)</drawSize>",
        "    </graphicData>",
        "    <size>(1,2)</size>",
        "    <tickerType>Normal</tickerType>",
        "    <passability>PassThroughOnly</passability>",
        "    <blockWind>true</blockWind>",
        "    <fillPercent>0.5</fillPercent>",
        "    <canOverlapZones>false</canOverlapZones>",
        "    <statBases>",
        "        <MaxHitPoints>250</MaxHitPoints>",
        "        <Flammability>1.0</Flammability>",
        "    </statBases>",
        "    <hasInteractionCell>true</hasInteractionCell>",
        "    <interactionCellOffset>(1,0,0)</interactionCellOffset>",
        "    <containedPawnsSelectable>true</containedPawnsSelectable>",
        "    <selectable>true</selectable>",
        "    <soundImpactDefault>BulletImpact_Metal</soundImpactDefault>",
        "    <leaveResourcesWhenKilled>true</leaveResourcesWhenKilled>",
        "    <filthLeaving>Filth_RubbleBuilding</filthLeaving>",
        "    <defaultPlacingRot>North</defaultPlacingRot>",
        "    <building>",
        "        <destroySound>BuildingDestroyed_Metal_Small</destroySound>",
        "        <isPlayerEjectable>true</isPlayerEjectable>",
        "    </building>",
        "</ThingDef>",
    ]


def cyber_clinic_permit_lines():
    """The cybernetic clinic privilege: choose a part, call a medical shuttle."""
    label_en, desc_en, _, _ = [esc(v) for v in CYBER_CLINIC_TEXT]
    title, cost, cooldown, favor, column, row = CYBER_CLINIC_VALUES
    return [
        '<RoyalTitlePermitDef ParentName="DropResourcesUpdated">',
        "    <defName>CyberClinic</defName>",
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <workerClass>%s</workerClass>" % CYBER_CLINIC_WORKER,
        "    <minTitle>%s</minTitle>" % title,
        "    <permitPointCost>%s</permitPointCost>" % cost,
        "    <cooldownDays>%s</cooldownDays>" % cooldown,
        "    <royalAid>",
        "        <favorCost>%s</favorCost>" % favor,
        "        <targetingRange>44.9</targetingRange>",
        "    </royalAid>",
        "    <usableOnWorldMap>false</usableOnWorldMap>",
        "    <modExtensions>",
        '        <li Class="NobilityExpanded.PermitExtensionList">',
        "            <type>Permit</type>",
        "            <category>%s</category>" % CYBER_CLINIC_THEME,
        "            <column>%s</column>" % column,
        "            <row>%s</row>" % row,
        "        </li>",
        '        <li Class="%s">' % CARD_ITEMS_CLASS,
        "            <containsOverride>%s</containsOverride>" % CYBER_CLINIC_CONTAINS_KEY,
        "        </li>",
        "    </modExtensions>",
        "</RoyalTitlePermitDef>",
    ]


def cyber_shuttle_lines():
    """The shuttle itself: the Trauma Team look, spawn-only.

    It is a casket in code (one humanlike pawn, one at a time), but it is not
    marked isCryptosleepCasket: pawns looking for a casket will never choose
    it. The 5x3 footprint and the interaction cell are copied from the vanilla
    Shuttle so the landing preview and the landing validator agree, and the art
    is the horizontal (east) view of the Trauma Team skin at its native 5:3,
    drawn at drawSize (5,3) so nothing is squashed and no grey tint is applied.
    """
    label_en, desc_en, _, _ = [esc(v) for v in CYBER_CLINIC_BUILDING_TEXT]
    return [
        '<ThingDef ParentName="BuildingBase">',
        "    <defName>%s</defName>" % CYBER_CLINIC_SHUTTLE,
        "    <thingClass>TwaiKs.Nobility.Building_ImperialCyberShuttle</thingClass>",
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <graphicData>",
        "        <texPath>%s</texPath>" % CYBER_CLINIC_TEXTURE_PATH,
        "        <graphicClass>Graphic_Single</graphicClass>",
        "        <drawSize>(5,3)</drawSize>",
        "        <shadowData>",
        "            <volume>(3.2, 1.0, 2.0)</volume>",
        "            <offset>(0, 0, -0.1)</offset>",
        "        </shadowData>",
        "    </graphicData>",
        "    <altitudeLayer>Building</altitudeLayer>",
        "    <size>(5,3)</size>",
        "    <tickerType>Normal</tickerType>",
        "    <passability>Impassable</passability>",
        "    <pathCost>50</pathCost>",
        "    <fillPercent>1</fillPercent>",
        "    <blockWind>true</blockWind>",
        "    <preventDroppingThingsOn>true</preventDroppingThingsOn>",
        "    <preventSkyfallersLandingOn>true</preventSkyfallersLandingOn>",
        "    <terrainAffordanceNeeded>Light</terrainAffordanceNeeded>",
        "    <hasInteractionCell>true</hasInteractionCell>",
        "    <interactionCellOffset>(0, 0, -2)</interactionCellOffset>",
        "    <selectable>true</selectable>",
        "    <soundImpactDefault>BulletImpact_Metal</soundImpactDefault>",
        "    <drawerType>RealtimeOnly</drawerType>",
        "    <uiIconScale>1.4</uiIconScale>",
        "    <statBases>",
        "        <MaxHitPoints>1000</MaxHitPoints>",
        "        <Flammability>0</Flammability>",
        "    </statBases>",
        "    <building>",
        "        <claimable>false</claimable>",
        "        <destroySound>BuildingDestroyed_Metal_Big</destroySound>",
        "        <isPlayerEjectable>true</isPlayerEjectable>",
        "    </building>",
        "</ThingDef>",
    ]


def cyber_shuttle_skyfaller_lines():
    """The descent and the ascent of the clinic's shuttle.

    The shuttle is carried down by the incoming skyfaller (the building sits in
    its inner container and is spawned on touchdown), so the def looks like the
    Royalty ShuttleIncoming and keeps its timings; the outward flight draws the
    same art and is a plain Skyfaller (the vanilla ShuttleLeaving class wants an
    ActiveTransporter inside, which a shuttle of the clinic is not). Both inherit
    SkyfallerBase of Core and borrow size and behaviour only: their own graphic is
    the Trauma Team texture, drawSize (5,3) like the building.
    """
    def skyfaller_def(def_name, label, thing_class, curves):
        lines = [
            '<ThingDef ParentName="ShuttleSkyfallerBase">',
            "    <defName>%s</defName>" % def_name,
            "    <label>%s</label>" % label,
        ]
        if thing_class:
            lines.append("    <thingClass>%s</thingClass>" % thing_class)
        lines.extend([
            "    <graphicData>",
            "        <texPath>%s</texPath>" % CYBER_CLINIC_TEXTURE_PATH,
            "        <graphicClass>Graphic_Single</graphicClass>",
            "        <shaderType>CutoutFlying</shaderType>",
            "        <drawSize>(5,3)</drawSize>",
            "        <color>(255,255,255)</color>",
            "    </graphicData>",
            "    <size>(5,3)</size>",
            "    <skyfaller>",
        ])
        lines.extend(indent_lines(curves, 8))
        lines.extend(["    </skyfaller>", "</ThingDef>"])
        return lines

    return [
        skyfaller_def(CYBER_CLINIC_INCOMING_SKYFALLER,
                      "imperial medical shuttle (incoming)",
                      CYBER_CLINIC_SKYFALLER_CLASS, CYBER_CLINIC_LANDING_CURVES),
        skyfaller_def(CYBER_CLINIC_LEAVING_SKYFALLER,
                      "imperial medical shuttle (leaving)",
                      None, CYBER_CLINIC_TAKEOFF_CURVES),
    ]


def add_item_op(def_name, thing, count, indent=12):
    """Append one itemData entry to an existing base permit."""
    pad = " " * indent
    xpath = ('Defs/RoyalTitlePermitDef[defName="%s"]/modExtensions'
             '/li[@Class="NobilityExpanded.PermitExtensionList"]/itemData' % def_name)
    return [
        pad + '<li Class="PatchOperationAdd">',
        pad + "    <xpath>%s</xpath>" % xpath,
        pad + "    <value>",
        pad + "        <li>",
        pad + "            <thing>%s</thing>" % thing,
        pad + "            <count>%s</count>" % count,
        pad + "        </li>",
        pad + "    </value>",
        pad + "</li>",
    ]


def plain_permit_lines(def_name, category, column, row, title, cost, cooldown, favor,
                       items, prerequisite=None):
    """Fixed drop permit on the base worker: no picker, every item is delivered."""
    label_en, desc_en, _, _ = [esc(v) for v in PERMIT_TEXT[def_name]]
    lines = [
        '<RoyalTitlePermitDef ParentName="DropResourcesUpdated">',
        "    <defName>%s</defName>" % def_name,
        "    <label>%s</label>" % label_en,
        "    <description>%s</description>" % desc_en,
        "    <minTitle>%s</minTitle>" % title,
    ]
    if prerequisite:
        lines.append("    <prerequisite>%s</prerequisite>" % prerequisite)
    lines += [
        "    <permitPointCost>%s</permitPointCost>" % cost,
        "    <cooldownDays>%s</cooldownDays>" % cooldown,
        "    <royalAid>",
        "        <favorCost>%s</favorCost>" % favor,
        "    </royalAid>",
        "    <modExtensions>",
        '        <li Class="NobilityExpanded.PermitExtensionList">',
        "            <type>Permit</type>",
        "            <category>%s</category>" % category,
        "            <column>%s</column>" % column,
        "            <row>%s</row>" % row,
        "            <itemData>",
    ]
    for thing, stuff in items:
        lines += [
            "                <li>",
            "                    <thing>%s</thing>" % thing,
            "                    <count>1</count>",
            "                    <stuff>%s</stuff>" % stuff,
            "                </li>",
        ]
    lines += [
        "            </itemData>",
        "        </li>",
        '        <li Class="%s">' % CARD_ITEMS_CLASS,
        "            <useStuffLabels>true</useStuffLabels>",
        "        </li>",
        "    </modExtensions>",
        "</RoyalTitlePermitDef>",
    ]
    return lines


def row_xpath(def_name):
    return ('Defs/RoyalTitlePermitDef[defName="%s"]/modExtensions'
            '/li[@Class="NobilityExpanded.PermitExtensionList"]/row' % def_name)


def move_row_op(def_name, row, conditional=False, indent=12):
    """Move a card to another row; conditional when its def may not be loaded."""
    pad = " " * indent
    if not conditional:
        return [
            pad + '<li Class="PatchOperationReplace">',
            pad + '    <xpath>%s</xpath>' % row_xpath(def_name),
            pad + "    <value>",
            pad + "        <row>%s</row>" % row,
            pad + "    </value>",
            pad + "</li>",
        ]
    return [
        pad + '<li Class="PatchOperationConditional">',
        pad + '    <xpath>Defs/RoyalTitlePermitDef[defName="%s"]</xpath>' % def_name,
        pad + '    <match Class="PatchOperationReplace">',
        pad + "        <xpath>%s</xpath>" % row_xpath(def_name),
        pad + "        <value>",
        pad + "            <row>%s</row>" % row,
        pad + "        </value>",
        pad + "    </match>",
        pad + "</li>",
    ]


def merge_items(permits, names, max_count=False, overrides=None, exclude=()):
    """Concatenate itemData of several base permits, one entry per thing."""
    merged = {}
    for name in names:
        for item in permits[name]["items"]:
            thing = item.get("thing")
            if not thing or thing in exclude:
                continue
            item = dict(item)
            if overrides and thing in overrides:
                item["count"] = str(overrides[thing])
            current = merged.get(thing)
            if current is None:
                merged[thing] = item
                continue
            if max_count and int(item.get("count") or 0) > int(current.get("count") or 0):
                merged[thing] = item
                continue
            for field in ("stuff", "quality", "qualityType", "ammoCount", "isTurret", "mayRequire"):
                if not current.get(field) and item.get(field):
                    current[field] = item[field]
    return list(merged.values())


def merge_pawns(permits, names, overrides=None, exclude=()):
    """Concatenate pawnData of several base permits, one entry per pawn kind."""
    merged = {}
    for name in names:
        for pawn in permits[name]["pawns"]:
            kind = pawn.get("pawn")
            if not kind or kind in exclude:
                continue
            pawn = dict(pawn)
            if overrides and kind in overrides:
                pawn["count"] = str(overrides[kind])
            if kind not in merged:
                merged[kind] = pawn
    return list(merged.values())


def item_sets(items):
    """One picker option per item; the label falls back to the item itself."""
    return [{"key": None, "items": [item]} for item in items]


def pawn_sets(pawns, keys=None):
    """One picker option per pawn kind; keyed names for colonists, else the pawn label."""
    out = []
    for pawn in pawns:
        out.append({"key": (keys or {}).get(pawn["pawn"]), "pawn": pawn})
    return out


def replace_count_op(def_name, thing, count, indent=12):
    """Change the count of one itemData entry in an existing base permit."""
    pad = " " * indent
    xpath = ('Defs/RoyalTitlePermitDef[defName="%s"]/modExtensions'
             '/li[@Class="NobilityExpanded.PermitExtensionList"]/itemData/li[thing="%s"]/count'
             % (def_name, thing))
    return [
        pad + '<li Class="PatchOperationReplace">',
        pad + "    <xpath>%s</xpath>" % xpath,
        pad + "    <value>",
        pad + "        <count>%s</count>" % count,
        pad + "    </value>",
        pad + "</li>",
    ]


def replace_field_op(def_name, field, value, indent=12):
    """Replace one field of a base permit (title, cooldown, price...)."""
    pad = " " * indent
    xpath = 'Defs/RoyalTitlePermitDef[defName="%s"]/%s' % (def_name, field)
    return [
        pad + '<li Class="PatchOperationReplace">',
        pad + "    <xpath>%s</xpath>" % xpath,
        pad + "    <value>",
        pad + "        <%s>%s</%s>" % (field, value, field),
        pad + "    </value>",
        pad + "</li>",
    ]


def sets_xpath(def_name):
    return ('Defs/RoyalTitlePermitDef[defName="%s"]/modExtensions'
            '/li[@Class="%s"]/sets' % (def_name, EXT_CLASS))


def remove_op(def_name, indent=12):
    pad = " " * indent
    return [
        pad + '<li Class="PatchOperationRemove">',
        pad + '    <xpath>Defs/RoyalTitlePermitDef[defName="%s"]</xpath>' % def_name,
        pad + "</li>",
    ]


def add_def_op(def_lines, indent=12):
    pad = " " * indent
    out = [
        pad + '<li Class="PatchOperationAdd">',
        pad + "    <xpath>/Defs</xpath>",
        pad + "    <value>",
    ]
    out.extend(indent_lines(def_lines, indent + 8))
    out.extend([pad + "    </value>", pad + "</li>"])
    return out


def add_sets_op(def_name, set_lines, indent=12):
    pad = " " * indent
    out = [
        pad + '<li Class="PatchOperationAdd">',
        pad + "    <xpath>%s</xpath>" % sets_xpath(def_name),
        pad + "    <value>",
    ]
    out.extend(indent_lines(set_lines, indent + 8))
    out.extend([pad + "    </value>", pad + "</li>"])
    return out


def nodarkness_ops(indent=12):
    # The incident keeps its defName: other defs may point at it, so it is not removed.
    # baseChance 0 is exactly how Core SK itself silences RaidEnemyDesperate - the
    # incident stays in the database and simply gets no weight, and IncidentWorker.
    # BaseChanceThisGame feeds that number to every storyteller comp. The conditional
    # keeps the patch harmless if a build ever drops the field.
    pad = " " * indent
    path = 'Defs/IncidentDef[defName="%s"]' % NODARK_INCIDENT
    return [
        pad + '<li Class="PatchOperationConditional">',
        pad + '    <xpath>%s/baseChance</xpath>' % path,
        pad + '    <match Class="PatchOperationReplace">',
        pad + '        <xpath>%s/baseChance</xpath>' % path,
        pad + "        <value>",
        pad + "            <baseChance>0</baseChance>",
        pad + "        </value>",
        pad + "    </match>",
        pad + '    <nomatch Class="PatchOperationAdd">',
        pad + '        <xpath>%s</xpath>' % path,
        pad + "        <value>",
        pad + "            <baseChance>0</baseChance>",
        pad + "        </value>",
        pad + "    </nomatch>",
        pad + "</li>",
    ]


def vile_petrochemical_ops(indent=12):
    # Rimefeller charges BufferSize chemfuel per StackSize products: CompRefinery
    # adds ConsumeRate/60 to its buffer every tick and spends the whole buffer on
    # one batch, so the fuel cost of one item is BufferSize/StackSize and nothing
    # else in the def matters. A high-modulus fiber was 120/2 = 60 chemfuel, while
    # every base chemical of the same refinery family (Polymers, Coke, Butadiene,
    # Xylene, Sulphates, Propylene) is 50/20 = 2.5. The patch sets the fibers to
    # that very same pair. Both fields are replaced under a conditional on the
    # field itself, so a build that renames the comp or drops a field is skipped
    # instead of breaking the patch.
    pad = " " * indent
    comp = ('Defs/ThingDef[defName="%s"]/comps/li[Product="%s"]'
            % (VILE_HM_REFINER, VILE_HM_PRODUCT))
    out = []
    for field, value in (("StackSize", VILE_FIBER_STACK),
                         ("BufferSize", VILE_FIBER_BUFFER)):
        out += [
            pad + '<li Class="PatchOperationConditional">',
            pad + '    <xpath>%s/%s</xpath>' % (comp, field),
            pad + '    <match Class="PatchOperationReplace">',
            pad + '        <xpath>%s/%s</xpath>' % (comp, field),
            pad + "        <value><%s>%d</%s></value>" % (field, value, field),
            pad + "    </match>",
            pad + "</li>",
        ]
    return out


def shuttle_skin_defs():
    """One ThingStyleDef per skin plus the style category they belong to.

    A style is only a graphicData swap: the shuttle keeps its def, its footprint
    and its comps, and Thing.Graphic draws styleDef.graphicData while a style is
    set. The shadow is read from the same graphicData (Graphic.ShadowGraphic
    builds it from shadowData), so every skin carries one that matches its
    visible size - without it the shuttle would lose its shadow.
    """
    lines = []
    for (def_name, folder, _source, texture, en_label,
         _ru_label, draw_size, shadow) in SHUTTLE_SKINS:
        lines.extend([
            "<ThingStyleDef>",
            "    <defName>%s</defName>" % def_name,
            "    <label>%s</label>" % esc(en_label),
            "    <graphicData>",
            "        <graphicClass>Graphic_Multi</graphicClass>",
            "        <texPath>%s/%s/%s</texPath>"
            % (SHUTTLE_SKIN_TEX_ROOT, folder, texture),
            "        <shaderType>CutoutComplex</shaderType>",
            "        <drawSize>%s</drawSize>" % draw_size,
            "        <shadowData>",
            "            <volume>%s</volume>" % shadow,
            "            <offset>(-0.1, 0, 0)</offset>",
            "        </shadowData>",
            "    </graphicData>",
            "</ThingStyleDef>",
        ])
    lines.extend([
        "<StyleCategoryDef>",
        "    <defName>%s</defName>" % SHUTTLE_SKIN_CATEGORY,
        "    <label>shuttle skins</label>",
        "    <thingDefStyles>",
    ])
    for (def_name, _folder, _source, _texture, _en, _ru,
         _draw_size, _shadow) in SHUTTLE_SKINS:
        lines.extend([
            "        <li>",
            "            <thingDef>%s</thingDef>" % SHUTTLE_SKIN_DEF,
            "            <styleDef>%s</styleDef>" % def_name,
            "        </li>",
        ])
    lines.extend([
        "    </thingDefStyles>",
        "</StyleCategoryDef>",
    ])
    return lines


def shuttle_skin_ops(indent=12):
    """The two comps of the shuttle: CompProperties_Styleable and our menu comp.

    CompProperties_Styleable is the engine's own "this thing can carry a style"
    comp - it is what makes Thing.StyleDef work and what writes the picked style
    into the save. Our comp only lists the skins and draws the gizmo; the comps
    are appended under a conditional on the shuttle def itself, so a build
    without Odyssey skips the patch instead of failing it (the folder is gated by
    the DLC anyway).
    """
    pad = " " * indent
    path = 'Defs/ThingDef[defName="%s"]' % SHUTTLE_SKIN_DEF
    comps = [
        pad + '<li Class="PatchOperationConditional">',
        pad + "    <xpath>%s</xpath>" % path,
        pad + '    <match Class="PatchOperationAdd">',
        pad + "        <xpath>%s/comps</xpath>" % path,
        pad + "        <value>",
        pad + '            <li Class="CompProperties_Styleable" />',
        pad + '            <li Class="%s">' % SHUTTLE_SKIN_COMP,
        pad + "                <skins>",
    ]
    for (def_name, _folder, _source, _texture, _en, _ru,
         _draw_size, _shadow) in SHUTTLE_SKINS:
        comps.append(pad + "                    <li>%s</li>" % def_name)
    comps.extend([
        pad + "                </skins>",
        pad + "            </li>",
        pad + "        </value>",
        pad + "    </match>",
        pad + "</li>",
    ])
    return [add_def_op(shuttle_skin_defs(), indent), comps]


def write_gate(path, comment, operations, feature=FEATURE_ID):
    lines = [
        '<?xml version="1.0" encoding="utf-8" ?>',
        "<!-- %s -->" % comment,
        "<Patch>",
        '    <Operation Class="TwaiKs.PatchOperationFeatureGate">',
        "        <feature>%s</feature>" % feature,
        "        <operations>",
    ]
    for op in operations:
        lines.extend(op)
    lines += [
        "        </operations>",
        "    </Operation>",
        "</Patch>",
    ]
    write(path, "\n".join(lines))



def nightgrass_ops(indent=12):
    # Add to Plant_Nightgrass the harvest fields ordinary grass carries: the

    # plant has no harvestedThingDef at all, so cutting it drops nothing; the
    # conditional keeps the patch harmless if another mod already made the
    # plant harvestable (a plain add would duplicate the node).
    pad = " " * indent
    path = 'Defs/ThingDef[defName="%s"]/plant' % NIGHTGRASS_PLANT
    return [
        pad + '<li Class="PatchOperationConditional">',
        pad + '    <xpath>%s/harvestedThingDef</xpath>' % path,
        pad + '    <nomatch Class="PatchOperationAdd">',
        pad + '        <xpath>%s</xpath>' % path,
        pad + "        <value>",
        pad + "            <harvestTag>%s</harvestTag>" % NIGHTGRASS_TAG,
        pad + "            <harvestedThingDef>%s</harvestedThingDef>" % NIGHTGRASS_THING,
        pad + "            <harvestYield>%d</harvestYield>" % NIGHTGRASS_YIELD,
        pad + "            <harvestMinGrowth>%s</harvestMinGrowth>" % NIGHTGRASS_MIN_GROWTH,
        pad + "        </value>",
        pad + "    </nomatch>",
        pad + "</li>",
    ]


def minesand_ops(indent=12):
    # The switch lives in a comp of our own assembly: the patch appends one <li> with
    # the compClass to the comps list of both extractors. No props class is needed -
    # Core SK itself registers its comps the same way (SK.CompAutoExtractorLimit).
    # The comps node is addressed by defName; Core SK is a hard requirement of the
    # folder, so the node is always there.
    pad = " " * indent
    out = []
    for def_name in MINE_SAND_DEFS:
        out += [
            pad + '<li Class="PatchOperationAdd">',
            pad + '    <xpath>Defs/ThingDef[defName="%s"]/comps</xpath>' % def_name,
            pad + "    <value>",
            pad + "        <li>",
            pad + "            <compClass>%s</compClass>" % MINE_SAND_COMP,
            pad + "        </li>",
            pad + "    </value>",
            pad + "</li>",
        ]
    return out


def airburst_ops(indent=12):
    # Combat Extended bursts an airburst shell high above the target (12 cells
    # for the 155mm, 8 for the 81/120mm mortars) and spreads every shard from
    # that one point. A shard aimed downward only crosses the column under the
    # burst when it is nearly vertical, so a high burst leaves a safe hole right
    # under itself: at 12 cells only ~0.2% of the shards can hit a pawn standing
    # there, at 2.5 cells it is ~12%. Core SK also replaces the whole fragments
    # comp of the 155mm and drops its downward cone, which makes the shards
    # leave almost horizontally and land 97-130 cells away.
    # So the patch lowers the burst to 2.5 cells (4.4 m, above CE's 2-cell walls)
    # and points the cone down; the radius stays at ~13 cells for the 155mm.
    pad = " " * indent
    out = []
    for def_name, height, angle in AIRBURST_SHELLS:
        projectile = 'Defs/ThingDef[defName="%s"]/projectile' % def_name
        comp = ('Defs/ThingDef[defName="%s"]/comps/'
                'li[@Class="CombatExtended.CompProperties_Fragments"]' % def_name)
        # The burst height is set outright; the conditional keeps the patch
        # harmless if another mod renamed or removed the field.
        out += [
            pad + '<li Class="PatchOperationConditional">',
            pad + '    <xpath>%s/aimHeightOffset</xpath>' % projectile,
            pad + '    <match Class="PatchOperationReplace">',
            pad + '        <xpath>%s/aimHeightOffset</xpath>' % projectile,
            pad + "        <value><aimHeightOffset>%s</aimHeightOffset></value>" % height,
            pad + "    </match>",
            pad + "</li>",
        ]
        # Core SK dropped the cone of the 155mm, so the field is replaced when it
        # exists (the mortars still carry -90~-48) and added when it does not.
        out += [
            pad + '<li Class="PatchOperationConditional">',
            pad + '    <xpath>%s</xpath>' % comp,
            pad + '    <match Class="PatchOperationConditional">',
            pad + '        <xpath>%s/fragAngleRange</xpath>' % comp,
            pad + '        <match Class="PatchOperationReplace">',
            pad + '            <xpath>%s/fragAngleRange</xpath>' % comp,
            pad + "            <value><fragAngleRange>%s</fragAngleRange></value>" % angle,
            pad + "        </match>",
            pad + '        <nomatch Class="PatchOperationAdd">',
            pad + '            <xpath>%s</xpath>' % comp,
            pad + "            <value><fragAngleRange>%s</fragAngleRange></value>" % angle,
            pad + "        </nomatch>",
            pad + "    </match>",
            pad + "</li>",
        ]
    return out


def cluster_ops(indent=12):
    # Combat Extended's own 155mm shells already carry every flight sound: the
    # soundAmbient loop while the shell is in the air, soundImpactAnticipate one
    # second (60 ticks, at 1x speed) before impact, and Artillery_HitThickRoof
    # when a thick mountain roof stops it. The cluster shell is a child of
    # Base155mmHowitzerShell, so it inherits all three and never re-declares
    # them: only soundExplode differs and points at our own SoundDef, whose clip
    # folder ships inside this gated feature (the game mounts every load folder
    # for audio clips too, not just textures).
    # The bomblets stay silent on purpose: the cluster recording already has the
    # sub-blasts in it, and two dozen loud explosions in a row would only stack
    # into clipping.
    pad = " " * indent

    def add(xpath, body):
        return ([pad + '<li Class="PatchOperationAdd">',
                 pad + "    <xpath>%s</xpath>" % xpath,
                 pad + "    <value>"]
                + [pad + "        " + line for line in body]
                + [pad + "    </value>", pad + "</li>"])

    sound = [
        "<SoundDef>",
        "    <defName>%s</defName>" % CLUSTER_SOUND,
        "    <context>MapOnly</context>",
        "    <maxSimultaneous>1</maxSimultaneous>",
        "    <priorityMode>PrioritizeNearest</priorityMode>",
        "    <subSounds>",
        "        <li>",
        "            <grains>",
        '                <li Class="AudioGrain_Folder">',
        "                    <clipFolderPath>%s</clipFolderPath>" % CLUSTER_SOUND_FOLDER,
        "                </li>",
        "            </grains>",
        "            <volumeRange>%s</volumeRange>" % CLUSTER_SOUND_VOLUME,
        "            <pitchRange>0.96~1.04</pitchRange>",
        "            <distRange>30~90</distRange>",
        "        </li>",
        "    </subSounds>",
        "</SoundDef>",
    ]

    # Core SK removes CE's Fragment_Bomblet, so the submunition is defined here.
    # projectile damageDef is what it does if it hits a pawn on the way down;
    # CompProperties_ExplosiveCE is the small blast on impact.
    bomblet = [
        '<ThingDef ParentName="BaseFragment">',
        "    <defName>%s</defName>" % CLUSTER_BOMBLET,
        "    <label>bomblet</label>",
        "    <thingClass>CombatExtended.ProjectileCE_Explosive</thingClass>",
        "    <graphicData>",
        "        <texPath>Things/Projectile/Fragments/Fragment_Small</texPath>",
        "        <graphicClass>Graphic_Single</graphicClass>",
        "    </graphicData>",
        '    <projectile Class="CombatExtended.ProjectilePropertiesCE">',
        "        <damageDef>Bomb</damageDef>",
        "        <damageAmountBase>40</damageAmountBase>",
        "        <speed>40</speed>",
        "        <armorPenetrationSharp>10</armorPenetrationSharp>",
        "        <armorPenetrationBlunt>8</armorPenetrationBlunt>",
        "        <gravityFactor>5</gravityFactor>",
        "        <tickToTruePos>0</tickToTruePos>",
        "    </projectile>",
        "    <comps>",
        '        <li Class="CombatExtended.CompProperties_ExplosiveCE">',
        "            <damageAmountBase>45</damageAmountBase>",
        "            <explosiveDamageType>Bomb</explosiveDamageType>",
        "            <explosiveRadius>1.5</explosiveRadius>",
        "        </li>",
        "    </comps>",
        "</ThingDef>",
    ]

    # The ammo category is what the turret's reload menu lists: one row per
    # category, so the cluster shell needs a row of its own.
    category = [
        "<CombatExtended.AmmoCategoryDef>",
        "    <defName>%s</defName>" % CLUSTER_AMMO_CLASS,
        "    <label>cluster</label>",
        "    <labelShort>Cluster</labelShort>",
        "    <description>Dispenses bomblets over the ground under the burst "
        "instead of relying on the impact point.</description>",
        "</CombatExtended.AmmoCategoryDef>",
    ]

    # The ammo item: the base gives it the cook-off sounds Core SK added
    # (MortarBomb_Explode plus ShellCookOff_Ambient), the trade and machining
    # table tags, mass and stack size. detonateProjectile is the cluster shell,
    # so a burning stack cooks off as a cluster burst.
    ammo = [
        '<ThingDef Class="CombatExtended.AmmoDef" ParentName="155mmHowitzerShellBase">',
        "    <defName>%s</defName>" % CLUSTER_AMMO,
        "    <label>155mm howitzer shell (Cluster)</label>",
        "    <description>155 mm cluster howitzer shell: bursts above the target "
        "and scatters bomblets over the ground under and around it.</description>",
        "    <statBases>",
        "        <MarketValue>150</MarketValue>",
        "    </statBases>",
        "    <graphicData>",
        "        <texPath>Things/Ammo/Cannon/Howitzer/AB</texPath>",
        "        <graphicClass>Graphic_StackCount</graphicClass>",
        "    </graphicData>",
        "    <ammoClass>%s</ammoClass>" % CLUSTER_AMMO_CLASS,
        "    <detonateProjectile>%s</detonateProjectile>" % CLUSTER_PROJECTILE,
        "    <generateAllowChance>1</generateAllowChance>",
        "    <spawnAsSiegeAmmo>false</spawnAsSiegeAmmo>",
        "    <thingSetMakerTags>",
        "        <li>RewardStandardCore</li>",
        "    </thingSetMakerTags>",
        "</ThingDef>",
    ]

    # The projectile: ParentName carries speed, flyOverhead, dropsCasings,
    # gravityFactor and shelling props from CE's base; the height fuse bursts it
    # at CLUSTER_BURST_HEIGHT cells and the fragments comp throws the bomblets.
    projectile = [
        '<ThingDef ParentName="Base155mmHowitzerShell">',
        "    <defName>%s</defName>" % CLUSTER_PROJECTILE,
        "    <label>155mm howitzer shell (Cluster)</label>",
        "    <thingClass>CombatExtended.ProjectileCE_HeightFuse</thingClass>",
        "    <graphicData>",
        "        <texPath>Things/Projectile/Cannon/Howitzer/AB</texPath>",
        "        <graphicClass>Graphic_Single</graphicClass>",
        "    </graphicData>",
        '    <projectile Class="CombatExtended.ProjectilePropertiesCE">',
        "        <damageDef>Bomb</damageDef>",
        "        <damageAmountBase>160</damageAmountBase>",
        "        <explosionRadius>3.5</explosionRadius>",
        "        <soundExplode>%s</soundExplode>" % CLUSTER_SOUND,
        "        <applyDamageToExplosionCellsNeighbors>true</applyDamageToExplosionCellsNeighbors>",
        "        <aimHeightOffset>%s</aimHeightOffset>" % CLUSTER_BURST_HEIGHT,
        "        <shellingProps>",
        "            <damage>0.33</damage>",
        "        </shellingProps>",
        "        <preExplosionSpawnSingleThingDef>CraterMedium</preExplosionSpawnSingleThingDef>",
        "    </projectile>",
        "    <comps>",
        '        <li Class="CombatExtended.CompProperties_Fragments">',
        "            <fragments>",
        "                <%s>%d</%s>" % (CLUSTER_BOMBLET, CLUSTER_BOMBLETS, CLUSTER_BOMBLET),
        "            </fragments>",
        "            <fragSpeedFactor>0.9</fragSpeedFactor>",
        "            <fragAngleRange>%s</fragAngleRange>" % CLUSTER_ANGLE,
        "            <fragXZAngleRange>0~360</fragXZAngleRange>",
        "        </li>",
        "    </comps>",
        "</ThingDef>",
    ]

    # The recipe keeps the shape Core SK gives the airburst one (Artillery_C2,
    # the bar categories, FSX and components, 2000 work), but with its own
    # ingredient list requested by the player: 60 solid bars, 15 ultrasolid bars,
    # 4 FSX, 2 electronic components and 1 integrated circuit set. CE's ammo
    # injector looks the recipe up by the name "Make" + the ammo defName and
    # hangs it on the machining table from the inherited
    # CE_AutoEnableCrafting_TableMachining tag, so the name must not be changed.
    ingredients = [
        "        <li>",
        "            <filter>",
        "                <categories>",
        "                    <li>SLDBar</li>",
        "                </categories>",
        "            </filter>",
        "            <count>60</count>",
        "        </li>",
        "        <li>",
        "            <filter>",
        "                <categories>",
        "                    <li>USLDBar</li>",
        "                </categories>",
        "            </filter>",
        "            <count>15</count>",
        "        </li>",
        "        <li>",
        "            <filter>",
        "                <thingDefs>",
        "                    <li>FSX</li>",
        "                </thingDefs>",
        "            </filter>",
        "            <count>4</count>",
        "        </li>",
        "        <li>",
        "            <filter>",
        "                <thingDefs>",
        "                    <li>ElectronicComponents</li>",
        "                </thingDefs>",
        "            </filter>",
        "            <count>2</count>",
        "        </li>",
        "        <li>",
        "            <filter>",
        "                <thingDefs>",
        "                    <li>Electronics</li>",
        "                </thingDefs>",
        "            </filter>",
        "            <count>1</count>",
        "        </li>",
    ]
    recipe = ([
        '<RecipeDef ParentName="ArtilleryAmmoRecipeBase">',
        "    <defName>%s</defName>" % CLUSTER_RECIPE,
        "    <label>make 155mm cluster howitzer shells x1</label>",
        "    <description>Craft 155mm cluster howitzer shells.</description>",
        "    <jobString>Making 155mm cluster howitzer shells.</jobString>",
        '    <researchPrerequisite Inherit="False" />',
        "    <researchPrerequisites>",
        "        <li>Artillery_C2</li>",
        "    </researchPrerequisites>",
        "    <workAmount>2000</workAmount>",
        "    <ingredients>",
    ] + ingredients + [
        "    </ingredients>",
        "    <fixedIngredientFilter>",
        "        <thingDefs>",
        "            <li>FSX</li>",
        "            <li>ElectronicComponents</li>",
        "            <li>Electronics</li>",
        "        </thingDefs>",
        "        <categories>",
        "            <li>SLDBar</li>",
        "            <li>USLDBar</li>",
        "        </categories>",
        "    </fixedIngredientFilter>",
        "    <products>",
        "        <%s>1</%s>" % (CLUSTER_AMMO, CLUSTER_AMMO),
        "    </products>",
        "    <skillRequirements>",
        "        <Crafting>5</Crafting>",
        "    </skillRequirements>",
        "</RecipeDef>",
    ])

    out = []
    out += add("/Defs", sound)
    out += add("/Defs", category)
    out += add("/Defs", bomblet)
    out += add("/Defs", ammo)
    out += add("/Defs", projectile)
    out += add("/Defs", recipe)
    # The ammoTypes list of a CE ammo set uses the ammo defName as the element
    # name and the projectile as its text, so the new link is a bare element,
    # not a <li>.
    out += add('Defs/CombatExtended.AmmoSetDef[defName="AmmoSet_155mmHowitzerShell"]/ammoTypes',
               ["<%s>%s</%s>" % (CLUSTER_AMMO, CLUSTER_PROJECTILE, CLUSTER_AMMO)])
    return out


def knockout_ops(indent=12):
    # A plain 155mm shell: ProjectileCE_Explosive and a six-cell blast, both
    # inherited from CE's Base155mmHowitzerShell and overridden only where this
    # shell differs. The blast carries a damage type of our own whose worker is
    # TwaiKs.KnockoutShell.DamageWorker_SleepGas: it gives every pawn in the blast
    # the very TwaiKs_BluntKnockout hediff the slaver's club and the blunt arrows
    # use, only straight away and for everyone at once, and skips anyone with
    # VacuumResistance above 0.5 (any vacuum helmet, a full suit, the breathless
    # gene).
    # explosionDamageFalloff stays false on purpose: with falloff the outer cells
    # would get only a few points and those pawns would wake up at once, while the
    # shell is meant to put the whole six-cell area down for the same twelve hours.
    # The ammo gets its own AmmoCategoryDef for the same reason the cluster shell
    # has one: the reload menu of a turret is built per category, and on GrenadeHE
    # the entry would not show up as its own row at all.
    pad = " " * indent

    def add(xpath, body):
        return ([pad + '<li Class="PatchOperationAdd">',
                 pad + "    <xpath>%s</xpath>" % xpath,
                 pad + "    <value>"]
                + [pad + "        " + line for line in body]
                + [pad + "    </value>", pad + "</li>"])

    category = [
        "<CombatExtended.AmmoCategoryDef>",
        "    <defName>%s</defName>" % KNOCKOUT_AMMO_CLASS,
        "    <label>sleeping gas</label>",
        "    <labelShort>Sleep</labelShort>",
        "    <description>A gas warhead: stuns everything under the burst instead of "
        "wounding it.</description>",
        "</CombatExtended.AmmoCategoryDef>",
    ]

    # damageDef and hediff do the whole job: the worker only adds the hediff, whose
    # severity counts points of stun, so no health is touched and nobody can be
    # killed by the shell.
    damage = [
        "<DamageDef>",
        "    <defName>%s</defName>" % KNOCKOUT_DAMAGE,
        "    <label>sleeping gas</label>",
        "    <workerClass>%s</workerClass>" % KNOCKOUT_WORKER,
        "    <hediff>TwaiKs_BluntKnockout</hediff>",
        "    <externalViolence>false</externalViolence>",
        "    <harmsHealth>false</harmsHealth>",
        "    <makesBlood>false</makesBlood>",
        "    <impactSoundType>Blunt</impactSoundType>",
        "    <armorCategory>Blunt</armorCategory>",
        "    <buildingDamageFactor>0</buildingDamageFactor>",
        "    <plantDamageFactor>0</plantDamageFactor>",
        "    <combatLogRules>Damage_Stun</combatLogRules>",
        "</DamageDef>",
    ]

    # Bought, never made: no CE_AutoEnableCrafting_* tag (there is no recipe, and
    # with such a tag the CE ammo injector would log an error), generateAllowChance
    # 0 (no loot, no quest rewards) and its own trade tag, which the traders below
    # are patched to sell. ParentName still carries mass, stack size and the
    # detonateProjectile behaviour of the ordinary 155mm shell.
    ammo = [
        '<ThingDef Class="CombatExtended.AmmoDef" ParentName="155mmHowitzerShellBase">',
        "    <defName>%s</defName>" % KNOCKOUT_AMMO,
        "    <label>155mm howitzer shell (Sleep)</label>",
        "    <description>155 mm sleeping-gas howitzer shell: the burst puts everyone "
        "in a six-cell area to sleep for about twelve hours. A helmet with vacuum "
        "protection keeps the gas out. It is not made in a workshop - only traders "
        "who deal in weapons and exotic goods carry it.</description>",
        "    <statBases>",
        "        <MarketValue>100</MarketValue>",
        "    </statBases>",
        "    <techLevel>Industrial</techLevel>",
        "    <graphicData>",
        "        <texPath>%s</texPath>" % KNOCKOUT_AMMO_TEXTURE,
        "        <graphicClass>Graphic_StackCount</graphicClass>",
        "    </graphicData>",
        "    <ammoClass>%s</ammoClass>" % KNOCKOUT_AMMO_CLASS,
        "    <detonateProjectile>%s</detonateProjectile>" % KNOCKOUT_PROJECTILE,
        "    <generateAllowChance>0</generateAllowChance>",
        "    <spawnAsSiegeAmmo>false</spawnAsSiegeAmmo>",
        "    <tradeTags Inherit=\"False\">",
        "        <li>CE_AmmoInjector</li>",
        "        <li>CE_AutoEnableTrade</li>",
        "        <li>%s</li>" % KNOCKOUT_TRADE_TAG,
        "    </tradeTags>",
        "</ThingDef>",
    ]

    projectile = [
        '<ThingDef ParentName="Base155mmHowitzerShell">',
        "    <defName>%s</defName>" % KNOCKOUT_PROJECTILE,
        "    <label>155mm howitzer shell (Sleep)</label>",
        "    <graphicData>",
        "        <texPath>%s</texPath>" % KNOCKOUT_PROJECTILE_TEXTURE,
        "        <graphicClass>Graphic_Single</graphicClass>",
        "    </graphicData>",
        '    <projectile Class="CombatExtended.ProjectilePropertiesCE">',
        "        <damageDef>%s</damageDef>" % KNOCKOUT_DAMAGE,
        "        <damageAmountBase>%s</damageAmountBase>" % KNOCKOUT_SEVERITY,
        "        <explosionRadius>%s</explosionRadius>" % KNOCKOUT_RADIUS,
        "        <explosionDamageFalloff>false</explosionDamageFalloff>",
        "        <applyDamageToExplosionCellsNeighbors>false</applyDamageToExplosionCellsNeighbors>",
        "        <shellingProps>",
        "            <damage>0.33</damage>",
        "        </shellingProps>",
        "    </projectile>",
        "</ThingDef>",
    ]

    # Every kind in KNOCKOUT_TRADERS is used only by Industrial, Spacer or Ultra
    # factions, so tribal and medieval traders never see the shell. The generator is
    # added only when the kind exists in this mod list: without a match the
    # conditional is a no-op, so a missing trader kind is not a patch error.
    # countRange 0~3 means the shelf is often, but not always, stocked.
    traders = []
    for kind in KNOCKOUT_TRADERS:
        xpath = 'Defs/TraderKindDef[defName="%s"]/stockGenerators' % kind
        traders += [
            pad + '<li Class="PatchOperationConditional">',
            pad + '    <xpath>%s</xpath>' % xpath,
            pad + '    <match Class="PatchOperationAdd">',
            pad + '        <xpath>%s</xpath>' % xpath,
            pad + "        <value>",
            pad + '            <li Class="StockGenerator_Tag">',
            pad + "                <tradeTag>%s</tradeTag>" % KNOCKOUT_TRADE_TAG,
            pad + "                <countRange>",
            pad + "                    <min>%s</min>" % KNOCKOUT_TRADER_COUNT[0],
            pad + "                    <max>%s</max>" % KNOCKOUT_TRADER_COUNT[1],
            pad + "                </countRange>",
            pad + "            </li>",
            pad + "        </value>",
            pad + "    </match>",
            pad + "</li>",
        ]

    out = []
    out += add("/Defs", category)
    out += add("/Defs", damage)
    out += add("/Defs", ammo)
    out += add("/Defs", projectile)
    out += traders
    # The ammoTypes of a CE ammo set use the ammo defName as the element name and
    # the projectile as its text, so the new link is a bare element, not a <li>.
    out += add('Defs/CombatExtended.AmmoSetDef[defName="%s"]/ammoTypes' % KNOCKOUT_SET,
               ["<%s>%s</%s>" % (KNOCKOUT_AMMO, KNOCKOUT_PROJECTILE, KNOCKOUT_AMMO)])
    return out


_UNIFIED_TEXT = None


def unified_text():
    """Merged def export of the running game, decoded once (UTF-16, ~38M chars)."""
    global _UNIFIED_TEXT
    if _UNIFIED_TEXT is None:
        _UNIFIED_TEXT = ""
        try:
            with open(UNIFIED_XML, "rb") as handle:
                head = handle.read(2)
            encoding = "utf-16" if head in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
            _UNIFIED_TEXT = open(UNIFIED_XML, encoding=encoding, errors="ignore").read()
        except Exception as error:  # noqa: BLE001 - the export is optional
            print("  unified.xml not readable, using defaults:", error)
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


def willow_yield():
    """harvestYield a plain willow tree gives in the running game.

    The value is read from the merged export, so a mod that rebalances the tree
    before TwaiKs is loaded carries over instead of a number going stale.
    """
    found = re.search(r"<harvestYield>(\d+)</harvestYield>", thing_body(WILLOW_TREE))
    if found:
        return found.group(1)
    print("  %s not found in unified.xml, willow yield falls back to 20" % WILLOW_TREE)
    return "20"


def plywood_users():
    """Workbenches whose recipe list carries each plywood-from-planks recipe."""
    text = unified_text()
    result = {}
    for source in PLYWOOD_SOURCES:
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
        if not users:
            users = list(PLYWOOD_USERS_FALLBACK[source])
            print("  no workbench found for %s, using %s" % (source, users))
        result[source] = users
    return result


def parse_plywood_recipes():
    """Source recipe data, with the fields inherited from its abstract parent."""
    result = {}
    try:
        root = ET.fromstring(read(WYP_RECIPES))
    except Exception as error:  # noqa: BLE001 - fall back to the values below
        print("  %s not readable: %s" % (WYP_RECIPES, error))
        root = None
    named = {}
    if root is not None:
        for node in root.findall("RecipeDef"):
            key = field_of(node, "defName") or node.get("Name")
            if key:
                named[key] = node

    def inherited(node, field):
        current = node
        seen = set()
        while current is not None and id(current) not in seen:
            seen.add(id(current))
            value = field_of(current, field)
            if value is not None:
                return value
            current = named.get(current.get("ParentName"))
        return None

    def inherited_node(node, field):
        """Same chain walk, but returns the child node (skillRequirements is a dict)."""
        current = node
        seen = set()
        while current is not None and id(current) not in seen:
            seen.add(id(current))
            child = current.find(field)
            if child is not None:
                return child
            current = named.get(current.get("ParentName"))
        return None

    for source in PLYWOOD_SOURCES:
        node = named.get(source)
        if node is None:
            print("  recipe %s not found, using 500 work and a 1:1 count" % source)
            result[source] = {
                "label": "make plywood from planks", "jobString": "Making Plywood.",
                "workAmount": "500", "workSpeedStat": "SmithingSpeed",
                "workSkill": "Crafting", "workSkillLearnFactor": "0.8",
                "effectWorking": None, "soundWorking": None, "skill": None,
                "count": "15", "output": "15",
            }
            continue
        ingredients = node.find("ingredients")
        first = ingredients.find("li") if ingredients is not None else None
        products = node.find("products")
        result[source] = {
            "label": field_of(node, "label") or "make plywood from planks",
            "jobString": inherited(node, "jobString") or "Making Plywood.",
            "workAmount": inherited(node, "workAmount") or "500",
            "workSpeedStat": inherited(node, "workSpeedStat") or "SmithingSpeed",
            "workSkill": inherited(node, "workSkill") or "Crafting",
            "workSkillLearnFactor": inherited(node, "workSkillLearnFactor") or "0.8",
            "effectWorking": inherited(node, "effectWorking"),
            "soundWorking": inherited(node, "soundWorking"),
            "skill": field_of(inherited_node(node, "skillRequirements"), "Crafting"),
            "count": (field_of(first, "count") if first is not None else None) or "15",
            "output": (field_of(products, PLYWOOD_THING) if products is not None else None) or "15",
        }
    return result


def riven_recipe_lines(def_name, recipe):
    """One RecipeDef: the source recipe cloned onto riven boards, one board = one sheet."""
    label = (recipe["label"] or "").replace("from planks", "from riven boards")
    lines = [
        "<RecipeDef>",
        "    <defName>%s</defName>" % def_name,
        "    <label>%s</label>" % esc(label),
        "    <description>%s</description>" % esc(RIVEN_DESC_EN),
        "    <jobString>%s</jobString>" % esc(recipe["jobString"]),
        "    <workAmount>%s</workAmount>" % recipe["workAmount"],
        "    <workSpeedStat>%s</workSpeedStat>" % recipe["workSpeedStat"],
        "    <workSkill>%s</workSkill>" % recipe["workSkill"],
        "    <workSkillLearnFactor>%s</workSkillLearnFactor>" % recipe["workSkillLearnFactor"],
    ]
    if recipe["effectWorking"]:
        lines.append("    <effectWorking>%s</effectWorking>" % recipe["effectWorking"])
    if recipe["soundWorking"]:
        lines.append("    <soundWorking>%s</soundWorking>" % recipe["soundWorking"])
    if recipe["skill"]:
        lines += ["    <skillRequirements>",
                  "        <Crafting>%s</Crafting>" % recipe["skill"],
                  "    </skillRequirements>"]
    lines += [
        "    <ingredients>",
        "        <li>",
        "            <filter>",
        "                <thingDefs>",
        "                    <li>%s</li>" % RIVEN_THING,
        "                </thingDefs>",
        "            </filter>",
        "            <count>%s</count>" % recipe["count"],
        "        </li>",
        "    </ingredients>",
        "    <fixedIngredientFilter>",
        "        <thingDefs>",
        "            <li>%s</li>" % RIVEN_THING,
        "        </thingDefs>",
        "    </fixedIngredientFilter>",
        "    <products>",
        "        <%s>%s</%s>" % (PLYWOOD_THING, recipe["output"], PLYWOOD_THING),
        "    </products>",
        "</RecipeDef>",
    ]
    return lines


def willow_values():
    """What a plain willow tree drops in the running game (merged export)."""
    body = thing_body(WILLOW_TREE)

    def field(name, default):
        found = re.search(r"<%s>([^<]+)</%s>" % (name, name), body)
        return found.group(1) if found else default

    return {
        "thing": field("harvestedThingDef", WILLOWGILL_THING),
        "yield": field("harvestYield", "20"),
        "minGrowth": field("harvestMinGrowth", "0.4"),
        "failable": field("harvestFailable", "false"),
        "tag": field("harvestTag", "Wood"),
    }


def willowgill_ops(indent=12):
    # PlantProperties.IsTree is true when harvestTag is "Wood" (RimWorld 1.7), and
    # the chop-wood designator wants HarvestableNow && IsTree. So a mushroom that
    # carries the willow's harvest fields plus the Wood tag is chopped like a tree
    # and drops logs, without becoming a tree for growth/passability purposes.
    # Both operations are conditional: a value set by another mod is left alone.
    pad = " " * indent
    path = 'Defs/ThingDef[defName="%s"]/plant' % WILLOWGILL_PLANT
    willow = willow_values()
    return [
        pad + '<li Class="PatchOperationConditional">',
        pad + '    <xpath>%s/harvestedThingDef</xpath>' % path,
        pad + '    <nomatch Class="PatchOperationAdd">',
        pad + '        <xpath>%s</xpath>' % path,
        pad + "        <value>",
        pad + "            <harvestedThingDef>%s</harvestedThingDef>" % willow["thing"],
        pad + "            <harvestYield>%s</harvestYield>" % willow["yield"],
        pad + "            <harvestMinGrowth>%s</harvestMinGrowth>" % willow["minGrowth"],
        pad + "            <harvestFailable>%s</harvestFailable>" % willow["failable"],
        pad + "        </value>",
        pad + "    </nomatch>",
        pad + "</li>",
        pad + '<li Class="PatchOperationConditional">',
        pad + '    <xpath>%s/harvestTag</xpath>' % path,
        pad + '    <nomatch Class="PatchOperationAdd">',
        pad + '        <xpath>%s</xpath>' % path,
        pad + "        <value>",
        pad + "            <harvestTag>%s</harvestTag>" % willow["tag"],
        pad + "        </value>",
        pad + "    </nomatch>",
        pad + "</li>",
    ]


def add_recipe_to_workbench(workbench, def_name, indent=12):
    """Put a recipe into a workbench's own recipe list (the way the mod does it).

    RecipeDef.recipeUsers is resolved from cross-references after the defs are
    built; a def added by a patch is not guaranteed to get them (and the failure
    is silent), so the list is patched directly. Everything is conditional: a
    missing workbench is skipped instead of failing the patch.
    """
    pad = " " * indent
    thing = 'Defs/ThingDef[defName="%s"]' % workbench
    return [
        pad + '<li Class="PatchOperationConditional">',
        pad + '    <xpath>%s</xpath>' % thing,
        pad + '    <match Class="PatchOperationConditional">',
        pad + '        <xpath>%s/recipes</xpath>' % thing,
        pad + '        <match Class="PatchOperationAdd">',
        pad + '            <xpath>%s/recipes</xpath>' % thing,
        pad + "            <value>",
        pad + "                <li>%s</li>" % def_name,
        pad + "            </value>",
        pad + "        </match>",
        pad + '        <nomatch Class="PatchOperationAdd">',
        pad + '            <xpath>%s</xpath>' % thing,
        pad + "            <value>",
        pad + "                <recipes>",
        pad + "                    <li>%s</li>" % def_name,
        pad + "                </recipes>",
        pad + "            </value>",
        pad + "        </nomatch>",
        pad + "    </match>",
        pad + "</li>",
    ]


def riven_plywood_ops(indent=12):
    recipes = parse_plywood_recipes()
    users = plywood_users()
    ops = []
    for source, def_name in PLYWOOD_SOURCES.items():
        ops.append(add_def_op(riven_recipe_lines(def_name, recipes[source]), indent))
    for source, def_name in PLYWOOD_SOURCES.items():
        for workbench in users[source]:
            ops.append(add_recipe_to_workbench(workbench, def_name, indent))
    return ops


def write_ru_recipe_definjected():
    """Russian text of the two riven board recipes (they live in the WYP-gated folder)."""
    recipes = parse_plywood_recipes()
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", ""]
    for source, def_name in PLYWOOD_SOURCES.items():
        count = recipes[source]["count"]
        label = "Сделать фанеру из колотых досок (x%s)" % count
        desc = ("Распустить колотые доски на тонкие листы и склеить их в фанеру, доска за лист. "
                "Работы столько же, сколько у фанеры из досок.")
        lines.append("    <%s.label>%s</%s.label>" % (def_name, esc(label), def_name))
        lines.append("    <%s.description>%s</%s.description>" % (def_name, esc(desc), def_name))
        lines.append("    <%s.jobString>%s</%s.jobString>"
                     % (def_name, esc("Делаю фанеру."), def_name))
        lines.append("")
    lines.append("</LanguageData>")
    write(OUT + r"\Features\RivenPlywood\Languages\Russian\DefInjected"
                r"\RecipeDef\TwaiKs.xml", "\n".join(lines))


ABOUT = """<?xml version="1.0" encoding="utf-8"?>
<ModMetaData>
    <name>TwaiKs</name>
    <author>twai</author>
    <supportedVersions>
        <li>1.7</li>
    </supportedVersions>
    <description>TwaiKs: набор патчей для HSK с уклоном в HMC Nobility Expanded.

Ребаланс привилегий: ресурсные выдачи увеличены (редкие металлы больше не проигрывают стали), в драгоценные металлы добавлен кремний x200. Патроны, турели, оружие, часть ресурсов, семена, животные и одежда выдаются одним пакетом с выбором награды, колонисты - одной кнопкой (отдельно только ангелы/highmate). Турели требуют более высокого титула. Новый сет брони, новый сет одежды в планах. Требует HMC Nobility Expanded и Royalty.

С Biotech: тайное общество вампиров внутри империи - шкала одобрения сангвофагов с отдельной вкладкой и кнопкой в нижней панели, жертвенный ритуал (Ideology), квест одинокой деревни и три привилегии: обращение в сангвофага, пара порабощённых бойцов и боевой гипноз на три дня.

Vile's Wood You Please: ивожабра (Willowgill) при срубке даёт ивовые брёвна (willow logs), а колотые доски (riven boards) превращаются в фанеру (plywood) 1 к 1 на древообрабатывающих станках.

Vile's Materials Science: высокомодульные волокна (high-modulus fibers) стоят столько же нефти, сколько базовые химикаты того же семейства, - 20 волокон за 50 химтоплива вместо 2 за 120, то есть 2.5 химтоплива за волокно, как у этилена, кокса, бутадиена, ксилола, бензола и пропилена. Восемь переработчиков Rimefeller, которые этот мод переименовал, получают русские названия по тому, что реально дают, вместо старых «переработчик напалма» и «переработчик нейтроамина».

Без посторонних аддонов: братские могилы Core SK снова не дают трупам гнить и одежде портиться; ночная трава Odyssey даёт сено.

Нелетальное оружие для начала игры: дубина работорговца и тупые стрелы. Обе вещи делаются с самого начала - на месте для ремесла и на кузнице, без исследований - и в принципе не могут никого убить: они не наносят ран, не вызывают кровотечения и не ломают части тела, а только оглушают. Два-три удара дубиной или три тупые стрелы из любого лука валят пешку с ног на несколько часов, после чего она приходит в себя сама; пленник, которого догнали такой стрелой, остаётся жив, не истекает кровью и не остаётся калекой. Тупые стрелы - это боеприпас Combat Extended, он подходит к любому луку, который заряжается обычными или сглаженными стрелами.

Darkest Night SK (тьма HSK): событие «Тьма» убрано из списка возможных событий. Все три его варианта - пассивная, надвигающаяся и обычная тьма - рассказчик больше не выбирает, поэтому карта не темнеет и тени на неё не приходят. «Неестественная тьма» из Anomaly - событие другого рода, оно остаётся.

Combat Extended: снаряды с воздушным подрывом (Airburst) - 155-мм гаубичный и 81/120-мм миномётные - снова бьют по земле под собой: взрыватель срабатывает на 2.5 клетки высоты (4.4 м, выше стен), осколки идут конусом вниз и накрывают как центр, так и округу, а не уносятся поверх всех за карту.

Кассетный 155-мм снаряд (Combat Extended + Core SK): подрывается в пяти клетках над целью и разбрасывает 26 суббоеприпасов вниз, поэтому накрывается земля под точкой подрыва, а не кольцо вокруг неё. Крафтится на станке с тем же рецептом, что и авиабурст, встречается в луте и в торговле. Звук выстрела, петля полёта и звук прилёта - от обычного 155-мм снаряда, свой звук только у взрыва.

Усыпляющий 155-мм снаряд (Combat Extended + Core SK): подрыв накрывает область шести клеток и сразу валит всех в ней спать примерно на двенадцать часов - тем же оглушением, что дают дубина работорговца и тупые стрелы, без ран, крови и смертей. Газ не действует на тех, у кого показатель VacuumResistance выше 0.5: это любой вакуумный шлем (сам по себе даёт 0.65–0.69), полный скафандр и ген «не дышит»; без шлема и в обычном головном уборе газ действует. Не крафтится и в луте не попадается: его возят только торговцы оружием и экзотикой индустриального уровня и выше, около 100 серебра за снаряд.

Добывающие установки Core SK (обычная и продвинутая): в их панели появился выбор, что добывать - минералы под собой, как раньше, или обычный песок (по 200 за шаг - вчетверо больше, чем даёт буровая установка). Они же больше не провоцируют нашествия насекомых рядом с собой: событие «слишком глубокая буровая» их не выбирает, и насекомые приходят только к буровой установке, за которой работает поселенец.

Шаттл Odyssey (пассажирский шаттл): к нему добавлены другие облики - XVB-02 «Вертибёрд», XVH-01 «Вертихок» и Zetatech Atlus из Trauma Team. Картинки взяты из модов Vertibird Transport и Trauma Team Missions и лежат здесь же, поэтому сами моды не нужны. Кнопка «Облик шаттла» на постройке переключает вид и запоминается вместе с шаттлом; габарит, цена, исследование, топливо, груз и полёт остаются ванильными, а картинки уменьшены до ванильных 3x5 без растяжения.

Кондиционеры HSK: после исследования «Управление температурой V» (верхняя ступень температуры в Core SK) любой кондиционер - ванильный, малый, холодный камень и промышленный - греет не хуже, чем охлаждает. Выставьте целевую температуру выше комнатной, и устройство начнёт обогревать, выбрасывая холод наружу; мощность, расход энергии и сторона выхлопа остаются прежними. Об этом же дописано в описании исследования.

Имперская кибернетическая клиника (Royalty): привилегия вызывает медицинский челнок, и он именно прилетает - снижается на площадку с той же анимацией и тем же звуком, что и имперский шаттл, а после посадки пациента так же уходит вверх, вместо того чтобы появляться и исчезать мгновенно. Окраска у челнока сразу «травма тим» (Zetatech Atlus из Trauma Team), а не имперский серый; сам мод Trauma Team Missions для этого не нужен.

Все функции отключаются в Настройки - Настройки модов - TwaiKs; там же Hardcore mode и Lord have mercy (Господи помилуй) для случайных наград. Включать мод в середине игры безопасно, выключать функции, добавляющие дефы, - только на новом сейве.

TwaiKs is a set of patches for HMC Nobility Expanded and Vile's Wood You Please: grouped picker-based permits with revised numbers, harder-to-get turrets, a new armor set, a sanguophage secret society with an approval scale, a sacrifice ritual, a village quest and three privileges, plus willowgill wood and a 1:1 plywood recipe. Vile's Materials Science's refineries are renamed in Russian after what they actually give, and its high-modulus fibers cost the same chemfuel per unit as the base chemicals of the same refinery family - 20 fibers per 50 chemfuel instead of 2 per 120. Three standalone fixes need no extra mods: mass graves keep bodies from rotting, night grass can be cut for hay, and the Combat Extended airburst shells (155mm / 81mm / 120mm) burst low and cover the ground under themselves instead of throwing their shards over it. A 155mm cluster shell is added as well: it bursts above the target and scatters bomblets over the ground beneath it, is craftable with the airburst recipe and shows up in loot and trade. A 155mm sleeping-gas shell puts everyone in a six-cell area to sleep for about twelve hours at once with the same non-lethal knockout the club and the blunt arrows use - no wounds, no bleeding, no deaths - and it skips pawns with VacuumResistance above 0.5, that is anyone in a vacuum helmet (0.65-0.69), a full suit or with the breathless gene (bare-headed pawns and ordinary headgear still breathe the gas); it is never crafted and never found in loot: only weapon and exotic goods traders of Industrial tech level and above stock it, at about 100 silver a shell. The Core SK mine extractors (the regular and the advanced one) gain a switch in their gizmo bar - the ore under them, or plain sand in bigger portions than a deep drill gives (200 per step instead of 50) - and stop provoking insect infestations around themselves. The darkness event of Darkest Night SK (bundled with Hardcore SK) is taken out of the incident pool, so the map no longer goes dark and no shadows spawn; the Anomaly darkness is a different event and stays. After the top temperature research (Temperature control V) every air conditioner also heats: set the target above the room temperature and it works as a heater, dumping its cold exhaust outside. The Odyssey passenger shuttle gains three alternative looks - the XVB-02 Vertibird, the XVH-01 Vertihawk and the Zetatech Atlus of Trauma Team - and the artwork of both source mods (Vertibird Transport and Trauma Team Missions) is bundled in, so neither mod is needed: one button on the shuttle switches the look and the choice is saved with the shuttle, while its footprint, cost, research, fuel, cargo and launch stay vanilla and the art is scaled to the vanilla 3x5 box without stretching. Every feature has its own switch in Options - Mod options - TwaiKs. The imperial cybernetic clinic's medical shuttle is painted in the Trauma Team look and flies in and out with the vanilla shuttle animation instead of popping in and out, and neither the Trauma Team Missions mod nor Odyssey is needed for it.

Non-lethal early weapons: the slaver's club and blunt arrows. Both are craftable from the start - the crafting spot and the smithies, no research - and can never kill anyone: no wounds, no bleeding, no destroyed body parts, they only stun. Two or three club hits, or three blunt arrows from any bow, put a pawn down for a few hours, and then it wakes up on its own; a prisoner caught with such an arrow stays alive, does not bleed out and is not crippled. The blunt arrows are Combat Extended ammo and fit any bow that loads ordinary or streamlined arrows.

https://github.com/twayshy/TwaiKs

Harmony is required.</description>
    <packageId>twai.tweaks</packageId>
    <modDependencies>
        <li>
            <packageId>brrainz.harmony</packageId>
            <displayName>Harmony</displayName>
            <steamWorkshopUrl>steam://url/CommunityFilePage/2009463077</steamWorkshopUrl>
            <downloadUrl>https://github.com/pardeike/HarmonyRimWorld/releases/latest</downloadUrl>
        </li>
    </modDependencies>
    <loadAfter>
        <li>Ludeon.RimWorld</li>
        <li>Ludeon.RimWorld.Royalty</li>
        <li>Ludeon.RimWorld.Odyssey</li>
        <li>skyarkhangel.HSK</li>
        <li>skyarkhangel.darkestnight</li>
        <li>ViTech.HCSKWood</li>
        <li>vitech.materialsscience</li>
        <li>Dubwise.Rimefeller</li>
        <li>pacas.nobility.expanded</li>
        <li>oskarpotocki.vfe.empire</li>
    </loadAfter>
</ModMetaData>
"""

LOADFOLDER_ENTRIES = """        <li>/</li>
        <li IfModActive="Ludeon.RimWorld.Odyssey">Features/ShuttleSkins</li>
        <li IfModActive="Ludeon.RimWorld.Odyssey">Features/Nightgrass</li>
        <li IfModActiveAll="Ludeon.RimWorld.Odyssey,ViTech.HCSKWood">Features/Willowgill</li>
        <li IfModActive="ViTech.HCSKWood">Features/RivenPlywood</li>
        <li IfModActiveAll="vitech.materialsscience,Dubwise.Rimefeller">Features/VilePetrochemical</li>
        <li IfModActive="CETeam.CombatExtended">Features/CEAirburst</li>
        <li IfModActiveAll="CETeam.CombatExtended,skyarkhangel.HSK">Features/CECluster</li>
        <li IfModActiveAll="CETeam.CombatExtended,skyarkhangel.HSK">Features/CEKnockoutShell</li>
        <li IfModActive="CETeam.CombatExtended">Features/NonLethalCE</li>
        <li IfModActive="skyarkhangel.HSK">Features/MassGrave</li>
        <li IfModActive="skyarkhangel.HSK">Features/MineSand</li>
        <li IfModActive="skyarkhangel.HSK">Features/MineInfestation</li>
        <li IfModActive="skyarkhangel.HSK">Features/CoolerThermostat</li>
        <li IfModActive="skyarkhangel.darkestnight">Features/NoDarkness</li>
        <li>Features/NonLethal</li>
        <li IfModActiveAll="notfood.seedsplease,ludeon.rimworld.ideology">Features/NobilityExpanded/SeedsPleaseIdeology</li>
        <li IfModActiveAll="notfood.seedsplease,arpomo6.hmc.biomes">Features/NobilityExpanded/SeedsPleaseBiomes</li>
        <li IfModActive="notfood.seedsplease">Features/NobilityExpanded/SeedsPlease</li>
        <li IfModActiveAll="Ludeon.RimWorld.Biotech,Ludeon.RimWorld.Ideology">Features/NobilityExpanded/Ideology</li>
        <li IfModActive="Ludeon.RimWorld.Biotech">Features/NobilityExpanded/Biotech</li>
        <li IfModActive="oskarpotocki.vfe.empire">Features/NobilityExpanded/VanillaFactionExpandedEmpire</li>
        <li IfModActiveAll="pacas.nobility.expanded,ludeon.rimworld.royalty">Features/NobilityExpanded</li>
"""

LOADFOLDERS = ('<?xml version="1.0" encoding="utf-8" ?>\n'
               '<!--\n'
               '  RimWorld reverses this list, so the last entry is applied first:\n'
               '  NobilityExpanded (defs) -> Biotech/SeedsPlease/... (patches that extend them)\n'
               '  -> MassGrave (Core SK, assembly only) -> MineSand (Core SK: sand for the\n'
               '  extractors) -> MineInfestation (Core SK: no bugs from the extractors)\n'
               '  -> CoolerThermostat (Core SK, assembly only: heating coolers after\n'
               '  Temperature control V) -> NoDarkness (Darkest Night SK of HSK: no\n'
               '  darkness incident)\n'
               '  -> NonLethal (the slaver\'s club and the knockout damage type; vanilla only)\n'
               '  -> NonLethalCE (Combat Extended: blunt arrows, arrow ammo sets, CE melee\n'
               '  verb and armor penetration for the club)\n'
               '  -> CEAirburst (Combat Extended)\n'
               '  -> CECluster (Combat Extended; its recipe also needs Core SK)\n'
               '  -> CEKnockoutShell (the same two mods: a 155mm sleeping-gas shell)\n'
               '  -> RivenPlywood\n'
               '  and Vile\'s Materials Science\' refineries -> Willowgill (Vile\'s Wood You\n'
               '  Please) -> Nightgrass (Odyssey) -> ShuttleSkins\n'
               '  (Odyssey: three alternative looks of the passenger shuttle) -> "/".\n'
               '  A folder that is not loaded is not enumerated at all, so a missing base mod\n'
               '  disables the whole feature without a single error.\n'
               '-->\n'
               '<loadFolders>\n'
               "    <v1.7>\n" + LOADFOLDER_ENTRIES + "    </v1.7>\n"
               "</loadFolders>\n")


def write_core_keyed():
    for lang, entries in CORE_KEYS.items():
        lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", ""]
        for key, value in entries:
            lines.append("    <%s>%s</%s>" % (key, value, key))
        lines += ["", "</LanguageData>"]
        write(OUT + r"\Languages\%s\Keyed\TwaiKs.xml" % lang, "\n".join(lines))


def write_ru_definjected():
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", ""]
    for name in PERMIT_TEXT:
        _, _, label_ru, desc_ru = PERMIT_TEXT[name]
        lines.append("    <%s.label>%s</%s.label>" % (name, label_ru, name))
        lines.append("    <%s.description>%s</%s.description>" % (name, desc_ru, name))
        lines.append("")
    lines.append("</LanguageData>")
    write(OUT + r"\Features\NobilityExpanded\Languages\Russian\DefInjected"
                r"\RoyalTitlePermitDef\Rebalanced.xml", "\n".join(lines))


def write_ru_thing_definjected():
    """Russian labels/descriptions of our spawn-only buildings."""
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", ""]
    for def_name, text in ((AUTODOC_BUILDING, AUTODOC_BUILDING_TEXT),
                            (CYBER_CLINIC_SHUTTLE, CYBER_CLINIC_BUILDING_TEXT)):
        _, _, label_ru, desc_ru = text
        lines.append("    <%s.label>%s</%s.label>" % (def_name, esc(label_ru), def_name))
        lines.append("    <%s.description>%s</%s.description>" % (def_name, esc(desc_ru), def_name))
        lines.append("")
    lines.append("</LanguageData>")
    write(OUT + r"\Features\NobilityExpanded\Languages\Russian\DefInjected"
                r"\ThingDef\TwaiKs.xml", "\n".join(lines))


def write_ru_hediff_definjected():
    """Russian labels/descriptions of both thrall hypnoses.

    The file sits inside the Biotech-gated folder, so without Biotech neither the
    hediff defs nor their translations are ever loaded.
    """
    thrall_label, thrall_desc = THRALL_HEDIFF_TEXT[2], THRALL_HEDIFF_TEXT[3]
    hyp_label, hyp_desc = HYPNOSIS_HEDIFF_TEXT[2], HYPNOSIS_HEDIFF_TEXT[3]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", ""]
    lines.append("    <%s.label>%s</%s.label>" % (THRALL_HEDIFF, esc(thrall_label), THRALL_HEDIFF))
    lines.append("    <%s.description>%s</%s.description>" % (THRALL_HEDIFF, esc(thrall_desc), THRALL_HEDIFF))
    lines.append("")
    lines.append("    <%s.label>%s</%s.label>" % (HYPNOSIS_HEDIFF, esc(hyp_label), HYPNOSIS_HEDIFF))
    lines.append("    <%s.description>%s</%s.description>" % (HYPNOSIS_HEDIFF, esc(hyp_desc), HYPNOSIS_HEDIFF))
    for index, stage_label in enumerate(HYPNOSIS_STAGE_LABELS_RU):
        lines.append("    <%s.stages.%d.label>%s</%s.stages.%d.label>"
                     % (HYPNOSIS_HEDIFF, index, esc(stage_label), HYPNOSIS_HEDIFF, index))
    lines += ["", "</LanguageData>"]
    write(OUT + r"\Features\NobilityExpanded\Biotech\Languages\Russian\DefInjected"
                r"\HediffDef\TwaiKs.xml", "\n".join(lines))


def write_ru_thought_definjected():
    """Russian label/description of the combat hypnosis mood thought."""
    label_ru, desc_ru = HYPNOSIS_THOUGHT_TEXT[2], HYPNOSIS_THOUGHT_TEXT[3]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", ""]
    lines.append("    <%s.label>%s</%s.label>" % (HYPNOSIS_THOUGHT, esc(label_ru), HYPNOSIS_THOUGHT))
    lines.append("    <%s.description>%s</%s.description>" % (HYPNOSIS_THOUGHT, esc(desc_ru), HYPNOSIS_THOUGHT))
    lines.append("    <%s.stages.0.label>%s</%s.stages.0.label>"
                 % (HYPNOSIS_THOUGHT, esc(label_ru), HYPNOSIS_THOUGHT))
    lines.append("    <%s.stages.0.description>%s</%s.stages.0.description>"
                 % (HYPNOSIS_THOUGHT, esc(desc_ru), HYPNOSIS_THOUGHT))
    lines += ["", "</LanguageData>"]
    write(OUT + r"\Features\NobilityExpanded\Biotech\Languages\Russian\DefInjected"
                r"\ThoughtDef\TwaiKs.xml", "\n".join(lines))


def write_ru_rank_definjected():
    """Russian labels and descriptions of the approval scale ranks."""
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", ""]
    for def_name, _, label_ru, _, desc_ru, _, _ in SANGUOPHAGE_RANKS:
        lines.append("    <%s.label>%s</%s.label>" % (def_name, esc(label_ru), def_name))
        lines.append("    <%s.description>%s</%s.description>"
                     % (def_name, esc(desc_ru), def_name))
        lines.append("")
    lines.append("</LanguageData>")
    write(OUT + r"\Features\NobilityExpanded\Biotech\Languages\Russian\DefInjected"
                r"\SanguophageRankDef\TwaiKs.xml", "\n".join(lines))


def write_ru_main_button_definjected():
    """Russian label and tooltip of the bottom-bar button."""
    button = SANGUOPHAGE_MAIN_BUTTON
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<LanguageData>",
        "    <%s.label>%s</%s.label>" % (button["defName"], esc(button["label_ru"]),
                                        button["defName"]),
        "    <%s.description>%s</%s.description>" % (button["defName"],
                                                   esc(button["description_ru"]),
                                                   button["defName"]),
        "</LanguageData>",
    ]
    write(OUT + r"\Features\NobilityExpanded\Biotech\Languages\Russian\DefInjected"
                r"\MainButtonDef\TwaiKs.xml", "\n".join(lines))


def write_ru_ritual_definjected():
    """Russian text of the sanguophage sacrifice (Ideology sub-folder)."""
    ritual = SANGUOPHAGE_RITUAL
    base = OUT + r"\Features\NobilityExpanded\Ideology\Languages\Russian\DefInjected"
    write(base + r"\RitualBehaviorDef\TwaiKs.xml", "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<LanguageData>",
        "    <%s.label>жертвоприношение сангвофагов</%s.label>"
        % (ritual["behavior"], ritual["behavior"]),
        "    <%s.letterTitle>Жертвоприношение сангвофагов</%s.letterTitle>"
        % (ritual["behavior"], ritual["behavior"]),
        "    <%s.letterText>Круг собирается вокруг пленника. {ORGANIZER_labelShort} "
        "произносит старые слова, и кровь, которая следует за ними, проливается не "
        "для богов и не для Империи — это дар тем, кто никогда не спит.</%s.letterText>"
        % (ritual["behavior"], ritual["behavior"]),
        "</LanguageData>",
    ]))
    write(base + r"\RitualOutcomeEffectDef\TwaiKs.xml", "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<LanguageData>",
        "    <%s.description>Кровь питает не только идеологию: тайные сангвофаги "
        "тоже её считают. В зависимости от качества ритуала колония получает от 8 "
        "до 20 очков их одобрения.</%s.description>"
        % (ritual["outcome"], ritual["outcome"]),
        "</LanguageData>",
    ]))
    write(base + r"\RitualPatternDef\TwaiKs.xml", "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<LanguageData>",
        "    <%s.shortDescOverride>жертвоприношение сангвофагов</%s.shortDescOverride>"
        % (ritual["pattern"], ritual["pattern"]),
        "    <%s.descOverride>Пленника приносят в жертву тайному кругу. Сангвофаги "
        "принимают кровь как знак верности и платят одобрением.</%s.descOverride>"
        % (ritual["pattern"], ritual["pattern"]),
        "</LanguageData>",
    ]))
    write(base + r"\PreceptDef\TwaiKs.xml", "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<LanguageData>",
        "    <%s.label>жертвоприношение сангвофагов</%s.label>"
        % (ritual["precept"], ritual["precept"]),
        "    <%s.description>Пленника приносят в жертву тайному кругу. Сангвофаги "
        "принимают кровь как знак верности и платят одобрением.</%s.description>"
        % (ritual["precept"], ritual["precept"]),
        "</LanguageData>",
    ]))


def write_ru_village_definjected():
    """Russian text of the village faction and its site part."""
    base = OUT + r"\Features\NobilityExpanded\Languages\Russian\DefInjected"
    write(base + r"\FactionDef\TwaiKs.xml", "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<LanguageData>",
        "    <%s.label>одинокие дикари</%s.label>" % (VILLAGE_FACTION, VILLAGE_FACTION),
        "    <%s.description>Несколько дикарей, поселившихся вдали от любого племени. "
        "Они ничего не должны ни Империи, ни соседям — именно поэтому сангвофаги "
        "указывают на них.</%s.description>" % (VILLAGE_FACTION, VILLAGE_FACTION),
        "</LanguageData>",
    ]))
    write(base + r"\SitePartDef\TwaiKs.xml", "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<LanguageData>",
        "    <%s.label>одинокая деревня</%s.label>" % (VILLAGE_SITE, VILLAGE_SITE),
        "    <%s.description>Деревня дикарей, которые никому не подчиняются. "
        "Сангвофаги хотят, чтобы её не стало.</%s.description>" % (VILLAGE_SITE, VILLAGE_SITE),
        "    <%s.arrivedLetter>Одинокая деревня людей, не принадлежащих ни одной "
        "фракции. Сангвофаги ждут.</%s.arrivedLetter>" % (VILLAGE_SITE, VILLAGE_SITE),
        "</LanguageData>",
    ]))

def write_cluster_ru_definjected():
    """Russian texts of the cluster shell; they live in the gated feature folder."""
    thing = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", ""]
    for def_name, label, description in (
            (CLUSTER_AMMO, "выстрел гаубичный 155 мм (кассетный)",
             "Кассетный 155-мм гаубичный боеприпас: подрывается над целью и "
             "разбрасывает суббоеприпасы по земле под собой и вокруг."),
            (CLUSTER_PROJECTILE, "снаряд 155 мм (кассетный)", None),
            (CLUSTER_BOMBLET, "суббоеприпас", None)):
        thing.append("    <%s.label>%s</%s.label>" % (def_name, label, def_name))
        if description:
            thing.append("    <%s.description>%s</%s.description>"
                         % (def_name, description, def_name))
        thing.append("")
    thing.append("</LanguageData>")
    write(OUT + r"\Features\CECluster\Languages\Russian\DefInjected"
                r"\ThingDef\TwaiKs.xml", "\n".join(thing))

    recipe = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", "",
              "    <%s.label>сделать 155-мм кассетные снаряды x1</%s.label>"
              % (CLUSTER_RECIPE, CLUSTER_RECIPE),
              "    <%s.description>Снарядить 155-мм кассетный гаубичный выстрел.</%s.description>"
              % (CLUSTER_RECIPE, CLUSTER_RECIPE),
              "    <%s.jobString>Снаряжение 155-мм кассетных снарядов.</%s.jobString>"
              % (CLUSTER_RECIPE, CLUSTER_RECIPE),
              "", "</LanguageData>"]
    write(OUT + r"\Features\CECluster\Languages\Russian\DefInjected"
                r"\RecipeDef\TwaiKs.xml", "\n".join(recipe))

    category = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", "",
                "    <%s.label>кассетный</%s.label>" % (CLUSTER_AMMO_CLASS, CLUSTER_AMMO_CLASS),
                "    <%s.labelShort>Кассетный</%s.labelShort>"
                % (CLUSTER_AMMO_CLASS, CLUSTER_AMMO_CLASS),
                "    <%s.description>Разбрасывает суббоеприпасы по земле под точкой "
                "подрыва, а не полагается на точку попадания.</%s.description>"
                % (CLUSTER_AMMO_CLASS, CLUSTER_AMMO_CLASS),
                "", "</LanguageData>"]
    write(OUT + r"\Features\CECluster\Languages\Russian\DefInjected"
                r"\AmmoCategoryDef\TwaiKs.xml", "\n".join(category))


def write_knockout_ru_definjected():
    """Russian texts of the sleeping-gas shell; they live in the gated feature folder."""
    root = OUT + r"\Features\CEKnockoutShell\Languages\Russian\DefInjected"
    thing = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", "",
             "    <%s.label>выстрел гаубичный 155 мм (усыпляющий)</%s.label>"
             % (KNOCKOUT_AMMO, KNOCKOUT_AMMO),
             "    <%s.description>155-мм гаубичный боеприпас со снотворным газом: подрыв "
             "усыпляет всех в области шести клеток примерно на двенадцать часов. Газ не "
             "пропускает вакуумный шлем (VacuumResistance выше 0.5). В мастерской не "
             "делается — его возят только торговцы оружием и экзотикой.</%s.description>"
             % (KNOCKOUT_AMMO, KNOCKOUT_AMMO),
             "",
             "    <%s.label>снаряд 155 мм (усыпляющий)</%s.label>"
             % (KNOCKOUT_PROJECTILE, KNOCKOUT_PROJECTILE),
             "", "</LanguageData>"]
    write(root + r"\ThingDef\TwaiKs.xml", "\n".join(thing))

    category = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", "",
                "    <%s.label>усыпляющий газ</%s.label>"
                % (KNOCKOUT_AMMO_CLASS, KNOCKOUT_AMMO_CLASS),
                "    <%s.labelShort>Усыпляющий</%s.labelShort>"
                % (KNOCKOUT_AMMO_CLASS, KNOCKOUT_AMMO_CLASS),
                "    <%s.description>Газовый боеприпас: не ранит, а усыпляет всё под точкой "
                "подрыва.</%s.description>" % (KNOCKOUT_AMMO_CLASS, KNOCKOUT_AMMO_CLASS),
                "", "</LanguageData>"]
    write(root + r"\AmmoCategoryDef\TwaiKs.xml", "\n".join(category))

    damage = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", "",
              "    <%s.label>усыпляющий газ</%s.label>" % (KNOCKOUT_DAMAGE, KNOCKOUT_DAMAGE),
              "", "</LanguageData>"]
    write(root + r"\DamageDef\TwaiKs.xml", "\n".join(damage))


def write_ru_vile_refiners_definjected():
    """Russian names of the eight refineries Vile's Materials Science rewrites.

    That mod replaces the label and the description of every Rimefeller refinery
    (ethylene, coke, butadiene, xylene, benzene, propylene, polymer fibers,
    high-modulus fibers), but the Russian texts of Rimefeller still describe the
    old products - "переработчик напалма", "переработчик нейтроамина" and so on.
    DefInjected of a mod that loads later wins, so the file lives here, in the
    gated folder, and follows the vanilla naming scheme: the blueprints and the
    frames get the same label with the usual "(проект)" / "(постройка)" tail.
    """
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", ""]
    for def_name, label, desc in VILE_REFINERY_RU:
        lines.append("    <%s.label>%s</%s.label>" % (def_name, esc(label), def_name))
        lines.append("    <%s.description>%s</%s.description>"
                     % (def_name, esc(desc), def_name))
        for suffix, tail in (("_Blueprint", " (проект)"),
                             ("_Blueprint_Install", " (проект)"),
                             ("_Frame", " (постройка)")):
            lines.append("    <%s%s.label>%s%s</%s%s.label>"
                         % (def_name, suffix, esc(label), esc(tail), def_name, suffix))
            if suffix == "_Frame":
                lines.append("    <%s%s.description>%s</%s%s.description>"
                             % (def_name, suffix, esc(desc), def_name, suffix))
        lines.append("")
    lines.append("</LanguageData>")
    write(OUT + "\\" + VILE_PETRO_ROOT.replace("/", "\\")
                + r"\Languages\Russian\DefInjected\ThingDef\Refiners.xml",
          "\n".join(lines))


def copy_cyber_shuttle_art():
    """Copies the Trauma Team view the clinic's shuttle is painted with.

    The source is the same PNG the passenger shuttle uses as its "Trauma Team"
    skin, but the nobility feature must not depend on Odyssey, where those skins
    live, so the file is copied into the feature folder and the defs point there.
    The east view is 640x384 - the 5:3 of the clinic's 5x3 pad - so it is taken
    as is and drawn at drawSize (5,3).
    """
    source_dir, name = CYBER_CLINIC_TEXTURE_SOURCE
    src = os.path.join(_HERE, SHUTTLE_SKIN_SOURCE, source_dir, name)
    if not os.path.isfile(src):
        raise SystemExit("cyber clinic shuttle art is missing: " + src)
    dst = os.path.join(OUT, CYBER_CLINIC_TEXTURE_ROOT.replace("/", "\\"),
                       CYBER_CLINIC_TEXTURE_FILE)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    print("cyber clinic: shuttle art copied (%s)" % CYBER_CLINIC_TEXTURE_PATH)


def copy_shuttle_skin_art():
    """Copies the three skins' PNGs into the gated folder.

    The art is not generated, it is taken as is from the two source mods and kept
    in Tools/skins (Tools is never deployed, so the game only ever sees the copy
    inside Features/ShuttleSkins/Textures). The names must stay as they are:
    Graphic_Multi looks for <texPath>_north/_east/_south/_west and for the paint
    mask right after the rotation suffix (_northm and so on). The vertibird mod
    ships no _west (the game mirrors the east one) and no masks at all, so its
    masks are red silhouettes made from the art's alpha, the way the DLC masks
    look; the trauma team shuttle comes with its own masks.
    """
    source = os.path.join(_HERE, SHUTTLE_SKIN_SOURCE)
    target = os.path.join(OUT, SHUTTLE_SKIN_ROOT.replace("/", "\\"), "Textures",
                          SHUTTLE_SKIN_TEX_ROOT.replace("/", "\\"))
    copied = 0
    # Both aircraft of the vertibird mod sit in one source folder, so the files are
    # picked one by one: <texture>_<rotation>.png plus its _m mask, when the source
    # mod ships one (the vertibird mod does not).
    for (_def_name, folder, source_dir, texture, _en, _ru,
         _draw_size, _shadow) in SHUTTLE_SKINS:
        src = os.path.join(source, source_dir)
        dst = os.path.join(target, folder)
        if not os.path.isdir(src):
            raise SystemExit("shuttle skin art is missing: " + src)
        os.makedirs(dst, exist_ok=True)
        for rotation in ("north", "south", "east", "west"):
            for suffix in ("", "m"):
                name = "%s_%s%s.png" % (texture, rotation, suffix)
                path = os.path.join(src, name)
                if not os.path.isfile(path):
                    continue
                shutil.copyfile(path, os.path.join(dst, name))
                copied += 1
    print("shuttle skins: %d textures copied (feature %s)"
          % (copied, SHUTTLE_SKIN_FEATURE_ID))


def write_shuttle_skin_texts():
    """Gizmo strings in both languages and the Russian style labels.

    Both live in the gated feature folder, like the cluster shell texts: without
    Odyssey the folder is not loaded, so these files are not either.
    """
    root = OUT + "\\" + SHUTTLE_SKIN_ROOT.replace("/", "\\")
    for lang, entries in SHUTTLE_SKIN_KEYS.items():
        lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", ""]
        for key, value in entries:
            lines.append("    <%s>%s</%s>" % (key, value, key))
        lines.append("</LanguageData>")
        write(root + r"\Languages\%s\Keyed" % lang + r"\TwaiKsShuttleSkins.xml",
              "\n".join(lines))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", ""]
    for (def_name, _folder, _source, _texture, _en, ru_label,
         _draw_size, _shadow) in SHUTTLE_SKINS:
        lines.append("    <%s.label>%s</%s.label>" % (def_name, ru_label, def_name))
        lines.append("")
    lines.append("</LanguageData>")
    write(root + r"\Languages\Russian\DefInjected\ThingStyleDef\TwaiKs.xml",
          "\n".join(lines))

    category = ['<?xml version="1.0" encoding="UTF-8"?>', "<LanguageData>", "",
                "    <%s.label>%s</%s.label>"
                % (SHUTTLE_SKIN_CATEGORY, SHUTTLE_SKIN_CATEGORY_RU, SHUTTLE_SKIN_CATEGORY),
                "", "</LanguageData>"]
    write(root + r"\Languages\Russian\DefInjected\StyleCategoryDef\TwaiKs.xml",
          "\n".join(category))


def clean():
    for rel in STALE:
        full = OUT + rel
        if os.path.isdir(full):
            shutil.rmtree(full)


def set_blocks(pairs):
    blocks = []
    for thing, count in pairs:
        blocks.extend(render_set(seed_set(thing, count), 0).split("\n"))
    return blocks


def main():
    apparel = parse_apparel()
    baby = parse_set_file(BABY_SRC)
    ranged = parse_permit_items()
    ultra = parse_armor_requirements()
    turrets = parse_permits(TURRET_SRC)
    ammo = parse_permits(AMMO_SRC)
    colonists = parse_permits(COLONIST_SRC)
    animals = parse_permits(ANIMAL_SRC)
    resources = parse_permits(RESOURCE_SRC)
    melee = parse_permits(MELEE_SRC)
    biotech = parse_permits(BIOTECH_SRC)

    def values(permit, cd=None, cost=None, favor=None):
        """Requirements of a base permit; missing fields fall back to parent defaults."""
        return (permit["minTitle"], cost or permit["cost"] or "1",
                cd or permit["cooldown"] or "45", favor or permit["favor"] or "0")
    seeds_base = parse_seeds(SEEDS_SRC)
    seeds_biomes = parse_seeds(SEEDS_BIOMES)
    seeds_ideology = parse_seeds(SEEDS_IDEOLOGY)

    clean()

    # The assembly centres every option on the 526 px panel, so only the row
    # separates the cards; a shared row would stack them on top of each other.
    layout = {"ApparelBasicSetDrop": (0, 1), "ApparelAdvancedSetDrop": (0, 2),
              "ApparelEliteSetDrop": (0, 3)}

    apparel_ops = [remove_op(n) for n in OLD_APPAREL]
    for name in ("ApparelBasicSetDrop", "ApparelAdvancedSetDrop", "ApparelEliteSetDrop"):
        p = apparel[name]
        column, row = layout[name]
        apparel_ops.append(add_def_op(permit_lines(
            name, "Apparel", column, row, p["minTitle"], p["cost"], p["cooldown"],
            p["favor"], p["sets"] + EXTRA_APPAREL.get(name, []))))
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\00_Nobility.xml",
               "Twelve apparel permits + two headers -> three grouped permits",
               apparel_ops)

    ranged_ops = [remove_op(n) for n in OLD_RANGED]
    row = 1
    for name in ("RangedEntertainmentDrop", "RangedHuntingDrop",
                 "RangedWarDrop", "RangedFuturisticDrop"):
        title, cost, cooldown, favor, sources, picked, excluded, contains = RANGED_GROUPS[name]
        items = []
        for source in sources:
            items.extend(ranged.get(source, []))
        for source, thing in picked:
            items.extend(i for i in ranged.get(source, []) if i.get("thing") == thing)
        if excluded:
            items = [i for i in items if i.get("thing") not in excluded]
        options = weapon_options(items)
        ranged_ops.append(add_def_op(permit_lines(
            name, "Ranged", 0, row, title, cost, cooldown, favor,
            options, contains_override=contains)))
        ranged[name] = {"sets": options}
        row += 1
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\10_Weapons.xml",
               "Twenty random ranged weapon permits -> four grouped permits, each handing out "
               "one weapon of its list at random",
               ranged_ops)

    # Armor category keeps its two-column layout (no centring patch there), so
    # the new pair goes right after ultra armor, in the Armor Sets group, and the
    # Accessories block below it is pushed down by one row. Every armor permit
    # of this family, ultra and balanced, now costs 4 permit points.
    armor_ops = [
        replace_field_op("UltraArmorDrop", "permitPointCost", ARMOR_SET_COST),
        replace_field_op("UltraArmorDropPlus", "permitPointCost", ARMOR_SET_COST),
        add_def_op(plain_permit_lines(
            "BalancedArmorDrop", "Armor", 0, 6,
            ultra["UltraArmorDrop"]["minTitle"], ARMOR_SET_COST,
            ultra["UltraArmorDrop"]["cooldown"], ultra["UltraArmorDrop"]["favor"],
            BALANCED_ARMOR["BalancedArmorDrop"])),
        add_def_op(plain_permit_lines(
            "BalancedArmorDropPlus", "Armor", 1, 6,
            ultra["UltraArmorDropPlus"]["minTitle"], ARMOR_SET_COST,
            ultra["UltraArmorDropPlus"]["cooldown"], ultra["UltraArmorDropPlus"]["favor"],
            BALANCED_ARMOR["BalancedArmorDropPlus"], prerequisite="BalancedArmorDrop")),
        move_row_op("AccessoriesPermitSmallTitle", 7),
        move_row_op("SoldierAccessoriesAltDrop", 8),
        move_row_op("SoldierAccessoriesDrop", 8),
        move_row_op("ShieldBeltDrop", 9),
        # Extra belts come from Defs_OnDemand and are only present with the
        # advanced shield belts mod, so their rows are patched conditionally.
        move_row_op("ShieldHeavyBeltDrop", 10, conditional=True),
        move_row_op("ShieldRangedBeltDrop", 11, conditional=True),
        move_row_op("ShieldQRBeltDrop", 11, conditional=True),
    ]
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\20_BalancedArmor.xml",
               "Balanced armor and balanced armor + added to the Armor sets category",
               armor_ops)

    # VFE Empire raises the ultra armor titles; the balanced pair follows it.
    vfe_ops = []
    for name, title in (("BalancedArmorDrop", VFE_ULTRA_TITLES["UltraArmorDrop"]),
                        ("BalancedArmorDropPlus", VFE_ULTRA_TITLES["UltraArmorDropPlus"])):
        pad = " " * 12
        vfe_ops.append([
            pad + '<li Class="PatchOperationReplace">',
            pad + '    <xpath>Defs/RoyalTitlePermitDef[defName="%s"]/minTitle</xpath>' % name,
            pad + "    <value>",
            pad + "        <minTitle>%s</minTitle>" % title,
            pad + "    </value>",
            pad + "</li>",
        ])
    write_gate(OUT + r"\Features\NobilityExpanded\VanillaFactionExpandedEmpire"
                    r"\Patches\30_BalancedArmorTitles.xml",
               "VFE Empire raises ultra armor titles; keep balanced armor in line",
               vfe_ops)

    # ---- Turrets: subcategories dropped, everything merged into five pickers.
    # Every turret permit hands out one random engine from its list (damaged or
    # not, the settings cannot change that), the anti-tank pair (Javelin and
    # TOW) is gone and standard turrets cost 2 points.
    turret_headers = [n for n, p in turrets.items()
                      if p["category"] == "Turrets" and p["type"] != "Permit"]
    turret_old = [n for n, p in turrets.items()
                  if p["category"] == "Turrets" and p["type"] == "Permit"]
    turret_groups = [
        ("TurretsMedievalSetDrop", 1, "BallistaDrop", None,
         ["BallistaDrop", "CatapultDrop"], "HMCTurretsMedievalContains", None),
        ("TurretsStandardSetDrop", 2, "MG2LightTurretDrop", None,
         ["MG1LightTurretDrop", "MG1HeavyTurretDrop", "MG2LightTurretDrop", "MG2HeavyTurretDrop",
          "AGS17TurretDrop", "AGS30TurretDrop"],
         "HMCTurretsStandardContains", "2"),
        ("TurretsArtillerySetDrop", 3, "A90MortarDrop", "45",
         ["A81MortarDrop", "A90MortarDrop", "A120MortarDrop", "A155MortarDrop", "MediumRKDrop"],
         "HMCTurretsArtilleryContains", None),
        ("TurretsAutoSetDrop", 4, "HeavyAutoTurretDrop", "45",
         ["LightAutoTurretDrop", "HeavyAutoTurretDrop", "BigLightAutoTurretDrop", "BigHeavyAutoTurretDrop"],
         "HMCTurretsAutoContains", None),
        ("TurretsAdvancedSetDrop", 5, "HeavyRKDrop", None,
         ["HeavyRKDrop", "HighTechLightAutoTurretDrop", "HighTechHeavyAutoTurretDrop"],
         "HMCTurretsAdvancedContains", None),
    ]
    turret_ops = [remove_op(n) for n in turret_headers + turret_old]
    turret_ops.append(add_def_op(header_lines("TurretsPermitTitle", "Turrets", 0, 0)))
    turret_ammo = {"Turret_Mortar": 25, "Turret_AGSThirty": 100, "Turret_AGLGrenadeLauncher": 100,
                   "NavalGunTurretGun": 120, "RLGun": 20}
    for def_name, row, source, cd, sources, contains, cost in turret_groups:
        title, cost, cooldown, favor = values(turrets[source], cd=cd, cost=cost)
        picks = drop_missing(merge_items(turrets, sources))
        for item in picks:
            if item["thing"] in turret_ammo:
                item["ammoCount"] = str(turret_ammo[item["thing"]])
        turret_ops.append(add_def_op(permit_lines(
            def_name, "Turrets", 0, row, title, cost, cooldown, favor,
            item_sets(picks), contains_override=contains)))
        print(def_name, "options:", len(picks))
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\30_Turrets.xml",
               "Manned and auto turrets merged into five picker permits", turret_ops)

    # ---- Ammunition: two subcategories and twelve permits -> four pickers
    ammo_headers = [n for n, p in ammo.items()
                    if p["category"] == "Ammunition" and p["type"] == "Category"]
    ammo_old = [n for n, p in ammo.items()
                if p["category"] == "Ammunition" and p["type"] == "Permit"]
    ammo_groups = [
        ("AmmoCivilianSetDrop", 1, "PistolAmmoDrop", None,
         ["PistolAmmoDrop", "ShotgunAmmoDrop"], "HMCAmmoCivilianContains"),
        ("AmmoMilitarySetDrop", 2, "MediumRifleAmmoDrop", None,
         ["SmallRifleAmmoDrop", "MediumRifleAmmoDrop", "BigRifleAmmoDrop", "GiantRifleAmmoDrop"],
         "HMCAmmoMilitaryContains"),
        ("AmmoExplosiveSetDrop", 3, "RocketsAmmoDrop", None,
         ["GrenadesAmmoDrop", "RocketsAmmoDrop", "FuelAmmoDrop", "ShellsAmmoDrop"],
         "HMCAmmoExplosiveContains"),
        ("AmmoAdvancedSetDrop", 4, "ChargedAmmoDrop", None,
         ["ChargedAmmoDrop", "EnergyAmmoDrop"], "HMCAmmoAdvancedContains"),
    ]
    ammo_ops = [remove_op(n) for n in ammo_headers + ammo_old]
    ammo_303 = ("Ammo_303British_FMJ", "Ammo_303British_AP", "Ammo_303British_HP")
    for def_name, row, source, cd, sources, contains in ammo_groups:
        title, cost, cooldown, favor = values(ammo[source], cd=cd)
        if def_name == "AmmoMilitarySetDrop":
            picks = drop_missing(merge_items(ammo, sources, max_count=True, exclude=ammo_303))
        else:
            picks = drop_missing(merge_items(ammo, sources, max_count=True))
        if def_name == "AmmoCivilianSetDrop":
            picks += [dict(item) for item in ammo["MediumRifleAmmoDrop"]["items"]
                      if item.get("thing") in ammo_303]
        ammo_ops.append(add_def_op(permit_lines(
            def_name, "Ammunition", 0, row, title, cost, cooldown, favor,
            item_sets(picks), contains_override=contains)))
        print(def_name, "options:", len(picks))
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\40_Ammunition.xml",
               "Twelve ammunition permits -> four picker permits", ammo_ops)

    # ---- Colonists: all twelve into one picker, highmate stays Biotech-only
    colonist_order = ["ColonistShootingDrop", "ColonistMeleeDrop", "ColonistConstructionDrop",
                      "ColonistMiningDrop", "ColonistCookingDrop", "ColonistPlantsDrop",
                      "ColonistAnimalsDrop", "ColonistCraftingDrop", "ColonistMedicineDrop",
                      "ColonistSocialDrop", "ColonistIntellectualDrop", "ColonistArtisticDrop"]
    colonist_old = [n for n, p in colonists.items()
                    if p["category"] == "Colonists" and p["type"] == "Permit"]
    colonist_pawns = drop_missing(merge_pawns(colonists, colonist_order), key="pawn")
    colonist_sets = pawn_sets(colonist_pawns, {p["pawn"]: p["pawn"] for p in colonist_pawns})
    colonist_ops = [remove_op(n) for n in colonist_old]
    colonist_ops.append(add_def_op(permit_lines(
        "ColonistsSetDrop", "Colonists", 0, 1, "Praetor", 2, 30, 10, colonist_sets,
        contains_override="HMCColonistsRegularContains", parent="DropAnimals")))
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\50_Colonists.xml",
               "Twelve colonist permits -> one picker permit", colonist_ops)
    print("ColonistsSetDrop options:", len(colonist_sets))

    highmate_old = [n for n, p in biotech.items()
                    if p["category"] == "Colonists" and p["type"] == "Permit"]
    highmate_sets = []
    for source, key in (("ColonistRomanceFemaleDrop", "HighmateFemale"),
                        ("ColonistRomanceMaleDrop", "HighmateMale")):
        for pawn in biotech[source]["pawns"]:
            highmate_sets.append({"key": key, "pawn": pawn})
    write_gate(OUT + r"\Features\NobilityExpanded\Biotech\Patches\20_Highmate.xml",
               "Highmate permits -> one picker permit (folder gated by Biotech)",
               [remove_op(n) for n in highmate_old]
               + [add_def_op(permit_lines(
                   "ColonistHighmateSetDrop", "Colonists", 0, 2, "Baron", 2, 30, 10,
                   highmate_sets, contains_override="HMCColonistHighmateContains",
                   parent="DropAnimals"))])

    # ---- Animals: pets stay, everything else merges into two pickers
    animal_headers = [n for n, p in animals.items()
                      if p["category"] == "Animals" and p["type"] == "Category"]
    animal_old = [n for n, p in animals.items()
                  if p["category"] == "Animals" and p["type"] == "Permit"]
    pet_pawns = drop_missing(animals["PetAnimalDrop"]["pawns"], key="pawn")
    regular_pawns = drop_missing(merge_pawns(
        animals,
        ["MilkAnimalDrop", "EggAnimalDrop", "MeatAnimalDrop", "CaravanAnimalDrop",
         "WoolAnimalDrop", "BattleAnimalDrop"],
        overrides={"Megasloth": 1, "Megabadger": 1}, exclude=("SmilodonPop",)), key="pawn")
    elite_pawns = merge_pawns(animals, ["ExoticAnimalDrop", "MythicalAnimalDrop"])
    if not any(p["pawn"] == "SmilodonPop" for p in elite_pawns):
        elite_pawns += [p for p in animals["BattleAnimalDrop"]["pawns"] if p["pawn"] == "SmilodonPop"]
    elite_pawns = drop_missing(elite_pawns, key="pawn")
    animal_ops = [remove_op(n) for n in animal_headers + animal_old]
    pet_values = values(animals["PetAnimalDrop"])
    animal_ops.append(add_def_op(permit_lines(
        "PetAnimalDrop", "Animals", 0, 1, pet_values[0], pet_values[1], pet_values[2],
        pet_values[3], pawn_sets(pet_pawns),
        contains_override="HMCAnimalsPetsContains", parent="DropAnimals")))
    regular_values = values(animals["WoolAnimalDrop"])
    animal_ops.append(add_def_op(permit_lines(
        "AnimalsRegularSetDrop", "Animals", 0, 2, regular_values[0], regular_values[1],
        regular_values[2], regular_values[3], pawn_sets(regular_pawns),
        contains_override="HMCAnimalsRegularContains", parent="DropAnimals")))
    elite_values = values(animals["ExoticAnimalDrop"])
    animal_ops.append(add_def_op(permit_lines(
        "AnimalsEliteSetDrop", "Animals", 0, 3, elite_values[0], elite_values[1],
        elite_values[2], elite_values[3], pawn_sets(elite_pawns),
        contains_override="HMCAnimalsEliteContains", parent="DropAnimals")))
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\60_Animals.xml",
               "Animals: pets kept, milk/egg/meat/pack/wool/war merged into one picker, exotic/mythical into another",
               animal_ops)
    print("Animal options pets/regular/elite:", len(pet_pawns), len(regular_pawns), len(elite_pawns))

    # ---- Resources: merged pairs + corrected amounts
    # (def_name, column, row, source, sources, overrides, contains, title).
    # The title is taken from the source permit unless it is given here: the
    # medicine/food and textiles/leather orders were moved down to Dean.
    resource_merges = [
        ("ResourcesMedicineFoodDrop", 0, 4, "GlitterMedDrop", ["FoodDrop", "GlitterMedDrop"],
         {"MedicineIndustrial": 10, "MedicineUltratech": 5}, "HMCResourcesMedicineFoodContains",
         "Acolyte"),
        ("ResourcesConstructionDrop", 1, 4, "BlocksDrop", ["WoodDrop", "BlocksDrop"],
         None, "HMCResourcesConstructionContains", None),
        ("ResourcesTextilesDrop", 0, 5, "WoolDrop", ["ClothDrop", "WoolDrop"],
         {"HempCloth": 750, "Flaxcloth": 750, "DevilstrandCloth": 300, "Velour": 300,
          "WoolMuffalo": 500, "WoolDromedary": 500, "WoolMegasloth": 500,
          "WoolAlpaca": 500, "WoolBison": 500}, "HMCResourcesTextilesContains", "Acolyte"),
        ("ResourcesProductionDrop", 1, 5, "ChemicalsDrop", ["ChemicalsDrop", "ComponentsDrop"],
         None, "HMCResourcesProductionContains", None),
        # Precious ores and special metals are one order now: the ores, the bars
        # and the alloys come in a single picker on the requirements of the
        # precious ores, and the card lists every one of them (no override).
        ("ResourcesPreciousDrop", 1, 2, "SilverDrop", ["SilverDrop", "PreciousMetalsDrop"],
         {"Gold": 90, "Coldstone": 90}, None, None),
    ]
    # Items the merge cannot take from a base permit (they were added by us).
    resource_extra_items = {"ResourcesPreciousDrop": [{"thing": "Silicon", "count": "200"}]}
    resource_ops = []
    for def_name, column, row, source, sources, overrides, contains, title in resource_merges:
        for name in sources:
            resource_ops.append(remove_op(name))
        base_title, cost, cooldown, favor = values(resources[source])
        picks = drop_missing(merge_items(resources, sources, overrides=overrides))
        picks += [dict(item) for item in resource_extra_items.get(def_name, [])]
        resource_ops.append(add_def_op(permit_lines(
            def_name, "Resources", column, row, title or base_title, cost, cooldown, favor,
            item_sets(picks), contains_override=contains)))
        print(def_name, "options:", len(picks))
    resource_counts = {
        "SteelDrop": {"Anglesite": 400, "Nickel": 300, "Ilmenite": 200, "Wolframite": 200},
        "IndustrialMetalsDrop": {"NickelBar": 200, "Cobalt": 200, "AlnicoAlloy": 200,
                                 "Tungsten": 100, "Plasteel": 100, "PobediteAlloy": 100,
                                 "StelliteAlloy": 100, "NitinolAlloy": 100, "Titanium": 100},
    }
    for def_name, changes in resource_counts.items():
        for thing, count in changes.items():
            resource_ops.append(replace_count_op(def_name, thing, count))
    # The transport shuttle became a cheap short-cooldown call: 1 permit point
    # and 15 days between flights.
    resource_ops.append(replace_field_op("CallTransportShuttle", "cooldownDays", "15"))
    resource_ops.append(replace_field_op("CallTransportShuttle", "permitPointCost", "1"))
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\70_Resources.xml",
               "Resources: food/medicine, wood/blocks, textiles/wool, chemicals/components and "
               "precious ores/special metals merged; ore amounts, the shuttle price and the "
               "titles corrected",
               resource_ops)

    # ---- Tools: multitool permits hand out two multitools
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\90_Tools.xml",
               "Multitool permits drop two multitools instead of one",
               [replace_count_op("AdvToolDrop", "Tool_Multitool", 2),
                replace_count_op("AdvToolDropPlus", "Tool_Multitool", 2)])

    # The autodoc capsule: a spawn-only building and the permit that drops it.
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\96_Autodoc.xml",
               "Autodoc capsule: a twelve-hour healing pod and the permit that drops it",
               [add_def_op(autodoc_permit_lines()),
                add_def_op(autodoc_building_lines())])

    # The cybernetic clinic: a medical shuttle that takes a colonist away and
    # brings them back cured, with the chosen bionic prosthesis fitted. The base
    # cybernetic prosthetic drop and the clinic are both priced at 4 points.
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\98_CyberClinic.xml",
               "Imperial cybernetic clinic: a medical shuttle and the part-replacing permit; "
               "the shuttle wears the Trauma Team look, flies in and out with the vanilla "
               "skyfaller animation, and the cybernetic prosthetic drop and the clinic cost "
               "4 permit points",
               [replace_field_op(CYBER_PROSTHETIC_DEF, "permitPointCost", CYBER_PROSTHETIC_COST),
                add_def_op(cyber_clinic_permit_lines()),
                add_def_op(cyber_shuttle_lines()),
                add_def_op(cyber_shuttle_skyfaller_lines()[0]),
                add_def_op(cyber_shuttle_skyfaller_lines()[1])])

    # ---- Melee: four pairs -> basic and advanced pickers
    melee_old = [n for n, p in melee.items()
                 if p["category"] == "Melee" and p["type"] == "Permit"]
    melee_basic = drop_missing(merge_items(
        melee, ["AgileMeleeDrop", "SharpMeleeDrop", "BluntMeleeDrop", "HeavyMeleeDrop"]))
    melee_plus = drop_missing(merge_items(
        melee, ["AgileMeleeDropPlus", "SharpMeleeDropPlus", "BluntMeleeDropPlus", "HeavyMeleeDropPlus"]))
    melee_ops = [remove_op(n) for n in melee_old]
    melee_ops.append(add_def_op(permit_lines(
        "MeleeBasicSetDrop", "Melee", 0, 1, "Acolyte", 1, 17, 2, item_sets(melee_basic),
        list_options=True)))
    melee_ops.append(add_def_op(permit_lines(
        "MeleeAdvancedSetDrop", "Melee", 0, 2, "Legatus", 3, 32, 12, item_sets(melee_plus),
        list_options=True, prerequisite="MeleeBasicSetDrop")))
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\80_Melee.xml",
               "Eight melee permits -> basic and advanced picker permits", melee_ops)
    print("Melee options basic/advanced:", len(melee_basic), len(melee_plus))

    seeds_ops = [remove_op(n) for n in OLD_SEEDS]
    seeds_ops.append(add_def_op(permit_lines(
        "SeedsAllSetDrop", "Seeds", 0, 1, "Acolyte", 1, 15, 2,
        [seed_set(t, c) for t, c in seeds_base], contains_override=SEEDS_CONTAINS_KEY)))
    write_gate(OUT + r"\Features\NobilityExpanded\SeedsPlease\Patches\10_Seeds.xml",
               "Ten seed permits -> one permit (folder gated by SeedsPlease)",
               seeds_ops)

    write_gate(OUT + r"\Features\NobilityExpanded\SeedsPleaseBiomes\Patches\20_AddBiomesSeeds.xml",
               "Extra seeds from arpomo6.hmc.biomes",
               [add_sets_op("SeedsAllSetDrop", set_blocks(seeds_biomes))])
    write_gate(OUT + r"\Features\NobilityExpanded\SeedsPleaseIdeology\Patches\21_AddIdeologySeeds.xml",
               "Extra seeds from Ideology",
               [add_sets_op("SeedsAllSetDrop", set_blocks(seeds_ideology))])
    write_gate(OUT + r"\Features\NobilityExpanded\Biotech\Patches\10_Baby.xml",
               "Baby clothes folded into the basic apparel set",
               [remove_op("BabyClothesDrop"),
                add_sets_op("ApparelBasicSetDrop", render_set(baby[0], 0).split("\n"))])
    write_gate(OUT + r"\Features\NobilityExpanded\Biotech\Patches\30_Sanguophage.xml",
               "Sanguophage privilege: one pawn becomes a sanguophage (folder gated by Biotech)",
               [add_def_op(sanguophage_permit_lines())])
    write_gate(OUT + r"\Features\NobilityExpanded\Biotech\Patches\40_VampireThralls.xml",
               "Sanguophage thralls: a pair of hypnotised slave fighters (folder gated by Biotech)",
               [add_def_op(vampire_thralls_permit_lines()),
                add_def_op(thrall_hediff_lines())])
    write_gate(OUT + r"\Features\NobilityExpanded\Biotech\Patches\50_CombatHypnosis.xml",
               "Sanguophage combat hypnosis: one enemy becomes a thrall for three days "
               "(folder gated by Biotech)",
               [add_def_op(sanguophage_hypnosis_permit_lines()),
                add_def_op(combat_hypnosis_hediff_lines()),
                add_def_op(combat_hypnosis_thought_lines())])
    write_gate(OUT + r"\Features\NobilityExpanded\Biotech\Patches\60_SanguophageApproval.xml",
               "The sanguophages' approval scale: a category plate, three ranks, a permit "
               "category of their own and the bottom-bar button (folder gated by Biotech)",
               [add_def_op(header_lines("SanguophagesPermitTitle", SANGUOPHAGE_CATEGORY, 0, 0)),
                add_def_op(sanguophage_rank_lines()),
                add_def_op(sanguophage_main_button_lines()),
                sanguophage_category_op()])
    write_gate(OUT + r"\Features\NobilityExpanded\Biotech\Patches\70_HemogenPacks.xml",
               "Hemogen packs move from Resources into the Sanguophages tab and ask for the "
               "initiate rank (folder gated by Biotech)",
               [vampire_food_ops()])
    write_gate(OUT + r"\Features\NobilityExpanded\Patches\95_SanguophageVillage.xml",
               "The village raid quest: a one-off tribal faction, its site part and "
               "the map generation step",
               [add_def_op(sanguophage_village_lines())])
    write_gate(OUT + r"\Features\NobilityExpanded\Ideology\Patches\80_SanguophageRitual.xml",
               "The sanguophages' sacrifice: a prisoner sacrifice that also feeds the "
               "approval scale (folder gated by Ideology and Biotech)",
               [add_def_op(sanguophage_ritual_lines())])

    write_gate(OUT + r"\Features\Nightgrass\Patches\10_Nightgrass.xml",
               "Night grass of the Glowforest (Odyssey) can be cut for hay, like ordinary grass "
               "(folder gated by Odyssey)",
               [nightgrass_ops()], NIGHTGRASS_FEATURE_ID)

    write_gate(OUT + r"\Features\Willowgill\Patches\10_Willowgill.xml",
               "Willowgill of the Glowforest (Odyssey) drops the same willow logs a willow tree "
               "drops (folder gated by Odyssey and Vile's Wood You Please)",
               [willowgill_ops()], WILLOWGILL_FEATURE_ID)

    write_gate(OUT + r"\Features\RivenPlywood\Patches\10_RivenPlywood.xml",
               "Riven boards turn into plywood one for one, the same work and counts as the mod's "
               "plywood-from-planks recipes (folder gated by Vile's Wood You Please)",
               riven_plywood_ops(), RIVEN_FEATURE_ID)

    write_gate(OUT + r"\Features\MineSand\Patches\10_MineSand.xml",
               "The mine extractors of Core SK get a comp of ours that lets the player switch "
               "them from the ore under them to plain sand (folder gated by Core SK)",
               [minesand_ops()], MINE_SAND_FEATURE_ID)

    write_gate(OUT + "\\" + NODARK_ROOT.replace("/", "\\") + r"\Patches\10_NoDarkness.xml",
               "The darkness event of Darkest Night SK (the mod HSK ships) is taken out of "
               "the incident pool: its baseChance drops to 0, so the storyteller never weighs "
               "it and no shadows come for the colony (folder gated by Darkest Night SK)",
               [nodarkness_ops()], NODARK_FEATURE_ID)

    write_gate(OUT + r"\Features\CEAirburst\Patches\10_CEAirburst.xml",
               "The 155mm airburst of Combat Extended gets its downward fragment cone back: "
               "another patch drops it, and without it the shards fly off the map "
               "(folder gated by Combat Extended)",
               [airburst_ops()], AIRBURST_FEATURE_ID)

    write_gate(OUT + r"\Features\VilePetrochemical\Patches\10_HMFibers.xml",
               "The high-modulus fibers of Vile's Materials Science cost the same chemfuel per "
               "unit as the base chemicals of the same refinery family: 20 products per 50 "
               "chemfuel instead of 2 per 120 (folder gated by that mod and Rimefeller)",
               [vile_petrochemical_ops()], VILE_PETRO_FEATURE_ID)

    write_gate(OUT + r"\Features\CECluster\Patches\10_CECluster.xml",
               "A 155mm cluster howitzer shell of our own: it bursts five cells above the "
               "target and throws bomblets downwards, so the ground under the burst is covered "
               "(feature fenced by Combat Extended and Core SK; only the explosion has its own "
               "sound, the flight and arrival sounds come from CE's base shell)",
               [cluster_ops()], CLUSTER_FEATURE_ID)

    write_gate(OUT + r"\Features\CEKnockoutShell\Patches\10_CEKnockout.xml",
               "A 155mm sleeping-gas howitzer shell of our own: the blast puts everyone "
               "in a six-cell area to sleep for about twelve hours with the non-lethal "
               "knockout the club and the blunt arrows use, and a DamageWorker of ours "
               "keeps anyone with vacuum protection above 0.5 immune - any vacuum helmet "
               "is enough (feature fenced by Combat Extended and Core SK, like the "
               "cluster shell)",
               [knockout_ops()], KNOCKOUT_FEATURE_ID)

    write_gate(OUT + r"\Features\ShuttleSkins\Patches\10_ShuttleSkins.xml",
               "The Odyssey passenger shuttle gets three alternative looks (Vertibird, "
               "Vertihawk, Trauma Team) and a gizmo that switches between them and the "
               "vanilla one; the art of the two source mods is copied into the feature "
               "folder, reduced to the vanilla 3x5 box without squashing it (folder gated "
               "by Odyssey)",
               shuttle_skin_ops(), SHUTTLE_SKIN_FEATURE_ID)
    copy_shuttle_skin_art()
    copy_cyber_shuttle_art()
    write_shuttle_skin_texts()

    write(OUT + r"\About\About.xml", ABOUT)
    write(OUT + r"\LoadFolders.xml", LOADFOLDERS)
    write_core_keyed()
    write_ru_definjected()
    write_ru_hediff_definjected()
    write_ru_thought_definjected()
    write_ru_rank_definjected()
    write_ru_main_button_definjected()
    write_ru_ritual_definjected()
    write_ru_village_definjected()
    write_ru_thing_definjected()
    write_ru_recipe_definjected()
    write_cluster_ru_definjected()
    write_knockout_ru_definjected()
    write_ru_vile_refiners_definjected()

    # keyed texts of the feature (set names, dialog strings, courtier comments)
    write(OUT + r"\Features\NobilityExpanded\Languages\English\Keyed\Rebalanced.xml", read(KEYED_EN))
    write(OUT + r"\Features\NobilityExpanded\Languages\Russian\Keyed\Rebalanced.xml", read(KEYED_RU))

    print("packageId:", PACKAGE_ID, "| feature:", FEATURE_ID, "| root:", FEATURE_ROOT)
    print("seeds base/extra:", len(seeds_base), len(seeds_biomes), len(seeds_ideology))
    for name in ("ApparelBasicSetDrop", "ApparelAdvancedSetDrop", "ApparelEliteSetDrop"):
        print(name, "sets:", len(apparel[name]["sets"]))
    for name in ("RangedEntertainmentDrop", "RangedHuntingDrop",
                 "RangedWarDrop", "RangedFuturisticDrop"):
        print(name, "weapons:", len(ranged[name]["sets"]))
    for name in BALANCED_ARMOR:
        print(name, "items:", len(BALANCED_ARMOR[name]))
    print("baby sets:", len(baby))
    print("thrall permit: %d per call, combat skills %d..%d, hediff %s"
          % (THRALL_COUNT, THRALL_MIN_SKILL, THRALL_MAX_SKILL, THRALL_HEDIFF))
    print("combat hypnosis: %d days, %d h crash, hediff %s, thought %s"
          % (HYPNOSIS_DAYS, HYPNOSIS_CRASH_HOURS, HYPNOSIS_HEDIFF, HYPNOSIS_THOUGHT))
    print("night grass: %s x%d, tag %s, min growth %s (feature %s)"
          % (NIGHTGRASS_THING, NIGHTGRASS_YIELD, NIGHTGRASS_TAG,
             NIGHTGRASS_MIN_GROWTH, NIGHTGRASS_FEATURE_ID))
    print("willowgill: %s x%s, tag %s, min growth %s, same as %s (feature %s)"
          % (WILLOWGILL_THING, willow_values()["yield"], willow_values()["tag"],
             willow_values()["minGrowth"], WILLOW_TREE, WILLOWGILL_FEATURE_ID))
    print("riven boards: %s -> %s, feature %s" % (RIVEN_THING, PLYWOOD_THING, RIVEN_FEATURE_ID))
    print("airburst: %s shells burst at %s cells with cone %s (feature %s)"
          % (len(AIRBURST_SHELLS), "/".join(sorted({h for _, h, _ in AIRBURST_SHELLS})),
             "/".join(sorted({a for _, _, a in AIRBURST_SHELLS})), AIRBURST_FEATURE_ID))
    print("cluster shell: %s -> %s, %d bomblets, sound %s (feature %s)"
          % (CLUSTER_AMMO, CLUSTER_PROJECTILE, CLUSTER_BOMBLETS, CLUSTER_SOUND,
             CLUSTER_FEATURE_ID))
    print("darkness: the %s incident of %s gets baseChance 0 (feature %s)"
          % (NODARK_INCIDENT, NODARK_PACKAGE, NODARK_FEATURE_ID))
    print("high-modulus fibers: %d x %s per %d chemfuel = %.2f per fiber (feature %s)"
          % (VILE_FIBER_STACK, VILE_HM_PRODUCT, VILE_FIBER_BUFFER,
             float(VILE_FIBER_BUFFER) / VILE_FIBER_STACK, VILE_PETRO_FEATURE_ID))
    recipes = parse_plywood_recipes()
    users = plywood_users()
    for source, def_name in PLYWOOD_SOURCES.items():
        recipe = recipes[source]
        print("  %s: %s work, %s -> %s %s, users %s"
              % (def_name, recipe["workAmount"], recipe["count"], recipe["output"],
                 PLYWOOD_THING, ", ".join(users[source])))
    print("assemblies are built by Tools/build.ps1")
    print("gate/removals are validated by Tools/verify_patch.py")


if __name__ == "__main__":
    main()

