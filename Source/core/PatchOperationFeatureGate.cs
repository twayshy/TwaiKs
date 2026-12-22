using System.Collections.Generic;
using System.Xml;
using Verse;

namespace TwaiKs
{
    /// <summary>
    /// Runs the nested operations only when the feature switch was on at startup.
    /// The feature folders themselves are also gated in LoadFolders, so a missing
    /// dependency means these files are never even loaded; this gate is what makes
    /// the user-facing toggles work for XML.
    /// </summary>
    public class PatchOperationFeatureGate : PatchOperation
    {
        public string feature;

        public List<PatchOperation> operations;

        private bool ran;

        protected override bool ApplyWorker(XmlDocument xml)
        {
            if (!TwaiKsMod.FeatureEnabled(feature))
            {
                // Intentionally skipped: report success so the patch log stays clean.
                Report("switched off, patch skipped", feature);
                return true;
            }
            ran = true;
            Report("patch applied", feature);
            if (operations == null)
            {
                return true;
            }
            for (int i = 0; i < operations.Count; i++)
            {
                if (!operations[i].Apply(xml))
                {
                    return false;
                }
            }
            return true;
        }

        private static readonly HashSet<string> reported = new HashSet<string>();

        /// <summary>
        /// One line per feature into Player.log, so it is obvious from the log
        /// whether a feature folder was loaded at all and whether its switch was on.
        /// </summary>
        private static void Report(string what, string featureId)
        {
            string id = featureId.NullOrEmpty() ? "?" : featureId;
            if (!reported.Add(id + "|" + what))
            {
                return;
            }
            Log.Message("[TwaiKs] feature '" + id + "': " + what);
        }

        public override IEnumerable<string> ConfigErrors()
        {
            if (feature.NullOrEmpty())
            {
                yield return "feature is not set";
            }
            else if (TwaiKsFeatures.ById(feature) == null)
            {
                yield return "unknown feature id: " + feature;
            }
            if (operations == null || operations.Count == 0)
            {
                yield return "operations list is empty";
                yield break;
            }
            for (int i = 0; i < operations.Count; i++)
            {
                foreach (string error in operations[i].ConfigErrors())
                {
                    yield return error;
                }
            }
        }

        public override void Complete(string modIdentifier)
        {
            base.Complete(modIdentifier);
            if (!ran || operations == null)
            {
                return;
            }
            for (int i = 0; i < operations.Count; i++)
            {
                operations[i].Complete(modIdentifier);
            }
        }
    }
}
