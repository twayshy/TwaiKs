using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// The approval scale as a main tab: a compact button in the bottom bar
    /// (MainButtonDef) opens this window. The scale belongs to the colony, so
    /// unlike a gizmo on a pawn it survives the noble.
    ///
    /// The window is only reachable once the colony has joined the circle: the
    /// button itself is filtered out by MainButtonWorker.Visible until then.
    /// </summary>
    public class MainTabWindow_SanguophageApproval : MainTabWindow
    {
        public override Vector2 RequestedTabSize
        {
            get { return new Vector2(520f, 500f); }
        }

        public override void DoWindowContents(Rect inRect)
        {
            SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
            if (approval == null || !approval.joined)
            {
                Widgets.Label(inRect, "TwaiKsSanguophageApprovalNotJoined".Translate());
                return;
            }
            Rect rect = inRect.ContractedBy(12f);
            float width = rect.width;
            float y = rect.y;
            Text.Font = GameFont.Medium;
            Widgets.Label(new Rect(rect.x, y, width, 34f), "TwaiKsSanguophageApprovalTitle".Translate());
            Text.Font = GameFont.Small;
            y += 44f;

            SanguophageRankDef rank = approval.Rank;
            string rankLabel = rank != null ? rank.LabelCap : "TwaiKsSanguophageApprovalNoRank".Translate().Resolve();
            Widgets.Label(new Rect(rect.x, y, width, 26f),
                "TwaiKsSanguophageApprovalRank".Translate(rankLabel));
            y += 26f;
            Widgets.Label(new Rect(rect.x, y, width, 26f),
                "TwaiKsSanguophageApprovalPoints".Translate(approval.points));
            y += 30f;

            Widgets.FillableBar(new Rect(rect.x, y, width, 20f), approval.Progress);
            y += 26f;
            SanguophageRankDef next = approval.NextRank;
            if (next != null)
            {
                Widgets.Label(new Rect(rect.x, y, width, 26f),
                    "TwaiKsSanguophageApprovalNext".Translate(next.minPoints - approval.points, next.LabelCap));
            }
            else
            {
                Widgets.Label(new Rect(rect.x, y, width, 26f), "TwaiKsSanguophageApprovalMaxRank".Translate());
            }
            y += 38f;

            Widgets.Label(new Rect(rect.x, y, width, 26f), "TwaiKsSanguophageApprovalRanks".Translate());
            y += 30f;
            List<SanguophageRankDef> ranks = SanguophageApprovalComponent.Ranks();
            for (int i = 0; i < ranks.Count; i++)
            {
                SanguophageRankDef entry = ranks[i];
                string line = "  - " + entry.LabelCap + " (" + entry.minPoints + ")";
                if (entry == rank)
                {
                    line += " — " + "TwaiKsSanguophageApprovalRankCurrent".Translate().Resolve();
                }
                Widgets.Label(new Rect(rect.x, y, width, 26f), line);
                y += 26f;
            }
        }
    }
}
