using System.Collections.Generic;
using RimWorld;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Colony-wide approval of the sanguophages: a second scale of ranks that
    /// gates the sanguophage privileges in addition to the imperial titles.
    ///
    /// The component is created by Verse.Game.FillComponents together with every
    /// other GameComponent (the engine instantiates all non-abstract subclasses
    /// of GameComponent), so no Harmony hook is needed for registration. It is
    /// saved with the colony and starts empty: the scale only becomes active
    /// once the player has been initiated into the sanguophages' circle
    /// (joined), which a future quest is going to do.
    /// </summary>
    public class SanguophageApprovalComponent : GameComponent
    {
        public bool joined;

        /// <summary>True once the invitation letter has been sent, so it is not repeated.</summary>
        public bool invited;

        public int points;

        /// <summary>Tick the colony joined, so the village offer can wait a couple of days.</summary>
        public int joinedTick = -1;

        /// <summary>Order of the highest rank the colony has reached, for the rank-up message.</summary>
        public int highestRankOrder = -1;

        public SanguophageApprovalComponent()
        {
        }

        public SanguophageApprovalComponent(Game game)
        {
        }

        /// <summary>The component of the running game, or null on the entry screen.</summary>
        public static SanguophageApprovalComponent Current()
        {
            Game game = Verse.Current.Game;
            return game == null ? null : game.GetComponent<SanguophageApprovalComponent>();
        }

        public override void ExposeData()
        {
            Scribe_Values.Look(ref joined, "twaiKsSanguophageJoined", false);
            Scribe_Values.Look(ref invited, "twaiKsSanguophageInvited", false);
            Scribe_Values.Look(ref points, "twaiKsSanguophagePoints", 0);
            Scribe_Values.Look(ref joinedTick, "twaiKsSanguophageJoinedTick", -1);
            Scribe_Values.Look(ref highestRankOrder, "twaiKsSanguophageHighestRank", -1);
        }

        /// <summary>
        /// The sacrifice is added to the ideoligion of the colony, so it stays
        /// available after a reload. Villagers are asked for it once joined.
        /// </summary>
        public override void LoadedGame()
        {
            Log.Message("[TwaiKs] loaded game, joined=" + joined);
            if (joined)
            {
                SanguophageRitual.EnsureInPlayerIdeo();
            }
        }

        /// <summary>Every rank of the scale, sorted from the lowest to the highest.</summary>
        public static List<SanguophageRankDef> Ranks()
        {
            List<SanguophageRankDef> ranks = new List<SanguophageRankDef>(
                DefDatabase<SanguophageRankDef>.AllDefsListForReading);
            ranks.Sort((left, right) => left.order.CompareTo(right.order));
            return ranks;
        }

        /// <summary>The highest rank whose minPoints the given amount of approval covers.</summary>
        public static SanguophageRankDef RankAt(int approval)
        {
            SanguophageRankDef best = null;
            foreach (SanguophageRankDef rank in DefDatabase<SanguophageRankDef>.AllDefsListForReading)
            {
                if (rank.minPoints > approval)
                {
                    continue;
                }
                if (best == null || rank.order > best.order)
                {
                    best = rank;
                }
            }
            return best;
        }

        public SanguophageRankDef Rank
        {
            get { return RankAt(points); }
        }

        /// <summary>The next rank of the scale, or null when the colony is at the top.</summary>
        public SanguophageRankDef NextRank
        {
            get
            {
                SanguophageRankDef next = null;
                int currentOrder = Rank != null ? Rank.order : int.MinValue;
                foreach (SanguophageRankDef rank in DefDatabase<SanguophageRankDef>.AllDefsListForReading)
                {
                    if (rank.order <= currentOrder)
                    {
                        continue;
                    }
                    if (next == null || rank.order < next.order)
                    {
                        next = rank;
                    }
                }
                return next;
            }
        }

        /// <summary>0..1 between the current rank and the next one, for the bar.</summary>
        public float Progress
        {
            get
            {
                SanguophageRankDef next = NextRank;
                if (next == null)
                {
                    return 1f;
                }
                int from = Rank != null ? Rank.minPoints : 0;
                int span = next.minPoints - from;
                if (span <= 0)
                {
                    return 1f;
                }
                float progress = (points - from) / (float)span;
                return progress < 0f ? 0f : (progress > 1f ? 1f : progress);
            }
        }

        /// <summary>True when the colony may use permits that ask for the rank.</summary>
        public static bool Meets(SanguophageRankDef required)
        {
            if (required == null)
            {
                return true;
            }
            SanguophageApprovalComponent approval = Current();
            if (approval == null || !approval.joined)
            {
                return false;
            }
            SanguophageRankDef current = approval.Rank;
            return current != null && current.order >= required.order;
        }

        /// <summary>Joins the circle; the invitation letter calls this when the player agrees.</summary>
        public void Join()
        {
            if (!NobilityFeature.Enabled || joined)
            {
                return;
            }
            joined = true;
            joinedTick = Find.TickManager.TicksGame;
            SanguophageRitual.EnsureInPlayerIdeo();
            Messages.Message("TwaiKsSanguophageJoined".Translate(), MessageTypeDefOf.PositiveEvent);
        }

        /// <summary>
        /// Marks the invitation as sent. Called right before the letter goes to
        /// the stack, so a reload cannot send a second one.
        /// </summary>
        public void MarkInvited()
        {
            invited = true;
        }

        /// <summary>Lets a future title change send a fresh invitation after a refusal.</summary>
        public void ClearInvitation()
        {
            invited = false;
        }

        /// <summary>
        /// Adds approval. Ignored before joining, so a colony that never met the
        /// sanguophages cannot climb the scale by accident.
        /// </summary>
        public void Award(int amount)
        {
            if (!NobilityFeature.Enabled || !joined || amount <= 0)
            {
                return;
            }
            points += amount;
            SanguophageRankDef rank = Rank;
            if (rank != null && rank.order > highestRankOrder)
            {
                highestRankOrder = rank.order;
                Messages.Message("TwaiKsSanguophageRankUp".Translate(rank.LabelCap),
                    MessageTypeDefOf.PositiveEvent);
            }
        }
    }
}
