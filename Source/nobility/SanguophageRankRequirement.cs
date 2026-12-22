using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// A permit can require a rank on the sanguophages' approval scale in
    /// addition to its imperial minTitle. The requirement is checked in
    /// RoyalTitlePermitDef.AvailableForPawn, so the permit cannot be bought
    /// until the colony is trusted enough, and it is printed on the permit card
    /// next to the imperial title requirement.
    /// </summary>
    public class SanguophageRankRequirement : DefModExtension
    {
        public SanguophageRankDef minRank;
    }
}
