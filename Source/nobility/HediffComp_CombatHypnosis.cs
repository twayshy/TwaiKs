using RimWorld;
using RimWorld.Planet;
using Verse;
using Verse.AI;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Settings of the combat hypnosis: how long the thrall serves, how long the
    /// crash after it lasts, the severity that switches the hediff into the crash
    /// stage and the memory thought that carries the mood bonus.
    /// </summary>
    public class HediffCompProperties_CombatHypnosis : HediffCompProperties
    {
        public float hypnosisDays = 3f;

        public float crashHours = 12f;

        public float crashSeverity = 1f;

        public ThoughtDef thought;

        public HediffCompProperties_CombatHypnosis()
        {
            compClass = typeof(HediffComp_CombatHypnosis);
        }
    }

    /// <summary>
    /// Two-phase hypnosis of an enemy pawn.
    ///
    /// Phase 1 (hypnosisDays): the pawn is a slave of the colony, blissfully
    /// happy thanks to the thought, feels half the pain and cannot rebel (the
    /// rebellion and alert patches treat it as a thrall).
    ///
    /// Phase 2 (crashHours): the moment the timer runs out the pawn drops
    /// unconscious - the second hediff stage caps Consciousness, the same way
    /// vanilla anesthesia does it. When the crash is over the hediff removes
    /// itself and the pawn is handed back to the faction it came from, hostile
    /// again.
    ///
    /// The faction is stored here because the guest tracker's slaveFaction is
    /// only a fallback: the guest status is wiped the moment the pawn changes
    /// faction, this value survives.
    /// </summary>
    public class HediffComp_CombatHypnosis : HediffComp
    {
        private int ticksLeft;

        private bool crashing;

        private bool shouldRemove;

        private Faction originalFaction;

        public HediffCompProperties_CombatHypnosis Props => (HediffCompProperties_CombatHypnosis)props;

        /// <summary>Set by the worker before the pawn is made a slave.</summary>
        public Faction OriginalFaction
        {
            get { return originalFaction; }
            set { originalFaction = value; }
        }

        public override bool CompShouldRemove => shouldRemove;

        public override void CompPostMake()
        {
            base.CompPostMake();
            ticksLeft = TicksOf(Props.hypnosisDays, GenDate.TicksPerDay);
        }

        public override void CompPostPostAdd(DamageInfo? dinfo)
        {
            base.CompPostPostAdd(dinfo);
            if (originalFaction == null)
            {
                // The worker adds the hediff before the slave status, so this is
                // still the enemy faction of the pawn.
                originalFaction = Pawn.Faction;
            }
            AddThought();
        }

        public override void CompPostTick(ref float severityAdjustment)
        {
            if (shouldRemove || Pawn.Dead)
            {
                return;
            }
            if (ticksLeft > 0)
            {
                ticksLeft--;
            }
            if (ticksLeft > 0)
            {
                // The memory is saved with the pawn; this only restores it when it
                // was lost (or when a save predates the thought).
                if (Pawn.IsHashIntervalTick(2500))
                {
                    AddThought();
                }
                return;
            }
            if (!crashing)
            {
                StartCrash();
            }
            else
            {
                // Removed by the health tracker, which then calls
                // CompPostPostRemoved and hands the pawn back.
                shouldRemove = true;
            }
        }

        private void StartCrash()
        {
            crashing = true;
            ticksLeft = TicksOf(Props.crashHours, GenDate.TicksPerHour);
            ReleaseFromColony();
            parent.Severity = Props.crashSeverity;
            if (Pawn.Spawned && Pawn.Faction != null && Pawn.Faction != Faction.OfPlayer)
            {
                Messages.Message("TwaiKsHypnosisCrash".Translate(Pawn.Named("PAWN")),
                    Pawn, MessageTypeDefOf.NeutralEvent);
            }
        }

        public override void CompPostPostRemoved()
        {
            base.CompPostPostRemoved();
            // The pawn was handed back when the crash started; a prisoner (or a pawn
            // the player sold, re-enslaved or emancipated in the meantime) must stay
            // exactly as it is, so only the mood thought is removed here.
            RemoveThought();
        }

        /// <summary>
        /// The three days are over: the pawn stops being a slave and goes back to
        /// its own faction right away, while the crash keeps it unconscious. The
        /// order matters: GenAI.CanBeCaptured refuses to capture a downed slave of
        /// the colony, but any downed pawn of another faction can be captured, so
        /// these twelve hours are the window to take the thrall prisoner. Nothing
        /// here touches faction goodwill - the pawn's attitude follows the faction
        /// relation, and a neutral or allied faction was already angered by the
        /// worker when the hypnosis was applied.
        /// </summary>
        private void ReleaseFromColony()
        {
            if (Pawn.Dead || Pawn.Destroyed || Pawn.Faction != Faction.OfPlayer)
            {
                return;
            }
            Faction faction = originalFaction;
            if (faction == null && Pawn.guest != null)
            {
                faction = Pawn.guest.SlaveFaction;
            }
            if (faction == null || faction == Faction.OfPlayer)
            {
                return;
            }
            if (Pawn.GetCaravan() != null)
            {
                // A thrall on the road: there is no map to be captured on, so the
                // pawn simply leaves the caravan and becomes a world pawn of its
                // faction again.
                Pawn.GetCaravan().RemovePawn(Pawn);
                Pawn.SetFaction(faction);
                Find.WorldPawns.PassToWorld(Pawn);
                return;
            }
            // A carried pawn or a pawn lying in a player bed is not a capture target
            // (HealthAIUtility.WantsToBeRescued refuses both), so put it on the
            // floor before changing sides.
            if (Pawn.CarriedBy != null)
            {
                Pawn.CarriedBy.carryTracker.TryDropCarriedThing(Pawn.PositionHeld, ThingPlaceMode.Near, out _);
            }
            if (Pawn.InBed())
            {
                Pawn.jobs.EndCurrentJob(JobCondition.InterruptForced);
            }
            // SetFaction clears the guest status by itself, so the slave is gone the
            // same tick the pawn changes sides.
            Pawn.SetFaction(faction);
        }

        private void AddThought()
        {
            if (Props.thought == null || Pawn.needs?.mood?.thoughts?.memories == null)
            {
                return;
            }
            MemoryThoughtHandler memories = Pawn.needs.mood.thoughts.memories;
            Thought_Memory memory = memories.GetFirstMemoryOfDef(Props.thought);
            if (memory == null)
            {
                memories.TryGainMemory(Props.thought);
                memory = memories.GetFirstMemoryOfDef(Props.thought);
            }
            if (memory != null)
            {
                // The mood bonus must not fade before the hypnosis does.
                memory.permanent = true;
            }
        }

        private void RemoveThought()
        {
            if (Props.thought == null || Pawn.needs?.mood?.thoughts?.memories == null)
            {
                return;
            }
            MemoryThoughtHandler memories = Pawn.needs.mood.thoughts.memories;
            Thought_Memory memory = memories.GetFirstMemoryOfDef(Props.thought);
            if (memory != null)
            {
                memories.RemoveMemory(memory);
            }
        }

        public override string CompLabelInBracketsExtra
        {
            get
            {
                if (ticksLeft <= 0)
                {
                    return null;
                }
                if (ticksLeft < 2500)
                {
                    return ticksLeft.ToStringSecondsFromTicks("F0");
                }
                return ticksLeft.ToStringTicksToPeriod(allowSeconds: true, shortForm: true,
                    canUseDecimals: true, allowYears: true);
            }
        }

        public override void CompExposeData()
        {
            base.CompExposeData();
            Scribe_Values.Look(ref ticksLeft, "ticksLeft", 0);
            Scribe_Values.Look(ref crashing, "crashing", defaultValue: false);
            Scribe_Values.Look(ref shouldRemove, "shouldRemove", defaultValue: false);
            Scribe_References.Look(ref originalFaction, "originalFaction");
        }

        private static int TicksOf(float amount, int ticksPerUnit)
        {
            return (int)(amount * ticksPerUnit);
        }
    }
}
