using HarmonyLib;
using NobilityExpanded;
using RimWorld;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// The base mod prints the card comment as "Comment from the imperial
    /// caterer:" followed by the DropComment_&lt;defName&gt; string. The
    /// sanguophages' privileges are not served by the imperial household: they
    /// come with a note from the butler of Archduke Corvinus Nightblood, who is
    /// a vampire himself but never forgets that he is staff, not a noble. His
    /// heading replaces the caterer's whenever the card being drawn belongs to
    /// the Sanguophages tab; every other permit keeps the caterer.
    ///
    /// The heading is a single keyed string that the base mod translates by
    /// name, so the only place to swap it per card is the translation call the
    /// card makes while drawing the selected permit.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class ButlerCommentPatch
    {
        private const string HeadingKey = "DropComment";
        private const string ButlerKey = "TwaiKsButlerComment";

        static ButlerCommentPatch()
        {
            if (!NobilityFeature.Enabled)
            {
                return;
            }
            Harmony harmony = new Harmony("twai.twaiks.nobility.butler");
            harmony.Patch(
                AccessTools.Method(typeof(Translator), "Translate", new[] { typeof(string) }),
                prefix: new HarmonyMethod(typeof(ButlerCommentPatch), nameof(Prefix)));
        }

        /// <summary>
        /// Called for every label in the game, so the cheap checks come first:
        /// only the comment heading is ever replaced, and only while the card of
        /// a sanguophage permit is the one being drawn.
        /// </summary>
        public static bool Prefix(string key, ref TaggedString __result)
        {
            if (key == null || key.Length != HeadingKey.Length || key != HeadingKey)
            {
                return true;
            }
            RoyalTitlePermitDef permit = PermitsCardCustomUtility.selectedPermit;
            if (permit == null || !IsSanguophagePermit(permit))
            {
                return true;
            }
            // A language we do not ship would otherwise print the raw key.
            if (!Translator.CanTranslate(ButlerKey))
            {
                return true;
            }
            __result = ButlerKey.Translate();
            return false;
        }

        private static bool IsSanguophagePermit(RoyalTitlePermitDef permit)
        {
            PermitExtensionList list = permit.GetModExtension<PermitExtensionList>();
            return list != null && list.category == "Sanguophages";
        }
    }
}
