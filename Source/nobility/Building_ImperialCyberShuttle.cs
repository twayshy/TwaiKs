using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;
using Verse.AI;
using Verse.Sound;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// The imperial medical shuttle called by the cybernetic clinic permit.
    /// It is a casket-shaped carrier: one free colonist is ordered aboard with
    /// the vanilla EnterCryptosleepCasket job, the shuttle takes off a moment
    /// later and the pawn is handed over to ImperialCyberClinicMapComponent,
    /// which keeps them out of the map for the duration of the treatment.
    /// On the way back a fresh shuttle lands, lets the cured colonist out and
    /// leaves; the prosthesis is already fitted by the component.
    /// </summary>
    public class Building_ImperialCyberShuttle : Building_CryptosleepCasket
    {
        public const string DefName = "TwaiKsImperialCyberShuttle";

        /// <summary>The skyfaller that brings a called shuttle down to the pad.</summary>
        public const string IncomingSkyfallerDefName = "TwaiKsCyberShuttleIncoming";

        /// <summary>The skyfaller that carries the shuttle away once it is done.</summary>
        public const string LeavingSkyfallerDefName = "TwaiKsCyberShuttleLeaving";

        /// <summary>The body part promised by the permit (Shoulder for an arm).</summary>
        public BodyPartDef targetPartDef;

        /// <summary>The bionic hediff installed in the promised part.</summary>
        public HediffDef targetImplantDef;

        /// <summary>0 left, 1 right, -1 for parts that have no side.</summary>
        public int targetSide = CyberClinicUtility.NoSide;

        /// <summary>Keyed noun ("arm", "heart") for the promised part.</summary>
        public string targetNounKey = string.Empty;

        /// <summary>Tick the shuttle leaves after a colonist boarded, or -1.</summary>
        public int departTick = -1;

        /// <summary>True for the shuttle that brings the cured colonist back.</summary>
        public bool returning;

        /// <summary>True once the outward flight has been handed to the component.</summary>
        public bool flightStarted;

        /// <summary>True when the returning patient actually received the implant.</summary>
        public bool returningImplanted;

        /// <summary>0 while the returning patient steps out, 1 while the shuttle waits to leave.</summary>
        private int returnStage = -1;

        private int returnStageTick = -1;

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

        /// <summary>The component transfers patients through this container.</summary>
        public ThingOwner Contents
        {
            get { return innerContainer; }
        }

        /// <summary>No manual opening: only the clinic takes the patient out.</summary>
        public override bool CanOpen => false;

        /// <summary>
        /// Brings a shuttle down onto the pad with the vanilla descent animation:
        /// the building rides inside a skyfaller and is spawned where it touches
        /// down. Returns false when the skyfaller def is missing, so the caller can
        /// spawn the building directly instead of losing the shuttle.
        /// </summary>
        public static bool LandWithAnimation(Building_ImperialCyberShuttle shuttle, IntVec3 cell,
            Map map, Rot4 rotation)
        {
            ThingDef skyfallerDef = DefDatabase<ThingDef>.GetNamedSilentFail(IncomingSkyfallerDefName);
            if (shuttle == null || map == null || skyfallerDef == null)
            {
                return false;
            }
            shuttle.Rotation = rotation;
            Skyfaller skyfaller = SkyfallerMaker.MakeSkyfaller(skyfallerDef, shuttle);
            GenSpawn.Spawn(skyfaller, cell, map, rotation);
            return true;
        }

        /// <summary>
        /// The shuttle climbs away instead of blinking out. The skyfaller only draws
        /// the ascent: the shuttle and its patient are already gone, and the landing
        /// sound of the def doubles as the take-off roar.
        /// </summary>
        public static bool LeaveWithAnimation(IntVec3 cell, Map map, Rot4 rotation)
        {
            ThingDef skyfallerDef = DefDatabase<ThingDef>.GetNamedSilentFail(LeavingSkyfallerDefName);
            if (map == null || skyfallerDef == null)
            {
                return false;
            }
            Skyfaller skyfaller = SkyfallerMaker.MakeSkyfaller(skyfallerDef);
            GenSpawn.Spawn(skyfaller, cell, map, rotation);
            return true;
        }

        public override void ExposeData()
        {
            base.ExposeData();
            Scribe_Defs.Look(ref targetPartDef, "targetPartDef");
            Scribe_Defs.Look(ref targetImplantDef, "targetImplantDef");
            Scribe_Values.Look(ref targetSide, "targetSide", CyberClinicUtility.NoSide);
            Scribe_Values.Look(ref targetNounKey, "targetNounKey", string.Empty);
            Scribe_Values.Look(ref departTick, "departTick", -1);
            Scribe_Values.Look(ref returning, "returning", false);
            Scribe_Values.Look(ref returningImplanted, "returningImplanted", false);
            Scribe_Values.Look(ref flightStarted, "flightStarted", false);
            Scribe_Values.Look(ref returnStage, "returnStage", -1);
            Scribe_Values.Look(ref returnStageTick, "returnStageTick", -1);
        }

        public override void SpawnSetup(Map map, bool respawningAfterLoad)
        {
            base.SpawnSetup(map, respawningAfterLoad);
            contentsKnown = true;
            // The shuttle touches down here, so this is the moment to tell the
            // player it is ready. A returning shuttle is announced by the clinic
            // instead, with the prosthesis it brought.
            if (!respawningAfterLoad && !returning && !flightStarted)
            {
                Messages.Message("TwaiKsCyberArrived".Translate(),
                    new LookTargets(Position, map), MessageTypeDefOf.NeutralEvent, historical: false);
            }
        }

        /// <summary>Only one free colonist, only while waiting for a patient.</summary>
        public override bool Accepts(Thing thing)
        {
            Pawn pawn = thing as Pawn;
            return CanReceive(pawn, out _) && base.Accepts(thing);
        }

        /// <summary>Everything that stops a pawn from being sent to the clinic.</summary>
        public bool CanReceive(Pawn pawn, out string reason)
        {
            reason = null;
            if (flightStarted || returning)
            {
                reason = "TwaiKsCyberReturning".Translate().Resolve();
                return false;
            }
            if (Occupant != null)
            {
                reason = "TwaiKsCyberOccupied".Translate().Resolve();
                return false;
            }
            if (pawn == null || pawn.RaceProps == null || !pawn.RaceProps.Humanlike)
            {
                reason = "TwaiKsCyberColonistOnly".Translate().Resolve();
                return false;
            }
            if (!pawn.IsColonist || pawn.IsQuestLodger())
            {
                reason = "TwaiKsCyberColonistOnly".Translate().Resolve();
                return false;
            }
            if (pawn.Dead)
            {
                reason = "TwaiKsCyberUnconscious".Translate().Resolve();
                return false;
            }
            if (pawn.InMentalState)
            {
                reason = "TwaiKsCyberInMentalState".Translate().Resolve();
                return false;
            }
            if (targetPartDef == null || targetImplantDef == null || targetNounKey.NullOrEmpty())
            {
                reason = "TwaiKsCyberNoPartChosen".Translate().Resolve();
                return false;
            }
            reason = CyberClinicUtility.CannotInstallReason(pawn, targetPartDef, targetImplantDef, targetSide);
            return reason == null;
        }

        /// <summary>
        /// The right-click option orders the vanilla cryptosleep job, which
        /// despawns the pawn and puts them in the shuttle. The vanilla warning
        /// ("the pawn will never come out") is suppressed by isPlayerEjectable
        /// on the ThingDef, just like the autodoc capsule.
        /// </summary>
        public override IEnumerable<FloatMenuOption> GetFloatMenuOptions(Pawn myPawn)
        {
            string reason;
            if (!CanReceive(myPawn, out reason))
            {
                if (reason != null)
                {
                    yield return new FloatMenuOption(
                        "TwaiKsCyberEnter".Translate() + ": " + reason, null);
                }
                yield break;
            }
            if (myPawn.Downed)
            {
                yield return new FloatMenuOption(
                    "TwaiKsCyberEnter".Translate() + ": " + "TwaiKsCyberIncapacitated".Translate(), null);
                yield break;
            }
            Pawn patient = myPawn;
            yield return new FloatMenuOption("TwaiKsCyberEnter".Translate(), delegate
            {
                Job job = JobMaker.MakeJob(JobDefOf.EnterCryptosleepCasket, this);
                patient.jobs.TryTakeOrderedJob(job, JobTag.Misc, requestQueueing: true);
            });
        }

        /// <summary>No manual ejection: the clinic decides when the patient is done.</summary>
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
            int now = Find.TickManager.TicksGame;
            if (returning)
            {
                TickReturning(now);
                return;
            }
            if (flightStarted)
            {
                return;
            }
            if (Occupant == null)
            {
                departTick = -1;
                return;
            }
            if (departTick < 0)
            {
                departTick = now + CyberClinicUtility.BoardingDelayTicks;
            }
            if (now >= departTick)
            {
                TakeOff(now);
            }
        }

        private void TakeOff(int now)
        {
            Pawn patient = Occupant;
            if (patient == null)
            {
                return;
            }
            ImperialCyberClinicMapComponent component = ImperialCyberClinicMapComponent.Current(Map);
            if (component == null)
            {
                Log.Error("TwaiKs: imperial cyber clinic map component is missing, the shuttle cannot take off");
                departTick = -1;
                return;
            }
            IntVec3 cell = Position;
            Map map = Map;
            int returnTick = now + CyberClinicUtility.AwayTicks;
            if (!component.BeginFlight(this, patient, cell, Rotation, returnTick))
            {
                Log.Error("TwaiKs: could not move the patient into the imperial cyber clinic component");
                departTick = -1;
                return;
            }
            flightStarted = true;
            if (!LeaveWithAnimation(cell, map, Rotation))
            {
                SoundDef leaving = DefDatabase<SoundDef>.GetNamedSilentFail("Shuttle_Leaving");
                if (leaving != null)
                {
                    leaving.PlayOneShot(SoundInfo.InMap(new TargetInfo(cell, map)));
                }
            }
            Messages.Message("TwaiKsCyberDeparted".Translate(patient.LabelShortCap, CyberClinicUtility.DurationLabel()),
                new LookTargets(cell, map), MessageTypeDefOf.NeutralEvent, historical: false);
            Destroy(DestroyMode.Vanish);
        }


        private void TickReturning(int now)
        {
            if (returnStage < 0)
            {
                returnStage = 0;
                returnStageTick = now + CyberClinicUtility.ReturnEjectDelayTicks;
                return;
            }
            if (returnStage == 0 && now >= returnStageTick)
            {
                Pawn patient = Occupant;
                if (patient != null)
                {
                    string implant = returningImplanted && targetImplantDef != null
                        ? targetImplantDef.LabelCap.Resolve() : null;
                    string text = implant.NullOrEmpty()
                        ? "TwaiKsCyberReturnedCured".Translate(patient.LabelShortCap).Resolve()
                        : "TwaiKsCyberReturned".Translate(patient.LabelShortCap, implant).Resolve();
                    Messages.Message(text, new LookTargets(Position, Map), MessageTypeDefOf.PositiveEvent,
                        historical: false);
                }
                EjectContents();
                returnStage = 1;
                returnStageTick = now + CyberClinicUtility.ReturnLeaveDelayTicks;
                return;
            }
            if (returnStage == 1 && now >= returnStageTick)
            {
                if (!LeaveWithAnimation(Position, Map, Rotation))
                {
                    SoundDef leaving = DefDatabase<SoundDef>.GetNamedSilentFail("Shuttle_Leaving");
                    if (leaving != null)
                    {
                        leaving.PlayOneShot(SoundInfo.InMap(new TargetInfo(Position, Map)));
                    }
                }
                Destroy(DestroyMode.Vanish);
            }
        }

        /// <summary>
        /// Ejection without the cryptosleep slime and sickness: the patient was
        /// not asleep for years, they simply come back cured. The pawn is
        /// spawned by TryDropAll, so Pawn.SpawnSetup adds its components.
        /// </summary>
        public override void EjectContents()
        {
            SoundDef exitSound = DefDatabase<SoundDef>.GetNamedSilentFail("Shuttle_PawnExit");
            if (exitSound == null)
            {
                exitSound = SoundDefOf.CryptosleepCasket_Eject;
            }
            if (!Destroyed)
            {
                exitSound.PlayOneShot(SoundInfo.InMap(new TargetInfo(Position, Map)));
            }
            innerContainer.TryDropAll(InteractionCell, Map, ThingPlaceMode.Near);
            contentsKnown = true;
        }

        /// <summary>A destroyed shuttle must not destroy the patient inside.</summary>
        public override void Destroy(DestroyMode mode = DestroyMode.Vanish)
        {
            if (Spawned && Occupant != null)
            {
                EjectContents();
            }
            base.Destroy(mode);
        }

        public override string GetInspectString()
        {
            string text = base.GetInspectString();
            string extra;
            if (targetPartDef == null || targetImplantDef == null)
            {
                extra = "TwaiKsCyberNoPartChosen".Translate().Resolve();
            }
            else
            {
                extra = "TwaiKsCyberPromised".Translate(
                    CyberClinicUtility.LabelOf(targetPartDef, targetSide, targetNounKey),
                    targetImplantDef.LabelCap).Resolve();
            }
            if (returning)
            {
                extra += "\n" + "TwaiKsCyberReturning".Translate().Resolve();
            }
            else if (flightStarted)
            {
                extra += "\n" + "TwaiKsCyberAway".Translate().Resolve();
            }
            else if (Occupant != null)
            {
                int seconds = departTick < 0 ? 0 : Mathf.Max(0, (departTick - Find.TickManager.TicksGame) / 60);
                extra += "\n" + "TwaiKsCyberDeparting".Translate(seconds).Resolve();
            }
            else
            {
                extra += "\n" + "TwaiKsCyberWaiting".Translate().Resolve();
            }
            return text.NullOrEmpty() ? extra : text + "\n" + extra;
        }

    }
}
