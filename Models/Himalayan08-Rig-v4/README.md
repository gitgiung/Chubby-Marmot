# 히말라야 마멋 08 기립 자세 v4

[Blender](Marmot08.blend) · [기립 전환 영상](Marmot08-Motion.mp4) · [FBX](Marmot08.fbx) · [GLB](Marmot08.glb)

## 2026-12-28 엎드린 자세

Blender는 `Sploot_Rounded` 1프레임에서 열린다. `MarmotRig`의 Action Editor에서 비교용 `Sploot`와 수정본 `Sploot_Rounded`를 선택한다. 둘 다 30fps, 1–61프레임 동안 자세를 유지한다. 두 자세와 표면 보정은 Blender에만 반영했다. 아래 FBX·GLB 및 기립 영상은 기존 버전이다.

[전체](Sploot-angle.png) · [위에서 본 모습](Sploot-top.png) · [볼과 앞다리](Sploot-detail.png) · [뒷발](Sploot-foot.png) · [수정 이력과 다음 작업](../../Documents/CODEX_HANDOFF.md)

`Sploot_Rounded • Smooth seams`는 해당 자세에서만 정점 수를 11,700개에서 10,001개로 바꾼다. 셰이프 키를 유지하려면 원본에 이 모디파이어를 영구 적용하지 않는다. Unity 전달 전에는 정점 순서와 음영, 진입·복귀 클립을 별도로 검증한다.

## 기립과 사족 복귀

사족 시작 자세는 Rise 첫 프레임에서 확인한다. 영상은 기립, 두리번거리기, 사족 복귀 순서다. 아래 비교에서는 아래쪽에서 접힘을 볼 수 있도록 바닥을 숨겼다.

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



## 점프와 착지

[점프 영상](Marmot08-Jump.mp4) · [이륙](Jump4.png) · [정점](Jump10.png) · [하강](Jump17.png) · [착지](Jump21.png)

기존 리그에서 [jump.py](jump.py)로 동작을 생성한다. Blender에서 마멋의 높이 변화는 미리보기에만 적용한다. Unity에서는 MarmotMovement가 수직 이동을 담당하며, 수직 속도로 JumpPhase를 계산한다. Jump는 1–19프레임, Land는 19–27프레임이다. 두 클립은 반복하지 않는다.

프로젝트 루트에서 다음 명령으로 FBX와 미리보기를 다시 만든다. Unity에 반영할 때는 Assets/Marmot08/Marmot08-Jump.fbx만 교체하고 기존 .meta 파일을 유지한다.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b Models/Himalayan08-Rig-v4/Marmot08.blend --python-exit-code 1 -P Models/Himalayan08-Rig-v4/jump.py -- preview
```

## 달리기

[반복 영상](Marmot08-Run.mp4) · [뒷발 지지](Run1.png) · [몸 펴기](Run5.png) · [앞발 지지](Run9.png) · [발 모으기](Run13.png)

[run.py](run.py)는 기존 v4 뼈로 제자리 달리기를 만든다. 60fps의 1–17프레임을 반복하며 마지막 자세는 첫 자세와 같다. 발이 땅에 닿을 때의 속도는 Unity 배율 0.67과 달리기 속도 3.6m/s를 기준으로 맞췄다. 이동하면서 왼쪽 또는 오른쪽 Shift를 누르거나 게임패드 왼쪽 스틱을 누르면 달린다.

프로젝트 루트에서 아래 명령을 실행한 뒤 Assets/Marmot08/Marmot08-Run.fbx만 교체한다. 기존 .meta는 유지한다.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b Models/Himalayan08-Rig-v4/Marmot08.blend --python-exit-code 1 -P Models/Himalayan08-Rig-v4/run.py -- preview
```
