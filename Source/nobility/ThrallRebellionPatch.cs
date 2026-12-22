using HarmonyLib;
using RimWorld;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Hypnotised thralls never rebel, and therefore never run away. The whole
    /// slave rebellion system funnels through
    /// SlaveRebellionUtility.CanParticipateInSlaveRebellion:
    ///   * Pawn_GuestTracker.GuestTrackerTickInterval -> InitiateSlaveRebellionMtbDays
    ///     returns -1 for a pawn that cannot participate, so no rebellion is ever
    ///     rolled;
    ///   * an existing rebellion never accepts the pawn (grand/local rebellion
    ///     lists and FindSlaveForRebellion);
    ///   * the warden's "spark slave rebellion" interaction gives up as well.
    /// A prefix that answers "cannot participate" is enough, so the base methods
    /// stay untouched.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class ThrallRebellionPatch
    {
        static ThrallRebellionPatch()
        {
            if (!NobilityFeature.Enabled)
            {
                return;
            }
            Harmony harmony = new Harmony("twai.twaiks.nobility.thralls");
            harmony.Patch(
                AccessTools.Method(typeof(SlaveRebellionUtility), nameof(SlaveRebellionUtility.CanParticipateInSlaveRebellion)),
                prefix: new HarmonyMethod(typeof(ThrallRebellionPatch), nameof(Prefix)));
        }

        /// <summary>False (with __result = false) when the pawn carries the hypnosis.</summary>
        public static bool Prefix(Pawn pawn, ref bool __result)
        {
            if (!ThrallUtility.IsThrall(pawn))
            {
                return true;
            }
            __result = false;
            return false;
        }
    }
}
