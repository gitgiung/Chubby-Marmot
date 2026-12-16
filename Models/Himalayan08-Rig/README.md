# 08번 히말라야 마멋 | 게임용 리그

[동작 미리보기](Marmot08-Motion.mp4) · [Blender](Marmot08.blend) · [FBX](Marmot08.fbx) · [GLB](Marmot08.glb)

08번 게임용 털 모델을 사용했다. 4K 텍스처에 털결을 담았고 별도 털 가닥은 없다. 삼각형 19,998개, 재질 1개, Root 포함 뼈 23개, 정점당 최대 4개 뼈를 사용한다. 중립 자세에서 코부터 꼬리까지 약 1m다.

## 동작

| 클립 | 길이 | 반복 | 용도 |
| --- | ---: | --- | --- |
| Idle | 2초 | 켜기 | 네 발로 서서 호흡 |
| Walk | 0.8초 | 켜기 | 제자리 사족보행 |
| Rise | 1초 | 끄기 | 네 발에서 뒷발로 일어서기 |
| Look | 2초 | 켜기 | 일어난 상태에서 좌우 살피기 |
| Lower | 1초 | 끄기 | 다시 네 발로 내려오기 |

Blender에서는 Walk가 선택되어 있다. 재생은 스페이스바로 한다. 다른 동작은 뼈대를 선택한 뒤 Dope Sheet의 Action Editor에서 고른다. 30fps 기준으로 시작은 1, 끝은 Walk 25, Rise와 Lower 31, Idle과 Look 61로 맞춘다. 반복할 때는 마지막 중복 프레임을 제외할 수 있다.

## Unity 적용 메모

- FBX와 텍스처를 함께 가져와 Generic 리그를 사용한다. FBX 가져오기 도구에 따라 클립 이름 앞에 뼈대 이름이 붙을 수 있다.
- Walk는 루트 이동이 없다. 원본 크기와 재생 속도에서 한 주기 전진 거리 0.125m에 맞춰 캐릭터를 초당 약 0.156m 이동시키는 값부터 시험한다. 미리보기 영상에만 이동과 카메라 추적을 적용했다.
- Idle과 Walk 사이를 짧게 섞고, 멈춘 후 Rise → Look → Lower → Idle 순으로 재생할 수 있다. 실제 게임에서 이 순서를 언제 사용할지는 미정이다.
- Base Map에 Marmot08-Fur-BaseColor.png, Normal Map에 Marmot08_normal.jpg를 사용한다. Marmot08_MetallicSmoothness.png는 sRGB를 끄고 R 채널을 금속성, 알파를 매끄러움으로 연결한다. Marmot08_rm.jpg는 G에 거칠기, B에 금속성이 든 GLB용 맵이다.
- Blender 재임포트로 메시와 클립을 검사했다. Unity 내 실행, 충돌체, Animator Controller는 아직 준비하지 않았다.
