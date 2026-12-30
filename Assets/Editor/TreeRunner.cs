// Temporary: runs "dll Type.Method args" lines from Temp/tree_cmd.txt, one per editor tick, answers in Temp/tree_out.txt. Never saves the scene. Delete when the headbutt tree is done.
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using UnityEditor;

[InitializeOnLoad]
static class TreeRunner
{
    static readonly Queue<string> queue = new Queue<string>();
    static readonly Dictionary<string, Assembly> loaded = new Dictionary<string, Assembly>();
    static double next;
    static TreeRunner() { EditorApplication.update += Tick; File.AppendAllText("Temp/tree_out.txt", "READY playing=" + EditorApplication.isPlaying + "\n"); }
    static void Tick()
    {
        if (queue.Count == 0)
        {
            if (EditorApplication.timeSinceStartup < next) return;
            next = EditorApplication.timeSinceStartup + 0.3;
            if (!File.Exists("Temp/tree_cmd.txt")) return;
            foreach (var l in File.ReadAllLines("Temp/tree_cmd.txt")) if (l.Trim() != "") queue.Enqueue(l.Trim());
            File.Delete("Temp/tree_cmd.txt");
            return;
        }
        if (EditorApplication.isPlayingOrWillChangePlaymode) { queue.Clear(); File.AppendAllText("Temp/tree_out.txt", "PLAYMODE, dropped\nEND\n"); return; }
        var a = queue.Dequeue().Split(' ');
        var t = EditorApplication.timeSinceStartup; string r;
        try
        {
            if (!loaded.TryGetValue(a[0], out var asm)) loaded[a[0]] = asm = Assembly.Load(File.ReadAllBytes(a[0]));
            int k = a[1].LastIndexOf('.');
            r = (string)asm.GetType(a[1].Substring(0, k), true).GetMethod(a[1].Substring(k + 1)).Invoke(null, new object[] { new ArraySegment<string>(a, 2, a.Length - 2).ToArray() });
        }
        catch (Exception e) { r = "ERROR " + e; queue.Clear(); }
        File.AppendAllText("Temp/tree_out.txt", "> " + string.Join(" ", a, 1, a.Length - 1) + "\n" + r + "\n[" + ((EditorApplication.timeSinceStartup - t) * 1000).ToString("F0") + " ms]\n" + (queue.Count == 0 ? "END\n" : ""));
    }
}
