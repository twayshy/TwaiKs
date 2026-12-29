using System.Collections.Generic;
using RimWorld;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// What the imperial cybernetic clinic can promise: a standard human body
    /// part and the bionic prosthesis that replaces it. Only parts that have a
    /// real <see cref="Hediff_AddedPart"/> definition in the current build are
    /// offered, so a modpack without Core SK simply gets a shorter list
    /// (hand, foot, neck, lung, kidney and liver implants come from Core SK;
    /// eyes, ears, arms, legs, jaw, tongue, spine, heart and stomach are
    /// defined by vanilla RimWorld).
    ///
    /// Everything is resolved by defName at runtime: the feature assembly never
    /// references Core SK, and no def is required for the permit to load.
    /// </summary>
    public static class CyberClinicUtility
    {
        /// <summary>How long the colonist stays at the clinic.</summary>
        /// <remarks>
        /// Development value: two hours. Release value:
        /// <c>GenDate.TicksPerDay * 2</c>.
        /// </remarks>
        public static readonly int AwayTicks = GenDate.TicksPerHour * 2;

        public const int BoardingDelayTicks = 120;

        public const int ReturnEjectDelayTicks = 120;

        public const int ReturnLeaveDelayTicks = 300;

        public const int MapCheckInterval = 30;

        /// <summary>Left (0), right (1) or a single part (-1).</summary>
        public const int NoSide = -1;

        public const int LeftSide = 0;

        public const int RightSide = 1;

        /// <summary>One selectable body part: a record of the human body.</summary>
        public class PartOption
        {
            public BodyPartDef partDef;

            public HediffDef implantDef;

            public int side;

            public string nounKey;
        }

        private class PartSpec
        {
            public string partDefName;

            public string implantDefName;

            public string nounKey;

            public bool mirrored;
        }

        // Shoulder is the part the vanilla InstallBionicArm recipe applies to;
        // the player sees it as an arm. The rest are literal body parts.
        private static readonly PartSpec[] Specs =
        {
            new PartSpec { partDefName = "Shoulder", implantDefName = "BionicArm", nounKey = "TwaiKsCyberPartArm", mirrored = true },
            new PartSpec { partDefName = "Leg", implantDefName = "BionicLeg", nounKey = "TwaiKsCyberPartLeg", mirrored = true },
            new PartSpec { partDefName = "Hand", implantDefName = "BionicHand", nounKey = "TwaiKsCyberPartHand", mirrored = true },
            new PartSpec { partDefName = "Foot", implantDefName = "BionicFoot", nounKey = "TwaiKsCyberPartFoot", mirrored = true },
            new PartSpec { partDefName = "Eye", implantDefName = "BionicEye", nounKey = "TwaiKsCyberPartEye", mirrored = true },
            new PartSpec { partDefName = "Ear", implantDefName = "BionicEar", nounKey = "TwaiKsCyberPartEar", mirrored = true },
            new PartSpec { partDefName = "Spine", implantDefName = "BionicSpine", nounKey = "TwaiKsCyberPartSpine", mirrored = false },
            new PartSpec { partDefName = "Stomach", implantDefName = "BionicStomach", nounKey = "TwaiKsCyberPartStomach", mirrored = false },
            new PartSpec { partDefName = "Heart", implantDefName = "BionicHeart", nounKey = "TwaiKsCyberPartHeart", mirrored = false },
            new PartSpec { partDefName = "Lung", implantDefName = "BionicLung", nounKey = "TwaiKsCyberPartLung", mirrored = true },
            new PartSpec { partDefName = "Kidney", implantDefName = "BionicKidney", nounKey = "TwaiKsCyberPartKidney", mirrored = true },
            new PartSpec { partDefName = "Liver", implantDefName = "BionicLiver", nounKey = "TwaiKsCyberPartLiver", mirrored = false },
            new PartSpec { partDefName = "Jaw", implantDefName = "BionicJaw", nounKey = "TwaiKsCyberPartJaw", mirrored = false },
            new PartSpec { partDefName = "Tongue", implantDefName = "BionicTongue", nounKey = "TwaiKsCyberPartTongue", mirrored = false },
        };

        /// <summary>Every part the current build can replace, with both sides.</summary>
        public static List<PartOption> Options()
        {
            List<PartOption> options = new List<PartOption>();
            BodyDef human = DefDatabase<BodyDef>.GetNamedSilentFail("Human");
            if (human == null)
            {
                return options;
            }
            for (int i = 0; i < Specs.Length; i++)
            {
                PartSpec spec = Specs[i];
                BodyPartDef partDef = DefDatabase<BodyPartDef>.GetNamedSilentFail(spec.partDefName);
                HediffDef implantDef = DefDatabase<HediffDef>.GetNamedSilentFail(spec.implantDefName);
                if (partDef == null || implantDef == null || implantDef.hediffClass == null)
                {
                    continue;
                }
                if (!typeof(Hediff_AddedPart).IsAssignableFrom(implantDef.hediffClass))
                {
                    continue;
                }
                if (spec.mirrored)
                {
                    for (int side = LeftSide; side <= RightSide; side++)
                    {
                        if (FindRecord(human, partDef, side) == null)
                        {
                            continue;
                        }
                        options.Add(new PartOption
                        {
                            partDef = partDef,
                            implantDef = implantDef,
                            side = side,
                            nounKey = spec.nounKey,
                        });
                    }
                }
                else
                {
                    if (FindRecord(human, partDef, NoSide) == null)
                    {
                        continue;
                    }
                    options.Add(new PartOption
                    {
                        partDef = partDef,
                        implantDef = implantDef,
                        side = NoSide,
                        nounKey = spec.nounKey,
                    });
                }
            }
            return options;
        }

        public static bool HasOptions()
        {
            return Options().Count > 0;
        }

        /// <summary>The body part record of a given body, matched by def and side.</summary>
        public static BodyPartRecord FindRecord(BodyDef body, BodyPartDef def, int side)
        {
            if (body == null || def == null)
            {
                return null;
            }
            List<BodyPartRecord> parts = body.GetPartsWithDef(def);
            if (parts == null || parts.Count == 0)
            {
                return null;
            }
            if (side == NoSide)
            {
                return parts[0];
            }
            for (int i = 0; i < parts.Count; i++)
            {
                if (SideOf(parts[i]) == side)
                {
                    return parts[i];
                }
            }
            // A modded body may localise every customLabel, including the raw
            // one. Human bodies list the left part before the right one.
            if (parts.Count >= 2)
            {
                return parts[side == LeftSide ? 0 : 1];
            }
            return null;
        }

        /// <summary>The same record on the actual pawn (its body can be modded).</summary>
        public static BodyPartRecord Resolve(Pawn pawn, BodyPartDef def, int side)
        {
            if (pawn == null || pawn.RaceProps == null)
            {
                return null;
            }
            return FindRecord(pawn.RaceProps.body, def, side);
        }

        /// <summary>0 for a left part, 1 for a right one, -1 when it is not sided.</summary>
        public static int SideOf(BodyPartRecord record)
        {
            if (record == null)
            {
                return NoSide;
            }
            // customLabel is a [MustTranslate] field, so in a Russian game it is
            // "левый глаз" and the English side check fails. PostLoad keeps the
            // raw label in untranslatedCustomLabel, which is exactly what we
            // need here. woundAnchorTag (LeftEye) is a second raw fallback.
            string label = record.untranslatedCustomLabel;
            if (label.NullOrEmpty())
            {
                label = record.customLabel;
            }
            if (!label.NullOrEmpty())
            {
                string lower = label.ToLowerInvariant();
                if (lower.Contains("left"))
                {
                    return LeftSide;
                }
                if (lower.Contains("right"))
                {
                    return RightSide;
                }
            }
            string anchor = record.woundAnchorTag;
            if (!anchor.NullOrEmpty())
            {
                string lowerAnchor = anchor.ToLowerInvariant();
                if (lowerAnchor.Contains("left"))
                {
                    return LeftSide;
                }
                if (lowerAnchor.Contains("right"))
                {
                    return RightSide;
                }
            }
            return NoSide;
        }

        /// <summary>A translated "left arm" / "рука (слева)" label.</summary>
        public static string LabelOf(PartOption option)
        {
            if (option == null || option.nounKey.NullOrEmpty())
            {
                return string.Empty;
            }
            string noun = option.nounKey.Translate().Resolve();
            if (option.side == LeftSide || option.side == RightSide)
            {
                string side = (option.side == LeftSide ? "TwaiKsCyberSideLeft" : "TwaiKsCyberSideRight")
                    .Translate().Resolve();
                noun = "TwaiKsCyberPartLabel".Translate(noun, side).Resolve();
            }
            return noun.CapitalizeFirst();
        }

        public static string LabelOf(BodyPartDef def, int side, string nounKey)
        {
            return LabelOf(new PartOption { partDef = def, side = side, nounKey = nounKey });
        }

        public static string Describe(PartOption option)
        {
            if (option == null || option.implantDef == null)
            {
                return string.Empty;
            }
            return "TwaiKsCyberPartDescription".Translate(LabelOf(option), option.implantDef.LabelCap).Resolve();
        }

        /// <summary>Two hours or two days, whichever AwayTicks currently is.</summary>
        public static string DurationLabel()
        {
            if (AwayTicks >= GenDate.TicksPerDay)
            {
                return "TwaiKsCyberDurationDays".Translate(
                    (AwayTicks / (float)GenDate.TicksPerDay).ToString("0.0")).Resolve();
            }
            return "TwaiKsCyberDurationHours".Translate(
                (AwayTicks / (float)GenDate.TicksPerHour).ToString("0.0")).Resolve();
        }

        /// <summary>Why a pawn cannot be sent to the clinic, or null when it can.</summary>
        public static string CannotInstallReason(Pawn pawn, BodyPartDef partDef, HediffDef implantDef, int side)
        {
            if (pawn == null || pawn.health == null)
            {
                return "TwaiKsCyberNoSuchPart".Translate().Resolve();
            }
            BodyPartRecord part = Resolve(pawn, partDef, side);
            if (part == null)
            {
                return "TwaiKsCyberNoSuchPart".Translate().Resolve();
            }
            HediffSet set = pawn.health.hediffSet;
            Hediff existing = set.GetDirectlyAddedPartFor(part);
            if (existing != null && existing.def == implantDef)
            {
                return "TwaiKsCyberAlreadyImplanted".Translate(implantDef.LabelCap).Resolve();
            }
            if (part.parent != null && set.PartIsMissing(part.parent))
            {
                return "TwaiKsCyberParentMissing".Translate(part.parent.LabelCap).Resolve();
            }
            if (set.PartIsMissing(part) && set.PartOrAnyAncestorHasDirectlyAddedParts(part))
            {
                return "TwaiKsCyberCovered".Translate(part.LabelCap).Resolve();
            }
            return null;
        }

        /// <summary>
        /// Every disease and wound, chronic conditions included, but never a
        /// missing part: lost limbs and organs stay lost. The promised part is
        /// restored separately by the prosthesis.
        /// </summary>
        public static int CureAll(Pawn pawn)
        {
            if (pawn == null || pawn.health == null)
            {
                return 0;
            }
            List<Hediff> hediffs = new List<Hediff>(pawn.health.hediffSet.hediffs);
            int cured = 0;
            for (int i = 0; i < hediffs.Count; i++)
            {
                Hediff hediff = hediffs[i];
                if (!CanCure(hediff))
                {
                    continue;
                }
                HealthUtility.Cure(hediff);
                cured++;
            }
            return cured;
        }

        private static bool CanCure(Hediff hediff)
        {
            HediffDef def = hediff.def;
            if (hediff is Hediff_MissingPart)
            {
                return false;
            }
            if (def.countsAsAddedPartOrImplant)
            {
                return false;
            }
            if (def == HediffDefOf.BloodLoss)
            {
                return true;
            }
            // Chronic diseases are exactly what this clinic is for, so the
            // everCurableByItem flag is deliberately not consulted.
            return def.isBad;
        }

        /// <summary>
        /// Installs the prosthesis, restoring the part if it was lost. Returns
        /// null on success or a reason why the implant was not fitted.
        /// </summary>
        public static string Install(Pawn pawn, BodyPartDef partDef, HediffDef implantDef, int side)
        {
            string reason = CannotInstallReason(pawn, partDef, implantDef, side);
            if (reason != null)
            {
                return reason;
            }
            BodyPartRecord part = Resolve(pawn, partDef, side);
            Hediff existing = pawn.health.hediffSet.GetDirectlyAddedPartFor(part);
            if (existing != null)
            {
                pawn.health.RemoveHediff(existing);
            }
            pawn.health.AddHediff(implantDef, part);
            return null;
        }

    }
}
