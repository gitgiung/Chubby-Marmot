# 히말라야 마멋 4K

Marmot4K.glb에 메시와 뼈대, PBR 텍스처가 들어 있습니다. 수정할 때는 Marmot4K.blend를 사용하세요.

## Unity에서 FBX 사용하기

1. Marmot4K.fbx와 아래 세 텍스처를 함께 가져옵니다. Rig 탭에서 Generic을 선택하고 Root 뼈를 기준으로 애니메이션을 만듭니다.
2. URP Lit 또는 Standard 재질 하나를 만들고 아래와 같이 연결합니다. 원본 해상도를 유지하려면 각 텍스처의 Max Size를 4096으로 설정합니다.

| 파일 | 연결 | 가져오기 설정 |
| --- | --- | --- |
| Marmot_BaseColor.jpg | Base Map 또는 Albedo | sRGB 켜기 |
| Marmot_Normal.jpg | Normal Map | Texture Type을 Normal map으로 설정 |
| Marmot_MetallicSmoothness.png | Metallic | sRGB 끄기, 알파 유지, Smoothness 소스는 Metallic Alpha |

3. 재질을 마멋의 Skinned Mesh Renderer에 지정합니다. 작은 화면용 빌드는 플랫폼별로 텍스처 크기를 줄여도 됩니다.

Marmot_RoughnessMetallic.jpg는 GLB 방식의 별도 맵입니다. 녹색은 거칠기, 파란색은 금속성입니다.

## 구조

높이 약 0.927 m, 발밑 원점, 삼각형 13,814개, 재질 1개, 뼈 16개, 정점당 최대 4개 뼈가 영향을 줍니다. 털은 표면 텍스처로 표현했습니다. 기본 자세만 포함하며 애니메이션 클립과 충돌체는 없습니다.
