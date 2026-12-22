using System.Collections.Generic;
using UnityEngine;
using Verse;

namespace TwaiKs
{
    /// <summary>
    /// Always-loaded part of TwaiKs: feature registry, settings and the XML gate.
    /// This assembly must never reference an optional mod assembly: if that mod is
    /// missing, the whole assembly would fail to load and take every feature with
    /// it. Anything that needs an optional mod lives in its own feature assembly,
    /// inside a LoadFolders-gated folder.
    /// </summary>
    public class TwaiKsMod : Mod
    {
        public static TwaiKsSettings Settings;

        public static TwaiKsMod Instance;

        public TwaiKsMod(ModContentPack content) : base(content)
        {
            Instance = this;
            // LoadedModManager.CreateModClasses runs before ApplyPatches, so the
            // settings are already available to PatchOperationFeatureGate.
            Settings = GetSettings<TwaiKsSettings>();
            LogDependencies();
        }

        /// <summary>
        /// Writes the feature dependencies into Player.log: which ids are missing and,
        /// for the two mods whose ids are easy to get wrong, the package ids the game
        /// actually sees. One restart instead of a guessing round.
        /// </summary>
        private static void LogDependencies()
        {
            foreach (TwaiKsFeature feature in TwaiKsFeatures.All)
            {
                List<string> missing = TwaiKsFeatures.MissingDependencies(feature);
                if (missing.Count > 0)
                {
                    Log.Warning("[TwaiKs] feature '" + feature.id + "' unavailable, missing: "
                                + missing.ToCommaList(false));
                }
            }
            foreach (ModMetaData mod in ModsConfig.ActiveModsInLoadOrder)
            {
                string name = (mod.Name ?? string.Empty).ToLower();
                if (name.Contains("wood you please") || name.Contains("odyssey"))
                {
                    Log.Message("[TwaiKs] active mod '" + mod.Name + "': packageId='"
                                + mod.PackageId + "', playerFacing='" + mod.PackageIdPlayerFacing
                                + "', modsConfigActive=" + mod.Active);
                }
            }
        }

        public override string SettingsCategory()
        {
            return "TwaiKs";
        }

        public override void DoSettingsWindowContents(Rect inRect)
        {
            TwaiKsSettingsUI.Draw(inRect);
        }

        /// <summary>True when the feature is switched on (or settings are not ready yet).</summary>
        public static bool FeatureEnabled(string featureId)
        {
            TwaiKsSettings settings = Settings;
            return settings == null || settings.IsEnabled(featureId);
        }
    }
}
