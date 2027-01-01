using System.Collections.Generic;
using HarmonyLib;
using NobilityExpanded;
using NobilityExpanded.Utilities;
using RimWorld;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Replaces the "Quality / Contains" block that the base mod builds from
    /// PermitExtensionList.itemData (and which is useless for grouped permits).
    /// For our picking permits the quality comes from the first set item and
    /// "Contains" lists the option names - or a single override line for the
    /// seeds permit. Fixed packs marked with PermitCardItemsExtension are listed
    /// here as well, with the stuff label standing in when it has no adjective.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class PermitCardTextPatch
    {
        static PermitCardTextPatch()
        {
            if (!NobilityFeature.Enabled)
            {
                return;
            }
            Harmony harmony = new Harmony("twai.twaiks.nobility.card");
            harmony.Patch(
                AccessTools.Method(typeof(TextFormatter), "FormAdditionalPermitInfoExtension"),
                prefix: new HarmonyMethod(typeof(PermitCardTextPatch), nameof(Prefix)));
        }

        public static bool Prefix(RoyalTitlePermitDef selectedPermit, ref TaggedString __result)
        {
            ApparelSetExtension extension = selectedPermit != null ? selectedPermit.GetModExtension<ApparelSetExtension>() : null;
            if (extension != null && extension.sets != null && extension.sets.Count > 0)
            {
                __result = BuildSetText(extension);
                return false;
            }
            PermitCardItemsExtension items = selectedPermit != null ? selectedPermit.GetModExtension<PermitCardItemsExtension>() : null;
            if (items != null && (items.useStuffLabels || !items.containsOverride.NullOrEmpty()))
            {
                __result = BuildItemText(selectedPermit, items);
                return false;
            }
            return true;
        }

        private static string BuildSetText(ApparelSetExtension extension)
        {
            string text = "DropTypeChoose".Translate().Resolve() + "\n";
            ItemDataInfo qualityItem = FirstItemWithQuality(extension);
            if (qualityItem != null)
            {
                // "SpecificGood"/"RangeExcellent" are the keys the base mod keeps
                // in TableTexts ("Quality: Good" / "Quality: Good-Masterwork").
                string qualityKey = (qualityItem.qualityType == "Range" ? "Range" : "Specific")
                    + qualityItem.quality;
                text += qualityKey.Translate().Resolve() + "\n\n";
            }
            else
            {
                text += "\n";
            }
            text += "ItemIncludedInPermit".Translate().Resolve() + "\n";
            if (!extension.containsOverride.NullOrEmpty())
            {
                // Multi-line overrides (the ammunition permits) are one entry per
                // line and each becomes its own bullet; a single-line override
                // (seeds, colonists, animals) stays one bullet.
                string overrideText = extension.containsOverride.Translate().Resolve();
                string[] lines = overrideText.Split('\n');
                for (int i = 0; i < lines.Length; i++)
                {
                    string line = lines[i].Trim();
                    if (line.Length > 0)
                    {
                        text += "  - " + line + "\n";
                    }
                }
            }
            else
            {
                for (int i = 0; i < extension.sets.Count; i++)
                {
                    // One line per selectable option. A set is delivered once as a
                    // whole ("x1"), a single-item option says how many pieces come
                    // with it (the merged precious ores list every stack size).
                    text += "  - " + ApparelSetExtension.LabelOf(extension.sets[i])
                        + (extension.listOptions
                            ? string.Empty
                            : " x" + ApparelSetExtension.CountOf(extension.sets[i])) + "\n";
                }
            }
            return text;
        }

        private static string BuildItemText(RoyalTitlePermitDef permit, PermitCardItemsExtension options)
        {
            PermitExtensionList list = permit.GetModExtension<PermitExtensionList>();
            bool choose = list != null && list.chooseTag;
            string text = (choose ? "DropTypeChoose" : "DropTypeSpecific").Translate().Resolve() + "\n\n";
            text += "ItemIncludedInPermit".Translate().Resolve() + "\n";
            if (!options.containsOverride.NullOrEmpty())
            {
                return text + "  - " + options.containsOverride.Translate().Resolve() + "\n";
            }
            if (list == null || list.itemData == null)
            {
                return text;
            }
            for (int i = 0; i < list.itemData.Count; i++)
            {
                ItemDataInfo item = list.itemData[i];
                if (item == null || item.thing == null)
                {
                    continue;
                }
                text += "  - " + ItemLabel(item) + " x" + item.count + "\n";
            }
            return text;
        }

        private static string ItemLabel(ItemDataInfo item)
        {
            string label = item.thing.LabelCap;
            if (item.stuff == null)
            {
                return label;
            }
            // Hyperweave has no stuffAdjective after the Core_SK patch, and the
            // base card then prints the item without any material at all.
            string adjective = item.stuff.stuffProps != null ? item.stuff.stuffProps.stuffAdjective : null;
            return (adjective.NullOrEmpty() ? item.stuff.LabelCap : adjective) + " " + label;
        }

        private static ItemDataInfo FirstItemWithQuality(ApparelSetExtension extension)
        {
            for (int i = 0; i < extension.sets.Count; i++)
            {
                List<ItemDataInfo> items = extension.sets[i].items;
                if (items == null)
                {
                    continue;
                }
                for (int j = 0; j < items.Count; j++)
                {
                    ItemDataInfo item = items[j];
                    if (item != null && !item.quality.NullOrEmpty())
                    {
                        return item;
                    }
                }
            }
            return null;
        }
    }
}
