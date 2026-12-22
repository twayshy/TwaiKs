using System.Collections.Generic;
using System.Reflection;
using HarmonyLib;
using NobilityExpanded;
using NobilityExpanded.Utilities;
using RimWorld;
using RimWorld.Planet;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// The permits we did not rebuild (SteelDrop, SilverDrop, IndustrialMetalsDrop,
    /// PreciousMetalsDrop, SerumsDrop, the prosthetic permits and the SeedsPlease /
    /// magazine add-ons) keep the base mod's worker, which opens
    /// Dialog_ChooseResource. Under "Lord have mercy" they have to roll a random
    /// entry of their itemData instead of asking: the prefixes pick the item,
    /// generate it, prime the dialog's static state exactly as its OK button does
    /// and then start targeting (the base OrderForceTarget still calls
    /// Dialog_ChooseResource.CallResources) or hand the drop to the caravan.
    /// MethodInfo.Invoke is deliberately not used for the base call: on a virtual
    /// method it dispatches to the override (verified), which would re-enter the
    /// patched method.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class HardcoreBaseResourcePatch
    {
        private static FieldInfo dialogThingsField;

        private static FieldInfo targetingParametersField;

        private static FieldInfo callerField;

        private static FieldInfo mapField;

        private static FieldInfo freeField;

        static HardcoreBaseResourcePatch()
        {
            if (!NobilityFeature.Enabled)
            {
                return;
            }
            dialogThingsField = AccessTools.Field(typeof(Dialog_ChooseResource), "things");
            System.Type targeted = typeof(RoyalTitlePermitWorker_Targeted);
            targetingParametersField = AccessTools.Field(targeted, "targetingParameters");
            callerField = AccessTools.Field(targeted, "caller");
            mapField = AccessTools.Field(targeted, "map");
            freeField = AccessTools.Field(targeted, "free");
            Harmony harmony = new Harmony("twai.twaiks.nobility.hardcore");
            harmony.Patch(
                AccessTools.Method(typeof(RoyalTitlePermitWorker_DropResourcesWithDialog), "BeginCallResources"),
                prefix: new HarmonyMethod(typeof(HardcoreBaseResourcePatch), nameof(PrefixMap)));
            harmony.Patch(
                AccessTools.Method(typeof(RoyalTitlePermitWorker_DropResourcesWithDialog), "BeginCallResourcesToCaravan"),
                prefix: new HarmonyMethod(typeof(HardcoreBaseResourcePatch), nameof(PrefixCaravan)));
        }

        public static bool PrefixMap(RoyalTitlePermitWorker_DropResourcesWithDialog __instance,
            Pawn caller, Faction faction, Map map, bool free)
        {
            List<Thing> things;
            if (!TryRoll(__instance, caller, faction, map, free, out things))
            {
                return true;
            }
            // Same targeting setup the base BeginCallResources does before adding
            // the dialog; the dialog's OK button would have started this targeting.
            // The worker fields are protected, so they are set by reflection.
            float range = __instance.def.royalAid.targetingRange;
            Pawn targetCaller = caller;
            Map targetMap = map;
            TargetingParameters parameters = new TargetingParameters
            {
                canTargetLocations = true,
                canTargetBuildings = false,
                canTargetPawns = false
            };
            parameters.validator = delegate(TargetInfo target)
            {
                if (range > 0f && target.Cell.DistanceTo(targetCaller.Position) > range)
                {
                    return false;
                }
                if (!GenGrid.Walkable(target.Cell, targetMap))
                {
                    return false;
                }
                return !target.Cell.Fogged(targetMap);
            };
            if (targetingParametersField != null)
            {
                targetingParametersField.SetValue(__instance, parameters);
            }
            if (callerField != null)
            {
                callerField.SetValue(__instance, caller);
            }
            if (mapField != null)
            {
                mapField.SetValue(__instance, map);
            }
            if (freeField != null)
            {
                freeField.SetValue(__instance, free);
            }
            Find.Targeter.BeginTargeting(__instance, null, false, null, null, true);
            return false;
        }

        public static bool PrefixCaravan(RoyalTitlePermitWorker_DropResourcesWithDialog __instance,
            Pawn caller, Faction faction, bool free)
        {
            List<Thing> things;
            if (!TryRoll(__instance, caller, faction, null, free, out things))
            {
                return true;
            }
            Caravan caravan = caller != null ? caller.GetCaravan() : null;
            if (caravan == null)
            {
                Log.Error("HMC Rebalanced: caravan not found for " + caller);
                return false;
            }
            if (ItemGenerator.WouldOverloadCaravan(caravan, things))
            {
                Pawn targetCaller = caller;
                Faction targetFaction = faction;
                bool targetFree = free;
                Find.WindowStack.Add(Dialog_MessageBox.CreateConfirmation("DropResourcesOverweightConfirm".Translate(), delegate
                {
                    Dialog_ChooseResource.CallResourcesToCaravan(targetCaller, targetFaction, targetFree);
                }));
            }
            else
            {
                Dialog_ChooseResource.CallResourcesToCaravan(caller, faction, free);
            }
            return false;
        }

        /// <summary>
        /// Rolls one itemData entry when the settings ask for it and prepares the
        /// dialog's static state; false means the normal dialog should open.
        /// </summary>
        private static bool TryRoll(RoyalTitlePermitWorker_DropResourcesWithDialog worker, Pawn caller,
            Faction faction, Map map, bool free, out List<Thing> things)
        {
            things = null;
            RoyalTitlePermitDef def = worker != null ? worker.def : null;
            if (!RoyalTitlePermitWorker_ChooseApparelSet.ShouldRandomize(def))
            {
                return false;
            }
            PermitExtensionList list = def.GetModExtension<PermitExtensionList>();
            List<ItemDataInfo> choices = new List<ItemDataInfo>();
            if (list != null && list.itemData != null)
            {
                for (int i = 0; i < list.itemData.Count; i++)
                {
                    ItemDataInfo item = list.itemData[i];
                    if (item != null && item.thing != null)
                    {
                        choices.Add(item);
                    }
                }
            }
            if (choices.Count == 0)
            {
                return false;
            }
            things = ItemGenerator.GenerateItemByType(choices[Rand.Range(0, choices.Count)]);
            if (things == null || things.Count == 0)
            {
                Log.Error("HMC Rebalanced: permit '" + def.defName + "' produced no items");
                things = null;
                return false;
            }
            // CallResources / CallResourcesToCaravan read their data from these
            // statics, exactly as after the dialog's OK button.
            Dialog_ChooseResource.SetData(worker, map, caller, faction, def, free, isNotCaravan: map != null);
            if (dialogThingsField != null)
            {
                dialogThingsField.SetValue(null, things);
            }
            return true;
        }
    }
}
