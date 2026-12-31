Shader "ChubbyMarmot/WaterFlow" {
  // See-through river water: drawn after everything solid, it reads the picture and depth behind it (URP asset: Depth Texture and Opaque Texture on)
  // and mixes the river bed in itself. It still writes depth and does not blend, so strips that overlap at joins never show double.
  // Mesh UV: x = 0..1 across, y = metres downstream; vertex colour r = streak amount (0 at joins), a = 1 calm .. 0 white water (waterfall).
  // shortcut: no ShadowCaster pass, add it if the water should ever cast shadows.
  Properties {
    _BaseColor ("Deep water (middle, joins)", Color) = (0.12, 0.36, 0.46, 1)
    _ShallowColor ("Shallow water (banks)", Color) = (0.28, 0.56, 0.58, 1)
    _StreakColor ("Streak", Color) = (0.62, 0.82, 0.88, 1)
    _FlowTex ("Streak mask (V = downstream)", 2D) = "black" {}
    _TileLen ("Metres per tile along", Float) = 8
    _Speed ("Flow m/s", Float) = 0.7
    _Strength ("Streak strength", Range(0, 1)) = 0.55
    [Header(Waves)]
    [Normal] _NormalMap ("Wave normal", 2D) = "bump" {}
    _NormalStrength ("Wave strength", Range(0, 2)) = 0.6
    _NormalTile1 ("Large wave tile (m)", Float) = 7
    _NormalTile2 ("Small wave tile (m)", Float) = 4.3
    _RiverWidth ("River width (m), keeps patterns square", Float) = 6.6
    [Header(Reflection and sun)]
    _ReflectStrength ("Sky reflection", Range(0, 1)) = 0.7
    _FresnelPower ("Fresnel power (higher = only at grazing angles)", Range(1, 8)) = 4
    _SpecStrength ("Sun highlight", Range(0, 2)) = 0.6
    _SpecPower ("Sun highlight sharpness", Range(16, 512)) = 260
    [Header(Caustics)]
    _CausticTex ("Caustic mask", 2D) = "black" {}
    _CausticColor ("Caustic colour", Color) = (0.55, 0.85, 0.8, 1)
    _CausticStrength ("Caustic strength", Range(0, 1)) = 0.35
    _CausticTile ("Caustic tile (m)", Float) = 5
    [Header(Water around bridge stones and gate bars)]
    _FoamColor ("Foam colour", Color) = (0.86, 0.95, 0.96, 1)
    _FoamStrength ("Foam strength", Range(0, 1)) = 0.7
    _WakeStrength ("Wake ripple strength", Range(0, 2)) = 1
    _Squeeze ("Speed-up in the gap", Range(0, 0.6)) = 0.4
    _DeckShade ("Shade under the bridge", Range(0, 1)) = 0.4
    [Header(Looking through the water)]
    _Clarity ("Clear depth (m), higher = more bed visible", Range(0.1, 5)) = 0.75
    _BedTint ("Tint on the bed", Color) = (0.42, 0.85, 0.9, 1)
    _Refraction ("Bed wobble (0 = off)", Range(0, 1)) = 0.35
    _BedCaustics ("Light ripples on the bed", Range(0, 2)) = 1
    _ShoreFoam ("Foam line depth (m)", Range(0, 0.3)) = 0.1
    _TimeOffset ("Time offset (check renders only)", Float) = 0
  }
  SubShader {
    Tags { "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" "Queue" = "Transparent" }
    HLSLINCLUDE
    #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
    CBUFFER_START(UnityPerMaterial)
      half4 _BaseColor, _ShallowColor, _StreakColor, _CausticColor; float4 _FlowTex_ST, _NormalMap_ST, _CausticTex_ST;
      float _TileLen, _Speed, _Strength, _TimeOffset, _NormalStrength, _NormalTile1, _NormalTile2, _RiverWidth;
      float _ReflectStrength, _FresnelPower, _SpecStrength, _SpecPower, _CausticStrength, _CausticTile;
      half4 _FoamColor; float _FoamStrength, _WakeStrength, _Squeeze, _DeckShade;
      half4 _BedTint; float _Clarity, _Refraction, _BedCaustics, _ShoreFoam;
    CBUFFER_END
    ENDHLSL
    Pass {
      Name "ForwardLit" Tags { "LightMode" = "UniversalForward" }
      ZWrite On
      HLSLPROGRAM
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
      #pragma multi_compile_fragment _ _SHADOWS_SOFT
      #pragma multi_compile_fog
      #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
      #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
      #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"
      TEXTURE2D(_FlowTex); SAMPLER(sampler_FlowTex); TEXTURE2D(_NormalMap); SAMPLER(sampler_NormalMap); TEXTURE2D(_CausticTex); SAMPLER(sampler_CausticTex);
      struct A { float4 pos : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; half4 col : COLOR; };
      struct V { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 ws : TEXCOORD1; half3 n : TEXCOORD2; half fog : TEXCOORD3; half streak : TEXCOORD4; nointerpolation float4 bridge : TEXCOORD5; nointerpolation float4 gate : TEXCOORD6; half white : TEXCOORD7; };

      // Every place where the river passes stones or bars: world x, z, angle of the line of stones/bars, angle the water flows (degrees, x towards z).
      // shortcut: typed in by hand, so update the row when a bridge, a water gate or the flow direction moves. All bridges share one size, all gates too.
      static const float4 Bridges[6] = {
        float4(-4.82, 53.67, 131.4, 23.7),  // Gate_4-5
        float4(-46.39, -8.76, 6.7, 92.8),   // Gate_1-3
        float4(-55.61, 14.98, 45.1, 146.9), // Gate_1-4
        float4(71.70, -9.53, 88.9, 0.0),    // Gate_2-3
        float4(66.80, 12.13, 100.1, -179.9),// Gate_3-4
        float4(-3.80, -49.72, 6.6, 108.0)   // Gate_1-2
      };
      static const float4 Gates[6] = {
        float4(-72.32, 37.80, 2.0, 103.3),   // WaterGate_0
        float4(-1.54, -77.65, -0.3, 84.0),   // WaterGate_1
        float4(112.07, -13.86, 94.4, -6.3),  // WaterGate_2
        float4(107.53, 15.35, 102.0, -175.1),// WaterGate_3
        float4(56.15, 69.06, 117.4, 14.7),   // WaterGate_4
        float4(-49.45, 56.27, 60.0, 7.1)     // WaterGate_5
      };
      float4 Nearest(float4 sites[6], float2 p) { float4 s = sites[0]; for (int k = 1; k < 6; k++) if (distance(p, sites[k].xy) < distance(p, s.xy)) s = sites[k]; return s; }
      V vert(A i) { V o; o.ws = TransformObjectToWorld(i.pos.xyz); o.pos = TransformWorldToHClip(o.ws); o.uv = i.uv; o.n = TransformObjectToWorldNormal(i.n); o.fog = ComputeFogFactor(o.pos.z); o.streak = i.col.r; o.white = 1 - i.col.a; o.bridge = Nearest(Bridges, o.ws.xz); o.gate = Nearest(Gates, o.ws.xz); return o; }

      // xy: metres along the line of stones/bars and metres downstream of it, following the flow.
      // zw: the same but square to the line, for the outlines of the stones and bars themselves where the river meets them at a slant.
      float4 SiteFrame(float3 ws, float4 site) {
        float2 r = ws.xz - site.xy, l, f; sincos(radians(site.z), l.y, l.x); sincos(radians(site.w), f.y, f.x);
        float lf = l.x * f.y - l.y * f.x, lr = l.x * r.y - l.y * r.x;
        return float4((r.x * f.y - r.y * f.x) / lf, lr / lf, dot(r, l), lr * sign(lf));
      }
      float Box(float2 p, float2 h) { float2 q = abs(p) - h; return length(max(q, 0)) + min(max(q.x, q.y), 0); }
      // Static bend of the pattern: lines close up into the gap and open again behind it, and because the lengthwise
      // stretch is squeezed there too, everything drifting through really moves faster in the gap. Zero away from the site.
      float2 Bend(float2 p, float reach, float narrow) {
        float g = exp(-p.y * p.y / (reach * reach)) * step(abs(p.x), 6);
        return float2(narrow * g, -_Squeeze * p.y * g);
      }
      float3 Behind(float2 suv) { // world position of whatever solid thing is behind the water at this screen point
        float d = SampleSceneDepth(suv);
        #if !UNITY_REVERSED_Z
          d = lerp(UNITY_NEAR_CLIP_VALUE, 1, d);
        #endif
        return ComputeWorldSpacePosition(suv, d, UNITY_MATRIX_I_VP);
      }
      half4 frag(V i) : SV_Target {
        float t = _Time.y + _TimeOffset;
        float4 pb = SiteFrame(i.ws, i.bridge), pg = SiteFrame(i.ws, i.gate);
        float2 bend = Bend(pb.xy, 3.2, 0.7) + Bend(pg.xy, 1.6, 0.25), uv = float2(0.5 + (i.uv.x - 0.5) * (1 + bend.x), i.uv.y + bend.y);
        // two layers at different speeds: the eye reads the drift as flow, and the repeat never lines up
        half a = SAMPLE_TEXTURE2D(_FlowTex, sampler_FlowTex, float2(uv.x, (uv.y - t * _Speed) / _TileLen)).r;
        half b = SAMPLE_TEXTURE2D(_FlowTex, sampler_FlowTex, float2(uv.x * 0.8 + 0.37, (uv.y - t * _Speed * 0.6) / (_TileLen * 1.6))).r;
        half edge = smoothstep(0, 0.22, i.uv.x) * smoothstep(1, 0.78, i.uv.x); // calm at the banks, and nothing to mismatch where another strip overlaps the edge
        half pattern = edge * i.streak;
        half s = saturate(a * 0.7 + b * 0.5) * pattern * _Strength;

        // metres across / downstream; every layer drifts downstream, each with its own speed and sideways slant
        float2 m = float2(uv.x * _RiverWidth, uv.y);
        half3 n1 = UnpackNormal(SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, (m - t * _Speed * float2(0.12, 1)) / _NormalTile1));
        half3 n2 = UnpackNormal(SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, (m - t * _Speed * float2(-0.2, 0.65)) / _NormalTile2 + float2(0.37, 0.61)));
        half2 slope = (n1.xy + n2.xy) * _NormalStrength * pattern;

        // Broken, drifting foam: long streaks times cells, both carried by the bent pattern
        half run = SAMPLE_TEXTURE2D(_FlowTex, sampler_FlowTex, float2(uv.x * 2.7, (uv.y - t * _Speed) / 3)).r;
        half cell = SAMPLE_TEXTURE2D(_CausticTex, sampler_CausticTex, (m + slope * 0.4 - t * _Speed * float2(0, 1)) / 1.7).r;
        half broken = saturate(0.25 + run * 0.6 + cell * 0.9), foam = 0;
        float2 q = pg.xy; q.x += (slope.x * 0.25 + sin(q.y * 3 - t * _Speed * 4 + q.x * 2) * 0.05) * saturate(q.y); // lanes sway more the further they trail
        if (abs(q.x) < 4 && q.y > -1.5 && q.y < 6) { // 15 bars, 0.25 m apart, 0.07 m radius, between two 1 m stone jambs
          float da = pg.z - clamp(round(pg.z / 0.25), -7, 7) * 0.25, back = max(q.y, 0);
          half gap = smoothstep(2.1 + back * 0.12, 1.85, abs(q.x)), lane = 0.5 + 0.5 * cos(q.x * 25.133), pair = 0.5 + 0.5 * cos(q.x * 12.566 + 1);
          half trail = q.y > 0 ? exp(-back / 0.9) : 0, late = q.y > 0 ? (1 - exp(-back / 0.7)) * exp(-back / 2) : 0; // thin lanes first, merging in pairs further down
          foam += smoothstep(0.15, 0.08, length(float2(da, pg.w))) * 0.9 * step(abs(pg.z), 2);
          foam += gap * (lane * lane * trail * 0.75 + pair * pair * late * 0.45) * broken;
          foam += gap * (q.y < 0 ? exp(q.y / 0.22) : 0) * (0.45 + 0.5 * broken); // water heaps up against the bars
          foam += smoothstep(0.16, 0.02, Box(float2(abs(pg.z) - 2.5, pg.w), 0.5)) * broken * 0.8;
          slope.x += gap * _WakeStrength * i.streak * (sin(q.x * 25.133) * trail * 0.5 + sin(q.x * 12.566 + 1) * late * 0.3);
          slope.y += gap * _WakeStrength * i.streak * (sin(back * 13 - t * 1.5) * trail * 0.3 - (q.y < 0 ? exp(q.y / 0.2) * 0.4 : 0));
        }
        half deck = 0;
        if (abs(pb.x) < 4.5 && pb.y > -4 && pb.y < 9) { // two 4.3 x 1.8 m stone footings, 5.2 m apart
          float edgeD = Box(float2(abs(pb.z) - 2.6, pb.w), float2(0.72, 1.97)) - 0.2, back = max(pb.y - 2.1, 0), wide = 0.16 + back * 0.1, curl = back * 2.2 - t * _Speed * 2.6;
          half front = smoothstep(-1.4, -2.3, pb.y); // the upstream face takes the push
          foam += smoothstep(0.28 + front * 0.14, 0.02, edgeD + cell * 0.1) * (0.5 + 0.5 * broken) * (0.75 + 0.25 * front);
          float off = abs(pb.x) - (1.68 + back * 0.05) + (slope.x * 0.25 + sin(curl + sign(pb.x)) * 0.2) * saturate(back * 0.7); half shear = exp(-off * off / (wide * wide)) * (pb.y > 1.2 ? exp(-back / 2.2) : 0);
          foam += shear * (0.3 + 0.7 * broken) * (0.65 + 0.35 * sin(curl + sign(pb.x) + 1.6)) * 0.9; // eddies peel off the stones left and right in turn
          half inGap = smoothstep(1.75, 1.3, abs(pb.x)) * exp(-pb.y * pb.y / 9);
          foam += inGap * run * 0.22; // fast streaks through the gap
          half ring = exp(-max(edgeD, 0) / 0.45) * sin(edgeD * 16 - t * 2.5) * (edgeD > 0 ? 1 : 0); // ripples pushed off the stones
          slope += _WakeStrength * i.streak * float2(sign(pb.x) * (-ring * 0.22 + shear * off / wide * 0.6), front * ring * 0.25);
          deck = smoothstep(2.3, 1.5, abs(pb.w));
        }
        foam = saturate(foam) * _FoamStrength * i.streak;

        // The mesh has no tangents: world directions of "across" and "downstream" come from the UV gradient.
        half3 up = normalize(i.n);
        float3 px = ddx(i.ws), py = ddy(i.ws), gx = cross(py, up), gy = cross(up, px);
        float2 ux = ddx(i.uv), uy = ddy(i.uv);
        float side = dot(px, gx) < 0 ? -1 : 1;
        half3 across = SafeNormalize(gx * ux.x + gy * uy.x) * side, down = SafeNormalize(gx * ux.y + gy * uy.y) * side;
        // At joins the flow patterns are off; waves and caustics mapped by world position are the same on every overlapping strip, so nothing mismatches.
        half2 j1 = UnpackNormal(SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, (i.ws.xz + t * _Speed * float2(0.25, 0.1)) / _NormalTile1)).xy;
        half2 j2 = UnpackNormal(SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, (i.ws.xz - t * _Speed * float2(0.1, 0.3)) / _NormalTile2)).xy;
        half2 join = (j1 + j2) * _NormalStrength * (1 - i.streak);
        half3 wave = across * slope.x + down * slope.y + half3(join.x, 0, join.y);
        half3 n = normalize(up + wave), nr = normalize(up + wave * 0.45); // softer waves for the sky, steep ones would mirror the horizon as rings

        // min of two drifting layers makes the web of light shimmer instead of just sliding
        half c1 = SAMPLE_TEXTURE2D(_CausticTex, sampler_CausticTex, (m + slope - t * _Speed * float2(0.08, 0.9)) / _CausticTile).r;
        half c2 = SAMPLE_TEXTURE2D(_CausticTex, sampler_CausticTex, (m + slope - t * _Speed * float2(-0.15, 0.55)) / (_CausticTile * 1.37) + float2(0.5, 0.23)).r;
        half caustic = (min(c1, c2) + (c1 + c2) * 0.1) * pattern;
        half k1 = SAMPLE_TEXTURE2D(_CausticTex, sampler_CausticTex, (i.ws.xz + join + t * _Speed * float2(0.25, 0.1)) / _CausticTile).r;
        half k2 = SAMPLE_TEXTURE2D(_CausticTex, sampler_CausticTex, (i.ws.xz + join - t * _Speed * float2(0.1, 0.3)) / (_CausticTile * 1.37)).r;
        caustic = (caustic + (min(k1, k2) + (k1 + k2) * 0.1) * (1 - i.streak)) * _CausticStrength;

        // The bed behind this pixel, nudged by the waves. Less nudge in shallow water, none if it would grab something standing in front of the water.
        float2 suv = GetNormalizedScreenSpaceUV(i.pos);
        // Mobile quality has both textures off: there the water stays solid instead of showing garbage.
        bool see = min(_CameraDepthTexture_TexelSize.z, _CameraOpaqueTexture_TexelSize.z) > 16;
        float3 bed = see ? Behind(suv) : i.ws - float3(0, 0.75 * edge, 0);
        float deep = max(i.ws.y - bed.y, 0);
        float2 nudge = mul((float3x3)UNITY_MATRIX_V, clamp(wave, -0.35, 0.35)).xy * _Refraction * 0.12 * saturate(deep * 3) / max(1, distance(i.ws, _WorldSpaceCameraPos) * 0.3);
        float3 moved = Behind(suv + nudge);
        if (see && moved.y < i.ws.y - 0.1) { suv += nudge; bed = moved; }
        half haze = see ? 1 - exp(-distance(bed, i.ws) / _Clarity) : 1;
        half b1 = SAMPLE_TEXTURE2D(_CausticTex, sampler_CausticTex, (bed.xz + join + t * _Speed * float2(0.25, 0.1)) / _CausticTile).r;
        half b2 = SAMPLE_TEXTURE2D(_CausticTex, sampler_CausticTex, (bed.xz - t * _Speed * float2(0.1, 0.3)) / (_CausticTile * 1.37)).r;
        // Foam where the water gets thinner than _ShoreFoam: soft towards the river, ragged, breathing in and out, with gaps drifting downstream
        half lap = 0.55 + 0.9 * cell + 0.3 * sin(t * 1.3 + dot(i.ws.xz, float2(1.1, 0.7)));
        half shore = saturate(1 - deep / max(_ShoreFoam * lap, 0.001)); shore *= shore * lerp(0.35, 1, saturate(run + cell));

        Light l = GetMainLight(TransformWorldToShadowCoord(i.ws));
        half3 lit = l.color * l.shadowAttenuation, v = normalize(GetWorldSpaceViewDir(i.ws));
        half ndv = saturate(dot(nr, v));
        half fresnel = 0.02 + 0.98 * pow(1 - ndv, _FresnelPower);
        half3 r = reflect(-v, nr); r.y = max(r.y, 0.02); // never mirror the underside of the sky
        half3 sky = DecodeHDREnvironment(SAMPLE_TEXTURECUBE_LOD(_GlossyEnvironmentCubeMap, sampler_GlossyEnvironmentCubeMap, r, 1), _GlossyEnvironmentCubeMap_HDR);
        half3 light = lit * saturate(dot(n, l.direction)) + SampleSH(n);
        half3 c = SampleSceneColor(suv) * lerp(1, _BedTint.rgb, saturate(deep * 4)) * (1 + (min(b1, b2) + (b1 + b2) * 0.15) * _BedCaustics * smoothstep(0, 0.15, deep) * l.shadowAttenuation);
        c = lerp(c, lerp(_ShallowColor.rgb, _BaseColor.rgb, haze) * light, haze);
        c += _CausticColor.rgb * caustic * light;
        c = lerp(c, _StreakColor.rgb * light, s);
        foam = max(foam, shore * _FoamStrength);
        foam = max(foam, saturate(i.white * (0.45 + a * 0.7 + run * 0.8 + cell * 0.25))); // long threads, broken up by the cells
        c = lerp(c, _FoamColor.rgb * light, foam);
        c = lerp(c, sky, fresnel * _ReflectStrength * (1 - foam) * (1 - deck * 0.8)); // the deck hides the sky
        // looking straight down keeps only a trace of the sun glint, so the river never washes out white from above
        c += lit * pow(saturate(dot(n, normalize(l.direction + v))), _SpecPower) * _SpecStrength * lerp(1, 0.05, ndv);
        c = min(c * (1 - deck * _DeckShade), 1);
        return half4(MixFog(c, i.fog), 1);
      }
      ENDHLSL
    }
  }
}
