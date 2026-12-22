using System.Collections.Generic;
using RimWorld;
using RimWorld.Planet;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Watches a loaded village map. The villagers are hostile from the start
    /// (the component makes their faction hostile before the site is created)
    /// and run on the same auto-flee logic as raiders; we only arm them with
    /// knives and clubs. The raid is done once the map has no hostile pawns
    /// left - killed, downed or fled - and the quest ends right there.
    /// </summary>
    public class VillageRaidMapComponent : MapComponent
    {
        private const int CheckInterval = 30;
        private const int GraceTicks = 120;

        private bool prepared;
        private int firstTick = -1;

        public VillageRaidMapComponent(Map map) : base(map)
        {
        }

        public override void MapComponentTick()
        {
            if (!NobilityFeature.Enabled)
            {
                return;
            }
            if (Find.TickManager.TicksGame % CheckInterval != 0)
            {
                return;
            }
            Site site = map.Parent as Site;
            if (!VillageRaidComponent.IsVillagePart(site))
            {
                return;
            }
            VillageRaidComponent raid = VillageRaidComponent.Current();
            if (raid == null || raid.completed)
            {
                return;
            }
            List<Pawn> villagers = new List<Pawn>();
            foreach (Pawn pawn in map.mapPawns.AllPawnsSpawned)
            {
                if (pawn.RaceProps == null || !pawn.RaceProps.Humanlike)
                {
                    continue;
                }
                if (pawn.Faction == null || pawn.Faction != site.Faction)
                {
                    continue;
                }
                villagers.Add(pawn);
            }
            if (!prepared)
            {
                prepared = true;
                firstTick = Find.TickManager.TicksGame;
                Arm(villagers);
                return;
            }
            // Give the map a moment to finish spawning the defenders.
            if (Find.TickManager.TicksGame - firstTick < GraceTicks)
            {
                return;
            }
            if (!GenHostility.AnyHostileActiveThreatToPlayer(map, countDormantPawnsAsHostile: true,
                    canBeFogged: true))
            {
                raid.Complete();
            }
        }

        /// <summary>Tribals with a knife or a club, exactly as the sanguophages described them.</summary>
        private static void Arm(List<Pawn> villagers)
        {
            ThingDef club = DefDatabase<ThingDef>.GetNamedSilentFail("MeleeWeapon_Club");
            ThingDef knife = DefDatabase<ThingDef>.GetNamedSilentFail("MeleeWeapon_Knife");
            for (int i = 0; i < villagers.Count; i++)
            {
                Pawn pawn = villagers[i];
                ThingDef weapon = ((i % 2 == 0) ? club : knife) ?? knife;
                if (pawn.equipment == null || weapon == null)
                {
                    continue;
                }
                pawn.equipment.DestroyAllEquipment(DestroyMode.Vanish);
                pawn.equipment.AddEquipment((ThingWithComps)ThingMaker.MakeThing(weapon));
            }
        }
    }
}
