using RimWorld;
using Verse;

namespace TwaiKs.KnockoutShell
{
    /// <summary>
    /// Damage worker of the 155mm sleeping-gas shell.
    ///
    /// The shell is an ordinary Combat Extended howitzer shell: at the point of
    /// impact it creates an explosion of six cells whose damage type points here.
    /// The blast reaches every pawn in those cells, and this worker gives each of
    /// them the very same hediff the slaver's club and the blunt arrows use
    /// (TwaiKs_BluntKnockout), only at once: no wound, no bleeding, no destroyed
    /// body parts, so the shell can not kill anyone.
    ///
    /// A sealed suit keeps the gas out. Odyssey measures that with the stat
    /// VacuumResistance, which runs from 0 to 1: a vacuum helmet alone already
    /// gives 0.65-0.69 and a suit 0.32-0.33, and the breathless gene adds 1.
    /// Anything above 0.5 counts as sealed, so a single vacuum helmet is enough
    /// to keep the gas out; bare-headed pawns and ordinary headgear still breathe
    /// it.
    ///
    /// The class lives in the gated feature assembly, so without Combat
    /// Extended the whole folder (defs and this assembly) is never loaded.
    /// </summary>
    public class DamageWorker_SleepGas : DamageWorker_AddGlobal
    {
        /// <summary>
        /// Anything above this counts as sealed. A vacuum helmet alone gives
        /// 0.65-0.69 and a full suit reaches 1, so the threshold sits between
        /// ordinary headgear (0) and a vacuum helmet, not at the very top.
        /// </summary>
        public const float SealedVacuumResistance = 0.5f;

        public override DamageResult Apply(DamageInfo dinfo, Thing thing)
        {
            Pawn pawn = thing as Pawn;
            if (pawn != null)
            {
                if (pawn.Dead || IsSealed(pawn))
                {
                    return new DamageResult();
                }
            }
            return base.Apply(dinfo, thing);
        }

        /// <summary>
        /// True when the pawn does not breathe the surrounding air: anything with
        /// vacuum protection above the threshold (a vacuum helmet, a full suit, the
        /// breathless gene) is sealed. Without Odyssey the stat does not exist and
        /// nobody is sealed.
        /// </summary>
        public static bool IsSealed(Pawn pawn)
        {
            StatDef vacuumResistance = StatDefOf.VacuumResistance;
            if (vacuumResistance == null)
            {
                return false;
            }
            return pawn.GetStatValue(vacuumResistance, true) > SealedVacuumResistance;
        }
    }
}
