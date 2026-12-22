using NobilityExpanded;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Marker for permits that deliver a fixed pack from the base mod's
    /// PermitExtensionList.itemData. The base card writes
    /// "&lt;stuffAdjective&gt; &lt;item&gt;", and hyperweave has no adjective
    /// (the Core_SK patch replaces its stuffProps without one), so the material
    /// silently disappeared from the card. With this extension the card is built
    /// by PermitCardTextPatch and falls back to the stuff's own label.
    ///
    /// containsOverride replaces the item list with a single translated line,
    /// which is what merged permits (dozens of entries) use.
    /// </summary>
    public class PermitCardItemsExtension : DefModExtension
    {
        public bool useStuffLabels = true;

        public string containsOverride;
    }
}
