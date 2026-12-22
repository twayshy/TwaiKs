namespace TwaiKs.Nobility
{
    /// <summary>
    /// Snapshot of the "nobility" switch, taken once at startup. The feature
    /// assembly is only loaded when HMC Nobility Expanded is active (LoadFolders
    /// gate); the switch decides whether it also patches anything.
    /// </summary>
    public static class NobilityFeature
    {
        public const string Id = "nobility";

        public static readonly bool Enabled = TwaiKsMod.FeatureEnabled(Id);
    }
}
