using System.Collections.Generic;
using RimWorld;
using Verse;
using Verse.Sound;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Keeps the colonists who are away at the imperial cybernetic clinic and
    /// brings them back when their time is up. The component lives on the
    /// colony map, is created by Map.FillComponents for every map and saved
    /// with the colony; the patients sit in its ThingOwner exactly the way a
    /// casket keeps its contents, so no pawn is ever turned into a world pawn.
    ///
    /// The feature is map-only and the permit refuses maps other than the
    /// player home, so a temporary caravan or site map cannot take a patient
    /// with it when it is closed.
    /// </summary>
    public class ImperialCyberClinicMapComponent : MapComponent, IThingHolder
    {
        /// <summary>One outward trip: the patient and the promised implant.</summary>
        public class Flight : IExposable
        {
            public Pawn pawn;

            public BodyPartDef partDef;

            public HediffDef implantDef;

            public int side = CyberClinicUtility.NoSide;

            public string nounKey;

            public int returnTick = -1;

            public IntVec3 landingCell;

            public Rot4 rotation = Rot4.North;

            public void ExposeData()
            {
                Scribe_References.Look(ref pawn, "pawn");
                Scribe_Defs.Look(ref partDef, "partDef");
                Scribe_Defs.Look(ref implantDef, "implantDef");
                Scribe_Values.Look(ref side, "side", CyberClinicUtility.NoSide);
                Scribe_Values.Look(ref nounKey, "nounKey", string.Empty);
                Scribe_Values.Look(ref returnTick, "returnTick", -1);
                Scribe_Values.Look(ref landingCell, "landingCell");
                Scribe_Values.Look(ref rotation, "rotation", Rot4.North);
            }
        }

        private ThingOwner patients;

        private List<Flight> flights = new List<Flight>();

        public ImperialCyberClinicMapComponent(Map map) : base(map)
        {
            patients = new ThingOwner<Thing>(this, oneStackOnly: false);
        }

        public static ImperialCyberClinicMapComponent Current(Map map)
        {
            return map == null ? null : map.GetComponent<ImperialCyberClinicMapComponent>();
        }

        public IThingHolder ParentHolder => null;

        public ThingOwner GetDirectlyHeldThings()
        {
            return patients;
        }

        public void GetChildHolders(List<IThingHolder> outChildren)
        {
            ThingOwnerUtility.AppendThingHoldersFromThings(outChildren, patients);
        }

        public override void ExposeData()
        {
            base.ExposeData();
            Scribe_Deep.Look(ref patients, "twaiKsCyberPatients", this);
            Scribe_Collections.Look(ref flights, "twaiKsCyberFlights", LookMode.Deep);
            if (Scribe.mode == LoadSaveMode.PostLoadInit)
            {
                if (patients == null)
                {
                    patients = new ThingOwner<Thing>(this, oneStackOnly: false);
                }
                if (flights == null)
                {
                    flights = new List<Flight>();
                }
                flights.RemoveAll(flight => flight == null || flight.pawn == null);
            }
        }

        /// <summary>
        /// Called by the shuttle right after a colonist boards: the pawn moves
        /// out of the shuttle into the component, the flight is remembered and
        /// the shuttle is free to leave (and be destroyed) empty.
        /// </summary>
        public bool BeginFlight(Building_ImperialCyberShuttle shuttle, Pawn pawn, IntVec3 landingCell,
            Rot4 rotation, int returnTick)
        {
            if (shuttle == null || pawn == null)
            {
                return false;
            }
            if (!shuttle.Contents.TryTransferToContainer(pawn, patients))
            {
                return false;
            }
            Flight flight = new Flight
            {
                pawn = pawn,
                partDef = shuttle.targetPartDef,
                implantDef = shuttle.targetImplantDef,
                side = shuttle.targetSide,
                nounKey = shuttle.targetNounKey,
                returnTick = returnTick,
                landingCell = landingCell,
                rotation = rotation,
            };
            flights.Add(flight);
            return true;
        }

        /// <summary>True while at least one free colonist is at the clinic.</summary>
        public bool HasAwayFreeColonist()
        {
            if (flights == null)
            {
                return false;
            }
            for (int i = 0; i < flights.Count; i++)
            {
                Flight flight = flights[i];
                if (flight == null || flight.pawn == null || flight.pawn.Destroyed || flight.pawn.Dead)
                {
                    continue;
                }
                if (flight.pawn.IsFreeColonist)
                {
                    return true;
                }
            }
            return false;
        }

        /// <summary>Checks every map, for GameEnder.</summary>
        public static bool AnyFreeColonistAway()
        {
            if (Find.Maps == null)
            {
                return false;
            }
            for (int i = 0; i < Find.Maps.Count; i++)
            {
                ImperialCyberClinicMapComponent component = Current(Find.Maps[i]);
                if (component != null && component.HasAwayFreeColonist())
                {
                    return true;
                }
            }
            return false;
        }

        public override void MapComponentTick()
        {
            if (!NobilityFeature.Enabled || flights == null || flights.Count == 0)
            {
                return;
            }
            int now = Find.TickManager.TicksGame;
            if (now % CyberClinicUtility.MapCheckInterval != 0)
            {
                return;
            }
            for (int i = flights.Count - 1; i >= 0; i--)
            {
                Flight flight = flights[i];
                if (flight == null || flight.pawn == null)
                {
                    flights.RemoveAt(i);
                    continue;
                }
                if (flight.returnTick < 0 || now < flight.returnTick)
                {
                    continue;
                }
                if (ReturnPatient(flight))
                {
                    flights.RemoveAt(i);
                }
            }
        }


        private bool ReturnPatient(Flight flight)
        {
            ThingDef shuttleDef = DefDatabase<ThingDef>.GetNamedSilentFail(
                Building_ImperialCyberShuttle.DefName);
            if (shuttleDef == null)
            {
                Log.Error("TwaiKs: thing def '" + Building_ImperialCyberShuttle.DefName
                    + "' is missing, a patient cannot come back from the clinic");
                return false;
            }
            Pawn pawn = flight.pawn;
            IntVec3 cell;
            if (!TryFindLandingCell(flight, shuttleDef, out cell))
            {
                return false;
            }
            bool implanted = false;
            if (!pawn.Dead)
            {
                CyberClinicUtility.CureAll(pawn);
                string reason = CyberClinicUtility.Install(pawn, flight.partDef, flight.implantDef, flight.side);
                implanted = reason == null;
                if (reason != null)
                {
                    Log.Warning("TwaiKs: the clinic could not fit the implant to " + pawn
                        + ": " + reason);
                }
            }
            Building_ImperialCyberShuttle shuttle =
                (Building_ImperialCyberShuttle)ThingMaker.MakeThing(shuttleDef);
            shuttle.returning = true;
            shuttle.returningImplanted = implanted;
            shuttle.targetPartDef = flight.partDef;
            shuttle.targetImplantDef = flight.implantDef;
            shuttle.targetSide = flight.side;
            shuttle.targetNounKey = flight.nounKey;
            if (!patients.TryTransferToContainer(pawn, shuttle.Contents))
            {
                Log.Error("TwaiKs: could not put the returning patient back into the shuttle");
                return false;
            }
            GenSpawn.Spawn(shuttle, cell, map, flight.rotation);
            SoundDef landing = DefDatabase<SoundDef>.GetNamedSilentFail("Shuttle_Landing");
            if (landing != null)
            {
                landing.PlayOneShot(SoundInfo.InMap(new TargetInfo(cell, map)));
            }
            return true;
        }

        /// <summary>The original cell, or the closest free one if it is blocked.</summary>
        private bool TryFindLandingCell(Flight flight, ThingDef shuttleDef, out IntVec3 cell)
        {
            Rot4 rotation = flight.rotation;
            if (CanLand(shuttleDef, flight.landingCell, rotation))
            {
                cell = flight.landingCell;
                return true;
            }
            return CellFinder.TryFindRandomCellNear(flight.landingCell, map, 30,
                candidate => CanLand(shuttleDef, candidate, rotation), out cell, maxTries: 300);
        }

        private bool CanLand(ThingDef shuttleDef, IntVec3 cell, Rot4 rotation)
        {
            return RoyalTitlePermitWorker_CallShuttle.ShuttleCanLandHere(
                new LocalTargetInfo(cell), map, shuttleDef, rotation).Accepted;
        }

    }
}
