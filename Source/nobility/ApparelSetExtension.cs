using System.Collections.Generic;
using NobilityExpanded;
using RimWorld;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// One selectable option: an apparel set, a single seed or one weapon.
    /// The dialog label is taken from, in order: <see cref="label"/>, the keyed
    /// entry "HMCSet_&lt;key&gt;_Label", the first item's own label.
    /// </summary>
    public class ApparelSetOption
    {
        public string key;

        public string label;

        public List<ItemDataInfo> items;

        /// <summary>Set by a permit that calls for pawns (colonists, animals).</summary>
        public PawnDataInfo pawn;
    }

    /// <summary>
    /// Mod extension attached to a permit def. Drives Dialog_ChooseApparelSet and
    /// the "Quality / Contains" block of the permit card (PermitCardTextPatch).
    /// One set is one radio button: an outfit (several garments) or a single
    /// weapon with its ammunition.
    /// </summary>
    public class ApparelSetExtension : DefModExtension
    {
        public List<ApparelSetOption> sets;

        /// <summary>
        /// Optional single line printed after "Contains:" instead of the full
        /// option list (used by the seeds permit, which would otherwise list
        /// dozens of seeds).
        /// </summary>
        public string containsOverride;

        /// <summary>
        /// Print the options as a plain bullet list (melee weapons): no "x1"
        /// suffix, because one option is one weapon and not a set.
        /// </summary>
        public bool listOptions;

        public static List<ApparelSetOption> SetsOf(RoyalTitlePermitDef def)
        {
            ApparelSetExtension extension = def != null ? def.GetModExtension<ApparelSetExtension>() : null;
            if (extension == null || extension.sets == null)
            {
                return new List<ApparelSetOption>();
            }
            // An item guarded with MayRequire is dropped by the XML loader when
            // its mod is not active, and the option is left with an empty item
            // list. Such an option would be drawn as a blank row and Accept would
            // generate nothing (this is the base mod's blank-entry bug), so it is
            // filtered out here.
            List<ApparelSetOption> usable = new List<ApparelSetOption>();
            for (int i = 0; i < extension.sets.Count; i++)
            {
                if (HasUsableItem(extension.sets[i]))
                {
                    usable.Add(extension.sets[i]);
                }
            }
            return usable;
        }

        private static bool HasUsableItem(ApparelSetOption option)
        {
            if (option == null)
            {
                return false;
            }
            if (option.pawn != null)
            {
                return option.pawn.pawn != null;
            }
            if (option.items == null)
            {
                return false;
            }
            for (int i = 0; i < option.items.Count; i++)
            {
                ItemDataInfo item = option.items[i];
                if (item != null && item.thing != null)
                {
                    return true;
                }
            }
            return false;
        }

        /// <summary>
        /// How many pieces an option delivers. A set is one set; a single-item
        /// option (a resource, a weapon, a turret) reports the count of that item,
        /// so the card can say "silver x1800" instead of "x1".
        /// </summary>
        public static int CountOf(ApparelSetOption option)
        {
            if (option == null || option.pawn != null)
            {
                return 1;
            }
            if (option.items == null || option.items.Count != 1 || option.items[0] == null)
            {
                return 1;
            }
            return option.items[0].count > 0 ? option.items[0].count : 1;
        }

        public static string LabelOf(ApparelSetOption option)
        {
            if (option == null)
            {
                return string.Empty;
            }
            if (!option.label.NullOrEmpty())
            {
                return option.label;
            }
            if (!option.key.NullOrEmpty())
            {
                string key = "HMCSet_" + option.key + "_Label";
                if (key.CanTranslate())
                {
                    return key.Translate().Resolve();
                }
            }
            if (option.pawn != null && option.pawn.pawn != null)
            {
                string text = option.pawn.pawn.LabelCap;
                if (option.pawn.count > 1)
                {
                    text += " x" + option.pawn.count;
                }
                return text;
            }
            ItemDataInfo first = FirstItem(option);
            return first != null ? first.thing.LabelCap : string.Empty;
        }

        public static string DescOf(ApparelSetOption option)
        {
            if (option == null)
            {
                return string.Empty;
            }
            if (!option.key.NullOrEmpty())
            {
                string key = "HMCSet_" + option.key + "_Desc";
                if (key.CanTranslate())
                {
                    return key.Translate().Resolve();
                }
            }
            if (option.pawn != null && option.pawn.pawn != null)
            {
                return option.pawn.pawn.description.NullOrEmpty()
                    ? option.pawn.pawn.LabelCap : option.pawn.pawn.description;
            }
            ItemDataInfo first = FirstItem(option);
            if (first != null)
            {
                return first.thing.description.NullOrEmpty() ? first.thing.LabelCap : first.thing.description;
            }
            return string.Empty;
        }

        private static ItemDataInfo FirstItem(ApparelSetOption option)
        {
            if (option.items == null || option.items.Count == 0)
            {
                return null;
            }
            return option.items[0] != null && option.items[0].thing != null ? option.items[0] : null;
        }
    }
}
