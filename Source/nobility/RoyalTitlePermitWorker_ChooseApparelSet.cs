using System.Collections.Generic;
using NobilityExpanded;
using NobilityExpanded.Utilities;
using RimWorld;
using RimWorld.Planet;
using UnityEngine;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Permit worker that hands out one option of the permit (an apparel set, one
    /// weapon with its ammo, one turret). It asks the player which option to take,
    /// except where the option is always rolled at random - the ranged weapon and
    /// turret permits - or where the settings ask for it, then drops it.
    /// Modeled on vanilla RoyalTitlePermitWorker_DropResources, so cooldown/favor/
    /// targeting behaviour is the same as every other drop permit.
    /// </summary>
    public class RoyalTitlePermitWorker_ChooseApparelSet : RoyalTitlePermitWorker_Targeted
    {
        private static readonly Texture2D CommandTex = ContentFinder<Texture2D>.Get("UI/Commands/CallAid", true);

        private Faction faction;

        private List<Thing> pendingThings = new List<Thing>();

        private PawnDataInfo pendingPawn;

        public override void OrderForceTarget(LocalTargetInfo target)
        {
            DropAt(target.Cell);
        }

        public override IEnumerable<FloatMenuOption> GetRoyalAidOptions(Map map, Pawn pawn, Faction faction)
        {
            if (AidDisabled_NewTemp(map, pawn, faction, out string reason))
            {
                yield return new FloatMenuOption(def.LabelCap + ": " + reason, null);
                yield break;
            }
            string description = def.LabelCap + ": ";
            if (FillAidOption(pawn, faction, ref description, out bool free))
            {
                Pawn caller = pawn;
                Map callerMap = map;
                Faction callerFaction = faction;
                bool callerFree = free;
                yield return new FloatMenuOption(description, delegate
                {
                    BeginChoosing(caller, callerFaction, callerMap, callerFree, true);
                });
            }
            else
            {
                yield return new FloatMenuOption(description + ": " + "CommandCallRoyalAidNotEnoughFavor".Translate().CapitalizeFirst(), null);
            }
        }

        /// <summary>Opens the set picker before any target is chosen, or rolls a random option.</summary>
        public void BeginChoosing(Pawn caller, Faction faction, Map map, bool free, bool onMap)
        {
            if (ShouldRandomize(def))
            {
                List<ApparelSetOption> sets = ApparelSetExtension.SetsOf(def);
                if (sets.Count > 0)
                {
                    ApparelSetOption pick = sets[Rand.Range(0, sets.Count)];
                    StartWithOption(pick, caller, map, faction, free, onMap);
                    return;
                }
            }
            Find.WindowStack.Add(new Dialog_ChooseApparelSet(this, map, caller, faction, free, onMap));
        }

        /// <summary>
        /// Ranged weapon and turret permits always roll their option: their cards
        /// say so and they have no picker at all. Hardcore mode rolls a random
        /// option for melee weapons, colonists, animals and apparel; "Lord have
        /// mercy" adds every other picker category (ammunition, seeds, resources).
        /// </summary>
        public static bool ShouldRandomize(RoyalTitlePermitDef def)
        {
            PermitExtensionList list = def != null ? def.GetModExtension<PermitExtensionList>() : null;
            string category = list != null ? list.category : null;
            if (category == "Ranged" || category == "Turrets")
            {
                return true;
            }
            TwaiKsSettings settings = TwaiKsMod.Settings;
            if (settings == null || !settings.hardcore)
            {
                return false;
            }
            switch (category)
            {
                case "Melee":
                case "Colonists":
                case "Animals":
                case "Apparel":
                    return true;
                default:
                    return settings.mercy;
            }
        }

        /// <summary>
        /// Takes a picked (or rolled) option: generates the items or pawns and
        /// either starts targeting or gives them to the caravan. Returns false when
        /// the option cannot be delivered.
        /// </summary>
        public bool StartWithOption(ApparelSetOption option, Pawn caller, Map map, Faction faction, bool free, bool onMap)
        {
            if (option == null)
            {
                Messages.Message("HMCNothingChosen".Translate().Resolve(), MessageTypeDefOf.RejectInput);
                return false;
            }
            if (option.pawn != null)
            {
                // Colonists and animals come by drop pod, map only.
                if (option.pawn.pawn == null || !onMap || map == null)
                {
                    Messages.Message("HMCNothingChosen".Translate().Resolve(), MessageTypeDefOf.RejectInput);
                    return false;
                }
                SetPendingPawn(option.pawn);
                BeginTargeting(caller, faction, map, free);
                return true;
            }
            if (option.items == null || option.items.Count == 0)
            {
                Messages.Message("HMCNothingChosen".Translate().Resolve(), MessageTypeDefOf.RejectInput);
                return false;
            }
            List<Thing> things = new List<Thing>();
            for (int i = 0; i < option.items.Count; i++)
            {
                ItemDataInfo item = option.items[i];
                if (item == null || item.thing == null)
                {
                    continue;
                }
                things.AddRange(ItemGenerator.GenerateItemByType(item));
            }
            if (things.Count == 0)
            {
                Log.Error("HMC Rebalanced: permit option '" + ApparelSetExtension.LabelOf(option) + "' generated no items");
                return false;
            }
            if (onMap && map != null)
            {
                SetPendingThings(things);
                BeginTargeting(caller, faction, map, free);
                return true;
            }
            Caravan caravan = caller.GetCaravan();
            if (ItemGenerator.WouldOverloadCaravan(caravan, things))
            {
                Pawn targetCaller = caller;
                Faction targetFaction = faction;
                bool targetFree = free;
                Find.WindowStack.Add(Dialog_MessageBox.CreateConfirmation("DropResourcesOverweightConfirm".Translate(), delegate
                {
                    GiveToCaravan(targetCaller, targetFaction, targetFree, things);
                }));
            }
            else
            {
                GiveToCaravan(caller, faction, free, things);
            }
            return true;
        }

        /// <summary>Called by the dialog once the player picked a set and the items were generated.</summary>
        public void SetPendingThings(List<Thing> things)
        {
            pendingPawn = null;
            pendingThings = things ?? new List<Thing>();
        }

        /// <summary>Called by the dialog when the picked option is a pawn (colonist or animal).</summary>
        public void SetPendingPawn(PawnDataInfo pawn)
        {
            pendingThings = new List<Thing>();
            pendingPawn = pawn;
        }

        public override IEnumerable<Gizmo> GetCaravanGizmos(Pawn pawn, Faction faction)
        {
            if (def != null && !def.usableOnWorldMap)
            {
                yield break;
            }
            if (!FillCaravanAidOption(pawn, faction, out string description, out bool free, out bool disableNotEnoughFavor))
            {
                yield break;
            }
            yield return new Command_Action
            {
                defaultLabel = def.LabelCap,
                defaultDesc = description,
                icon = CommandTex,
                Disabled = disableNotEnoughFavor,
                disabledReason = "CommandCallRoyalAidNotEnoughFavor".Translate().CapitalizeFirst(),
                action = delegate
                {
                    BeginChoosing(pawn, faction, null, free, false);
                }
            };
        }

        /// <summary>Starts cell targeting for the pod drop.</summary>
        public void BeginTargeting(Pawn caller, Faction faction, Map map, bool free)
        {
            this.caller = caller;
            this.map = map;
            this.faction = faction;
            this.free = free;
            targetingParameters = new TargetingParameters
            {
                canTargetLocations = true,
                canTargetBuildings = false,
                canTargetPawns = false
            };
            float range = RangeClamped;
            Pawn targetCaller = caller;
            Map targetMap = map;
            targetingParameters.validator = delegate(TargetInfo target)
            {
                if (range > 0f && target.Cell.DistanceTo(targetCaller.Position) > range)
                {
                    return false;
                }
                if (target.Cell.Fogged(targetMap))
                {
                    return false;
                }
                return DropCellFinder.CanPhysicallyDropInto(target.Cell, targetMap, canRoofPunch: true);
            };
            Find.Targeter.BeginTargeting(this);
        }

        /// <summary>Gives the generated items straight to a caravan.</summary>
        public void GiveToCaravan(Pawn caller, Faction faction, bool free, List<Thing> things)
        {
            if (things == null || things.Count == 0)
            {
                Log.Error("HMC Rebalanced: permit option produced no items");
                return;
            }
            Caravan caravan = caller.GetCaravan();
            if (caravan == null)
            {
                Log.Error("HMC Rebalanced: caravan not found for " + caller);
                return;
            }
            for (int i = 0; i < things.Count; i++)
            {
                CaravanInventoryUtility.GiveThing(caravan, things[i]);
            }
            Messages.Message("MessagePermitTransportDropCaravan".Translate(faction.Named("FACTION"), caller.Named("PAWN")), caravan, MessageTypeDefOf.NeutralEvent);
            caller.royalty.GetPermit(def, faction).Notify_Used();
            if (!free)
            {
                caller.royalty.TryRemoveFavor(faction, def.royalAid.favorCost);
            }
        }

        private void DropAt(IntVec3 cell)
        {
            if (pendingPawn != null)
            {
                DropPawns(cell);
                return;
            }
            if (pendingThings == null || pendingThings.Count == 0)
            {
                Log.Error("HMC Rebalanced: no permit option items to drop");
                return;
            }
            ActiveTransporterInfo transporterInfo = new ActiveTransporterInfo();
            transporterInfo.innerContainer.TryAddRangeOrTransfer(pendingThings);
            DropPodUtility.MakeDropPodAt(cell, map, transporterInfo);
            Messages.Message("MessagePermitTransportDrop".Translate(faction.Named("FACTION")), new LookTargets(cell, map), MessageTypeDefOf.NeutralEvent);
            caller.royalty.GetPermit(def, faction).Notify_Used();
            if (!free)
            {
                caller.royalty.TryRemoveFavor(faction, def.royalAid.favorCost);
            }
            pendingThings.Clear();
        }

        /// <summary>
        /// Colonists and animals arrive by drop pod, one pod per pawn, the same
        /// way the base mod's CallPawns worker does it.
        /// </summary>
        private void DropPawns(IntVec3 cell)
        {
            if (pendingPawn == null || pendingPawn.pawn == null)
            {
                Log.Error("HMC Rebalanced: no pawn chosen for the drop");
                return;
            }
            for (int i = 0; i < pendingPawn.count; i++)
            {
                Pawn pawn = PermitPawnsGenerator.GeneratePawnWithGender(pendingPawn, i);
                TradeUtility.SpawnDropPod(cell + new IntVec3(i, 0, 0), map, pawn);
            }
            Messages.Message("MessagePermitTransportDrop".Translate(faction.Named("FACTION")), new LookTargets(cell, map), MessageTypeDefOf.NeutralEvent);
            caller.royalty.GetPermit(def, faction).Notify_Used();
            if (!free)
            {
                caller.royalty.TryRemoveFavor(faction, def.royalAid.favorCost);
            }
            pendingPawn = null;
        }
    }
}
