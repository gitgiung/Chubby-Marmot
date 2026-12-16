# 08번 기립 자세 수정본

[기립 → 둘러보기 → 내려오기](Marmot08-Motion.mp4) · [Blender](Marmot08.blend) · [FBX](Marmot08.fbx) · [GLB](Marmot08.glb)

| 방향 | 이전 | 수정 | 실사 참고 |
| --- | --- | --- | --- |
| 정면 | ![이전 정면](Before-Front.png) | ![수정 정면](After-Front.png) | ![실사 정면](../../References/Himalayan-Marmot-4Views/front.png) |
| 측면 | ![이전 측면](Before-Side.png) | ![수정 측면](After-Side.png) | ![실사 측면](../../References/Himalayan-Marmot-4Views/right.png) |

Blender를 열면 Look 첫 프레임이 보인다. 스페이스바를 누르면 서서 좌우를 살핀다. 다른 동작은 MarmotRig를 선택한 뒤 Dope Sheet의 Action Editor에서 바꾼다. 뼈대 표시가 필요하면 Viewport Overlays에서 Bones를 켠다.

| 동작 | 구간 (30fps) | 재생 |
| --- | --- | --- |
| Idle | 1–61 | 사족 대기 반복 |
| Walk | 1–25 | 제자리 걷기 반복 |
| Rise | 1–31 | 기립 1회 |
| Look | 1–61 | 두 발로 둘러보기 반복 |
| Lower | 1–31 | 사족 자세 복귀 1회 |

앞발 끝 중심 간격은 몸통 최대 너비의 51.4%에서 28.8%로 줄었다. Look 첫 프레임에서 각 FrontPaw의 가중치가 0.8보다 큰 정점 중 가장 낮은 지점부터 23mm 이내인 정점들의 좌우 평균 위치로 측정했다. 실사 사진에 대한 비율은 눈대중으로 추정한 참고값이다.

원본 사족 메시와 4K 털결 텍스처를 유지했다. Belly, Sternum, Throat 세 보조 뼈를 추가해 총 26개다. 정점당 최대 4개 뼈를 사용한다. 기존 23개 뼈 리그와 구분해 모델과 애니메이션을 함께 가져온다. Walk는 루트 이동이 없으며 원래 크기에서 한 주기당 0.125m 이동을 기준으로 한다.

Unity에서는 Generic 리그를 사용한다. FBX와 같은 폴더의 Marmot08-Fur-BaseColor.png를 Base Map에, Marmot08_normal.jpg를 Normal Map에 연결한다. Marmot08_MetallicSmoothness.png는 sRGB를 끄고 R 채널을 금속성, 알파를 매끄러움으로 사용한다. Unity 실행 검증은 하지 않았다.
