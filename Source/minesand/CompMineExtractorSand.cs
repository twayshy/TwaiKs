using System.Collections.Generic;
using Verse;

namespace TwaiKs.MineSand
{
    /// <summary>
    /// Comp of the Core SK mine extractors (Extractor, RareExtractor): lets the player
    /// switch what the mine digs for - the minerals under it, as before, or plain sand.
    ///
    /// The choice lives on the building itself (a saved bool), so every extractor keeps
    /// its own setting. The comp is added to the defs by the gated XML patch, and the
    /// Harmony patches of MineSandFeature read this flag; without the comp the flag is
    /// simply absent and the extractor behaves exactly as Core SK made it.
    /// </summary>
    public class CompMineExtractorSand : ThingComp
    {
        public const string SandDefName = "SandResource";

        private bool sandSelected;

        public bool SandSelected
        {
            get { return sandSelected; }
        }

        /// <summary>
        /// Sand of Core SK. The portion per step is set in MineSandFeature (200, while
        /// the deep drill gives 50), not by the def.
        /// </summary>
        public static ThingDef SandDef
        {
            get { return DefDatabase<ThingDef>.GetNamedSilentFail(SandDefName); }
        }

        public override void PostExposeData()
        {
            base.PostExposeData();
            Scribe_Values.Look(ref sandSelected, "twaiKsSandSelected", false);
        }

        public override IEnumerable<Gizmo> CompGetGizmosExtra()
        {
            yield return new Command_Action
            {
                defaultLabel = "TwaiKsMineResourceMode".Translate(CurrentResourceLabel()),
                defaultDesc = "TwaiKsMineResourceModeDesc".Translate(),
                action = OpenResourceMenu,
            };
        }

        private string CurrentResourceLabel()
        {
            ThingDef sand = SandDef;
            if (sandSelected && sand != null)
            {
                return sand.LabelCap;
            }
            return "TwaiKsMineResourceMinerals".Translate();
        }

        private void OpenResourceMenu()
        {
            List<FloatMenuOption> options = new List<FloatMenuOption>();
            options.Add(new FloatMenuOption("TwaiKsMineResourceMinerals".Translate(),
                delegate { sandSelected = false; }));
            ThingDef sand = SandDef;
            if (sand != null)
            {
                options.Add(new FloatMenuOption(sand.LabelCap, delegate { sandSelected = true; }));
            }
            Find.WindowStack.Add(new FloatMenu(options));
        }
    }
}
