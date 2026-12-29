using HarmonyLib;
using RimWorld;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// A colonist at the imperial clinic is despawned and therefore is not
    /// counted by GameEnder. If the last colonist is sent away, the game would
    /// otherwise decide that the colony is gone and show the "everyone is
    /// dead" letter. The postfix keeps the colony alive while a free colonist
    /// is away and lets the normal check resume as soon as they are back.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class CyberClinicGameEnderPatch
    {
        static CyberClinicGameEnderPatch()
        {
            if (!NobilityFeature.Enabled)
            {
                return;
            }
            Harmony harmony = new Harmony("twai.twaiks.nobility.clinic.gameender");
            harmony.Patch(
                AccessTools.Method(typeof(GameEnder), nameof(GameEnder.CheckOrUpdateGameOver)),
                postfix: new HarmonyMethod(typeof(CyberClinicGameEnderPatch), nameof(Postfix)));
        }

        public static void Postfix(GameEnder __instance)
        {
            if (!NobilityFeature.Enabled || __instance == null || !__instance.gameEnding)
            {
                return;
            }
            if (ImperialCyberClinicMapComponent.AnyFreeColonistAway())
            {
                __instance.gameEnding = false;
            }
        }
    }
}
