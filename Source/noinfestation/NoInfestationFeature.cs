using System.Reflection;
using HarmonyLib;
using RimWorld;
using Verse;

namespace TwaiKs.NoInfestation
{
    /// <summary>
    /// Feature "noinfestation": the electric mine extractors of Core SK (Extractor and
    /// RareExtractor) stop provoking insect infestations around themselves.
    ///
    /// Core SK marks both extractors with CompProperties_CreatesInfestations, the same
    /// comp the vanilla deep drill carries. The "too deep" event (IncidentWorker_
    /// DeepDrillInfestation, SK.Events) picks its target through
    /// DeepDrillInfestationIncidentUtility.GetUsableDeepDrills, which walks every thing
    /// in the CreatesInfestations group whose CompCreatesInfestations.
    /// CanCreateInfestationNow is true - so an extractor is just as good a target for
    /// a bug tunnel as a manned deep drill, and the tunnel opens right next to it.
    ///
    /// The feature makes that property answer "false" for the two extractors: they are
    /// skipped by the event and the bugs come only to a real deep drill. The deep
    /// drill, the mountain infestations and everything else stay untouched.
    ///
    /// Harmony only, no XML and no reference to Core_SK.dll: no def is changed, so the
    /// switch is save-safe and the feature simply does nothing when Core SK is absent.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class NoInfestationFeature
    {
        public const string FeatureId = "noinfestation";

        /// <summary>defNames of the two electric mine extractors of Core SK.</summary>
        private static readonly string[] ExtractorDefNames = { "Extractor", "RareExtractor" };

        static NoInfestationFeature()
        {
            if (!TwaiKsMod.FeatureEnabled(FeatureId))
            {
                return;
            }
            MethodInfo canCreate = AccessTools.PropertyGetter(
                typeof(CompCreatesInfestations), "CanCreateInfestationNow");
            if (canCreate == null)
            {
                Log.Warning("[TwaiKs] no infestation: CompCreatesInfestations.CanCreateInfestationNow"
                            + " not found, extractors still provoke infestations.");
                return;
            }
            new Harmony("twai.tweaks.noinfestation").Patch(canCreate, prefix: new HarmonyMethod(
                typeof(NoInfestationFeature).GetMethod(nameof(BlockInfestation),
                    BindingFlags.Static | BindingFlags.NonPublic)));
            Log.Message("[TwaiKs] no infestation: electric mine extractors no longer provoke"
                        + " insect infestations (feature " + FeatureId + ").");
        }

        /// <summary>An extractor never counts as a source of an infestation.</summary>
        private static bool BlockInfestation(CompCreatesInfestations __instance, ref bool __result)
        {
            if (__instance == null || !IsElectricMine(__instance.parent))
            {
                return true;
            }
            __result = false;
            return false;
        }

        /// <summary>By defName only: the class names differ between HSK builds.</summary>
        private static bool IsElectricMine(Thing parent)
        {
            if (parent == null || parent.def == null)
            {
                return false;
            }
            string defName = parent.def.defName;
            for (int i = 0; i < ExtractorDefNames.Length; i++)
            {
                if (defName == ExtractorDefNames[i])
                {
                    return true;
                }
            }
            return false;
        }
    }
}
