using System.Collections.Generic;
using UnityEngine;
using Verse;

namespace TwaiKs
{
    /// <summary>Body of Options - Mod options - TwaiKs.</summary>
    public static class TwaiKsSettingsUI
    {
        public static void Draw(Rect inRect)
        {
            TwaiKsSettings settings = TwaiKsMod.Settings;
            if (settings == null)
            {
                return;
            }
            Listing_Standard listing = new Listing_Standard();
            listing.Begin(inRect);
            listing.Label("TwaiKs_Settings_Header".Translate());
            listing.GapLine();

            for (int i = 0; i < TwaiKsFeatures.All.Count; i++)
            {
                TwaiKsFeature feature = TwaiKsFeatures.All[i];
                List<string> missing = TwaiKsFeatures.MissingDependencies(feature);
                if (missing.Count > 0)
                {
                    listing.Label(feature.Label + " - " + "TwaiKs_Unavailable".Translate());
                    listing.Label(ColoredText.Colorize(
                        "TwaiKs_MissingDeps".Translate(missing.ToCommaList(false)), ColorLibrary.RedReadable));
                    listing.Gap();
                    continue;
                }

                bool value = settings.IsEnabled(feature.id);
                string tooltip = feature.Description + "\n\n" + "TwaiKs_RestartHint".Translate();
                listing.CheckboxLabeled(feature.Label, ref value, tooltip);
                if (value != settings.IsEnabled(feature.id))
                {
                    settings.SetEnabled(feature.id, value);
                }
                if (feature.breaksSave)
                {
                    listing.Label(ColoredText.Colorize("TwaiKs_SaveWarning".Translate(), ColorLibrary.RedReadable));
                }
                listing.Gap();
            }

            listing.GapLine();
            listing.Label("TwaiKs_Settings_RandomHeader".Translate());
            listing.CheckboxLabeled("TwaiKs_Settings_Hardcore".Translate(), ref settings.hardcore,
                "TwaiKs_Settings_Hardcore_Desc".Translate());
            if (settings.hardcore)
            {
                listing.CheckboxLabeled("TwaiKs_Settings_Mercy".Translate(), ref settings.mercy,
                    "TwaiKs_Settings_Mercy_Desc".Translate());
            }
            listing.Gap();

            listing.GapLine();
            listing.Label("TwaiKs_RestartHint".Translate());
            listing.End();
        }
    }
}
