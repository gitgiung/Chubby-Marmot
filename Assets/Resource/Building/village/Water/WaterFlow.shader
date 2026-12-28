Shader "ChubbyMarmot/WaterFlow" {
  // Opaque river water. Mesh UV: x = 0..1 across, y = metres downstream; vertex colour r = streak amount (0 at joins).
  // shortcut: no ShadowCaster pass, add it if the water should ever cast shadows.
  Properties {
    _BaseColor ("Water", Color) = (0.35, 0.6, 0.72, 1)
    _StreakColor ("Streak", Color) = (0.62, 0.82, 0.88, 1)
    _FlowTex ("Streak mask (V = downstream)", 2D) = "black" {}
    _TileLen ("Metres per tile along", Float) = 8
    _Speed ("Flow m/s", Float) = 0.7
    _Strength ("Streak strength", Range(0, 1)) = 0.55
    _TimeOffset ("Time offset (check renders only)", Float) = 0
  }
  SubShader {
    Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
    HLSLINCLUDE
    #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
    CBUFFER_START(UnityPerMaterial)
      half4 _BaseColor, _StreakColor; float4 _FlowTex_ST; float _TileLen, _Speed, _Strength, _TimeOffset;
    CBUFFER_END
    ENDHLSL
    Pass {
      Name "ForwardLit" Tags { "LightMode" = "UniversalForward" }
      HLSLPROGRAM
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
      #pragma multi_compile_fragment _ _SHADOWS_SOFT
      #pragma multi_compile_fog
      #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
      TEXTURE2D(_FlowTex); SAMPLER(sampler_FlowTex);
      struct A { float4 pos : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; half4 col : COLOR; };
      struct V { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 ws : TEXCOORD1; half3 n : TEXCOORD2; half fog : TEXCOORD3; half streak : TEXCOORD4; };
      V vert(A i) { V o; o.ws = TransformObjectToWorld(i.pos.xyz); o.pos = TransformWorldToHClip(o.ws); o.uv = i.uv; o.n = TransformObjectToWorldNormal(i.n); o.fog = ComputeFogFactor(o.pos.z); o.streak = i.col.r; return o; }
      half4 frag(V i) : SV_Target {
        float t = _Time.y + _TimeOffset;
        // two layers at different speeds: the eye reads the drift as flow, and the repeat never lines up
        half a = SAMPLE_TEXTURE2D(_FlowTex, sampler_FlowTex, float2(i.uv.x, (i.uv.y - t * _Speed) / _TileLen)).r;
        half b = SAMPLE_TEXTURE2D(_FlowTex, sampler_FlowTex, float2(i.uv.x * 0.8 + 0.37, (i.uv.y - t * _Speed * 0.6) / (_TileLen * 1.6))).r;
        half edge = smoothstep(0, 0.22, i.uv.x) * smoothstep(1, 0.78, i.uv.x); // calm at the banks, and nothing to mismatch where another strip overlaps the edge
        half s = saturate(a * 0.7 + b * 0.5) * edge * i.streak * _Strength;
        half3 albedo = lerp(_BaseColor.rgb, _StreakColor.rgb, s);
        half3 n = normalize(i.n);
        Light l = GetMainLight(TransformWorldToShadowCoord(i.ws));
        half3 lit = l.color * l.shadowAttenuation;
        half3 h = normalize(l.direction + normalize(GetWorldSpaceViewDir(i.ws)));
        half3 c = albedo * (lit * saturate(dot(n, l.direction)) + SampleSH(n)) + lit * pow(saturate(dot(n, h)), 180) * 0.35;
        return half4(MixFog(c, i.fog), 1);
      }
      ENDHLSL
    }
    Pass {
      Name "DepthOnly" Tags { "LightMode" = "DepthOnly" }
      ColorMask R
      HLSLPROGRAM
      #pragma vertex vert
      #pragma fragment frag
      float4 vert(float4 pos : POSITION) : SV_POSITION { return TransformObjectToHClip(pos.xyz); }
      half frag(float4 pos : SV_POSITION) : SV_Target { return pos.z; }
      ENDHLSL
    }
    Pass { // SSAO reads depth and normals from here
      Name "DepthNormals" Tags { "LightMode" = "DepthNormals" }
      HLSLPROGRAM
      #pragma vertex vert
      #pragma fragment frag
      #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/PackNormalsTexture.hlsl"
      struct V { float4 pos : SV_POSITION; float3 n : TEXCOORD0; };
      V vert(float4 pos : POSITION, float3 n : NORMAL) { V o; o.pos = TransformObjectToHClip(pos.xyz); o.n = TransformObjectToWorldNormal(n); return o; }
      half4 frag(V i) : SV_Target { return half4(PackNormalWSToTexture(normalize(i.n)), 0); }
      ENDHLSL
    }
  }
}
