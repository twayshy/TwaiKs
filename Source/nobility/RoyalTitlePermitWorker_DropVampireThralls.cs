using System.Collections.Generic;
using RimWorld;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Noble privilege: asks the Empire for a pair of sanguophage thralls - humans
    /// who are already hypnotised slaves. They are generated like the vanilla
    /// Biotech thrall pawn kind (random backstory, traits and skills), but both
    /// combat skills are rolled from the permit's floor upwards, they arrive as
    /// slaves of the colony and carry the permanent hypnosis hediff that slows
    /// every kind of work down and stops them from ever rebelling.
    ///
    /// The permit is not a picker: like the base mod's CallPawns worker it asks
    /// for a drop cell and delivers the pawns by drop pod.
    /// </summary>
    public class RoyalTitlePermitWorker_DropVampireThralls : RoyalTitlePermitWorker_Targeted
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

        /// <summary>Starts cell targeting for the pod drop (map only).</summary>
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

        /// <summary>Called by the targeter once the player clicked a drop cell.</summary>
        public override void OrderForceTarget(LocalTargetInfo target)
        {
            DropThralls(target.Cell);
        }

        private void DropThralls(IntVec3 cell)
        {
            ThrallPermitExtension options = def.GetModExtension<ThrallPermitExtension>();
            int count = options != null && options.count > 0 ? options.count : 1;
            int dropped = 0;
            for (int i = 0; i < count; i++)
            {
                Pawn thrall = GenerateThrall(options, i);
                if (thrall == null)
                {
                    continue;
                }
                // One pod per pawn, the same way the base mod's CallPawns worker
                // delivers its colonists.
                TradeUtility.SpawnDropPod(cell + new IntVec3(i, 0, 0), map, thrall);
                dropped++;
            }
            if (dropped == 0)
            {
                Messages.Message("HMCNothingChosen".Translate().Resolve(), MessageTypeDefOf.RejectInput);
                return;
            }
            Messages.Message("MessagePermitTransportDrop".Translate(faction.Named("FACTION")), new LookTargets(cell, map), MessageTypeDefOf.NeutralEvent);
            caller.royalty.GetPermit(def, faction).Notify_Used();
            if (!free)
            {
                caller.royalty.TryRemoveFavor(faction, def.royalAid.favorCost);
            }
        }

        /// <summary>
        /// One thrall: the vanilla Biotech thrall pawn kind, forced to a baseliner
        /// human, then turned into a slave of the colony and given the hypnosis.
        /// </summary>
        private static Pawn GenerateThrall(ThrallPermitExtension options, int index)
        {
            PawnKindDef kind = PawnKindDefOf.SanguophageThrall;
            if (kind == null)
            {
                // Biotech is a hard requirement of this permit (it lives in the
                // Biotech-gated folder), but a def replacement from another mod
                // could still remove the kind.
                kind = PawnKindDefOf.Slave;
            }
            if (kind == null)
            {
                Log.Error("TwaiKs: neither SanguophageThrall nor Slave pawn kind is loaded, the thrall permit cannot spawn anybody");
                return null;
            }
            PawnGenerationRequest request = new PawnGenerationRequest(
                kind,
                Faction.OfPlayer,
                PawnGenerationContext.NonPlayer,
                forceGenerateNewPawn: true,
                canGeneratePawnRelations: false,
                mustBeCapableOfViolence: true,
                colonistRelationChanceFactor: 0f,
                allowPregnant: false,
                forcedXenotype: ModsConfig.BiotechActive ? XenotypeDefOf.Baseliner : null);
            Pawn pawn = PawnGenerator.GeneratePawn(request);
            if (pawn == null || pawn.guest == null)
            {
                Log.Error("TwaiKs: pawn generation for the thrall permit failed");
                return null;
            }
            // The generator makes a player-faction pawn; the guest tracker turns
            // it into a slave of that faction (the vanilla path a purchased or
            // enslaved pawn takes).
            pawn.guest.SetGuestStatus(Faction.OfPlayer, GuestStatus.Slave);
            pawn.workSettings?.EnableAndInitializeIfNotAlreadyInitialized();
            RollCombatSkills(pawn, options);
            AddHypnosis(pawn, options);
            return pawn;
        }

        /// <summary>Every stat stays random, only the combat skills get a floor.</summary>
        private static void RollCombatSkills(Pawn pawn, ThrallPermitExtension options)
        {
            if (pawn.skills == null)
            {
                return;
            }
            int min = options != null ? options.minCombatSkill : 10;
            int max = options != null ? options.maxCombatSkill : 20;
            if (max < min)
            {
                max = min;
            }
            RollSkill(pawn, SkillDefOf.Shooting, min, max);
            RollSkill(pawn, SkillDefOf.Melee, min, max);
        }

        private static void RollSkill(Pawn pawn, SkillDef skillDef, int min, int max)
        {
            SkillRecord skill = pawn.skills.GetSkill(skillDef);
            if (skill != null)
            {
                skill.Level = Rand.RangeInclusive(min, max);
            }
        }

        /// <summary>
        /// The hypnosis sits on the brain, cannot be cured and cannot be removed by
        /// part restoration. A missing hediff def is a broken mod list, not a
        /// reason to fail the whole drop.
        /// </summary>
        private static void AddHypnosis(Pawn pawn, ThrallPermitExtension options)
        {
            string defName = options != null && !options.hediff.NullOrEmpty()
                ? options.hediff : "TwaiKs_VampireThrallHypnosis";
            HediffDef hediff = DefDatabase<HediffDef>.GetNamedSilentFail(defName);
            if (hediff == null)
            {
                Log.Error("TwaiKs: hediff '" + defName + "' is missing, the thrall arrives without hypnosis");
                return;
            }
            BodyPartRecord brain = pawn.health.hediffSet.GetBrain();
            if (brain != null)
            {
                pawn.health.AddHediff(hediff, brain);
            }
            else
            {
                pawn.health.AddHediff(hediff);
            }
        }
    }
}
