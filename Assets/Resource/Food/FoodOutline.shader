Shader "Chubby Marmot/Food Outline"
{
    Properties {
        [HDR] _Tint ("Outline", Color) = (1,0.86,0.25,1)
        _Width ("Width (pixels)", Range(1,6)) = 4
    }
    SubShader {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry+50" "RenderType"="Opaque" }
        Pass {
            Cull Front
            ZWrite Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _Tint;
                float _Width;
            CBUFFER_END
            float4 Vert(float3 position : POSITION, float3 normal : NORMAL) : SV_POSITION
            {
                float4 clip = TransformObjectToHClip(position);
                float3 viewNormal = TransformWorldToViewDir(TransformObjectToWorldNormal(normal));
                float2 dir = mul((float3x3)UNITY_MATRIX_P, viewNormal).xy
                    + clip.xy * viewNormal.z / max(clip.w, 0.001);
                dir *= _ScaledScreenParams.xy;
                clip.xy += dir * rsqrt(max(dot(dir,dir),0.0001)) * _Width * 2.0 * clip.w / _ScaledScreenParams.xy;
                return clip;
            }
            half4 Frag() : SV_Target { return _Tint; }
            ENDHLSL
        }
    }
}
