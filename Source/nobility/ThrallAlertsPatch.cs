using System.Collections.Generic;
using HarmonyLib;
using RimWorld;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Hypnotised thralls cannot rebel, so the two vanilla slave alerts must not
    /// count them:
    ///   * Alert_SlavesUnsuppressed lists slaves whose suppression dropped below
    ///     30% (Need_Suppression.IsHigh is true when the level is LOW) - a thrall
    ///     does not care about suppression and can never act on it;
    ///   * Alert_SlavesUnattended lists every slave when no free colonist is on
    ///     the map - again only a rebellion risk.
    /// Both alerts read a "Targets" property; the postfix removes thralls from
    /// that list (it is the same list object the alert later uses for its
    /// explanation, so the explanation matches).
    /// </summary>
    [StaticConstructorOnStartup]
    public static class ThrallAlertsPatch
    {
        static ThrallAlertsPatch()
        {
            if (!NobilityFeature.Enabled)
            {
                return;
            }
            Harmony harmony = new Harmony("twai.twaiks.nobility.alerts");
            HarmonyMethod postfix = new HarmonyMethod(typeof(ThrallAlertsPatch), nameof(Postfix));
            harmony.Patch(
                AccessTools.PropertyGetter(typeof(Alert_SlavesUnsuppressed), "Targets"),
                postfix: postfix);
            harmony.Patch(
                AccessTools.PropertyGetter(typeof(Alert_SlavesUnattended), "Targets"),
                postfix: postfix);
        }

        public static void Postfix(ref List<Pawn> __result)
        {
            if (__result == null || __result.Count == 0)
            {
                return;
            }
            __result.RemoveAll(ThrallUtility.IsThrall);
        }
    }
}
