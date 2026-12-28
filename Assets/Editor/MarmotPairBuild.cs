using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;

public static class MarmotPairBuild
{
    [MenuItem("Tools/Marmot/Build Local Pair (Windows)")]
    public static void Build() => BuildPair("Builds/LocalPair/Marmot.exe", "MARMOT_LOCAL_PAIR");

    [MenuItem("Tools/Marmot/Build Steam Pair (Windows, App 480)")]
    public static void BuildSteam()
    {
        const string folder = "Builds/SteamPair";
        BuildPair(folder + "/Marmot.exe", "MARMOT_STEAM_PAIR", "MARMOT_LOCAL_PAIR");
        File.WriteAllText(folder + "/steam_appid.txt", "480", System.Text.Encoding.ASCII);
        var package = UnityEditor.PackageManager.PackageInfo.FindForAssetPath("Packages/com.rlabrecque.steamworks.net/package.json");
        File.Copy(Path.Combine(package.resolvedPath, "LICENSE.md"), folder + "/Steamworks.NET-LICENSE.md", true);
        File.Copy("Documents/SteamPair.md", folder + "/README.md", true);
    }

    static void BuildPair(string output, params string[] defines)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(output));
        var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
        {
            scenes = new[] { "Assets/Scenes/SampleScene.unity" },
            locationPathName = output,
            target = BuildTarget.StandaloneWindows64,
            extraScriptingDefines = defines
        });
        if (report.summary.result != BuildResult.Succeeded)
            throw new BuildFailedException("Pair build failed. Check the build log.");
        if (!UnityEngine.Application.isBatchMode) EditorUtility.RevealInFinder(output);
    }
}
