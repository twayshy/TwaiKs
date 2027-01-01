using System;
using System.Reflection;
using HarmonyLib;
using RimWorld;
using Verse;

namespace TwaiKs.NoDarkness
{
    /// <summary>
    /// Feature "nodarkness": the darkness event of Darkest Night SK (the mod HSK ships
    /// as Mods\DarkestNight_SK) never fires.
    ///
    /// The mod defines one IncidentDef "Darkness" (worker Darkest_SK.IncidentWorker_
    /// BlackVoid, category ThreatBig, baseChance 3.5, earliestDay 60) that picks one of
    /// three DarknessEventDef variants - passive, looming and aggressive - and then
    /// darkens the whole map, freezes it and spawns shadows that hunt colonists. The
    /// XML patch of this feature drops its baseChance to 0, so the storyteller never
    /// weighs it; this prefix is the hard stop under that: the worker cannot pass
    /// IncidentWorker.CanFireNow, so no comp, quest or leftover setting can fire it
    /// either. The Anomaly "unnatural darkness" (UnnaturalDarkness) is untouched.
    ///
    /// Harmony only, no XML besides the baseChance patch and no reference to
    /// Darkest_SK.dll: the worker is recognised by its type name at startup, so the
    /// feature simply does nothing when Darkest Night SK is absent. No def is added or
    /// removed, which makes the switch save-safe.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class NoDarknessFeature
    {
        public const string FeatureId = "nodarkness";

        /// <summary>The darkness incident worker of Darkest Night SK, searched by name.</summary>
        private const string DarknessWorkerTypeName = "Darkest_SK.IncidentWorker_BlackVoid";

        private static Type darknessWorker;

        static NoDarknessFeature()
        {
            if (!TwaiKsMod.FeatureEnabled(FeatureId))
            {
                return;
            }
            darknessWorker = AccessTools.TypeByName(DarknessWorkerTypeName);
            if (darknessWorker == null)
            {
                Log.Warning("[TwaiKs] no darkness: " + DarknessWorkerTypeName
                            + " not found, the darkness event still fires.");
                return;
            }
            MethodInfo canFireNow = AccessTools.Method(typeof(IncidentWorker),
                nameof(IncidentWorker.CanFireNow));
            if (canFireNow == null)
            {
                Log.Warning("[TwaiKs] no darkness: IncidentWorker.CanFireNow not found,"
                            + " the darkness event still fires.");
                return;
            }
            new Harmony("twai.tweaks.nodarkness").Patch(canFireNow, prefix: new HarmonyMethod(
                typeof(NoDarknessFeature).GetMethod(nameof(BlockDarkness),
                    BindingFlags.Static | BindingFlags.NonPublic)));
            Log.Message("[TwaiKs] no darkness: the darkness event of Darkest Night SK is out"
                        + " of the incident pool (feature " + FeatureId + ").");
        }

        /// <summary>The darkness worker never gets past the storyteller's feasibility check.</summary>
        private static bool BlockDarkness(IncidentWorker __instance, ref bool __result)
        {
            // IsInstanceOfType, not a type comparison: a build that subclasses the
            // worker still fires the same darkness.
            if (__instance == null || darknessWorker == null
                || !darknessWorker.IsInstanceOfType(__instance))
            {
                return true;
            }
            __result = false;
            return false;
        }
    }
}
