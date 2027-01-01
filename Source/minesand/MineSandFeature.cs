using System;
using System.Reflection;
using HarmonyLib;
using RimWorld;
using UnityEngine;
using Verse;

namespace TwaiKs.MineSand
{
    /// <summary>
    /// Feature "minesand": the electric mine extractors of Core SK (Extractor and
    /// RareExtractor) can be switched from the minerals under them to plain sand.
    ///
    /// Both extractors dig through one private method
    /// Building_Extractor.GetNextResource(out ThingDef, out int, out IntVec3) (the
    /// advanced one has its own copy). It returns "false" for the fallback - the rock
    /// of the map - and "true" for a real vein in the deep resource grid, and that
    /// difference matters: TryProducePortion only produces the ore read from the grid
    /// when the flag is true, and writes the remaining count back into the grid. Sand
    /// is not a vein, so "true" would write sand into the grid under the mine and
    /// destroy whatever real ore was there.
    ///
    /// So when sand is selected the comp does two things instead:
    ///   * GetNextResource reports sand (it feeds the inspect line, the resource-limit
    ///     comp and ValuableResourcesPresent), and
    ///   * TryProducePortion is skipped and does the sand portion itself - four times
    ///     what the deep drill gives (200 per step instead of 50), the same yield
    ///     factor, dropped on the interaction cell. A mine eats a lot of sand (glass
    ///     batch, silicon), so the drill-sized portion was replaced by a bigger one.
    ///
    /// The assembly deliberately references neither Core_SK.dll nor
    /// Core_SK_MasakiModule.dll: the classes are found by name at startup, so a
    /// different HSK build cannot break assembly loading.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class MineSandFeature
    {
        public const string FeatureId = "minesand";

        /// <summary>thingClass names of the two electric extractors of Core SK.</summary>
        private static readonly string[] ExtractorClasses =
        {
            "SK.Building_Extractor",
            "SK.Building_AdvancedExtractor",
        };

        /// <summary>
        /// Sand per step: 200 instead of the 50 of the deep drill. A stack of sand holds
        /// 900, so one portion still fits into a single stack.
        /// </summary>
        private const int SandPerPortion = 200;

        static MineSandFeature()
        {
            if (!TwaiKsMod.FeatureEnabled(FeatureId))
            {
                return;
            }
            Harmony harmony = new Harmony("twai.tweaks.minesand");
            foreach (string className in ExtractorClasses)
            {
                Type extractor = AccessTools.TypeByName(className);
                if (extractor == null)
                {
                    Log.Warning("[TwaiKs] mine sand: " + className + " not found, that extractor keeps digging only ore.");
                    continue;
                }
                MethodInfo nextResource = InstanceMethod(extractor, "GetNextResource", 3);
                if (nextResource != null)
                {
                    harmony.Patch(nextResource, prefix: new HarmonyMethod(
                        typeof(MineSandFeature).GetMethod(nameof(SandResourcePrefix),
                            BindingFlags.Static | BindingFlags.NonPublic)));
                }
                else
                {
                    Log.Warning("[TwaiKs] mine sand: " + className + ".GetNextResource not found.");
                }
                MethodInfo produce = InstanceMethod(extractor, "TryProducePortion", 1);
                if (produce != null)
                {
                    harmony.Patch(produce, prefix: new HarmonyMethod(
                        typeof(MineSandFeature).GetMethod(nameof(SandPortionPrefix),
                            BindingFlags.Static | BindingFlags.NonPublic)));
                }
                else
                {
                    Log.Warning("[TwaiKs] mine sand: " + className + ".TryProducePortion not found.");
                }
            }

            // The auto-limit comp of Core SK asks the static GetNextResource which ore is
            // under the mine; with sand selected it has to see sand, otherwise its limit
            // would count the wrong resource after every portion.
            Type limitComp = AccessTools.TypeByName("SK.CompAutoExtractorLimit");
            if (limitComp != null)
            {
                MethodInfo current = AccessTools.PropertyGetter(limitComp, "CurrentResource");
                if (current != null)
                {
                    harmony.Patch(current, postfix: new HarmonyMethod(
                        typeof(MineSandFeature).GetMethod(nameof(CurrentResourcePostfix),
                            BindingFlags.Static | BindingFlags.NonPublic)));
                }
            }
            Log.Message("[TwaiKs] mine sand: extractors can be switched to sand (feature " + FeatureId + ").");
        }

        /// <summary>The instance overload: the static one takes extra arguments and is skipped.</summary>
        private static MethodInfo InstanceMethod(Type type, string name, int parameters)
        {
            foreach (MethodInfo method in type.GetMethods(
                BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic))
            {
                if (!method.IsStatic && method.Name == name
                    && method.GetParameters().Length == parameters)
                {
                    return method;
                }
            }
            return null;
        }

        /// <summary>
        /// Only when sand is selected: report sand as the resource under the mine.
        /// "false" is the "no vein" answer, so nothing is taken from the deep grid.
        /// </summary>
        private static bool SandResourcePrefix(ThingWithComps __instance, ref ThingDef __0,
            ref int __1, ref IntVec3 __2, ref bool __result)
        {
            CompMineExtractorSand comp = __instance.GetComp<CompMineExtractorSand>();
            if (comp == null || !comp.SandSelected)
            {
                return true;
            }
            ThingDef sand = CompMineExtractorSand.SandDef;
            if (sand == null)
            {
                return true;
            }
            __0 = sand;
            __1 = int.MaxValue;
            __2 = __instance.Position;
            __result = false;
            return false;
        }

        /// <summary>
        /// Only when sand is selected: one portion of sand instead of the original
        /// portion (which would roll the map's base rock and write into the deep grid).
        /// </summary>
        private static bool SandPortionPrefix(ThingWithComps __instance, float __0)
        {
            float yieldPct = __0;
            CompMineExtractorSand comp = __instance.GetComp<CompMineExtractorSand>();
            if (comp == null || !comp.SandSelected)
            {
                return true;
            }
            ThingDef sand = CompMineExtractorSand.SandDef;
            if (sand == null)
            {
                return true;
            }
            int stackCount = Mathf.Max(1, GenMath.RoundRandom(SandPerPortion * yieldPct));
            Thing portion = ThingMaker.MakeThing(sand, null);
            portion.stackCount = stackCount;
            GenPlace.TryPlaceThing(portion, __instance.InteractionCell, __instance.Map, ThingPlaceMode.Near);
            return false;
        }

        /// <summary>SK.CompAutoExtractorLimit.CurrentResource sees sand while sand is selected.</summary>
        private static void CurrentResourcePostfix(ThingComp __instance, ref ThingDef __result)
        {
            if (__instance == null)
            {
                return;
            }
            ThingWithComps parent = __instance.parent as ThingWithComps;
            if (parent == null)
            {
                return;
            }
            CompMineExtractorSand comp = parent.GetComp<CompMineExtractorSand>();
            if (comp == null || !comp.SandSelected)
            {
                return;
            }
            ThingDef sand = CompMineExtractorSand.SandDef;
            if (sand != null)
            {
                __result = sand;
            }
        }
    }
}
