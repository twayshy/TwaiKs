using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Settings of the "sanguophage thralls" permit: how many slaves arrive per
    /// call, the combat skill floor and ceiling they are generated with, and the
    /// hediff that keeps them hypnotised. The permit is a drop permit (no picker),
    /// so the numbers are read by RoyalTitlePermitWorker_DropVampireThralls.
    /// </summary>
    public class ThrallPermitExtension : DefModExtension
    {
        public int count = 2;

        public int minCombatSkill = 10;

        public int maxCombatSkill = 20;

        public string hediff = "TwaiKs_VampireThrallHypnosis";
    }
}
