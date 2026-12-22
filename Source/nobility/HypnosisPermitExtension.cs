using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Settings of the "sanguophage hypnosis" permit: the hediff that is put on
    /// the chosen enemy. The permit itself is a targeted one (the player clicks
    /// a hostile pawn), so the def only carries the hediff name; the durations
    /// live in the hediff comp properties.
    ///
    /// The extension also marks the permit for CenterApparelPermitsPatch, which
    /// keeps every Colonists card in the same centred column.
    /// </summary>
    public class HypnosisPermitExtension : DefModExtension
    {
        public string hediff = "TwaiKs_CombatHypnosis";
    }
}
