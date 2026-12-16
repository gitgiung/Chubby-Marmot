# 08번 기립 자세 v3

[기립 → 둘러보기 → 내려오기](Marmot08-Motion.mp4) · [Blender](Marmot08.blend) · [FBX](Marmot08.fbx) · [GLB](Marmot08.glb)

| 방향 | 이전 | 수정 | 실사 참고 |
| --- | --- | --- | --- |
| 정면 | ![이전 정면](Before-Front.png) | ![수정 정면](After-Front.png) | ![실사 정면](../../References/Himalayan-Marmot-4Views/front.png) |
| 측면 | ![이전 측면](Before-Side.png) | ![수정 측면](After-Side.png) | ![실사 측면](../../References/Himalayan-Marmot-4Views/right.png) |

Blender를 열면 Look 첫 프레임의 오른쪽을 바라보는 측면이 보인다. 스페이스바를 누르면 서서 좌우를 살핀다. 다른 동작은 MarmotRig를 선택한 뒤 Dope Sheet의 Action Editor에서 바꾼다. 뼈대 표시가 필요하면 Viewport Overlays에서 Bones를 켠다.

| 동작 | 구간 (30fps) | 재생 |
| --- | --- | --- |
| Idle | 1–61 | 사족 대기 반복 |
| Walk | 1–25 | 제자리 걷기 반복 |
| Rise | 1–31 | 기립 1회 |
| Look | 1–61 | 두 발로 둘러보기 반복 |
| Lower | 1–31 | 사족 자세 복귀 1회 |

v2와 같은 배율의 정투영으로 비교했다. 앞다리는 팔꿈치부터 손목까지 완만하게 뻗고 앞발 끝은 아래로 향한다. 뒷발 위치를 고정하고 몸통을 뒤로 옮겼다. 엉덩이를 낮추고 꼬리는 뒤로 길게 펼쳤다. 실사보다 위팔이 두껍고 뒤꿈치와 발바닥이 이어지는 부분에 작은 굴곡이 남아 있다.

원본 사족 메시와 4K 털결 텍스처를 유지했다. v2에 뒤꿈치 보조 뼈 2개와 꼬리 보조 뼈 3개를 추가해 총 31개다. 정점당 최대 4개 뼈를 사용한다. v2의 26개 뼈 리그와 구분해 모델과 애니메이션을 함께 가져온다. Walk는 루트 이동이 없으며 원래 크기에서 한 주기당 0.125m 이동을 기준으로 한다.

Unity에서는 Generic 리그를 사용한다. FBX와 같은 폴더의 Marmot08-Fur-BaseColor.png를 Base Map에, Marmot08_normal.jpg를 Normal Map에 연결한다. Marmot08_MetallicSmoothness.png는 sRGB를 끄고 R 채널을 금속성, 알파를 매끄러움으로 사용한다. Unity 실행 검증은 하지 않았다.

