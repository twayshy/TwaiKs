using System.Collections.Generic;
using RimWorld;
using Verse;
using Verse.AI;
using Verse.Sound;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// The one-use autodoc capsule the permit drops: a cryptosleep casket that
    /// does not put anybody to sleep for years but cures them.
    ///
    /// A colonist ordered inside is treated for three hours and then let out by
    /// the building itself; the treatment cures every curable hediff (wounds,
    /// infections, diseases) but never restores a missing part, so lost limbs
    /// and destroyed organs stay lost. Twelve hours after the drop the capsule
    /// shuts down and destroys itself with DestroyMode.Vanish, which leaves no
    /// explosion and no slag. If somebody is still inside at that moment, the
    /// shutdown waits until the treatment is over and the pawn is out.
    ///
    /// The building inherits the vanilla casket, so entering is the vanilla
    /// EnterCryptosleepCasket job: the pawn despawns into the container, the
    /// building ticks while it is on the map, and EjectContents spawns the pawn
    /// back next to the capsule.
    /// </summary>
    public class Building_Autodoc : Building_CryptosleepCasket
    {
        public const int TreatmentTicks = GenDate.TicksPerHour * 3;

        public const int LifetimeTicks = GenDate.TicksPerHour * 12;

        /// <summary>Ticks since the capsule landed; the twelve-hour clock.</summary>
        private int ageTicks;

        /// <summary>Ticks left for the current patient, -1 when nobody is inside.</summary>
        private int treatmentTicksLeft = -1;

        /// <summary>Twelve hours are over; the capsule leaves as soon as it is empty.</summary>
        private bool shuttingDown;

        public Pawn Occupant
        {
            get
            {
                if (innerContainer == null || innerContainer.Count != 1)
                {
                    return null;
                }
                return innerContainer[0] as Pawn;
            }
        }

        public override void ExposeData()
        {
            base.ExposeData();
            Scribe_Values.Look(ref ageTicks, "ageTicks", 0);
            Scribe_Values.Look(ref treatmentTicksLeft, "treatmentTicksLeft", -1);
            Scribe_Values.Look(ref shuttingDown, "shuttingDown", false);
        }

        public override void SpawnSetup(Map map, bool respawningAfterLoad)
        {
            base.SpawnSetup(map, respawningAfterLoad);
            if (!respawningAfterLoad)
            {
                ageTicks = 0;
            }
            if (Occupant != null && treatmentTicksLeft < 0)
            {
                treatmentTicksLeft = TreatmentTicks;
            }
        }

        /// <summary>Only an empty capsule takes one humanlike pawn at a time.</summary>
        public override bool Accepts(Thing thing)
        {
            return Occupant == null
                && thing is Pawn pawn
                && pawn.RaceProps.Humanlike
                && base.Accepts(thing);
        }

        /// <summary>
        /// The right-click option replaces the vanilla casket menu: the vanilla
        /// one warns that the pawn will never come out on its own, which is the
        /// opposite of what this capsule does.
        /// </summary>
        public override IEnumerable<FloatMenuOption> GetFloatMenuOptions(Pawn myPawn)
        {
            if (Occupant != null)
            {
                yield return new FloatMenuOption(
                    "TwaiKsEnterAutodoc".Translate() + ": " + "TwaiKsAutodocOccupied".Translate(), null);
                yield break;
            }
            if (shuttingDown)
            {
                yield return new FloatMenuOption(
                    "TwaiKsEnterAutodoc".Translate() + ": " + "TwaiKsAutodocShuttingDown".Translate(), null);
                yield break;
            }
            if (!myPawn.RaceProps.Humanlike || myPawn.IsQuestLodger()
                || (!myPawn.IsColonist && !myPawn.IsPrisonerOfColony && !myPawn.IsSlaveOfColony))
            {
                yield break;
            }
            Pawn patient = myPawn;
            yield return new FloatMenuOption("TwaiKsEnterAutodoc".Translate(), delegate
            {
                Job job = JobMaker.MakeJob(JobDefOf.EnterCryptosleepCasket, this);
                patient.jobs.TryTakeOrderedJob(job, JobTag.Misc, requestQueueing: true);
            });
        }

        /// <summary>No manual ejection: the capsule decides when the patient is done.</summary>
        public override IEnumerable<Gizmo> GetGizmos()
        {
            return new List<Gizmo>();
        }

        protected override void Tick()
        {
            base.Tick();
            if (Destroyed)
            {
                return;
            }
            ageTicks++;
            Pawn occupant = Occupant;
            if (occupant == null)
            {
                treatmentTicksLeft = -1;
            }
            else
            {
                if (treatmentTicksLeft < 0)
                {
                    treatmentTicksLeft = TreatmentTicks;
                }
                treatmentTicksLeft--;
                if (treatmentTicksLeft <= 0)
                {
                    Heal(occupant);
                    EjectContents();
                    Messages.Message("TwaiKsAutodocHealedMessage".Translate(occupant.LabelShortCap),
                        occupant, MessageTypeDefOf.PositiveEvent, historical: false);
                }
            }
            if (!shuttingDown && ageTicks >= LifetimeTicks)
            {
                // The twelve hours are over; with a patient inside the capsule
                // waits for the treatment to finish before leaving.
                shuttingDown = true;
            }
            if (shuttingDown && Occupant == null)
            {
                Messages.Message("TwaiKsAutodocShutdownMessage".Translate(), this,
                    MessageTypeDefOf.NeutralEvent, historical: false);
                // Vanish is the quiet removal: no explosion, no slag, no damage.
                Destroy(DestroyMode.Vanish);
            }
        }

        /// <summary>
        /// The vanilla casket adds slime and cryptosleep sickness when ejecting.
        /// Here the pawn simply steps out cured, so the eject is reimplemented
        /// without those effects.
        /// </summary>
        public override void EjectContents()
        {
            List<Pawn> pawns = new List<Pawn>();
            foreach (Thing thing in innerContainer)
            {
                if (thing is Pawn pawn)
                {
                    pawns.Add(pawn);
                }
            }
            foreach (Pawn pawn in pawns)
            {
                PawnComponentsUtility.AddComponentsForSpawn(pawn);
            }
            if (!Destroyed)
            {
                SoundDefOf.CryptosleepCasket_Eject.PlayOneShot(
                    SoundInfo.InMap(new TargetInfo(Position, Map)));
            }
            innerContainer.TryDropAll(InteractionCell, Map, ThingPlaceMode.Near);
            contentsKnown = true;
        }

        public override string GetInspectString()
        {
            string text = base.GetInspectString();
            float lifetimeLeft = (LifetimeTicks - ageTicks) / (float)GenDate.TicksPerHour;
            if (lifetimeLeft < 0f)
            {
                lifetimeLeft = 0f;
            }
            string extra = "TwaiKsAutodocLifetime".Translate(lifetimeLeft.ToString("0.0"));
            Pawn occupant = Occupant;
            if (occupant != null && treatmentTicksLeft >= 0)
            {
                float treatmentLeft = treatmentTicksLeft / (float)GenDate.TicksPerHour;
                extra += "\n" + "TwaiKsAutodocTreating".Translate(
                    occupant.LabelShortCap, treatmentLeft.ToString("0.0"));
            }
            if (shuttingDown)
            {
                extra += "\n" + "TwaiKsAutodocShuttingDown".Translate();
            }
            return text.NullOrEmpty() ? extra : text + "\n" + extra;
        }

        /// <summary>
        /// Cures every hediff an item could cure, except chronic conditions,
        /// implants and added parts, and except missing parts: the capsule heals
        /// wounds and diseases, it does not regrow limbs or organs.
        /// </summary>
        private static void Heal(Pawn pawn)
        {
            if (pawn.health == null)
            {
                return;
            }
            List<Hediff> hediffs = new List<Hediff>(pawn.health.hediffSet.hediffs);
            for (int i = 0; i < hediffs.Count; i++)
            {
                Hediff hediff = hediffs[i];
                if (CanCure(hediff))
                {
                    HealthUtility.Cure(hediff);
                }
            }
        }

        private static bool CanCure(Hediff hediff)
        {
            HediffDef def = hediff.def;
            if (hediff is Hediff_MissingPart)
            {
                return false;
            }
            if (!def.everCurableByItem || def.chronic || def.countsAsAddedPartOrImplant)
            {
                return false;
            }
            if (def == HediffDefOf.BloodLoss)
            {
                return true;
            }
            // Fresh and old wounds, including scars; everything else is a disease
            // or another bad condition, and those count as well.
            return hediff is Hediff_Injury || def.isBad;
        }
    }
}
