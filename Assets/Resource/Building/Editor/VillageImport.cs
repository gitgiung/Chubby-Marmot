// Import settings for the village building FBX (Blender, FBX_SCALE_UNITS export), wherever they are in the project:
// a building is any <name>.fbx with a <name>_Textures folder beside it.
// 1 Blender m = 1 unit, axis conversion baked (object roots still keep a 90 degree X rotation), materials from the FBX,
// *_N textures as normal maps, big textures keep their size, MAT_Glass* transparent.
using System.IO;
using UnityEditor;
using UnityEditor.AssetImporters;
using UnityEngine;

class VillageImport : AssetPostprocessor
{
    const string Suffix = "_Textures";
    internal static string TexDir(string fbx) => fbx.Substring(0, fbx.Length - 4) + Suffix;
    bool IsBuilding => assetPath.EndsWith(".fbx", System.StringComparison.OrdinalIgnoreCase) && Directory.Exists(TexDir(assetPath));
    bool IsBuildingTexture
    {
        get
        {
            string dir = Path.GetDirectoryName(assetPath).Replace('\\', '/');
            return dir.EndsWith(Suffix) && File.Exists(dir.Substring(0, dir.Length - Suffix.Length) + ".fbx");
        }
    }
    public override uint GetVersion() => 8;
    public override int GetPostprocessOrder() => 100; // after the URP material description preprocessor

    // the URP preprocessor leaves the maps empty (it cannot find the embedded files); bind them from <fbx>_Textures/ by file name
    void OnPreprocessMaterialDescription(MaterialDescription d, Material m, AnimationClip[] clips)
    {
        if (!IsBuilding) return;
        string dir = TexDir(assetPath) + "/";
        foreach (var (key, prop) in new[] { ("DiffuseColor", "_BaseMap"), ("NormalMap", "_BumpMap"), ("Bump", "_BumpMap") })
        {
            if (!d.TryGetProperty(key, out TexturePropertyDescription t)) continue;
            string file = Path.GetFileName(string.IsNullOrEmpty(t.relativePath) ? t.path : t.relativePath);
            context.DependsOnArtifact(dir + file);
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(dir + file);
            if (!tex) { Debug.LogWarning($"VILLAGE_TEX_MISSING {assetPath} {m.name} {key} {file}"); continue; }
            m.SetTexture(prop, tex);
            if (prop == "_BaseMap") { m.SetTexture("_MainTex", tex); m.SetColor("_BaseColor", Color.white); }
            else m.EnableKeyword("_NORMALMAP");
            // 12-22: <name>_MS.png next to <name>_BC.png (RGB metallic 0, A smoothness); FBX cannot carry it, so it is found by name
            string ms = dir + file.Replace("_BC.", "_MS.");
            if (prop == "_BaseMap" && file.Contains("_BC.") && File.Exists(ms))
            {
                context.DependsOnArtifact(ms);
                m.SetTexture("_MetallicGlossMap", AssetDatabase.LoadAssetAtPath<Texture2D>(ms));
                m.EnableKeyword("_METALLICSPECGLOSSMAP"); m.SetFloat("_Smoothness", 1f); m.SetFloat("_SmoothnessTextureChannel", 0f);
            }
        }
        // 12-22: stone walls are flat now, the stones read from the normal map only; Blender uses strength 2 (FBX drops it)
        if (m.name.StartsWith("MAT_Rubble")) m.SetFloat("_BumpScale", 2f);
        if (m.name.StartsWith("MAT_ForestHut")) m.SetFloat("_BumpScale", 1f); // some came out of Blender at 0.6; the other houses use 1
    }

    void OnPreprocessModel()
    {
        if (!IsBuilding) return;
        var m = (ModelImporter)assetImporter;
        m.useFileScale = true; m.globalScale = 1f; m.bakeAxisConversion = true;
        m.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
        m.materialLocation = ModelImporterMaterialLocation.InPrefab;
        m.importAnimation = false; m.importCameras = false; m.importLights = false;
    }

    void OnPreprocessTexture()
    {
        if (!IsBuildingTexture) return;
        var t = (TextureImporter)assetImporter;
        string n = System.IO.Path.GetFileNameWithoutExtension(assetPath);
        if (n.EndsWith("_N") || n.EndsWith("_Normal")) t.textureType = TextureImporterType.NormalMap;
        if (n.EndsWith("_MS")) { t.sRGBTexture = false; t.alphaIsTransparency = false; }
        t.maxTextureSize = 8192; // shortcut: keeps every source size; lower per texture when budgeting memory
        t.anisoLevel = 8; // stone strips are seen at grazing angles along the walls
        t.textureCompression = TextureImporterCompression.CompressedHQ; // BC7: BC1 blocked the soft stone normals
    }

    void OnPostprocessMaterial(Material mat)
    {
        if (!IsBuilding || !mat.name.Contains("Glass")) return;
        mat.SetFloat("_Surface", 1); mat.SetFloat("_Blend", 0);
        mat.SetFloat("_SrcBlend", (float)UnityEngine.Rendering.BlendMode.SrcAlpha);
        mat.SetFloat("_DstBlend", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
        mat.SetFloat("_ZWrite", 0);
        mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
        mat.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
        if (mat.HasProperty("_BaseColor")) { var c = mat.GetColor("_BaseColor"); c.a = 0.3f; mat.SetColor("_BaseColor", c); }
    }
}

// Doors get Assets/Script/PhysicsDoor.cs, so they open by physics in every scene that uses the FBX.
// A class of its own: raising VillageImport's version would also reimport every texture.
class DoorImport : AssetPostprocessor
{
    void OnPostprocessModel(GameObject root)
    {
        if (Path.GetFileName(assetPath).Contains("Door") && Directory.Exists(VillageImport.TexDir(assetPath))) root.AddComponent<PhysicsDoor>();
    }
}

// The wall section with the dog hole is solid, cracked and in pieces now (12-29); it breaks in every scene that uses the FBX.
// So does the crate (SM_Crate_Breakable): two headbutts (the first swaps to the piece called *Damaged), small pieces of wood.
class BreakableWallImport : AssetPostprocessor
{
    void OnPostprocessModel(GameObject root)
    {
        bool crate = Path.GetFileName(assetPath).Contains("Crate_Breakable");
        if (!crate && !Path.GetFileName(assetPath).Contains("Wall_DogHole")) return;
        var breakable = root.AddComponent<BreakableWall>();
        if (crate) (breakable.hitsToBreak, breakable.piecesPerCubicMetre, breakable.pieceRest, breakable.pieceSize) = (2, 70, .06f, new Vector2(.7f, 1.1f));
        // Scenes store the root turned by 90 degrees, as in the one-piece FBX before; keep that whatever the pieces were imported with.
        var pieces = new System.Collections.Generic.List<Transform>();
        foreach (Transform piece in root.transform) pieces.Add(piece);
        foreach (var piece in pieces) piece.SetParent(null, true);
        root.transform.localRotation = Quaternion.Euler(90, 0, 0);
        foreach (var piece in pieces)
        {
            piece.SetParent(root.transform, true);
            // the rubble, copied when the wall breaks, and the crate after its first hit
            if (piece.name.Contains("WallStone") || piece.name.Contains("Debris") || piece.name.Contains("Damaged")) piece.gameObject.SetActive(false);
        }
    }
}

// Colliders come with the FBX, so they follow every copy of a building in every scene and survive a new export.
// Walls, floors and furniture: the mesh itself. *_Ladder*: a leaning box with Ladder.cs. *_Stair*: the mesh plus a ramp over the treads.
// The box and the ramp are invisible, so they are on Ignore Raycast, where the camera does not bump into them.
class ColliderImport : AssetPostprocessor
{
    void OnPostprocessModel(GameObject root)
    {
        if (!Directory.Exists(VillageImport.TexDir(assetPath)) || Path.GetFileName(assetPath).Contains("Door")) return;
        foreach (var part in root.GetComponentsInChildren<MeshFilter>(true)) // also what BreakableWallImport switched off
        {
            if (part.name.Contains("PrayerFlags") || part.name.Contains("WallStone") || part.name.Contains("Debris")) continue; // cloth on a rope, rubble to walk through
            if (part.name.Contains("_Ladder")) { AddLadder(root, part); continue; }
            part.gameObject.AddComponent<MeshCollider>().sharedMesh = part.sharedMesh;
            if (part.name.Contains("_Stair")) AddRamp(root, part);
        }
    }

    static void AddLadder(GameObject root, MeshFilter part)
    {
        var points = System.Array.ConvertAll(part.sharedMesh.vertices, part.transform.TransformPoint);
        Vector3 mean = Vector3.zero, lean = Vector3.zero;
        foreach (var p in points) mean += p / points.Length;
        float spread = 0;
        foreach (var p in points) { lean += (p - mean) * (p.y - mean.y); spread += (p.y - mean.y) * (p.y - mean.y); }
        lean /= spread; // how far the ladder goes sideways per metre of height
        Vector3 into = Mathf.Abs(lean.x) > Mathf.Abs(lean.z) ? new Vector3(lean.x, 0, 0) : new Vector3(0, 0, lean.z);
        Vector3 along = into + Vector3.up;
        var turn = Quaternion.LookRotation(Vector3.Cross(Vector3.Cross(along, into), along), along);
        var box = new Bounds(Quaternion.Inverse(turn) * points[0], Vector3.zero);
        foreach (var p in points) box.Encapsulate(Quaternion.Inverse(turn) * p);
        AddBox(root, part.name + "_Climb", turn, box.center, box.size).AddComponent<Ladder>();
    }

    static void AddRamp(GameObject root, MeshFilter part)
    {
        // the treads are the big level faces; the highest one is the landing
        var points = System.Array.ConvertAll(part.sharedMesh.vertices, part.transform.TransformPoint);
        var corners = part.sharedMesh.triangles;
        var levels = new System.Collections.Generic.SortedDictionary<int, (float area, Bounds box)>(); // by height in cm
        for (int i = 0; i < corners.Length; i += 3)
        {
            Vector3 a = points[corners[i]], b = points[corners[i + 1]], c = points[corners[i + 2]], up = Vector3.Cross(b - a, c - a);
            if (up.y < 0.95f * up.magnitude || up.y <= 0) continue;
            int level = Mathf.RoundToInt(a.y * 100);
            var (area, box) = levels.TryGetValue(level, out var known) ? known : (0, new Bounds(a, Vector3.zero));
            box.Encapsulate(a); box.Encapsulate(b); box.Encapsulate(c);
            levels[level] = (area + up.y / 2, box);
        }
        var treads = new System.Collections.Generic.List<Bounds>();
        foreach (var (area, box) in levels.Values)
        {
            if (area <= 0.05f) continue;
            if (treads.Count > 0 && box.max.y - treads[^1].max.y < 0.1f) treads.RemoveAt(treads.Count - 1); // a beam top right under a landing
            treads.Add(box);
        }
        if (treads.Count < 3) { Debug.LogWarning($"STAIR_WITHOUT_TREADS {part.name}"); return; }

        Bounds first = treads[0], last = treads[treads.Count - 2];
        Vector3 way = last.center - first.center;
        Vector3 into = Mathf.Abs(way.x) > Mathf.Abs(way.z) ? new Vector3(Mathf.Sign(way.x), 0, 0) : new Vector3(0, 0, Mathf.Sign(way.z));
        Vector3 Nose(Bounds t) => new Vector3(t.center.x, t.max.y, t.center.z) - into * Mathf.Abs(Vector3.Dot(t.extents, into));
        Vector3 along = Vector3.ProjectOnPlane(Nose(last) - Nose(first), Vector3.Cross(Vector3.up, into));
        Vector3 At(float y) => Nose(first) + along * ((y - Nose(first).y) / along.y);
        Vector3 foot = At(part.GetComponent<Renderer>().bounds.min.y), top = At(treads[treads.Count - 1].max.y);
        var turn = Quaternion.LookRotation(along);
        const float Thick = 0.1f, Lift = 0.02f; // above the rounded front edges, or the nose of the marmot meets a tread first and stops
        float width = 2 * Mathf.Abs(Vector3.Dot(first.extents, turn * Vector3.right));
        AddBox(root, part.name + "_Ramp", turn, Quaternion.Inverse(turn) * ((foot + top) / 2) + Vector3.down * (Thick / 2 - Lift),
            new Vector3(width, Thick, (top - foot).magnitude));
    }

    // centre is given in the box's own axes
    static GameObject AddBox(GameObject root, string name, Quaternion turn, Vector3 centre, Vector3 size)
    {
        var box = new GameObject(name) { layer = LayerMask.NameToLayer("Ignore Raycast") };
        box.transform.SetPositionAndRotation(turn * centre, turn);
        box.transform.SetParent(root.transform, true);
        box.AddComponent<BoxCollider>().size = size;
        return box;
    }
}
