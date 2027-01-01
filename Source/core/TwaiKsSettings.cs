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

        /// <summary>Combat Extended + Core SK: a 155mm cluster shell with its own explosion sound.</summary>
        public bool cecluster = true;

        /// <summary>Combat Extended + Core SK: a 155mm shell that puts everyone in the blast to sleep.</summary>
        public bool ceknockout = true;

        /// <summary>Core SK: the mine extractors can be switched from ore to plain sand.</summary>
        public bool minesand = true;

        /// <summary>Core SK: the electric mine extractors stop provoking insect infestations.</summary>
        public bool noinfestation = true;

        /// <summary>Darkest Night SK (HSK): the darkness incident never reaches the event pool.</summary>
        public bool nodarkness = true;

        /// <summary>Vile's Materials Science: high-modulus fibers cost what base chemicals do.</summary>
        public bool vilepetrochemical = true;

        /// <summary>Core SK: after Temperature control V every air conditioner also heats.</summary>
        public bool coolerthermostat = true;

        /// <summary>Odyssey: the passenger shuttle can be switched between its alternative looks.</summary>
        public bool shuttleskins = true;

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
                case "cecluster":
                    return cecluster;
                case "ceknockout":
                    return ceknockout;
                case "minesand":
                    return minesand;
                case "noinfestation":
                    return noinfestation;
                case "nodarkness":
                    return nodarkness;
                case "vilepetrochemical":
                    return vilepetrochemical;
                case "coolerthermostat":
                    return coolerthermostat;
                case "shuttleskins":
                    return shuttleskins;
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
                case "cecluster":
                    cecluster = value;
                    break;
                case "ceknockout":
                    ceknockout = value;
                    break;
                case "minesand":
                    minesand = value;
                    break;
                case "noinfestation":
                    noinfestation = value;
                    break;
                case "nodarkness":
                    nodarkness = value;
                    break;
                case "vilepetrochemical":
                    vilepetrochemical = value;
                    break;
                case "coolerthermostat":
                    coolerthermostat = value;
                    break;
                case "shuttleskins":
                    shuttleskins = value;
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
            Scribe_Values.Look(ref cecluster, "cecluster", true);
            Scribe_Values.Look(ref ceknockout, "ceknockout", true);
            Scribe_Values.Look(ref minesand, "minesand", true);
            Scribe_Values.Look(ref noinfestation, "noinfestation", true);
            Scribe_Values.Look(ref nodarkness, "nodarkness", true);
            Scribe_Values.Look(ref vilepetrochemical, "vilepetrochemical", true);
            Scribe_Values.Look(ref coolerthermostat, "coolerthermostat", true);
            Scribe_Values.Look(ref shuttleskins, "shuttleskins", true);
            Scribe_Values.Look(ref hardcore, "hardcore", false);
            Scribe_Values.Look(ref mercy, "mercy", false);
        }
    }
}
