using System.Reflection;
using HarmonyLib;
using RimWorld;
using UnityEngine;
using Verse;

namespace TwaiKs.CoolerThermostat
{
    /// <summary>
    /// Feature "coolerthermostat": once the top temperature research of Core SK
    /// (Temperature control V, defName Temperature_control_C3) is finished, every air
    /// conditioner of the pack can heat as well as cool.
    ///
    /// All the coolers of the pack are one class, Building_Cooler: the vanilla Cooler,
    /// RH_SmallCooler, ColdstoneBattery and RedistHeat_IndustrialCooler. The heater of
    /// HSK is the very same class with a positive energyPerSecond, so the prefix skips
    /// anything that is not a cooler by sign and leaves vanilla heating untouched.
    ///
    /// Building_Cooler.TickRare only ever moves heat out of the inner room: it calls
    /// GenTemperature.ControlTemperatureTempChange with the (negative) energyPerSecond,
    /// which answers 0 as soon as the target temperature is reached - so a cooler with
    /// the target above the room temperature just idles at low power. That idle case is
    /// exactly what the prefix takes over: it repeats the vanilla formula with the sign
    /// of the energy flipped, so capacity, power draw, the efficiency falloff and the
    /// exhaust on the outer side stay the same - only the direction changes. Everything
    /// else (cooling, power off, outdoor rooms, blocked cells) is left to vanilla.
    ///
    /// Harmony only: no def is added or removed, so the switch is save-safe, and the
    /// ability appears the moment the research finishes, without a restart.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class CoolerThermostatFeature
    {
        public const string FeatureId = "coolerthermostat";

        /// <summary>The top temperature project of Core SK ("Temperature control V").</summary>
        public const string ResearchDefName = "Temperature_control_C3";

        /// <summary>Keyed line appended to the description of that project.</summary>
        public const string ResearchLineKey = "TwaiKs_CoolerThermostat_ResearchLine";

        /// <summary>Building_Cooler dumps 1.25x the energy it moves out of the back.</summary>
        private const float HeatOutputMultiplier = 1.25f;

        /// <summary>TickRare runs every 250 ticks, that is 4.1666665 seconds.</summary>
        private const float RareTickSeconds = 4.1666665f;

        /// <summary>Set once at startup; null when Core SK does not define the project.</summary>
        private static ResearchProjectDef research;

        static CoolerThermostatFeature()
        {
            if (!TwaiKsMod.FeatureEnabled(FeatureId))
            {
                return;
            }
            research = DefDatabase<ResearchProjectDef>.GetNamedSilentFail(ResearchDefName);
            if (research == null)
            {
                Log.Warning("[TwaiKs] cooler thermostat: " + ResearchDefName
                            + " not found, air conditioners keep cooling only.");
                return;
            }
            AddResearchLine();
            MethodInfo tickRare = AccessTools.Method(typeof(Building_Cooler),
                nameof(Building_Cooler.TickRare));
            if (tickRare == null)
            {
                Log.Warning("[TwaiKs] cooler thermostat: Building_Cooler.TickRare not found,"
                            + " air conditioners keep cooling only.");
                return;
            }
            new Harmony("twai.tweaks.coolerthermostat").Patch(tickRare, prefix: new HarmonyMethod(
                typeof(CoolerThermostatFeature).GetMethod(nameof(HeatWhenBelowTarget),
                    BindingFlags.Static | BindingFlags.NonPublic)));
            Log.Message("[TwaiKs] cooler thermostat: after " + ResearchDefName
                        + " every air conditioner also heats (feature " + FeatureId + ").");
        }

        /// <summary>
        /// Appends the feature line to the description of the project instead of replacing
        /// it: Core SK ships the placeholder "description" today, and whatever a future
        /// build writes there is kept. Translations are already applied at this point, so
        /// the line comes from the Keyed files of the current language.
        /// </summary>
        private static void AddResearchLine()
        {
            if (!ResearchLineKey.CanTranslate())
            {
                return;
            }
            string line = ResearchLineKey.Translate().Resolve();
            if (line.NullOrEmpty())
            {
                return;
            }
            string text = research.description;
            if (text.NullOrEmpty())
            {
                research.description = line;
                return;
            }
            if (text.Contains(line))
            {
                // Defs reloaded (hot reload): do not append the same line twice.
                return;
            }
            research.description = text.TrimEnd() + "\n\n" + line;
        }

        /// <summary>
        /// Runs only for a real cooler whose target is above the room temperature - the
        /// case vanilla answers with zero heat change and low power. Returns false when it
        /// did the work, true to let vanilla tick the building.
        /// </summary>
        private static bool HeatWhenBelowTarget(Building_Cooler __instance)
        {
            ResearchProjectDef project = research;
            if (project == null || !project.IsFinished)
            {
                return true;
            }
            CompTempControl temp = __instance.compTempControl;
            CompPowerTrader power = __instance.compPowerTrader;
            Map map = __instance.Map;
            if (temp == null || power == null || map == null || !power.PowerOn)
            {
                return true;
            }
            // Positive energyPerSecond is the wall heater of HSK, built on the same class:
            // it already heats on its own and its formula is not ours to change.
            if (temp.Props.energyPerSecond >= 0f)
            {
                return true;
            }
            // Same cells as vanilla: south is the room side, north the exhaust side.
            IntVec3 inner = __instance.Position + IntVec3.South.RotatedBy(__instance.Rotation);
            IntVec3 outer = __instance.Position + IntVec3.North.RotatedBy(__instance.Rotation);
            if (!inner.InBounds(map) || !outer.InBounds(map))
            {
                return true;
            }
            if (inner.Impassable(map) || outer.Impassable(map))
            {
                return true;
            }
            Room room = inner.GetRoom(map);
            if (room == null || room.UsesOutdoorTemperature)
            {
                return true;
            }
            float target = temp.TargetTemperature;
            if (room.Temperature >= target)
            {
                // At or above the target the vanilla cooler cools or idles by itself.
                return true;
            }

            // The formula of Building_Cooler.TickRare, with the energy sign flipped: a
            // colder exhaust side costs efficiency here exactly as a hotter one does
            // when the device cools.
            float inside = room.Temperature;
            float outside = outer.GetTemperature(map);
            float difference = outside - inside;
            if (outside - 40f > difference)
            {
                difference = outside - 40f;
            }
            float efficiency = 1f - difference * (1f / 130f);
            if (efficiency < 0f)
            {
                efficiency = 0f;
            }
            float energy = -temp.Props.energyPerSecond * efficiency * RareTickSeconds;
            float delta = GenTemperature.ControlTemperatureTempChange(inner, map, energy, target);
            bool heating = !Mathf.Approximately(delta, 0f);
            CompProperties_Power props = power.Props;
            if (heating)
            {
                room.Temperature += delta;
                // The exhaust side gets the opposite of what the room gets.
                GenTemperature.PushHeat(outer, map, -energy * HeatOutputMultiplier);
                power.PowerOutput = -props.PowerConsumption;
            }
            else
            {
                power.PowerOutput = -props.PowerConsumption * temp.Props.lowPowerConsumptionFactor;
            }
            temp.operatingAtHighPower = heating;
            return false;
        }
    }
}
