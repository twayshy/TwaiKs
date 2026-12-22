using HarmonyLib;
using NobilityExpanded;
using RimWorld;
using UnityEngine;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// The base mod lays permits out on a fixed 526 px canvas: column 0 is flush
    /// left, column 1 is flush right and column 2 is clipped away entirely. This
    /// postfix places every permit that uses our set extension (apparel groups and
    /// the weapon permits with their picker) in one column in the middle of the
    /// panel. Rows must stay unique per category, otherwise the cards stack.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class CenterApparelPermitsPatch
    {
        private const float CanvasWidth = 526f;

        private const float PermitWidth = 200f;

        static CenterApparelPermitsPatch()
        {
            if (!NobilityFeature.Enabled)
            {
                return;
            }
            Harmony harmony = new Harmony("twai.twaiks.nobility.layout");
            harmony.Patch(
                AccessTools.Method(typeof(PermitsCardCustomUtility), "DrawPosition"),
                postfix: new HarmonyMethod(typeof(CenterApparelPermitsPatch), nameof(Postfix)));
        }

        public static void Postfix(RoyalTitlePermitDef permit, ref Vector2 __result)
        {
            if (permit == null)
            {
                return;
            }
            // Picking permits carry the set extension; the thrall and hypnosis
            // privileges are plain targeted permits but sit in the same centred
            // column. The sanguophage privileges carry the approval requirement,
            // and the xenogerm one carries neither of the other extensions, so
            // that marker is enough to centre the whole category.
            if (!permit.HasModExtension<ApparelSetExtension>()
                && !permit.HasModExtension<ThrallPermitExtension>()
                && !permit.HasModExtension<HypnosisPermitExtension>()
                && !permit.HasModExtension<SanguophageRankRequirement>())
            {
                return;
            }
            // Resource permits keep the base two-column grid next to the untouched
            // resource permits; the centred categories are Apparel, Ranged, Turrets,
            // Ammunition, Colonists, Animals, Melee and Sanguophages.
            PermitExtensionList list = permit.GetModExtension<PermitExtensionList>();
            if (list != null && list.category == "Resources")
            {
                return;
            }
            __result = new Vector2((CanvasWidth - PermitWidth) / 2f, __result.y);
        }
    }
}
