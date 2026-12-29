# 마멋 머리 장식

SampleScene에서 H로 다음 장식, Shift + H로 이전 장식을 선택한다. 맨머리부터 볼캡, 비니, 꽃 벙거지, 왕관, 버섯, 냄비, 뚫어뻥, 닭, 마멋 탑 순으로 돌아간다. [얼굴 장식](../Facewear/README.md)은 F로 따로 선택한다. 선택은 현재 플레이에만 적용된다. 식빵을 빼면서 7~9번을 다시 배정했다. 통신에는 Marmot.Pose.8를 사용하므로 두 PC에서 같은 버전으로 빌드한다.

[동작 비교](Motion.mp4) · [기본 체형](Preview.png) · [비만 체형](Obese.png) · [Blender 원본](Headwear.blend)

## 동작 확인

동영상은 마멋의 자세를 고정하고 Unity에서 계산한 부품별 변환을 Blender로 옮겨 30fps로 렌더링한 비교용 영상이다. 달리기, 대기, 점프, 착지, 씹기 입력을 차례로 적용했다.

- 달리면 비니의 방울, 벙거지 꽃, 왕관과 뚫어뻥 손잡이가 서로 다른 폭으로 흔들린다.
- 점프 후 착지하면 볼캡의 챙과 냄비가 흔들리고 버섯이 눌렸다 펴진다.
- 닭은 대기 중 두 번씩 머리를 쪼고 점프할 때 날개를 편다.
- 마멋 탑은 두 마리가 차례로 흔들린다. 음식을 먹을 때 Nibble 블렌드셰이프를 읽어 위쪽 마멋이 조금 늦게 따라 씹는다.

## 모델 편집

Blender에서 MarmotRig의 Head에 연결된 Source_01_0_Cap이 기본으로 보인다. Outliner에서 Source_ 뒤에 두 자리 장식 번호를 붙여 검색한다. 같은 번호에 속한 부품의 눈과 렌더 표시를 모두 켜고 나머지를 끈다.

Unity에서는 MarmotHeadwear가 Head 아래에 최대 네 개의 MeshFilter를 재사용한다. Hats.fbx의 메시 이름은 두 자리 장식 번호, 부품 번호, 이름 순이다. 부품 0은 기본 몸체다. 나머지는 별도로 회전하는 부품이다. 모든 부품이 Head의 좌표계를 공유한다. FBX 전체를 씬에 배치하면 모든 장식이 겹친다. Palette.mat가 UV에 따라 Dyes와 Finish에서 색과 표면 속성을 읽는다.

애니메이션은 Assets/Marmot08/MarmotHeadwear.cs의 Animate에서 실시간 계산한다. MarmotMovement가 이동 상태와 씹기 값을 전달한다. 두 명이 플레이할 때 LocalMarmotPair가 음식 동작을 적용한 후 두 플레이어의 장식을 갱신한다. Unity에서 최종 확인할 때 기립, 포복, 감량 중에도 착용 상태를 확인한다.

프로젝트 루트에서 Blender 5.3으로 다음 명령을 실행하면 기본 마멋으로부터 장식을 다시 만든다. Headwear.blend, Preview.png, Hats.fbx, Dyes.png, Finish.png가 교체되므로 수동 편집본은 별도로 보관한다.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b Models/Himalayan08-Rig-v4/Marmot08.blend --python-exit-code 1 -P Models/Headwear/build.py
```
