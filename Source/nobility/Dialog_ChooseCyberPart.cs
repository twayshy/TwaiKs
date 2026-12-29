using System;
using System.Collections.Generic;
using UnityEngine;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// The body part picker shown before the shuttle is called. It lists only
    /// standard human parts that have a real bionic prosthesis in the current
    /// build, both sides where the part is mirrored, with the implant in the
    /// tooltip. The chosen option is handed back to the permit worker, which
    /// then asks where the shuttle should land.
    /// </summary>
    public class Dialog_ChooseCyberPart : Window
    {
        private readonly List<CyberClinicUtility.PartOption> options;

        private readonly Action<CyberClinicUtility.PartOption> onAccept;

        private CyberClinicUtility.PartOption chosen;

        private Vector2 scrollPosition;

        private float scrollHeight = 100f;

        public Dialog_ChooseCyberPart(List<CyberClinicUtility.PartOption> options,
            Action<CyberClinicUtility.PartOption> onAccept) : base(null)
        {
            this.options = options ?? new List<CyberClinicUtility.PartOption>();
            this.onAccept = onAccept;
            if (this.options.Count > 0)
            {
                chosen = this.options[0];
            }
            forcePause = true;
            absorbInputAroundWindow = true;
            closeOnClickedOutside = false;
        }

        public override Vector2 InitialSize => new Vector2(480f, 640f);

        public override void DoWindowContents(Rect inRect)
        {
            Text.Font = GameFont.Small;
            Widgets.Label(new Rect(0f, 0f, inRect.width, 24f), "TwaiKsCyberChoosePart".Translate().Resolve());
            Rect outRect = new Rect(0f, 30f, inRect.width, inRect.height - 90f);
            Rect viewRect = new Rect(0f, 0f, outRect.width - 16f, scrollHeight);
            Widgets.BeginScrollView(outRect, ref scrollPosition, viewRect);
            float curY = 0f;
            if (options.Count == 0)
            {
                Widgets.Label(new Rect(0f, curY, viewRect.width, 28f), "TwaiKsCyberNoParts".Translate().Resolve());
            }
            for (int i = 0; i < options.Count; i++)
            {
                CyberClinicUtility.PartOption option = options[i];
                Rect row = new Rect(0f, curY, viewRect.width, 28f);
                if (Widgets.RadioButtonLabeled(row, CyberClinicUtility.LabelOf(option), chosen == option))
                {
                    chosen = option;
                }
                if (Mouse.IsOver(row))
                {
                    Widgets.DrawHighlight(row);
                    TooltipHandler.TipRegion(row, CyberClinicUtility.Describe(option));
                }
                curY += 32f;
            }
            if (Event.current.type == EventType.Layout)
            {
                scrollHeight = Mathf.Max(curY + 4f, outRect.height);
            }
            Widgets.EndScrollView();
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

        private void Accept()
        {
            CyberClinicUtility.PartOption option = chosen;
            if (option == null)
            {
                return;
            }
            Close();
            if (onAccept != null)
            {
                onAccept(option);
            }
        }
    }
}
