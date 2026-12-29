using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Noble privilege: drops one autodoc capsule (Building_Autodoc) at the
    /// chosen cell through a supply pod. The capsule is temporary (twelve
    /// hours), cures the colonist inside in three hours and destroys itself
    /// quietly once it is empty; everything else lives in the building class.
    ///
    /// Like the other targeted permits, this one asks for a cell and refuses
    /// cells the 1x2 capsule cannot land on.
    /// </summary>
    public class RoyalTitlePermitWorker_DropAutodoc : RoyalTitlePermitWorker_Targeted
    {
        public const string BuildingDefName = "TwaiKsAutodoc";

        private Faction faction;

        /// <summary>
        /// The permit's range. RangeClamped cannot be used here for drawing:
        /// it takes the minimum of the def's range and the weather cap, and the
        /// cap is -1 for every vanilla weather, so the ring would disappear.
        /// </summary>
        private float Range
        {
            get
            {
                float range = def.royalAid != null ? def.royalAid.targetingRange : 0f;
                return range > 0f ? range : 39.9f;
            }
        }

        private static ThingDef AutodocDef
        {
            get { return DefDatabase<ThingDef>.GetNamedSilentFail(BuildingDefName); }
        }

        public override IEnumerable<FloatMenuOption> GetRoyalAidOptions(Map map, Pawn pawn, Faction faction)
        {
            if (AidDisabled_NewTemp(map, pawn, faction, out string reason))
            {
                yield return new FloatMenuOption(def.LabelCap + ": " + reason, null);
                yield break;
            }
            if (AutodocDef == null)
            {
                Log.Error("TwaiKs: thing def '" + BuildingDefName + "' is missing, the autodoc permit does nothing");
                yield return new FloatMenuOption(def.LabelCap + ": " + "TwaiKsAutodocMissing".Translate(), null);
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
                    BeginTargeting(caller, callerFaction, callerMap, callerFree);
                });
            }
            else
            {
                yield return new FloatMenuOption(description + ": " + "CommandCallRoyalAidNotEnoughFavor".Translate().CapitalizeFirst(), null);
            }
        }

        /// <summary>Starts cell targeting: the capsule lands exactly where clicked.</summary>
        public void BeginTargeting(Pawn caller, Faction faction, Map map, bool free)
        {
            this.caller = caller;
            this.map = map;
            this.faction = faction;
            this.free = free;
            float range = Range;
            Pawn targetCaller = caller;
            Map targetMap = map;
            ThingDef capsuleDef = AutodocDef;
            targetingParameters = new TargetingParameters
            {
                canTargetLocations = true,
                canTargetBuildings = false,
                canTargetPawns = false
            };
            targetingParameters.validator = delegate(TargetInfo target)
            {
                if (target.Cell.Fogged(targetMap))
                {
                    return false;
                }
                if (range > 0f && target.Cell.DistanceTo(targetCaller.Position) > range)
                {
                    return false;
                }
                if (!DropCellFinder.CanPhysicallyDropInto(target.Cell, targetMap, canRoofPunch: true))
                {
                    return false;
                }
                return capsuleDef != null
                    && GenSpawn.CanSpawnAt(capsuleDef, target.Cell, targetMap, Rot4.North);
            };
            Find.Targeter.BeginTargeting(this);
        }

        public override void DrawHighlight(LocalTargetInfo target)
        {
            if (caller != null && caller.Spawned)
            {
                GenDraw.DrawRadiusRing(caller.Position, Range, Color.white);
            }
            if (target.IsValid)
            {
                GenDraw.DrawTargetHighlight(target);
            }
        }

        public override void OrderForceTarget(LocalTargetInfo target)
        {
            ThingDef capsuleDef = AutodocDef;
            if (capsuleDef == null)
            {
                Messages.Message("TwaiKsAutodocMissing".Translate(), MessageTypeDefOf.RejectInput);
                return;
            }
            IntVec3 cell = target.Cell;
            if (!GenSpawn.CanSpawnAt(capsuleDef, cell, map, Rot4.North))
            {
                Messages.Message("TwaiKsAutodocNoRoom".Translate(), new LookTargets(cell, map),
                    MessageTypeDefOf.RejectInput, historical: false);
                return;
            }
            DropCapsule(cell, capsuleDef);
            Messages.Message("MessagePermitTransportDrop".Translate(faction.Named("FACTION")),
                new LookTargets(cell, map), MessageTypeDefOf.NeutralEvent);
            caller.royalty.GetPermit(def, faction).Notify_Used();
            if (!free)
            {
                caller.royalty.TryRemoveFavor(faction, def.royalAid.favorCost);
            }
        }

        /// <summary>
        /// The capsule rides in the vanilla supply pod. spawnWipeMode is set so
        /// the pod spawns the building itself instead of trying to place it as
        /// an item (GenPlace would not accept a building).
        /// </summary>
        private void DropCapsule(IntVec3 cell, ThingDef capsuleDef)
        {
            Thing capsule = ThingMaker.MakeThing(capsuleDef);
            ActiveTransporterInfo info = new ActiveTransporterInfo();
            info.innerContainer.TryAdd(capsule);
            info.openDelay = ActiveTransporterInfo.DefaultOpenDelay;
            info.spawnWipeMode = WipeMode.Vanish;
            DropPodUtility.MakeDropPodAt(cell, map, info, faction);
        }
    }
}
