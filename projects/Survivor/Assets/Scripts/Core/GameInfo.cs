namespace Survivor.Core
{
    // Plain C# with no UnityEngine: everything in Core is tested by Tests/ with dotnet.
    public static class GameInfo
    {
        public const string Name = "Survivor";

        public static string StartMessage() => Name + " started";
    }
}
