using System.Collections.Generic;
using System.Linq;
using Verse;

namespace TwaiKs
{
    /// <summary>Description of one toggleable feature (id, texts, hard requirements).</summary>
    public class TwaiKsFeature
    {
        public string id;

        public string labelKey;

        public string descKey;

        /// <summary>Package ids that all must be active for the feature to be usable.</summary>
        public string[] requires;

        /// <summary>Turning it off after a colony started may remove defs the save refers to.</summary>
        public bool breaksSave = true;

        public string Label
        {
            get { return labelKey.CanTranslate() ? labelKey.Translate().Resolve() : labelKey; }
        }

        public string Description
        {
            get { return descKey.CanTranslate() ? descKey.Translate().Resolve() : descKey; }
        }
    }

    /// <summary>
    /// Registry of features. Keep it free of any type from optional mods: the
    /// core assembly is loaded even when those mods are absent.
    /// </summary>
    public static class TwaiKsFeatures
    {
        public static readonly List<TwaiKsFeature> All = new List<TwaiKsFeature>
        {
            new TwaiKsFeature
            {
                id = "nobility",
                labelKey = "TwaiKs_Feature_Nobility_Label",
                descKey = "TwaiKs_Feature_Nobility_Desc",
                requires = new[] { "pacas.nobility.expanded", "ludeon.rimworld.royalty" },
            },
            new TwaiKsFeature
            {
                id = "nightgrass",
                labelKey = "TwaiKs_Feature_Nightgrass_Label",
                descKey = "TwaiKs_Feature_Nightgrass_Desc",
                requires = new[] { "ludeon.rimworld.odyssey" },
                // Nothing is removed and no defs are added: the plant def only gets
                // its harvest fields, so switching the feature off is save-safe.
                breaksSave = false,
            },
            new TwaiKsFeature
            {
                id = "massgrave",
                labelKey = "TwaiKs_Feature_MassGrave_Label",
                descKey = "TwaiKs_Feature_MassGrave_Desc",
                requires = new[] { "skyarkhangel.HSK" },
                // Harmony only, and every patch checks the grave at run time: no defs
                // are added or removed, so switching the feature off is save-safe.
                breaksSave = false,
            },
            new TwaiKsFeature
            {
                id = "willowgill",
                labelKey = "TwaiKs_Feature_Willowgill_Label",
                descKey = "TwaiKs_Feature_Willowgill_Desc",
                // The mushroom is Odyssey's, the log is Vile's Wood You Please's.
                requires = new[] { "ludeon.rimworld.odyssey", "ViTech.HCSKWood" },
                // The plant only gets its harvest fields; nothing is added or removed.
                breaksSave = false,
            },
            new TwaiKsFeature
            {
                id = "rivenplywood",
                labelKey = "TwaiKs_Feature_RivenPlywood_Label",
                descKey = "TwaiKs_Feature_RivenPlywood_Desc",
                requires = new[] { "ViTech.HCSKWood" },
                // Two RecipeDefs are added: turning the feature off after a colony
                // started may leave a bill that points at a recipe that is gone.
                breaksSave = true,
            },
            new TwaiKsFeature
            {
                id = "ceairburst",
                labelKey = "TwaiKs_Feature_CEAirburst_Label",
                descKey = "TwaiKs_Feature_CEAirburst_Desc",
                requires = new[] { "CETeam.CombatExtended" },
                // One field of an existing projectile def is filled in when it is
                // missing; nothing is added or removed, so switching it off is safe.
                breaksSave = false,
            },
            new TwaiKsFeature
            {
                id = "cecluster",
                labelKey = "TwaiKs_Feature_CECluster_Label",
                descKey = "TwaiKs_Feature_CECluster_Desc",
                // The recipe copies the airburst one as Core SK patches it
                // (Artillery_C2, the bar categories, powder), so Core SK is
                // required as well as Combat Extended.
                requires = new[] { "CETeam.CombatExtended", "skyarkhangel.HSK" },
                // An ammo def, its projectile, its bomblet, a SoundDef and a recipe
                // are added: switching the feature off mid-colony leaves the save
                // with a bill and with stacks that point at defs that are gone.
                breaksSave = true,
            },
            new TwaiKsFeature
            {
                id = "ceknockout",
                labelKey = "TwaiKs_Feature_CEKnockout_Label",
                descKey = "TwaiKs_Feature_CEKnockout_Desc",
                // The ammo, its projectile and its damage type are Combat
                // Extended defs, and the recipe copies the cluster one as Core
                // SK patches it (Artillery_C2, the bar categories, powder).
                requires = new[] { "CETeam.CombatExtended", "skyarkhangel.HSK" },
                // An ammo def, its projectile, a damage type, an ammo category
                // and a recipe are added: switching the feature off mid-colony
                // leaves the save with a bill and with stacks that point at
                // defs that are gone.
                breaksSave = true,
            },
            new TwaiKsFeature
            {
                id = "minesand",
                labelKey = "TwaiKs_Feature_MineSand_Label",
                descKey = "TwaiKs_Feature_MineSand_Desc",
                requires = new[] { "skyarkhangel.HSK" },
                // The extractor defs only get one more comp and the switch lives in that
                // comp: RimWorld 1.7 rebuilds the comps of a thing from its def on load,
                // so a def without the comp loads fine and loses nothing.
                breaksSave = false,
            },
            new TwaiKsFeature
            {
                id = "noinfestation",
                labelKey = "TwaiKs_Feature_NoInfestation_Label",
                descKey = "TwaiKs_Feature_NoInfestation_Desc",
                requires = new[] { "skyarkhangel.HSK" },
                // Harmony only: one property of CompCreatesInfestations answers false for
                // the two extractors, no def is touched, so the switch is save-safe.
                breaksSave = false,
            },
            new TwaiKsFeature
            {
                id = "nodarkness",
                labelKey = "TwaiKs_Feature_NoDarkness_Label",
                descKey = "TwaiKs_Feature_NoDarkness_Desc",
                requires = new[] { "skyarkhangel.darkestnight" },
                // The incident keeps its def: its baseChance drops to 0 (the way Core SK
                // silences RaidEnemyDesperate) and the worker answers "cannot fire", so
                // nothing is added or removed and the switch is save-safe.
                breaksSave = false,
            },
            new TwaiKsFeature
            {
                id = "vilepetrochemical",
                labelKey = "TwaiKs_Feature_VilePetrochemical_Label",
                descKey = "TwaiKs_Feature_VilePetrochemical_Desc",
                // The refineries are Rimefeller's, but only Vile's Materials Science
                // rewrites what they produce (and the Russian names only need fixing
                // once it did).
                requires = new[] { "vitech.materialsscience", "Dubwise.Rimefeller" },
                // Two numbers of an existing refinery comp are rewritten: no def is
                // added or removed, so switching the feature off is save-safe.
                breaksSave = false,
            },
            new TwaiKsFeature
            {
                id = "coolerthermostat",
                labelKey = "TwaiKs_Feature_CoolerThermostat_Label",
                descKey = "TwaiKs_Feature_CoolerThermostat_Desc",
                requires = new[] { "skyarkhangel.HSK" },
                // Harmony only: one prefix on Building_Cooler.TickRare and one line
                // appended to the description of the research project. No def is added or
                // removed, so switching the feature off is save-safe.
                breaksSave = false,
            },
            new TwaiKsFeature
            {
                id = "shuttleskins",
                labelKey = "TwaiKs_Feature_ShuttleSkins_Label",
                descKey = "TwaiKs_Feature_ShuttleSkins_Desc",
                requires = new[] { "ludeon.rimworld.odyssey" },
                // The patch adds three ThingStyleDefs, their style category and two comps
                // to the shuttle def; the art is a Textures folder of the same gated
                // folder. A shuttle that already wears a skin draws its own def graphic
                // again once the switch is off, because the style reference is written by
                // CompStyleable - and that comp is gone with the patch, so the save has
                // nothing left to point at.
                breaksSave = false,
            },
        };

        public static TwaiKsFeature ById(string id)
        {
            return All.FirstOrDefault(f => f.id == id);
        }

        public static bool IsActive(string packageId)
        {
            // The game loads exactly ModsConfig.ActiveModsInLoadOrder. ModMetaData.Active
            // is a different thing: it asks ModsConfig.IsActive, which lowercases the id
            // and compares it with the raw text of <activeMods>. A hand-edited config
            // with "ViTech.HCSKWood" therefore makes the mod look inactive (and silences
            // IfModActive in LoadFolders) while the mod itself loads fine. So match the
            // ids case-insensitively against the list the game actually loads.
            foreach (ModMetaData mod in ModsConfig.ActiveModsInLoadOrder)
            {
                if (mod == null)
                {
                    continue;
                }
                if (string.Equals(mod.PackageId, packageId, System.StringComparison.OrdinalIgnoreCase)
                    || string.Equals(mod.PackageIdPlayerFacing, packageId, System.StringComparison.OrdinalIgnoreCase))
                {
                    return true;
                }
            }
            return false;
        }

        public static List<string> MissingDependencies(TwaiKsFeature feature)
        {
            if (feature == null || feature.requires == null)
            {
                return new List<string>();
            }
            return feature.requires.Where(packageId => !IsActive(packageId)).ToList();
        }
    }
}
