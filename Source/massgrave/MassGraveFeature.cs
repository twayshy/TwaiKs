using System;
using System.Reflection;
using HarmonyLib;
using RimWorld;
using Verse;

namespace TwaiKs.MassGrave
{
    /// <summary>
    /// Feature "massgrave": bodies kept in a mass grave (Core SK) stop rotting, and the
    /// apparel they wear stops deteriorating.
    ///
    /// Core SK's MassGraves.Building_MassGrave.TickRare deliberately ticks CompRottable
    /// of every corpse it holds - that tick is what makes bodies rot inside the grave.
    /// The rot is frozen by skipping CompRottable.TickInterval for anything held by a
    /// mass grave. Worn apparel is handled separately by
    /// SteadyEnvironmentEffects.TryDoDeteriorate, which walks the worn apparel of a
    /// corpse as well, so that method is gated too.
    ///
    /// This assembly must not reference MassGraves.dll: the grave is recognised by its
    /// def names (MassGrave, MassGraveAlt) and by the thingClass name, so a different
    /// HSK build, or no HSK at all, cannot break assembly loading.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class MassGraveFeature
    {
        public const string FeatureId = "massgrave";

        private const string GraveThingClass = "MassGraves.Building_MassGrave";

        /// <summary>Apparel -> apparel tracker -> pawn -> corpse -> grave is depth 4; the cap only guards against a loop.</summary>
        private const int MaxHolderDepth = 32;

        static MassGraveFeature()
        {
            if (!TwaiKsMod.FeatureEnabled(FeatureId))
            {
                return;
            }
            Harmony harmony = new Harmony("twai.tweaks.massgrave");
            MethodInfo rotTick = AccessTools.Method(typeof(CompRottable), "TickInterval",
                new[] { typeof(int) });
            if (rotTick != null)
            {
                harmony.Patch(rotTick,
                    prefix: new HarmonyMethod(typeof(MassGraveFeature), nameof(SkipRotTick)));
            }
            else
            {
                Log.Warning("[TwaiKs] mass grave: CompRottable.TickInterval not found, corpses will still rot.");
            }
            MethodInfo deterioration = AccessTools.Method(typeof(SteadyEnvironmentEffects),
                "TryDoDeteriorate");
            if (deterioration != null)
            {
                harmony.Patch(deterioration,
                    prefix: new HarmonyMethod(typeof(MassGraveFeature), nameof(SkipDeterioration)));
            }
            else
            {
                Log.Warning("[TwaiKs] mass grave: SteadyEnvironmentEffects.TryDoDeteriorate not found, "
                            + "worn apparel may still wear out.");
            }
            Log.Message("[TwaiKs] mass grave: rot and deterioration inside mass graves are frozen "
                        + "(feature massgrave).");
        }

        /// <summary>Nothing that rots inside a mass grave advances its rot while the feature is on.</summary>
        private static bool SkipRotTick(CompRottable __instance)
        {
            return !IsInsideMassGrave(__instance.ParentHolder);
        }

        /// <summary>A corpse inside a mass grave, and the apparel it wears, are not damaged by the environment.</summary>
        private static bool SkipDeterioration(Thing t)
        {
            return !IsInsideMassGrave(t.ParentHolder);
        }

        /// <summary>
        /// Walks the holder chain up (apparel -> apparel tracker -> pawn -> corpse ->
        /// grave) and reports whether a mass grave is on it.
        /// </summary>
        private static bool IsInsideMassGrave(IThingHolder holder)
        {
            for (int depth = 0; holder != null && depth < MaxHolderDepth; depth++)
            {
                Building building = holder as Building;
                if (building != null && IsMassGraveDef(building.def))
                {
                    return true;
                }
                holder = holder.ParentHolder;
            }
            return false;
        }

        private static bool IsMassGraveDef(ThingDef def)
        {
            if (def == null)
            {
                return false;
            }
            if (def.defName == "MassGrave" || def.defName == "MassGraveAlt")
            {
                return true;
            }
            Type thingClass = def.thingClass;
            return thingClass != null && thingClass.FullName == GraveThingClass;
        }
    }
}
