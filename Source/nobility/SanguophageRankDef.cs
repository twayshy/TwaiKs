using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// One step of the sanguophages' approval scale. The scale works like the
    /// imperial titles: a rank is defined by the amount of approval it needs and
    /// by an order, so two ranks can never share the same seniority.
    ///
    /// The label and the description are ordinary Def fields, translated the
    /// usual way (DefInjected); the defs themselves live in the Biotech-gated
    /// patch, so without Biotech no rank exists and no permit asks for one.
    /// </summary>
    public class SanguophageRankDef : Def
    {
        /// <summary>Approval needed to hold this rank.</summary>
        public int minPoints = 1;

        /// <summary>Position on the scale; higher is more trusted.</summary>
        public int order;
    }
}
