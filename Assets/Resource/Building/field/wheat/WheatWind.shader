// URP Lit plus wind: waves of sway roll over the field. Roots stand still, ears move most.
// The sway depends only on world position and height, so every LOD, shadow and depth pass bends alike.
// shortcut: forward passes only (PC and Mobile use Forward+/Forward), add a GBuffer pass if the project goes deferred.
Shader "ChubbyMarmot/WheatWind"
{
    Properties
    {
        [Header(Wind)]
        _WindStrength("Wind Strength (m at the ears)", Range(0, 0.12)) = 0.07
        _WindSpeed("Wind Speed (m per second)", Range(0, 8)) = 2.5
        _WindWaveSize("Wave Size (m)", Range(2, 30)) = 8
        _WindDirection("Wind Direction (x, z)", Vector) = (1, 0, 0, 0)

        [Header(Surface)]
        [MainTexture] _BaseMap("Albedo", 2D) = "white" {}
        [MainColor] _BaseColor("Color", Color) = (1,1,1,1)
        _Smoothness("Smoothness", Range(0, 1)) = 0.5
        _Metallic("Metallic", Range(0, 1)) = 0
        [HideInInspector] _Cutoff("Alpha Cutoff", Range(0, 1)) = 0.5
        [HideInInspector] _SpecColor("Specular", Color) = (0.2, 0.2, 0.2)
        [HideInInspector] _EmissionColor("Emission", Color) = (0,0,0)
        [HideInInspector] _BumpScale("Normal Scale", Float) = 1
        [HideInInspector] _OcclusionStrength("Occlusion", Range(0, 1)) = 1
        [HideInInspector] _Surface("Surface", Float) = 0
        [HideInInspector] _ReceiveFog("Receive Fog", Float) = 1
    }

    HLSLINCLUDE
    #pragma target 3.5
    #pragma multi_compile_instancing
    #pragma instancing_options renderinglayer
    #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DOTS.hlsl"
    #include "Packages/com.unity.render-pipelines.universal/Shaders/LitInput.hlsl"

    float _WindStrength, _WindSpeed, _WindWaveSize;
    float4 _WindDirection;

    // World offset at a vertex, never longer than _WindStrength. Call after UNITY_SETUP_INSTANCE_ID.
    float3 WheatSway(float3 positionOS)
    {
        float3 p = TransformObjectToWorld(positionOS);
        float bend = saturate((p.y - UNITY_MATRIX_M._m13) / 0.7);
        float2 wind = _WindDirection.xz + float2(1e-5, 0);
        wind /= length(wind);
        // uneven wave fronts, so it does not look like corrugated iron
        float clump = 0.9 * sin(dot(p.xz, float2(0.31, 0.83))) + 0.5 * sin(dot(p.xz, float2(1.7, -1.3)));
        float wave = sin(TWO_PI * (dot(p.xz, wind) - _WindSpeed * _Time.y) / _WindWaveSize + clump);
        float flutter = sin(dot(p.xz, float2(2.3, 3.1)) - 2.7 * _Time.y);
        float2 sway = wind * (0.8 * wave + 0.18 * flutter) + float2(-wind.y, wind.x) * 0.15 * flutter * wave;
        return float3(sway.x, 0, sway.y) * (_WindStrength * bend * bend);
    }

    #define SWAY(position) { UNITY_SETUP_INSTANCE_ID(input); position.xyz = TransformWorldToObject(TransformObjectToWorld(position.xyz) + WheatSway(position.xyz)); }
    ENDHLSL

    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "UniversalMaterialType" = "Lit" "IgnoreProjector" = "True" }

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment LitPassFragment
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _LIGHT_FALLOFF_QUADRATIC
            #pragma multi_compile _ EVALUATE_SH_MIXED EVALUATE_SH_VERTEX
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_ATLAS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _LIGHT_COOKIES
            #pragma multi_compile_fragment _FOG_ANALYTIC _FOG_VOLUMETRIC
            #pragma multi_compile _ _LIGHT_LAYERS
            #pragma multi_compile_fragment _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile _ _EXPOSURE
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/RenderingLayers.hlsl"
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Fog.hlsl"
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/ProbeVolumeVariants.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/Shaders/LitForwardPass.hlsl"
            Varyings Vertex(Attributes input) { SWAY(input.positionOS) return LitPassVertex(input); }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }
            ColorMask 0

            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment ShadowPassFragment
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/Shaders/ShadowCasterPass.hlsl"
            Varyings Vertex(Attributes input) { SWAY(input.positionOS) return ShadowPassVertex(input); }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ColorMask R

            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment DepthOnlyFragment
            #include "Packages/com.unity.render-pipelines.universal/Shaders/DepthOnlyPass.hlsl"
            Varyings Vertex(Attributes input) { SWAY(input.position) return DepthOnlyVertex(input); }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }

            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment DepthNormalsFragment
            #pragma multi_compile _ _WRITE_SMOOTHNESS
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/RenderingLayers.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/Shaders/LitDepthNormalsPass.hlsl"
            Varyings Vertex(Attributes input) { SWAY(input.positionOS) return DepthNormalsVertex(input); }
            ENDHLSL
        }
    }
    FallBack "Hidden/Universal Render Pipeline/FallbackError"
}
