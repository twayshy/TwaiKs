using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;
using Verse.Sound;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Noble privilege: picks a standard body part, calls an imperial medical
    /// shuttle and takes one colonist to an imperial clinic. The clinic cures
    /// every disease, chronic ones included, and fits the bionic prosthesis of
    /// the chosen part; other missing parts stay missing. The pawn is away for
    /// CyberClinicUtility.AwayTicks and comes back on the same shuttle.
    ///
    /// The worker mirrors the vanilla call-transport-shuttle permit: the
    /// targeter previews the shuttle, validates its 5x3 footprint and its
    /// interaction cell, and the shuttle is spawned as a building.
    /// </summary>
    public class RoyalTitlePermitWorker_CyberClinic : RoyalTitlePermitWorker_Targeted
    {
        private Faction faction;

        private CyberClinicUtility.PartOption pendingPart;

        /// <summary>
        /// The permit's range. RangeClamped takes the minimum of the def's
        /// range and the weather cap, and the cap is -1 for every vanilla
        /// weather, so the ring would disappear; the same workaround is used by
        /// the autodoc permit.
        /// </summary>
        private float Range
        {
            get
            {
                float range = def.royalAid != null ? def.royalAid.targetingRange : 0f;
                return range > 0f ? range : 44.9f;
            }
        }

        private static ThingDef ShuttleDef
        {
            get { return DefDatabase<ThingDef>.GetNamedSilentFail(Building_ImperialCyberShuttle.DefName); }
        }

        public override IEnumerable<FloatMenuOption> GetRoyalAidOptions(Map map, Pawn pawn, Faction faction)
        {
            if (AidDisabled_NewTemp(map, pawn, faction, out string reason, temperatureMatters: false))
            {
                yield return new FloatMenuOption(def.LabelCap + ": " + reason, null);
                yield break;
            }
            if (map == null || !map.IsPlayerHome)
            {
                yield return new FloatMenuOption(def.LabelCap + ": " + "TwaiKsCyberHomeOnly".Translate(), null);
                yield break;
            }
            if (ShuttleDef == null)
            {
                Log.Error("TwaiKs: thing def '" + Building_ImperialCyberShuttle.DefName
                    + "' is missing, the cyber clinic permit does nothing");
                yield return new FloatMenuOption(def.LabelCap + ": " + "TwaiKsCyberMissing".Translate(), null);
                yield break;
            }
            if (!CyberClinicUtility.HasOptions())
            {
                yield return new FloatMenuOption(def.LabelCap + ": " + "TwaiKsCyberNoParts".Translate(), null);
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
                    BeginChoosing(caller, callerFaction, callerMap, callerFree);
                });
            }
            else
            {
                yield return new FloatMenuOption(description + ": "
                    + "CommandCallRoyalAidNotEnoughFavor".Translate().CapitalizeFirst(), null);
            }
        }

        /// <summary>Asks for the body part, then for the landing cell.</summary>
        public void BeginChoosing(Pawn caller, Faction faction, Map map, bool free)
        {
            List<CyberClinicUtility.PartOption> options = CyberClinicUtility.Options();
            if (options.Count == 0)
            {
                Messages.Message("TwaiKsCyberNoParts".Translate(), MessageTypeDefOf.RejectInput);
                return;
            }
            if (RoyalTitlePermitWorker_ChooseApparelSet.ShouldRandomize(def))
            {
                BeginTargeting(caller, faction, map, free, options[Rand.Range(0, options.Count)]);
                return;
            }
            Pawn chosenCaller = caller;
            Map chosenMap = map;
            Faction chosenFaction = faction;
            bool chosenFree = free;
            Find.WindowStack.Add(new Dialog_ChooseCyberPart(options, delegate(CyberClinicUtility.PartOption option)
            {
                BeginTargeting(chosenCaller, chosenFaction, chosenMap, chosenFree, option);
            }));
        }

        /// <summary>Starts cell targeting for the shuttle landing.</summary>
        public void BeginTargeting(Pawn caller, Faction faction, Map map, bool free,
            CyberClinicUtility.PartOption part)
        {
            this.caller = caller;
            this.map = map;
            this.faction = faction;
            this.free = free;
            this.pendingPart = part;
            ThingDef shuttleDef = ShuttleDef;
            if (shuttleDef == null)
            {
                Messages.Message("TwaiKsCyberMissing".Translate(), MessageTypeDefOf.RejectInput);
                return;
            }
            float range = Range;
            Rot4 rotation = shuttleDef.defaultPlacingRot;
            targetingParameters = new TargetingParameters
            {
                canTargetSelf = false,
                canTargetLocations = true,
                canTargetPawns = false,
                canTargetBuildings = false,
                canTargetItems = false,
                canTargetFires = false
            };
            targetingParameters.validator = delegate(TargetInfo target)
            {
                if (target.Cell.Fogged(map))
                {
                    return false;
                }
                if (range > 0f && target.Cell.DistanceTo(caller.Position) > range)
                {
                    return false;
                }
                return RoyalTitlePermitWorker_CallShuttle.ShuttleCanLandHere(
                    new LocalTargetInfo(target.Cell), map, shuttleDef, rotation).Accepted;
            };
            Find.Targeter.BeginTargeting(this);
        }


        public override void DrawHighlight(LocalTargetInfo target)
        {
            if (caller != null && caller.Spawned)
            {
                GenDraw.DrawRadiusRing(caller.Position, Range, Color.white);
            }
            ThingDef shuttleDef = ShuttleDef;
            if (shuttleDef != null)
            {
                RoyalTitlePermitWorker_CallShuttle.DrawShuttleGhost(
                    target, map, shuttleDef, shuttleDef.defaultPlacingRot);
            }
            else if (target.IsValid)
            {
                GenDraw.DrawTargetHighlight(target);
            }
        }

        public override bool ValidateTarget(LocalTargetInfo target, bool showMessages = true)
        {
            if (!base.ValidateTarget(target, showMessages))
            {
                return false;
            }
            ThingDef shuttleDef = ShuttleDef;
            if (shuttleDef == null)
            {
                if (showMessages)
                {
                    Messages.Message("TwaiKsCyberMissing".Translate(), MessageTypeDefOf.RejectInput);
                }
                return false;
            }
            if (Range > 0f && target.Cell.DistanceTo(caller.Position) > Range)
            {
                if (showMessages)
                {
                    Messages.Message("TwaiKsCyberOutOfRange".Translate(), MessageTypeDefOf.RejectInput);
                }
                return false;
            }
            AcceptanceReport report = RoyalTitlePermitWorker_CallShuttle.ShuttleCanLandHere(
                target, map, shuttleDef, shuttleDef.defaultPlacingRot);
            if (!report.Accepted)
            {
                if (showMessages)
                {
                    Messages.Message(report.Reason, new LookTargets(target.Cell, map),
                        MessageTypeDefOf.RejectInput, historical: false);
                }
                return false;
            }
            return true;
        }

        public override void OnGUI(LocalTargetInfo target)
        {
            ThingDef shuttleDef = ShuttleDef;
            bool valid = target.IsValid && shuttleDef != null
                && RoyalTitlePermitWorker_CallShuttle.ShuttleCanLandHere(
                    target, map, shuttleDef, shuttleDef.defaultPlacingRot).Accepted;
            GenUI.DrawMouseAttachment(valid ? TexCommand.Attack : TexCommand.CannotShoot);
        }


        public override void OrderForceTarget(LocalTargetInfo target)
        {
            ThingDef shuttleDef = ShuttleDef;
            if (shuttleDef == null || pendingPart == null)
            {
                Messages.Message("TwaiKsCyberMissing".Translate(), MessageTypeDefOf.RejectInput);
                return;
            }
            AcceptanceReport report = RoyalTitlePermitWorker_CallShuttle.ShuttleCanLandHere(
                target, map, shuttleDef, shuttleDef.defaultPlacingRot);
            if (!report.Accepted)
            {
                Messages.Message(report.Reason, new LookTargets(target.Cell, map),
                    MessageTypeDefOf.RejectInput, historical: false);
                return;
            }
            Thing thing = ThingMaker.MakeThing(shuttleDef);
            Building_ImperialCyberShuttle shuttle = thing as Building_ImperialCyberShuttle;
            if (shuttle == null)
            {
                Log.Error("TwaiKs: thing def '" + Building_ImperialCyberShuttle.DefName
                    + "' does not use Building_ImperialCyberShuttle");
                return;
            }
            shuttle.targetPartDef = pendingPart.partDef;
            shuttle.targetImplantDef = pendingPart.implantDef;
            shuttle.targetSide = pendingPart.side;
            shuttle.targetNounKey = pendingPart.nounKey;
            // The shuttle flies in instead of appearing on the pad: it descends
            // inside a skyfaller and the building itself shows up at touchdown,
            // with its own message and the landing sound of the skyfaller def.
            if (!Building_ImperialCyberShuttle.LandWithAnimation(
                shuttle, target.Cell, map, shuttleDef.defaultPlacingRot))
            {
                GenSpawn.Spawn(shuttle, target.Cell, map, shuttleDef.defaultPlacingRot);
                SoundDef landing = DefDatabase<SoundDef>.GetNamedSilentFail("Shuttle_Landing");
                if (landing != null)
                {
                    landing.PlayOneShot(SoundInfo.InMap(new TargetInfo(target.Cell, map)));
                }
            }
            Messages.Message("TwaiKsCyberIncoming".Translate(), new LookTargets(target.Cell, map),
                MessageTypeDefOf.NeutralEvent, historical: false);
            caller.royalty.GetPermit(def, faction).Notify_Used();
            if (!free)
            {
                caller.royalty.TryRemoveFavor(faction, def.royalAid.favorCost);
            }
            pendingPart = null;
        }

    }
}
