using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Shared lookup of the thrall hypnoses. Used by the rebellion patch (the
    /// pawn cannot participate in a rebellion) and by the alert patch (the game
    /// should not warn about slave escapes that cannot happen).
    ///
    /// Two hediffs make a thrall: the permanent hypnosis the drop privilege puts
    /// on its slaves, and the combat hypnosis the targeted privilege puts on an
    /// enemy for a few days.
    /// </summary>
    public static class ThrallUtility
    {
        public const string HediffName = "TwaiKs_VampireThrallHypnosis";

        public const string CombatHypnosisName = "TwaiKs_CombatHypnosis";

        private static HediffDef hediffDef;

        private static HediffDef combatHypnosisDef;

        public static HediffDef Hypnosis
        {
            get
            {
                if (hediffDef == null)
                {
                    hediffDef = DefDatabase<HediffDef>.GetNamedSilentFail(HediffName);
                }
                return hediffDef;
            }
        }

        public static HediffDef CombatHypnosis
        {
            get
            {
                if (combatHypnosisDef == null)
                {
                    combatHypnosisDef = DefDatabase<HediffDef>.GetNamedSilentFail(CombatHypnosisName);
                }
                return combatHypnosisDef;
            }
        }

        public static bool IsThrall(Pawn pawn)
        {
            return Has(pawn, Hypnosis) || Has(pawn, CombatHypnosis);
        }

        private static bool Has(Pawn pawn, HediffDef def)
        {
            return def != null && pawn != null && pawn.health != null
                && pawn.health.hediffSet.HasHediff(def);
        }
    }
}
