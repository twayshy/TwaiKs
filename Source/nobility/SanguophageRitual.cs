using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// The sanguophages' sacrifice: the vanilla sacrifice letter, memories and
    /// outcome table, plus a line with the approval the circle paid. Attachable
    /// rewards (seed pods, inspirations) are switched off in the def, and the
    /// consumable extras are deliberately not applied.
    /// </summary>
    public class RitualOutcomeEffectWorker_SanguophageSacrifice : RitualOutcomeEffectWorker_FromQuality
    {
        public RitualOutcomeEffectWorker_SanguophageSacrifice()
        {
        }

        public RitualOutcomeEffectWorker_SanguophageSacrifice(RitualOutcomeEffectDef def) : base(def)
        {
        }

        public override void Apply(float progress, Dictionary<Pawn, int> totalPresence,
            LordJob_Ritual jobRitual)
        {
            float quality = GetQuality(jobRitual, progress);
            RitualOutcomePossibility outcome = GetOutcome(quality, jobRitual);
            LookTargets letterLookTargets = jobRitual.selectedTarget;
            string text = outcome.description.Formatted(jobRitual.Ritual.Label).CapitalizeFirst();
            string moodBreakdown = def.OutcomeMoodBreakdown(outcome);
            if (!moodBreakdown.NullOrEmpty())
            {
                text = text + "\n\n" + moodBreakdown;
            }
            text = text + "\n\n" + OutcomeQualityBreakdownDesc(quality, progress, jobRitual);

            SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
            if (approval != null && approval.joined)
            {
                int reward = Mathf.RoundToInt(
                    Mathf.Lerp(SanguophageRitual.MinPoints, SanguophageRitual.MaxPoints, quality));
                text = text + "\n\n" + "TwaiKsSanguophageSacrificeOutcome".Translate(reward);
                approval.Award(reward);
            }

            Find.LetterStack.ReceiveLetter(
                "OutcomeLetterLabel".Translate(outcome.label.Named("OUTCOMELABEL"),
                    jobRitual.Ritual.Label.Named("RITUALLABEL")),
                text, outcome.Positive ? LetterDefOf.RitualOutcomePositive : LetterDefOf.RitualOutcomeNegative,
                letterLookTargets);
            foreach (KeyValuePair<Pawn, int> item in totalPresence)
            {
                if (!outcome.roleIdsNotGainingMemory.NullOrEmpty())
                {
                    RitualRole role = jobRitual.assignments.RoleForPawn(item.Key);
                    if (role != null && outcome.roleIdsNotGainingMemory.Contains(role.id))
                    {
                        continue;
                    }
                }
                if (outcome.memory != null)
                {
                    GiveMemoryToPawn(item.Key, outcome.memory, jobRitual);
                }
            }
        }
    }

    /// <summary>
    /// Puts the sacrifice into the player's ideology. Vanilla keeps rituals in
    /// memes and regenerates them with the ideoligion, so a mod that adds one to
    /// a running colony has to add the precept by hand: PreceptMaker creates it
    /// from our PreceptDef, and Ideo.AddPrecept fills it with the ritual pattern
    /// (behaviour + outcome).
    /// </summary>
    public static class SanguophageRitual
    {
        public const string PreceptDefName = "TwaiKsPrecept_SanguophageSacrifice";
        public const string PatternDefName = "TwaiKsPattern_SanguophageSacrifice";

        /// <summary>Approval for a botched ritual and for a perfect one.</summary>
        public const int MinPoints = 8;
        public const int MaxPoints = 20;

        public static Ideo PlayerIdeo()
        {
            if (!ModsConfig.IdeologyActive || Find.IdeoManager == null
                || Find.IdeoManager.classicMode)
            {
                return null;
            }
            Faction player = Faction.OfPlayer;
            return player?.ideos?.PrimaryIdeo;
        }

        /// <summary>True when the sacrifice is already a precept of the player's ideoligion.</summary>
        public static bool HasRitual(Ideo ideo)
        {
            if (ideo == null)
            {
                return false;
            }
            PreceptDef def = DefDatabase<PreceptDef>.GetNamedSilentFail(PreceptDefName);
            if (def == null)
            {
                return false;
            }
            foreach (Precept precept in ideo.PreceptsListForReading)
            {
                if (precept.def == def)
                {
                    return true;
                }
            }
            return false;
        }

        /// <summary>Adds the sacrifice to the player's ideoligion; false if it is already there.</summary>
        public static bool EnsureInPlayerIdeo()
        {
            if (!NobilityFeature.Enabled)
            {
                return false;
            }
            Ideo ideo = PlayerIdeo();
            if (ideo == null)
            {
                Log.Message("[TwaiKs] sacrifice: no player ideoligion (Ideology inactive, " +
                    "classic mode, or the colony has none)");
                return false;
            }
            if (HasRitual(ideo))
            {
                Log.Message("[TwaiKs] sacrifice: already in the ideoligion, refreshing it");
                // A precept saved before this version still carries the old
                // worker and the old behaviour (no killing stages), and it may
                // have been rolled as a date ritual with an attached reward.
                ApplyFixes(PlayerSacrifice());
                return false;
            }
            PreceptDef def = DefDatabase<PreceptDef>.GetNamedSilentFail(PreceptDefName);
            RitualPatternDef pattern = DefDatabase<RitualPatternDef>.GetNamedSilentFail(PatternDefName);
            if (def == null || pattern == null)
            {
                Log.Message("[TwaiKs] sacrifice: defs missing, precept=" + (def != null) +
                    " pattern=" + (pattern != null));
                return false;
            }
            Precept precept = PreceptMaker.MakePrecept(def);
            ideo.AddPrecept(precept, init: true, null, pattern);
            ApplyFixes(PlayerSacrifice());
            Log.Message("[TwaiKs] sacrifice: precept added to " + ideo.name);
            return true;
        }

        /// <summary>Brings an already saved sacrifice in line with the current defs.</summary>
        public static void ApplyFixes(Precept_Ritual ritual)
        {
            if (ritual == null || ritual.def == null || ritual.def.ritualPatternBase == null)
            {
                Log.Message("[TwaiKs] sacrifice: cannot refresh, the precept or its pattern is missing");
                return;
            }
            RitualPatternDef pattern = ritual.def.ritualPatternBase;
            if (pattern.ritualBehavior != null)
            {
                ritual.behavior = pattern.ritualBehavior.GetInstance();
            }
            if (pattern.ritualOutcomeEffect != null)
            {
                ritual.outcomeEffect = pattern.ritualOutcomeEffect.GetInstance();
            }
            // A precept created while the vanilla animal sacrifice was still in
            // place keeps its animal pattern, date trigger and reward; pull every
            // field over to our pattern so it becomes an anytime blood ritual.
            ritual.sourcePattern = pattern;
            if (pattern.nameMaker != null)
            {
                ritual.nameMaker = pattern.nameMaker;
            }
            ritual.shortDescOverride = pattern.shortDescOverride;
            ritual.descOverride = pattern.descOverride;
            ritual.iconPathOverride = pattern.iconPathOverride;
            ritual.cancelIconPathOverride = pattern.cancelIconPathOverride;
            ritual.patternGroupTag = pattern.patternGroupTag;
            ritual.obligationTriggers.Clear();
            if (ritual.activeObligations != null)
            {
                ritual.activeObligations.Clear();
            }
            ritual.attachableOutcomeEffect = null;
            ritual.generatedAttachedReward = false;
            ritual.canBeAnytime = pattern.canStartAnytime;
            ritual.isAnytime = pattern.alwaysStartAnytime || pattern.canStartAnytime;
            ritual.RegenerateName();
            Log.Message("[TwaiKs] sacrifice: refreshed, anytime=" + ritual.isAnytime +
                " triggers=" + ritual.obligationTriggers.Count);
        }

        /// <summary>The sacrifice precept of the player's ideoligion, or null.</summary>
        public static Precept_Ritual PlayerSacrifice()
        {
            Ideo ideo = PlayerIdeo();
            if (ideo == null)
            {
                return null;
            }
            foreach (Precept precept in ideo.PreceptsListForReading)
            {
                if (precept is Precept_Ritual ritual && ritual.def != null
                    && ritual.def.defName == PreceptDefName)
                {
                    return ritual;
                }
            }
            return null;
        }

        /// <summary>
        /// The sacrifice inherits SacrificeBehaviorBase, whose preceptRequirements
        /// demand an altar precept (ThingDef.isAltar) in the ideoligion. Without
        /// one vanilla refuses to start the ritual.
        /// </summary>
        public static bool HasAltar(Ideo ideo)
        {
            if (ideo == null)
            {
                return false;
            }
            foreach (Precept precept in ideo.PreceptsListForReading)
            {
                if (precept is Precept_Building building && building.ThingDef != null
                    && building.ThingDef.isAltar)
                {
                    return true;
                }
            }
            return false;
        }

        /// <summary>Adds an altar building precept to the player's ideoligion; false if one exists.</summary>
        public static bool EnsureAltarInPlayerIdeo()
        {
            Ideo ideo = PlayerIdeo();
            if (ideo == null || HasAltar(ideo))
            {
                return false;
            }
            PreceptRequirement_Altar requirement = new PreceptRequirement_Altar();
            Precept precept = requirement.MakePrecept(ideo);
            if (precept == null)
            {
                return false;
            }
            ideo.AddPrecept(precept, init: true);
            return true;
        }
    }
}
