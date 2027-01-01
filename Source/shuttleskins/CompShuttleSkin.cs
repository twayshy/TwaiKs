using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;

namespace TwaiKs.ShuttleSkins
{
    /// <summary>
    /// Skins of the Odyssey passenger shuttle (PassengerShuttle): the props list the
    /// ThingStyleDefs the player can switch between, and the comp puts one gizmo on the
    /// shuttle that offers them in a float menu.
    ///
    /// The graphic itself is not stored here: the engine's own style mechanism does it.
    /// The gated XML patch appends CompProperties_Styleable next to this comp, and
    /// Thing.Graphic returns styleDef.graphicData.GraphicColoredFor(this) whenever a
    /// style is set, so the look is a def reference that CompStyleable already writes
    /// to the save. Without a selected style the shuttle draws its own def graphic.
    ///
    /// Nothing else of the shuttle changes: same footprint (3x5), cost, research,
    /// fuel, transporter and launch. This comp only picks the picture.
    /// </summary>
    public class CompShuttleSkin : ThingComp
    {
        public CompProperties_ShuttleSkin Props
        {
            get { return (CompProperties_ShuttleSkin)props; }
        }

        /// <summary>
        /// CompStyleable of the same building. It is what makes Thing.StyleDef work, and
        /// it is added by the same patch; without it there is nothing to switch, so the
        /// gizmo stays away instead of doing nothing.
        /// </summary>
        private CompStyleable Styleable
        {
            get
            {
                ThingWithComps owner = parent as ThingWithComps;
                return owner == null ? null : owner.compStyleable;
            }
        }

        private ThingStyleDef CurrentSkin
        {
            get { return parent.StyleDef; }
        }

        public override IEnumerable<Gizmo> CompGetGizmosExtra()
        {
            if (Styleable == null || Props.skins.NullOrEmpty())
            {
                yield break;
            }
            yield return new Command_Action
            {
                defaultLabel = "TwaiKsShuttleSkin".Translate(CurrentSkinLabel()),
                defaultDesc = "TwaiKsShuttleSkinDesc".Translate(),
                icon = CurrentSkinIcon(),
                action = OpenSkinMenu,
            };
        }

        private string CurrentSkinLabel()
        {
            ThingStyleDef skin = CurrentSkin;
            if (skin == null)
            {
                return "TwaiKsShuttleSkinVanilla".Translate();
            }
            return skin.LabelCap;
        }

        /// <summary>Icon of the current skin, so the button shows what is on the pad.</summary>
        private Texture CurrentSkinIcon()
        {
            ThingStyleDef skin = CurrentSkin;
            if (skin != null && skin.UIIcon != null)
            {
                return skin.UIIcon;
            }
            return parent.def.uiIcon;
        }

        private void OpenSkinMenu()
        {
            List<FloatMenuOption> options = new List<FloatMenuOption>();
            options.Add(new FloatMenuOption("TwaiKsShuttleSkinVanilla".Translate(),
                delegate { SetSkin(null); }));
            List<ThingStyleDef> skins = Props.skins;
            for (int i = 0; i < skins.Count; i++)
            {
                ThingStyleDef skin = skins[i];
                if (skin == null)
                {
                    continue;
                }
                ThingStyleDef chosen = skin;
                options.Add(new FloatMenuOption(chosen.LabelCap, delegate { SetSkin(chosen); }));
            }
            Find.WindowStack.Add(new FloatMenu(options));
        }

        private void SetSkin(ThingStyleDef skin)
        {
            if (CurrentSkin == skin)
            {
                return;
            }
            // Thing.StyleDef drops the cached style graphic; Notify_ColorChanged drops
            // both graphic caches and dirties the mesh, so the new look shows at once.
            parent.StyleDef = skin;
            parent.Notify_ColorChanged();
        }
    }

    public class CompProperties_ShuttleSkin : CompProperties
    {
        /// <summary>
        /// Alternative looks, in menu order (the vanilla look is always offered first and
        /// is not listed here). Every entry is a ThingStyleDef with its own graphicData.
        /// </summary>
        public List<ThingStyleDef> skins = new List<ThingStyleDef>();

        public CompProperties_ShuttleSkin()
        {
            compClass = typeof(CompShuttleSkin);
        }
    }
}
