using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Noble privilege: a sanguophage hypnotises one enemy human, who then fights
    /// for the colony for three days as a slave - blissfully happy, feeling half
    /// the pain and unable to rebel. When the hypnosis wears off the pawn drops
    /// unconscious for twelve hours and wakes up back in its own faction, hostile
    /// again (the timer and the faction return live in
    /// HediffComp_CombatHypnosis).
    ///
    /// The permit is not a picker: it asks for a pawn with the usual
    /// RoyalTitlePermitWorker_Targeted targeting, so the noble can point at any
    /// hostile human on the map.
    /// </summary>
    public class RoyalTitlePermitWorker_SanguophageHypnosis : RoyalTitlePermitWorker_Targeted
    {
        private Faction faction;

        /// <summary>
        /// The permit's own range. RangeClamped cannot be used here: it takes the
        /// minimum of royalAid.targetingRange and the weather maxRangeCap, and that
        /// cap is -1 for every vanilla weather. The result is -1, so any
        /// "range > 0" check silently drops the limit and the whole map becomes a
        /// valid target.
        /// </summary>
        private float Range
        {
            get
            {
                float range = def.royalAid != null ? def.royalAid.targetingRange : 0f;
                return range > 0f ? range : 39.9f;
            }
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
                    BeginTargeting(caller, callerFaction, callerMap, callerFree);
                });
            }
            else
            {
                yield return new FloatMenuOption(description + ": " + "CommandCallRoyalAidNotEnoughFavor".Translate().CapitalizeFirst(), null);
            }
        }

        /// <summary>Starts pawn targeting; only a hostile human is selectable.</summary>
        public void BeginTargeting(Pawn caller, Faction faction, Map map, bool free)
        {
            this.caller = caller;
            this.map = map;
            this.faction = faction;
            this.free = free;
            float range = Range;
            Pawn targetCaller = caller;
            targetingParameters = new TargetingParameters
            {
                canTargetSelf = false,
                canTargetPawns = true,
                canTargetHumans = true,
                canTargetAnimals = false,
                canTargetMechs = false,
                canTargetSubhumans = false,
                canTargetEntities = false,
                canTargetBuildings = false,
                canTargetItems = false,
                canTargetFires = false,
                canTargetPlants = false,
                canTargetCorpses = false,
                canTargetLocations = false,
                mapObjectTargetsMustBeAutoAttackable = false
            };
            targetingParameters.validator = delegate(TargetInfo target)
            {
                Pawn targetPawn = target.Thing as Pawn;
                if (targetPawn == null)
                {
                    return false;
                }
                if (range > 0f && target.Cell.DistanceTo(targetCaller.Position) > range)
                {
                    return false;
                }
                return CanHypnotise(targetPawn, out _);
            };
            Find.Targeter.BeginTargeting(this);
        }

        /// <summary>
        /// The base version draws the ring with RangeClamped, which is -1 with the
        /// vanilla weather cap, so no ring would be visible at all.
        /// </summary>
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

        /// <summary>
        /// Warns under the cursor when the clicked pawn belongs to a faction that is
        /// not at war with the colony: hypnotising it will anger the faction the
        /// same way capturing one of its members does.
        /// </summary>
        public override void OnGUI(LocalTargetInfo target)
        {
            Pawn targetPawn = target.Pawn;
            bool valid = targetPawn != null && CanHypnotise(targetPawn, out _);
            string warning = string.Empty;
            if (valid && targetPawn.Faction != null && !targetPawn.Faction.HostileTo(Faction.OfPlayer))
            {
                warning = "AngersFaction".Translate().CapitalizeFirst();
            }
            GenUI.DrawMouseAttachment(valid ? TexCommand.Attack : TexCommand.CannotShoot, warning);
        }

        public override bool ValidateTarget(LocalTargetInfo target, bool showMessages = true)
        {
            if (!base.ValidateTarget(target, showMessages))
            {
                return false;
            }
            Pawn targetPawn = target.Pawn;
            if (targetPawn == null)
            {
                return false;
            }
            if (!CanHypnotise(targetPawn, out string reason))
            {
                if (showMessages)
                {
                    Messages.Message(reason, targetPawn, MessageTypeDefOf.RejectInput, historical: false);
                }
                return false;
            }
            return true;
        }

        /// <summary>Called by the targeter once the player clicked a valid pawn.</summary>
        public override void OrderForceTarget(LocalTargetInfo target)
        {
            Pawn targetPawn = target.Pawn;
            if (targetPawn == null)
            {
                return;
            }
            if (!CanHypnotise(targetPawn, out string reason))
            {
                Messages.Message(reason, targetPawn, MessageTypeDefOf.RejectInput, historical: false);
                return;
            }
            HediffDef hediffDef = ResolveHediff();
            if (hediffDef == null)
            {
                return;
            }
            Faction targetFaction = targetPawn.Faction;
            if (targetFaction != null && !targetFaction.HostileTo(Faction.OfPlayer))
            {
                // Exactly what vanilla charges for capturing a member of a neutral
                // or allied faction: goodwill drops to -75 and the faction turns
                // hostile. Raiders are hostile already, so nothing happens there.
                Messages.Message("MessageCapturingWillAngerFaction".Translate(targetPawn.Named("PAWN")),
                    targetPawn, MessageTypeDefOf.CautionInput, historical: false);
                targetFaction.Notify_MemberCaptured(targetPawn, Faction.OfPlayer);
            }
            Hypnotise(targetPawn, hediffDef);
            Messages.Message("TwaiKsHypnosisMessage".Translate(caller.Named("NOBLE"), targetPawn.Named("PAWN")),
                targetPawn, MessageTypeDefOf.PositiveEvent);
            caller.royalty.GetPermit(def, faction).Notify_Used();
            if (!free)
            {
                caller.royalty.TryRemoveFavor(faction, def.royalAid.favorCost);
            }
        }

        /// <summary>
        /// Any human of another faction can be picked - hostile, neutral or allied.
        /// Hypnotising a neutral or allied pawn angers that faction (see
        /// OrderForceTarget); a raider is at war already, so there is nothing to
        /// anger. Slaves, prisoners, quest lodgers, subhumans, hidden factions and
        /// pawns that already carry a hypnosis are refused.
        /// </summary>
        private static bool CanHypnotise(Pawn pawn, out string reason)
        {
            reason = null;
            bool valid = pawn != null && !pawn.Dead && !pawn.Destroyed
                && pawn.RaceProps.Humanlike && !pawn.IsSubhuman
                && pawn.Faction != null && pawn.Faction != Faction.OfPlayer
                && !pawn.Faction.Hidden
                && !pawn.IsPrisonerOfColony && !pawn.IsSlaveOfColony
                && !pawn.IsQuestLodger() && !ThrallUtility.IsThrall(pawn);
            if (!valid)
            {
                reason = "TwaiKsHypnosisInvalidTarget".Translate().Resolve();
            }
            return valid;
        }

        /// <summary>The hediff the permit puts on the pawn (name comes from the def).</summary>
        private HediffDef ResolveHediff()
        {
            HypnosisPermitExtension options = def.GetModExtension<HypnosisPermitExtension>();
            string defName = options != null && !options.hediff.NullOrEmpty()
                ? options.hediff : ThrallUtility.CombatHypnosisName;
            HediffDef hediffDef = DefDatabase<HediffDef>.GetNamedSilentFail(defName);
            if (hediffDef == null)
            {
                Log.Error("TwaiKs: hediff '" + defName + "' is missing, the hypnosis permit does nothing");
            }
            return hediffDef;
        }

        /// <summary>
        /// Puts the combat hypnosis on the brain and makes the pawn a slave of the
        /// colony. The hediff goes first: its comp remembers the faction the pawn
        /// comes from before the guest tracker changes sides.
        /// </summary>
        private void Hypnotise(Pawn pawn, HediffDef hediffDef)
        {
            Faction originalFaction = pawn.Faction;
            BodyPartRecord brain = pawn.health.hediffSet.GetBrain();
            Hediff hediff = brain != null
                ? pawn.health.AddHediff(hediffDef, brain)
                : pawn.health.AddHediff(hediffDef);
            HediffComp_CombatHypnosis comp = hediff != null ? hediff.TryGetComp<HediffComp_CombatHypnosis>() : null;
            if (comp != null)
            {
                comp.OriginalFaction = originalFaction;
            }
            // The guest tracker sets the player faction and remembers the original
            // one in slaveFaction; the comp above keeps its own copy.
            pawn.guest.SetGuestStatus(Faction.OfPlayer, GuestStatus.Slave);
            pawn.workSettings?.EnableAndInitializeIfNotAlreadyInitialized();
        }
    }
}
