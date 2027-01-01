using System.Linq;
using RimWorld;
using Verse;

namespace TwaiKs.Nobility
{
    /// <summary>
    /// The landing of the imperial medical shuttle. The shuttle is not spawned out
    /// of thin air: it is carried by this skyfaller, which draws the shuttle's own
    /// graphic and the vanilla shuttle descent curves, and the building appears on
    /// the pad the moment the skyfaller touches down.
    ///
    /// This is the vanilla <c>ShuttleIncoming</c> stripped of its claim to be an
    /// active transporter: our shuttle is a casket, not a transporter, and that
    /// interface reads its first contained thing as an active transporter, which
    /// would throw here. The one thing kept is the blueprint cleanup: a blueprint
    /// on the pad must not block the landing.
    /// </summary>
    public class Skyfaller_ImperialCyberShuttle : Skyfaller
    {
        protected override void SpawnThings()
        {
            for (int i = innerContainer.Count - 1; i >= 0; i--)
            {
                Thing thing = innerContainer[i];
                foreach (IntVec3 cell in GenAdj.CellsOccupiedBy(Position, thing.Rotation, thing.def.Size))
                {
                    CancelBlueprints(cell);
                }
                IntVec3 interaction = ThingUtility.InteractionCellWhenAt(
                    thing.def, Position, thing.Rotation, Map);
                CancelBlueprints(interaction);
            }
            base.SpawnThings();
        }

        private void CancelBlueprints(IntVec3 cell)
        {
            foreach (Thing thing in Map.thingGrid.ThingsAt(cell).ToList())
            {
                if (thing.def.IsBlueprint)
                {
                    thing.Destroy(DestroyMode.Cancel);
                }
            }
        }
    }
}
