# 히말라야 마멋 08 기립 자세 v4

[Blender](Marmot08.blend) · [기립 전환 영상](Marmot08-Motion.mp4) · [FBX](Marmot08.fbx) · [GLB](Marmot08.glb)

Blender는 Rise 첫 프레임에서 열린다. 영상은 기립, 두리번거리기, 사족 복귀 순서다. 아래 비교에서는 아래쪽에서 접힘을 볼 수 있도록 바닥을 숨겼다.

| 부위 | v3 | v4 |
|---|---|---|
| 가슴과 앞다리 | ![이전](Before-Chest.png) | ![수정](After-Chest.png) |
| 꼬리와 뒷다리 | ![이전](Before-Tail.png) | ![수정](After-Tail.png) |
| 정면 | ![이전](Before-Front.png) | ![수정](After-Front.png) |
| 반대편 하체 | ![이전](Before-Rear.png) | ![수정](After-Rear.png) |
| 측면 | ![이전](Before-Side.png) | ![수정](After-Side.png) |

팔꿈치와 손목을 따로 이동하던 처리를 제거했다. 가슴과 목의 볼륨을 조정하고 기립 중간과 마지막 자세를 기준으로 가중치를 다시 계산했다. 꼬리 윗면을 누르던 Plume 보조 뼈 3개를 빼고 꼬리 뿌리 이동 폭을 줄였다. 손목의 작은 굴곡과 엉덩이 아래의 짧은 접힘은 남아 있다.

19,998 삼각형, 4K 텍스처, 뼈 28개, 정점당 최대 4개 뼈. v4 모델과 클립을 함께 사용한다. Blender에서 FBX와 GLB를 다시 불러와 다섯 동작의 지면 높이를 확인했다. Unity에서는 아직 확인하지 않았다.

| 동작 | 구간 (30fps) | 재생 |
| --- | --- | --- |
| Idle | 1–61 | 사족 대기 반복 |
| Walk | 1–25 | 제자리 걷기 반복 |
| Rise | 1–31 | 기립 1회 |
| Look | 1–61 | 두 발로 둘러보기 반복 |
| Lower | 1–31 | 사족 자세 복귀 1회 |

Unity에서는 Generic 리그를 사용한다. FBX와 같은 폴더의 Marmot08-Fur-BaseColor.png를 Base Map에, Marmot08_normal.jpg를 Normal Map에 연결한다. Marmot08_MetallicSmoothness.png는 sRGB를 끄고 R 채널을 금속성, 알파를 매끄러움으로 사용한다. Unity 실행 검증은 하지 않았다.


