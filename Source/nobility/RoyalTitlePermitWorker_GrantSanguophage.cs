using System.Collections.Generic;
using RimWorld;
using Verse;
using Verse.Sound;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Noble privilege: a single use turns one pawn into a sanguophage (the
    /// Biotech "vampire"), the same result the sanguophage meeting quest grants
    /// through GeneUtility.ReimplantXenogerm - but without a donor:
    /// the target gets the sanguophage xenotype, every gene of it as a xenogene,
    /// the implant sound, the xenogermination coma and a regrowing xenogerm.
    ///
    /// The permit is not a picker: it asks for the pawn with the drop-permit
    /// targeting (like every other RoyalTitlePermitWorker_Targeted), so the
    /// noble can pick themselves or anybody in the colony.
    /// </summary>
    public class RoyalTitlePermitWorker_GrantSanguophage : RoyalTitlePermitWorker_Targeted
    {
        private Faction faction;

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

        /// <summary>Starts pawn targeting; only a pawn we can turn is selectable.</summary>
        public void BeginTargeting(Pawn caller, Faction faction, Map map, bool free)
        {
            this.caller = caller;
            this.map = map;
            this.faction = faction;
            this.free = free;
            float range = RangeClamped;
            Pawn targetCaller = caller;
            targetingParameters = new TargetingParameters
            {
                canTargetSelf = true,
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
                return CanTurn(targetPawn, out _);
            };
            Find.Targeter.BeginTargeting(this);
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
            if (!CanTurn(targetPawn, out string reason))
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
            if (!CanTurn(targetPawn, out string reason))
            {
                Messages.Message(reason, targetPawn, MessageTypeDefOf.RejectInput, historical: false);
                return;
            }
            TurnInto(targetPawn);
            Messages.Message("TwaiKsSanguophageMessage".Translate(caller.Named("NOBLE"), targetPawn.Named("PAWN")),
                targetPawn, MessageTypeDefOf.PositiveEvent);
            caller.royalty.GetPermit(def, faction).Notify_Used();
            if (!free)
            {
                caller.royalty.TryRemoveFavor(faction, def.royalAid.favorCost);
            }
        }

        /// <summary>
        /// Same restrictions the vanilla xenogerm implant has: colony pawns only,
        /// no temporary faction members, no second sanguophage, no pawn already
        /// in a xenogermination coma, and the pawn's ideoligion must allow both
        /// becoming a non-preferred xenotype and spreading the bloodfeeder gene.
        /// </summary>
        private static bool CanTurn(Pawn pawn, out string reason)
        {
            reason = null;
            if (!ModsConfig.BiotechActive)
            {
                reason = "TwaiKsSanguophageNoBiotech".Translate().Resolve();
                return false;
            }
            if (pawn.genes == null)
            {
                reason = "MessageCanOnlyTargetColonistsPrisonersAndSlaves".Translate().Resolve();
                return false;
            }
            if (pawn.IsQuestLodger())
            {
                reason = "TemporaryFactionMember".Translate(pawn.Named("PAWN")).Resolve();
                return false;
            }
            if (!pawn.IsColonist && !pawn.IsPrisonerOfColony && !pawn.IsSlaveOfColony)
            {
                reason = "MessageCanOnlyTargetColonistsPrisonersAndSlaves".Translate().Resolve();
                return false;
            }
            if (pawn.genes.HasActiveGene(GeneDefOf.Hemogenic))
            {
                reason = "MessageCannotUseOnSameXenotype".Translate(pawn).Resolve();
                return false;
            }
            if (pawn.health.hediffSet.HasHediff(HediffDefOf.XenogerminationComa))
            {
                reason = "InXenogerminationComa".Translate().Resolve();
                return false;
            }
            if (ModsConfig.IdeologyActive)
            {
                bool bloodfeederAllowed = IdeoUtility.DoerWillingToDo(HistoryEventDefOf.PropagateBloodfeederGene, pawn);
                bool xenotypeAllowed = IdeoUtility.DoerWillingToDo(HistoryEventDefOf.BecomeNonPreferredXenotype, pawn)
                    || pawn.Ideo.PreferredXenotypes.Contains(XenotypeDefOf.Sanguophage);
                if (!bloodfeederAllowed || !xenotypeAllowed)
                {
                    reason = "IdeoligionForbids".Translate().Resolve();
                    return false;
                }
            }
            return true;
        }

        /// <summary>
        /// The recipient part of GeneUtility.ReimplantXenogerm, with the sanguophage
        /// xenotype standing in for a donor's own xenogerm.
        /// </summary>
        private static void TurnInto(Pawn pawn)
        {
            XenotypeDef sanguophage = XenotypeDefOf.Sanguophage;
            pawn.genes.SetXenotype(sanguophage);
            // Vanilla passes every gene as a xenogene, so a later extraction or
            // replacement behaves exactly like a real implanted xenogerm.
            pawn.genes.ClearXenogenes();
            for (int i = 0; i < sanguophage.genes.Count; i++)
            {
                pawn.genes.AddGene(sanguophage.genes[i], xenogene: true);
            }
            if (!sanguophage.soundDefOnImplant.NullOrUndefined())
            {
                sanguophage.soundDefOnImplant.PlayOneShot(SoundInfo.InMap(pawn));
            }
            pawn.health.AddHediff(HediffDefOf.XenogerminationComa);
            GeneUtility.UpdateXenogermReplication(pawn);
        }
    }
}
