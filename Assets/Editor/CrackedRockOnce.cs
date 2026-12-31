// One-off editor helper (12-30): puts SM_CrackedRock under the HeadbuttTrainer of the open scene and checks it.
// Goes in Assets/Editor, takes one command at a time from Temp/cr_cmd.txt, answers in Temp/cr_out.txt. Never saves the scene.
// Delete it from the project when the work is done; the scene does not need it.
using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

[InitializeOnLoad]
static class CrackedRockOnce
{
    const string Cmd = "Temp/cr_cmd.txt", Out = "Temp/cr_out.txt";
    const string Fbx = "Assets/Resource/Building/cracked_rock/SM_CrackedRock.fbx";

    static CrackedRockOnce()
    {
        EditorApplication.update += Tick;
        File.AppendAllText(Out, "READY playing=" + EditorApplication.isPlaying + "\n");
    }

    static void Tick()
    {
        if (!File.Exists(Cmd)) return;
        string line = File.ReadAllText(Cmd).Trim();
        File.Delete(Cmd);
        var sb = new StringBuilder("> " + line + "\n");
        try { Run(line.Split(' '), sb); } catch (Exception e) { sb.AppendLine("ERROR " + e); }
        File.AppendAllText(Out, sb.ToString() + "DONE\n");
    }

    static float F(string s) => float.Parse(s, CultureInfo.InvariantCulture);
    static string V(Vector3 v) => FormattableString.Invariant($"({v.x:F3} {v.y:F3} {v.z:F3})");
    static HeadbuttLesson Lesson => UnityEngine.Object.FindObjectsByType<HeadbuttLesson>(FindObjectsInactive.Include, FindObjectsSortMode.None).Single();

    // bounds of everything drawn under t, in the trainer's own axes (x right, y up, z ahead)
    static string Box(Transform root, Transform t)
    {
        var pts = t.GetComponentsInChildren<MeshFilter>(true).Where(m => m.sharedMesh)
            .SelectMany(m => m.sharedMesh.vertices.Select(v => root.InverseTransformPoint(m.transform.TransformPoint(v)))).ToArray();
        if (pts.Length == 0) return "no mesh";
        var lo = pts.Aggregate(Vector3.Min); var hi = pts.Aggregate(Vector3.Max);
        return V(lo) + " .. " + V(hi);
    }

    static void Run(string[] a, StringBuilder sb)
    {
        var lesson = Lesson; var root = lesson.transform; var scene = lesson.gameObject.scene;
        var so = new SerializedObject(lesson);
        switch (a[0])
        {
            case "info":
                sb.AppendLine(scene.path + " dirty=" + scene.isDirty + " playing=" + EditorApplication.isPlaying + " trainer " + V(root.position) + " yaw " + root.eulerAngles.y.ToString("F1", CultureInfo.InvariantCulture));
                sb.AppendLine("stones=" + so.FindProperty("stones").objectReferenceValue?.name + " rubble=" + so.FindProperty("rubble").objectReferenceValue?.name);
                foreach (Transform c in root) sb.AppendLine("  " + c.name + " active=" + c.gameObject.activeSelf + " " + Box(root, c));
                foreach (Transform c in root) foreach (Transform d in c) if (d.GetComponent<MeshFilter>()) sb.AppendLine("    " + c.name + "/" + d.name + " active=" + d.gameObject.activeSelf + " collider=" + (bool)d.GetComponent<Collider>() + " " + Box(root, d));
                // the ground around the rock, against the trainer's feet: + is a bump, - a dip
                for (float z = 3; z >= -0.5f; z -= 0.5f)
                {
                    var row = new StringBuilder("  ground z " + z.ToString("F1", CultureInfo.InvariantCulture) + ":");
                    for (float x = -2.5f; x <= 2.5f; x += 0.5f)
                    {
                        var w = root.TransformPoint(new Vector3(x, 0, z));
                        var t = Terrain.activeTerrains.OrderBy(k => Mathf.Abs(k.SampleHeight(w) + k.transform.position.y - w.y)).First();
                        row.Append(((t.SampleHeight(w) + t.transform.position.y - w.y) * 100).ToString(" 0;-0", CultureInfo.InvariantCulture));
                    }
                    sb.AppendLine(row + " cm");
                }
                break;

            case "place":
            {
                if (EditorApplication.isPlayingOrWillChangePlaymode) { sb.AppendLine("ERROR playing"); return; }
                var asset = AssetDatabase.LoadAssetAtPath<GameObject>(Fbx);
                if (!asset) { sb.AppendLine("ERROR not imported " + Fbx); return; }
                var before = root.Find("SM_CrackedRock"); if (before) Undo.DestroyObjectImmediate(before.gameObject);
                var go = (GameObject)PrefabUtility.InstantiatePrefab(asset, root);
                Undo.RegisterCreatedObjectUndo(go, "Cracked rock");
                go.name = "SM_CrackedRock"; go.transform.localPosition = Vector3.zero;
                go.transform.localRotation = Quaternion.Euler(0, 180, 0);   // Blender -Y, the way the trainer faces, comes in as Unity -Z
                var rock = go.transform.Find("SM_CrackedRock").gameObject; var debris = go.transform.Find("SM_CrackedRock_Debris").gameObject;
                Undo.RecordObject(debris, "Cracked rock"); debris.SetActive(false);
                foreach (var name in new[] { "Practice", "Rubble" })   // the blue slate boulder and its rubble stay in the prefab, switched off here
                {
                    var old = root.Find(name).gameObject; Undo.RecordObject(old, "Cracked rock"); old.SetActive(false);
                    PrefabUtility.RecordPrefabInstancePropertyModifications(old);
                }
                so.FindProperty("stones").objectReferenceValue = rock; so.FindProperty("rubble").objectReferenceValue = debris;
                so.ApplyModifiedProperties();
                EditorSceneManager.MarkSceneDirty(scene);
                sb.AppendLine("placed, rock " + Box(root, rock.transform) + " debris " + Box(root, debris.transform));
                break;
            }

            // gap t: how far the rock's face is in front of the trainer's skin at clip time t (seconds); below 0 = he is inside the rock
            case "gap":
            {
                var animator = (Animator)so.FindProperty("trainer").objectReferenceValue;
                var clip = animator.runtimeAnimatorController.animationClips[0];
                var rock = ((GameObject)so.FindProperty("stones").objectReferenceValue).GetComponent<Collider>();
                Physics.SyncTransforms();
                foreach (var ts in a.Skip(1))
                {
                    Pose(animator, clip, F(ts), () =>
                    {
                        float gap = 9; Vector3 at = Vector3.zero; var mesh = new Mesh();
                        foreach (var skin in animator.GetComponentsInChildren<SkinnedMeshRenderer>())
                        {
                            skin.BakeMesh(mesh, true);
                            foreach (var v in mesh.vertices)
                            {
                                var p = skin.transform.TransformPoint(v);
                                if (rock.Raycast(new Ray(p - root.forward * 0.6f, root.forward), out var hit, 1.6f) && hit.distance - 0.6f < gap) { gap = hit.distance - 0.6f; at = root.InverseTransformPoint(p); }
                            }
                        }
                        UnityEngine.Object.DestroyImmediate(mesh);
                        sb.AppendLine("t " + ts + " of " + clip.length.ToString("F2", CultureInfo.InvariantCulture) + " gap " + (gap * 1000).ToString("F1", CultureInfo.InvariantCulture) + " mm at " + V(at));
                    });
                }
                break;
            }

            // shot file rock|debris t ex ey ez tx ty tz fov : camera and target in the trainer's axes, t < 0 = as he stands in the scene
            case "shot":
            {
                var stones = (GameObject)so.FindProperty("stones").objectReferenceValue; var rubble = (GameObject)so.FindProperty("rubble").objectReferenceValue;
                bool s0 = stones.activeSelf, r0 = rubble.activeSelf;
                stones.SetActive(a[2] == "rock"); rubble.SetActive(a[2] != "rock");
                try
                {
                    var animator = (Animator)so.FindProperty("trainer").objectReferenceValue;
                    Vector3 eye = root.TransformPoint(new Vector3(F(a[4]), F(a[5]), F(a[6]))), target = root.TransformPoint(new Vector3(F(a[7]), F(a[8]), F(a[9])));
                    Action take = () => Take(a[1], eye, Quaternion.LookRotation(target - eye), F(a[10]));
                    if (F(a[3]) < 0) take(); else Pose(animator, animator.runtimeAnimatorController.animationClips[0], F(a[3]), take);
                    sb.AppendLine("saved " + a[1]);
                }
                finally { stones.SetActive(s0); rubble.SetActive(r0); }
                break;
            }

            default: sb.AppendLine("ERROR unknown command"); break;
        }
    }

    // shows the trainer at a moment of his clip, runs the action, puts him back as the scene has him
    static void Pose(Animator animator, AnimationClip clip, float t, Action then)
    {
        AnimationMode.StartAnimationMode();
        try
        {
            AnimationMode.BeginSampling(); AnimationMode.SampleAnimationClip(animator.gameObject, clip, t); AnimationMode.EndSampling();
            then();
        }
        finally { AnimationMode.StopAnimationMode(); }
    }

    static void Take(string file, Vector3 p, Quaternion q, float fov)
    {
        const int w = 1100, h = 800;
        var go = new GameObject("TmpCrackedRockCam") { hideFlags = HideFlags.HideAndDontSave };
        var rt = RenderTexture.GetTemporary(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false); var old = RenderTexture.active;
        try
        {
            var c = go.AddComponent<Camera>(); c.enabled = false; c.fieldOfView = fov; c.nearClipPlane = 0.05f; c.farClipPlane = 500;
            go.transform.SetPositionAndRotation(p, q); c.targetTexture = rt; c.Render();
            RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, w, h), 0, 0); tex.Apply();
            File.WriteAllBytes(file, tex.EncodeToJPG(88)); c.targetTexture = null;
        }
        finally { RenderTexture.active = old; RenderTexture.ReleaseTemporary(rt); UnityEngine.Object.DestroyImmediate(tex); UnityEngine.Object.DestroyImmediate(go); }
    }
}
