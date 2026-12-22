using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using LudeonTK;
using NobilityExpanded;
using NobilityExpanded.Utilities;
using RimWorld;
using UnityEngine;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// Wires the sanguophage approval scale into the game:
    ///
    /// * RoyalTitlePermitDef.AvailableForPawn - a permit with a
    ///   SanguophageRankRequirement stays locked until the colony holds that
    ///   rank, whatever its imperial title and permit points say;
    /// * TextFormatter.FormBasicPermitInfo - the permit card prints the
    ///   requirement in red or white next to the imperial title;
    /// * Pawn_RoyaltyTracker.OnPostTitleChanged - the first Dean (Acolyte) rank
    ///   sends the sanguophages' invitation letter;
    /// * PermitsCardCustomUtility.SetCategoryButton - the Sanguophages permit
    ///   category is hidden until the colony joins;
    /// * MainButtonWorker.Visible - the bottom-bar button that opens the scale
    ///   is hidden until the colony joins. The scale belongs to the colony, so a
    ///   pawn's death cannot take the window away.
    ///
    /// Everything is patched only when the feature is on; a feature that is off
    /// does not even install Harmony.
    /// </summary>
    [StaticConstructorOnStartup]
    public static class SanguophageApprovalPatches
    {
        static SanguophageApprovalPatches()
        {
            if (!NobilityFeature.Enabled || !ModsConfig.BiotechActive)
            {
                return;
            }
            Harmony harmony = new Harmony("twai.twaiks.nobility.approval");
            harmony.Patch(
                AccessTools.Method(typeof(RoyalTitlePermitDef), "AvailableForPawn"),
                prefix: new HarmonyMethod(typeof(SanguophageApprovalPatches), nameof(AvailableForPawnPrefix)));
            harmony.Patch(
                AccessTools.Method(typeof(TextFormatter), "FormBasicPermitInfo"),
                postfix: new HarmonyMethod(typeof(SanguophageApprovalPatches), nameof(FormBasicPermitInfoPostfix)));
            harmony.Patch(
                AccessTools.Method(typeof(Pawn_RoyaltyTracker), "OnPostTitleChanged"),
                postfix: new HarmonyMethod(typeof(SanguophageApprovalPatches), nameof(TitleChangedPostfix)));
            harmony.Patch(
                AccessTools.Method(typeof(PermitsCardCustomUtility), "SetCategoryButton"),
                postfix: new HarmonyMethod(typeof(SanguophageApprovalPatches), nameof(SetCategoryButtonPostfix)));
            harmony.Patch(
                AccessTools.PropertyGetter(typeof(MainButtonWorker), "Visible"),
                postfix: new HarmonyMethod(typeof(SanguophageApprovalPatches), nameof(MainButtonVisiblePostfix)));
            harmony.Patch(
                AccessTools.Method(typeof(Quest), "Accept"),
                postfix: new HarmonyMethod(typeof(SanguophageApprovalPatches), nameof(QuestAcceptPostfix)));
        }

        /// <summary>defName of the main tab button that opens the scale.</summary>
        public const string ButtonDefName = "TwaiKsSanguophageApproval";

        /// <summary>Locks a permit when the colony has not earned the required rank yet.</summary>
        public static bool AvailableForPawnPrefix(RoyalTitlePermitDef __instance, ref bool __result)
        {
            if (__instance == null)
            {
                return true;
            }
            SanguophageRankRequirement requirement = __instance.GetModExtension<SanguophageRankRequirement>();
            if (requirement == null)
            {
                return true;
            }
            if (SanguophageApprovalComponent.Meets(requirement.minRank))
            {
                return true;
            }
            __result = false;
            return false;
        }

        /// <summary>Adds the approval requirement to the card, right after the title one.</summary>
        public static void FormBasicPermitInfoPostfix(RoyalTitlePermitDef selectedPermit, ref TaggedString __result)
        {
            if (selectedPermit == null)
            {
                return;
            }
            SanguophageRankRequirement requirement = selectedPermit.GetModExtension<SanguophageRankRequirement>();
            if (requirement == null || requirement.minRank == null)
            {
                return;
            }
            bool met = SanguophageApprovalComponent.Meets(requirement.minRank);
            string line = "TwaiKsSanguophageRankRequirement".Translate(requirement.minRank.LabelCap).Resolve();
            __result += "\n\n" + ColoredText.Colorize(line, met ? Color.white : ColorLibrary.RedReadable);
        }

        /// <summary>
        /// Every title change runs through here (SetTitle and the favor upgrade),
        /// so the first Dean (Acolyte) rank triggers the sanguophages' invitation
        /// once. The letter can still be postponed, and a refusal lets a later
        /// title change offer it again.
        /// </summary>
        public static void TitleChangedPostfix(Pawn_RoyaltyTracker __instance, Faction faction,
            RoyalTitleDef newTitle)
        {
            if (!NobilityFeature.Enabled || __instance == null || newTitle == null)
            {
                return;
            }
            SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
            if (approval == null || approval.joined || approval.invited)
            {
                return;
            }
            Pawn pawn = __instance.pawn;
            if (pawn == null || !pawn.IsColonist || pawn.IsQuestLodger())
            {
                return;
            }
            // The circle sits inside the Empire; titles of other factions do not
            // open it.
            if (Faction.OfEmpire == null || faction != Faction.OfEmpire)
            {
                return;
            }
            RoyalTitleDef acolyte = DefDatabase<RoyalTitleDef>.GetNamedSilentFail("Acolyte");
            if (acolyte == null || newTitle.seniority < acolyte.seniority)
            {
                return;
            }
            SendInvitation(pawn, approval);
        }

        /// <summary>Puts the choice letter into the stack; used by the title hook and debug.</summary>
        public static void SendInvitation(Pawn pawn, SanguophageApprovalComponent approval)
        {
            if (pawn == null || approval == null)
            {
                return;
            }
            approval.MarkInvited();
            ChoiceLetter_SanguophageInvitation letter = new ChoiceLetter_SanguophageInvitation();
            letter.def = LetterDefOf.PositiveEvent;
            letter.Label = "TwaiKsSanguophageInvitationLabel".Translate();
            letter.title = "TwaiKsSanguophageInvitationTitle".Translate().Resolve();
            letter.Text = "TwaiKsSanguophageInvitationText".Translate();
            letter.lookTargets = new LookTargets(pawn);
            letter.relatedFaction = Faction.OfEmpire;
            Find.LetterStack.ReceiveLetter(letter);
        }

        /// <summary>Keeps the Sanguophages tab out of the category menu until the colony joins.</summary>
        public static void SetCategoryButtonPostfix(ref List<FloatMenuOption> __result)
        {
            if (!NobilityFeature.Enabled || __result == null)
            {
                return;
            }
            SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
            if (approval != null && approval.joined)
            {
                return;
            }
            string label = "PermitCategory_Sanguophages".Translate().Resolve();
            __result.RemoveAll(option => option != null && option.Label == label);
        }

        /// <summary>Hides the bottom-bar button until the colony has joined the circle.</summary>
        public static void MainButtonVisiblePostfix(MainButtonWorker __instance, ref bool __result)
        {
            if (!NobilityFeature.Enabled || !__result || __instance == null)
            {
                return;
            }
            MainButtonDef def = __instance.def;
            if (def == null || def.defName != ButtonDefName)
            {
                return;
            }
            SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
            if (approval == null || !approval.joined)
            {
                __result = false;
            }
        }

        /// <summary>
        /// Accepting the village offer from the Quests tab goes through the same
        /// Quest.Accept as the letter; the spawn hangs off this postfix so both
        /// paths behave identically.
        /// </summary>
        public static void QuestAcceptPostfix(Quest __instance)
        {
            if (!NobilityFeature.Enabled || __instance == null)
            {
                return;
            }
            VillageRaidComponent raid = VillageRaidComponent.Current();
            if (raid == null || raid.quest != __instance)
            {
                return;
            }
            if (!raid.TryLaunchSite())
            {
                Messages.Message("TwaiKsVillageRaidNoSpot".Translate(), MessageTypeDefOf.RejectInput);
            }
        }

        // Debug helpers: the scale has no in-game source yet, so it can be
        // exercised without a quest. They stay in the feature assembly and do
        // nothing when the feature is off.
        [DebugAction("TwaiKs", "Sanguophages: join the circle",
            actionType = DebugActionType.Action, allowedGameStates = AllowedGameStates.PlayingOnMap)]
        private static void DebugJoin()
        {
            SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
            if (approval != null)
            {
                approval.Join();
            }
        }

        [DebugAction("TwaiKs", "Sanguophages: +10 approval",
            actionType = DebugActionType.Action, allowedGameStates = AllowedGameStates.PlayingOnMap)]
        private static void DebugAward()
        {
            SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
            if (approval == null)
            {
                return;
            }
            if (!approval.joined)
            {
                approval.Join();
            }
            approval.Award(10);
        }

        [DebugAction("TwaiKs", "Sanguophages: send invitation",
            actionType = DebugActionType.Action, allowedGameStates = AllowedGameStates.PlayingOnMap)]
        private static void DebugInvite()
        {
            SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
            if (approval == null)
            {
                return;
            }
            Pawn pawn = Find.Selector.SingleSelectedThing as Pawn;
            if (pawn == null && Find.AnyPlayerHomeMap != null)
            {
                pawn = Find.AnyPlayerHomeMap.mapPawns.FreeColonistsSpawned.FirstOrDefault();
            }
            if (pawn == null)
            {
                Messages.Message("TwaiKsSanguophageApprovalNoPawn".Translate(), MessageTypeDefOf.RejectInput);
                return;
            }
            approval.ClearInvitation();
            SendInvitation(pawn, approval);
        }

        [DebugAction("TwaiKs", "Sanguophages: add the sacrifice ritual",
            actionType = DebugActionType.Action, allowedGameStates = AllowedGameStates.PlayingOnMap)]
        private static void DebugAddRitual()
        {
            if (SanguophageRitual.EnsureInPlayerIdeo())
            {
                Messages.Message("TwaiKsSanguophageRitualAdded".Translate(), MessageTypeDefOf.PositiveEvent);
            }
            else
            {
                Messages.Message("TwaiKsSanguophageRitualNotAdded".Translate(), MessageTypeDefOf.RejectInput);
            }
        }

        [DebugAction("TwaiKs", "Sanguophages: add an altar to the ideoligion",
            actionType = DebugActionType.Action, allowedGameStates = AllowedGameStates.PlayingOnMap)]
        private static void DebugAddAltar()
        {
            if (SanguophageRitual.EnsureAltarInPlayerIdeo())
            {
                Messages.Message("TwaiKsSanguophageAltarAdded".Translate(), MessageTypeDefOf.PositiveEvent);
            }
            else
            {
                Messages.Message("TwaiKsSanguophageAltarNotAdded".Translate(), MessageTypeDefOf.RejectInput);
            }
        }

        [DebugAction("TwaiKs", "Sanguophages: open the sacrifice dialog",
            actionType = DebugActionType.Action, allowedGameStates = AllowedGameStates.PlayingOnMap)]
        private static void DebugOpenSacrifice()
        {
            Precept_Ritual ritual = SanguophageRitual.PlayerSacrifice();
            if (ritual == null)
            {
                if (!SanguophageRitual.EnsureInPlayerIdeo())
                {
                    Messages.Message("TwaiKsSanguophageRitualNotAdded".Translate(), MessageTypeDefOf.RejectInput);
                    return;
                }
                ritual = SanguophageRitual.PlayerSacrifice();
            }
            if (ritual == null)
            {
                return;
            }
            Thing target = Find.Selector.SingleSelectedThing;
            if (target == null)
            {
                Messages.Message("TwaiKsSanguophageRitualSelectTarget".Translate(), MessageTypeDefOf.RejectInput);
                return;
            }
            ritual.ShowRitualBeginWindow(new TargetInfo(target));
        }

        [DebugAction("TwaiKs", "Sanguophages: send village raid letter",
            actionType = DebugActionType.Action, allowedGameStates = AllowedGameStates.PlayingOnMap)]
        private static void DebugVillageLetter()
        {
            VillageRaidComponent raid = VillageRaidComponent.Current();
            if (raid == null)
            {
                return;
            }
            if (!raid.Offer(Find.TickManager.TicksGame))
            {
                Messages.Message("TwaiKsVillageRaidAlreadyRunning".Translate(), MessageTypeDefOf.RejectInput);
            }
        }

        [DebugAction("TwaiKs", "Sanguophages: spawn the village now",
            actionType = DebugActionType.Action, allowedGameStates = AllowedGameStates.PlayingOnMap)]
        private static void DebugVillageLaunch()
        {
            VillageRaidComponent raid = VillageRaidComponent.Current();
            if (raid == null)
            {
                return;
            }
            if (!raid.TryLaunchSite())
            {
                Messages.Message("TwaiKsVillageRaidNoSpot".Translate(), MessageTypeDefOf.RejectInput);
            }
        }

        [DebugAction("TwaiKs", "Sanguophages: finish the village raid",
            actionType = DebugActionType.Action, allowedGameStates = AllowedGameStates.PlayingOnMap)]
        private static void DebugVillageDone()
        {
            VillageRaidComponent raid = VillageRaidComponent.Current();
            if (raid != null)
            {
                raid.Complete();
            }
        }
    }
}
