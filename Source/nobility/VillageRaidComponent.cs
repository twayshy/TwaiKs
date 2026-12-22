using System.Collections.Generic;
using RimWorld;
using RimWorld.Planet;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// The "burn a village" quest. A small settlement that belongs to nobody in
    /// particular appears next to the colony: the sanguophages want it gone, and
    /// they pay in approval.
    ///
    /// This is a real quest (it lands in the Quests tab), not a one-off letter:
    /// while the approval is below the top rank the circle keeps coming back,
    /// half a year to a year after the previous raid was finished, refused or
    /// expired.
    ///
    /// The settlement has its own one-off faction, so attacking it never touches
    /// the goodwill of the Empire, the tribes or any other major faction.
    /// </summary>
    public class VillageRaidComponent : GameComponent
    {
        public const string FactionDefName = "TwaiKsVillage";
        public const string SitePartDefName = "TwaiKsVillageSite";

        /// <summary>Approval for wiping the village out.</summary>
        public const int Points = 25;

        /// <summary>At least the minimum vanilla asks for a settlement (90).</summary>
        public const float ThreatPoints = 90f;

        /// <summary>How long the offer stays: the letter hides and the quest fails.</summary>
        public const int OfferTimeoutTicks = 300000;

        /// <summary>
        /// Random gap between raids: half a year to a year (60 days a year). The
        /// circle does not send a village often - it is a favour, not a chore.
        /// </summary>
        public static readonly IntRange OfferDelayTicks = new IntRange(1800000, 3600000);

        public Quest quest;
        public int nextOfferTick = -1;
        public bool completed;
        public Site site;
        public Faction faction;

        public VillageRaidComponent()
        {
        }

        public VillageRaidComponent(Game game)
        {
        }

        public static VillageRaidComponent Current()
        {
            Game game = Verse.Current.Game;
            return game == null ? null : game.GetComponent<VillageRaidComponent>();
        }

        public override void ExposeData()
        {
            Scribe_References.Look(ref quest, "twaiKsVillageRaidQuest");
            Scribe_Values.Look(ref nextOfferTick, "twaiKsVillageRaidNextOffer", -1);
            Scribe_Values.Look(ref completed, "twaiKsVillageRaidCompleted", false);
            Scribe_References.Look(ref site, "twaiKsVillageRaidSite");
            Scribe_References.Look(ref faction, "twaiKsVillageRaidFaction");
        }

        public override void GameComponentTick()
        {
            if (!NobilityFeature.Enabled)
            {
                return;
            }
            int ticks = Find.TickManager.TicksGame;
            SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
            if (approval == null || !approval.joined)
            {
                return;
            }
            if (nextOfferTick < 0)
            {
                nextOfferTick = ticks + OfferDelayTicks.RandomInRange;
            }
            if (quest != null)
            {
                // The offer expired or the player refused to answer: the quest
                // ends and the circle will come back later.
                if (quest.State == QuestState.NotYetAccepted && quest.TicksUntilExpiry == 0)
                {
                    quest.End(QuestEndOutcome.Fail, sendLetter: false);
                    quest = null;
                    ScheduleNext(ticks);
                }
                else if (quest.Historical)
                {
                    quest = null;
                    ScheduleNext(ticks);
                }
                return;
            }
            if (ticks >= nextOfferTick && approval.points < MaxPoints())
            {
                Offer(ticks);
            }
        }

        /// <summary>Approval of the top rank: past it the circle asks for nothing more.</summary>
        public static int MaxPoints()
        {
            int max = 0;
            foreach (SanguophageRankDef rank in SanguophageApprovalComponent.Ranks())
            {
                if (rank.minPoints > max)
                {
                    max = rank.minPoints;
                }
            }
            return max;
        }

        private void ScheduleNext(int ticks)
        {
            nextOfferTick = ticks + OfferDelayTicks.RandomInRange;
        }

        /// <summary>Creates the quest and its letter; debug can call it directly.</summary>
        public bool Offer(int ticks)
        {
            if (quest != null || !NobilityFeature.Enabled)
            {
                return false;
            }
            Quest newQuest = Quest.MakeRaw();
            newQuest.name = "TwaiKsVillageRaidQuestName".Translate().Resolve();
            newQuest.description = "TwaiKsVillageRaidQuestDesc".Translate();
            newQuest.acceptanceExpireTick = ticks + OfferTimeoutTicks;
            Find.QuestManager.Add(newQuest);
            quest = newQuest;
            // The standard "quest available" letter, the same one every vanilla
            // quest arrives with; the offer itself lives in the Quests tab.
            QuestUtility.SendLetterQuestAvailable(newQuest);
            return true;
        }

        /// <summary>The player agreed: spawn the village and start the quest.</summary>
        public bool AcceptQuest()
        {
            if (quest == null)
            {
                return false;
            }
            // Quest.Accept is the same call the Quests tab makes; its Harmony
            // postfix (QuestAcceptPostfix) spawns the village.
            quest.Accept(null);
            return site != null;
        }

        /// <summary>The player said no: the quest fails, another offer comes later.</summary>
        public void RefuseQuest()
        {
            if (quest == null)
            {
                return;
            }
            quest.End(QuestEndOutcome.Fail, sendLetter: false);
            quest = null;
            ScheduleNext(Find.TickManager.TicksGame);
        }

        /// <summary>True when there is no living village of ours on the world map.</summary>
        public bool CanLaunchSite()
        {
            return site == null || site.Destroyed;
        }

        /// <summary>
        /// Creates the village next to the colony. Returns false when there is
        /// nowhere to put it or the faction cannot be created.
        /// </summary>
        public bool TryLaunchSite()
        {
            if (!CanLaunchSite())
            {
                return false;
            }
            Map home = Find.AnyPlayerHomeMap;
            if (home == null || !home.Tile.Valid)
            {
                return false;
            }
            PlanetTile tile;
            if (!TileFinder.TryFindNewSiteTile(out tile, home.Tile, 2, 5, allowCaravans: true))
            {
                return false;
            }
            if (!EnsureFaction())
            {
                return false;
            }
            SitePartDef part = DefDatabase<SitePartDef>.GetNamedSilentFail(SitePartDefName);
            if (part == null)
            {
                return false;
            }
            Site village = SiteMaker.MakeSite(part, tile, faction,
                ifHostileThenMustRemainHostile: true, threatPoints: ThreatPoints);
            if (village == null)
            {
                return false;
            }
            Find.WorldObjects.Add(village);
            site = village;
            completed = false;
            Find.LetterStack.ReceiveLetter("TwaiKsVillageRaidSpawnedLabel".Translate(),
                "TwaiKsVillageRaidSpawnedText".Translate(village.Label),
                LetterDefOf.ThreatSmall, new LookTargets(village));
            return true;
        }

        /// <summary>One-off faction of the village: a small hostile tribe, not part of world politics.</summary>
        private bool EnsureFaction()
        {
            FactionDef def = DefDatabase<FactionDef>.GetNamedSilentFail(FactionDefName);
            if (def == null)
            {
                return false;
            }
            if (faction == null)
            {
                faction = Find.FactionManager.FirstFactionOfDef(def);
            }
            if (faction == null)
            {
                FactionGenerator.CreateFactionAndAddToManager(def);
                faction = Find.FactionManager.FirstFactionOfDef(def);
            }
            if (faction == null)
            {
                return false;
            }
            // Villagers must be hostile the moment the map loads, like raiders,
            // otherwise they just wander off and the raid has no one to fight.
            if (!faction.HostileTo(Faction.OfPlayer))
            {
                faction.TryAffectGoodwillWith(Faction.OfPlayer, -1000, canSendMessage: false,
                    canSendHostilityLetter: false);
                if (!faction.HostileTo(Faction.OfPlayer))
                {
                    faction.SetRelation(new FactionRelation(Faction.OfPlayer,
                        FactionRelationKind.Hostile));
                }
            }
            return true;
        }

        /// <summary>Called by VillageRaidMapComponent when nobody is left to resist.</summary>
        public void Complete()
        {
            if (completed)
            {
                return;
            }
            completed = true;
            SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
            if (approval != null)
            {
                approval.Award(Points);
            }
            Find.LetterStack.ReceiveLetter("TwaiKsVillageRaidDoneLabel".Translate(),
                "TwaiKsVillageRaidDoneText".Translate(Points),
                LetterDefOf.PositiveEvent, site == null ? null : new LookTargets(site));
            if (quest != null)
            {
                quest.End(QuestEndOutcome.Success, sendLetter: false);
                quest = null;
            }
            ScheduleNext(Find.TickManager.TicksGame);
        }

        /// <summary>True when the site carries our village part.</summary>
        public static bool IsVillagePart(Site site)
        {
            if (site == null || site.parts == null)
            {
                return false;
            }
            foreach (SitePart part in site.parts)
            {
                if (part != null && part.def != null && part.def.defName == SitePartDefName)
                {
                    return true;
                }
            }
            return false;
        }
    }
}
