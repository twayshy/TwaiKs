using Verse;

namespace TwaiKs
{
    /// <summary>
    /// Per-feature switches shown under Options - Mod options. Defs and Harmony
    /// patches are applied only when the switch was on at startup, so any change
    /// needs a game restart.
    /// </summary>
    public class TwaiKsSettings : ModSettings
    {
        public bool nobility = true;

        /// <summary>Odyssey: cutting night grass yields hay, the same way ordinary grass does.</summary>
        public bool nightgrass = true;

        /// <summary>Core SK: bodies in a mass grave stop rotting, worn apparel stops wearing out.</summary>
        public bool massgrave = true;

        /// <summary>Odyssey + Vile's Wood You Please: cutting willowgill drops willow logs.</summary>
        public bool willowgill = true;

        /// <summary>Vile's Wood You Please: riven boards turn into plywood one for one.</summary>
        public bool rivenplywood = true;

        /// <summary>Combat Extended: the 155mm airburst keeps its downward fragment cone.</summary>
        public bool ceairburst = true;

        /// <summary>Random drop instead of the picker in the weapon/turret/pawn/apparel categories.</summary>
        public bool hardcore = false;

        /// <summary>Only under hardcore: randomise every remaining picker (ammo, seeds, resources).</summary>
        public bool mercy = false;

        public bool IsEnabled(string featureId)
        {
            switch (featureId)
            {
                case "nobility":
                    return nobility;
                case "nightgrass":
                    return nightgrass;
                case "massgrave":
                    return massgrave;
                case "willowgill":
                    return willowgill;
                case "rivenplywood":
                    return rivenplywood;
                case "ceairburst":
                    return ceairburst;
                default:
                    return true;
            }
        }

        public void SetEnabled(string featureId, bool value)
        {
            switch (featureId)
            {
                case "nobility":
                    nobility = value;
                    break;
                case "nightgrass":
                    nightgrass = value;
                    break;
                case "massgrave":
                    massgrave = value;
                    break;
                case "willowgill":
                    willowgill = value;
                    break;
                case "rivenplywood":
                    rivenplywood = value;
                    break;
                case "ceairburst":
                    ceairburst = value;
                    break;
            }
        }

        public override void ExposeData()
        {
            base.ExposeData();
            Scribe_Values.Look(ref nobility, "nobility", true);
            Scribe_Values.Look(ref nightgrass, "nightgrass", true);
            Scribe_Values.Look(ref massgrave, "massgrave", true);
            Scribe_Values.Look(ref willowgill, "willowgill", true);
            Scribe_Values.Look(ref rivenplywood, "rivenplywood", true);
            Scribe_Values.Look(ref ceairburst, "ceairburst", true);
            Scribe_Values.Look(ref hardcore, "hardcore", false);
            Scribe_Values.Look(ref mercy, "mercy", false);
        }
    }
}
