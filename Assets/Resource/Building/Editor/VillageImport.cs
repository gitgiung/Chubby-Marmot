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
    public override uint GetVersion() => 5;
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
