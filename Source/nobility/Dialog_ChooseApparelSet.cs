using System.Collections.Generic;
using NobilityExpanded;
using NobilityExpanded.Utilities;
using RimWorld;
using RimWorld.Planet;
using UnityEngine;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Picker shown every time the permit is used: one radio button per set
    /// (an apparel outfit or a single weapon with its ammo). Unlike the base
    /// mod's Dialog_ChooseResource (which labels options by the first item),
    /// this lists proper set names taken from keyed translations and falls back
    /// to the item's own label when the set has no key (weapon options).
    /// </summary>
    public class Dialog_ChooseApparelSet : Window
    {
        private readonly RoyalTitlePermitWorker_ChooseApparelSet worker;

        private readonly Map map;

        private readonly Pawn caller;

        private readonly Faction faction;

        private readonly bool free;

        private readonly bool onMap;

        private readonly List<ApparelSetOption> sets;

        private readonly Dictionary<ApparelSetOption, string> contents = new Dictionary<ApparelSetOption, string>();

        private ApparelSetOption chosen;

        private Vector2 scrollPosition;

        private float scrollHeight = 100f;

        public Dialog_ChooseApparelSet(RoyalTitlePermitWorker_ChooseApparelSet worker, Map map, Pawn caller, Faction faction, bool free, bool onMap) : base(null)
        {
            this.worker = worker;
            this.map = map;
            this.caller = caller;
            this.faction = faction;
            this.free = free;
            this.onMap = onMap;
            sets = ApparelSetExtension.SetsOf(worker != null ? worker.def : null);
            for (int i = 0; i < sets.Count; i++)
            {
                contents[sets[i]] = ContentsOf(sets[i]);
            }
            chosen = sets.Count > 0 ? sets[0] : null;
            forcePause = true;
            absorbInputAroundWindow = true;
            closeOnClickedOutside = false;
        }

        public override Vector2 InitialSize => new Vector2(480f, 700f);

        public override void DoWindowContents(Rect inRect)
        {
            Text.Font = GameFont.Small;
            Widgets.Label(new Rect(0f, 0f, inRect.width, 24f), "HMCPickSet".Translate());
            Rect outRect = new Rect(0f, 30f, inRect.width, inRect.height - 170f);
            Rect viewRect = new Rect(0f, 0f, outRect.width - 16f, scrollHeight);
            Widgets.BeginScrollView(outRect, ref scrollPosition, viewRect);
            float curY = 0f;
            for (int i = 0; i < sets.Count; i++)
            {
                ApparelSetOption option = sets[i];
                Rect row = new Rect(0f, curY, viewRect.width, 28f);
                if (Widgets.RadioButtonLabeled(row, ApparelSetExtension.LabelOf(option), chosen == option))
                {
                    chosen = option;
                }
                if (Mouse.IsOver(row))
                {
                    Widgets.DrawHighlight(row);
                    TooltipHandler.TipRegion(row, ApparelSetExtension.DescOf(option));
                }
                curY += 32f;
            }
            if (Event.current.type == EventType.Layout)
            {
                scrollHeight = Mathf.Max(curY + 4f, outRect.height);
            }
            Widgets.EndScrollView();
            DrawFooter(inRect);
        }

        private void DrawFooter(Rect inRect)
        {
            float num = inRect.height - 130f;
            if (chosen != null && chosen.items != null && chosen.items.Count > 0)
            {
                if (!contents.TryGetValue(chosen, out string text))
                {
                    text = string.Empty;
                }
                Widgets.Label(new Rect(0f, num, inRect.width, 70f), text);
            }
            float buttonY = inRect.height - 40f;
            if (Widgets.ButtonText(new Rect(inRect.width - 140f, buttonY, 65f, 32f), "OK".Translate().Resolve()))
            {
                Accept();
            }
            if (Widgets.ButtonText(new Rect(inRect.width - 70f, buttonY, 70f, 32f), "Cancel".Translate().Resolve()))
            {
                Close();
            }
        }

        private static string ContentsOf(ApparelSetOption option)
        {
            if (option == null)
            {
                return string.Empty;
            }
            if (option.pawn != null)
            {
                return ApparelSetExtension.LabelOf(option);
            }
            if (option.items == null)
            {
                return string.Empty;
            }
            List<string> parts = new List<string>();
            for (int i = 0; i < option.items.Count; i++)
            {
                ItemDataInfo item = option.items[i];
                if (item == null || item.thing == null)
                {
                    continue;
                }
                string text = item.thing.LabelCap;
                if (item.count > 1)
                {
                    text = text + " x" + item.count;
                }
                if (item.ammoCount > 0)
                {
                    text = text + " + " + "HMCPickAmmo".Translate(item.ammoCount).Resolve();
                }
                parts.Add(text);
            }
            return string.Join(", ", parts.ToArray());
        }

        private void Accept()
        {
            // The worker also generates the items and starts targeting; the same
            // path is used when hardcore mode rolls an option without the dialog.
            if (worker.StartWithOption(chosen, caller, map, faction, free, onMap))
            {
                Close();
            }
        }
    }
}
