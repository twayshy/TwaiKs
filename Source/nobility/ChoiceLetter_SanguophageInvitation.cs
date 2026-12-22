using System.Collections.Generic;
using RimWorld;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// The invitation the hidden sanguophages send once a colonist reaches the
    /// Dean (Acolyte) rank in the Empire. It is a choice letter without a
    /// timeout: accepting joins the colony to the circle, which unlocks the
    /// Sanguophages tab and the approval scale; postponing keeps the letter in
    /// the stack; refusing clears the invitation flag, so a later title change
    /// may offer it again.
    /// </summary>
    public class ChoiceLetter_SanguophageInvitation : ChoiceLetter
    {
        public override bool CanDismissWithRightClick
        {
            get { return false; }
        }

        public override IEnumerable<DiaOption> Choices
        {
            get
            {
                DiaOption accept = new DiaOption("TwaiKsSanguophageInvitationAccept".Translate());
                accept.action = delegate
                {
                    SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
                    if (approval != null)
                    {
                        approval.Join();
                    }
                    Find.LetterStack.RemoveLetter(this);
                };
                accept.resolveTree = true;
                yield return accept;

                yield return Option_Postpone;

                DiaOption refuse = new DiaOption("TwaiKsSanguophageInvitationRefuse".Translate());
                refuse.action = delegate
                {
                    SanguophageApprovalComponent approval = SanguophageApprovalComponent.Current();
                    if (approval != null)
                    {
                        approval.ClearInvitation();
                    }
                    Find.LetterStack.RemoveLetter(this);
                };
                refuse.resolveTree = true;
                yield return refuse;
            }
        }
    }
}
