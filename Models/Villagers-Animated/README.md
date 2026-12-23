# 주민 10명 전신 애니메이션

[영상](Villagers.mp4) · [발견](Detect.png) · [달리기](Run.png) · [고함](Shout.png) · [체념](GiveUp.png)

[목장 주인의 동작](../Rancher-04-Rig/build.py)을 [주민 표정 리그](../Villagers-Expressions/README.md)에 맞춰 적용했다. 걷기와 달리기는 제자리 동작이다. 아래 속도는 키 1m, 재생 배속 1에서 발이 지면에 머무는 구간의 이동량으로 계산한 m/s 값이다. 실제 배치 시 모델 배율과 재생 배속을 곱한다.

| 주민 | 편집 | 연속 시퀀스 | 개별 클립 | 걷기 | 달리기 |
| --- | --- | --- | --- | ---: | ---: |
| 01 빵집 아주머니 | [blend](01-Baker/Villager01-Baker-Animated.blend) | [fbx](01-Baker/Villager01-Baker-Animated.fbx) | [glb](01-Baker/Villager01-Baker-Animated.glb) | 0.260 | 0.710 |
| 02 상점 주인 | [blend](02-Shopkeeper/Villager02-Shopkeeper-Animated.blend) | [fbx](02-Shopkeeper/Villager02-Shopkeeper-Animated.fbx) | [glb](02-Shopkeeper/Villager02-Shopkeeper-Animated.glb) | 0.264 | 0.720 |
| 03 약초 할머니 | [blend](03-Herbalist/Villager03-Herbalist-Animated.blend) | [fbx](03-Herbalist/Villager03-Herbalist-Animated.fbx) | [glb](03-Herbalist/Villager03-Herbalist-Animated.glb) | 0.237 | 0.647 |
| 04 목수 | [blend](04-Carpenter/Villager04-Carpenter-Animated.blend) | [fbx](04-Carpenter/Villager04-Carpenter-Animated.fbx) | [glb](04-Carpenter/Villager04-Carpenter-Animated.glb) | 0.267 | 0.728 |
| 05 찻집 주인 | [blend](05-TeaKeeper/Villager05-TeaKeeper-Animated.blend) | [fbx](05-TeaKeeper/Villager05-TeaKeeper-Animated.fbx) | [glb](05-TeaKeeper/Villager05-TeaKeeper-Animated.glb) | 0.262 | 0.715 |
| 06 우체부 | [blend](06-Postman/Villager06-Postman-Animated.blend) | [fbx](06-Postman/Villager06-Postman-Animated.fbx) | [glb](06-Postman/Villager06-Postman-Animated.glb) | 0.254 | 0.694 |
| 07 직조공 | [blend](07-Weaver/Villager07-Weaver-Animated.blend) | [fbx](07-Weaver/Villager07-Weaver-Animated.fbx) | [glb](07-Weaver/Villager07-Weaver-Animated.glb) | 0.256 | 0.699 |
| 08 당근 소년 | [blend](08-CarrotBoy/Villager08-CarrotBoy-Animated.blend) | [fbx](08-CarrotBoy/Villager08-CarrotBoy-Animated.fbx) | [glb](08-CarrotBoy/Villager08-CarrotBoy-Animated.glb) | 0.259 | 0.707 |
| 09 마멋 소녀 | [blend](09-MarmotGirl/Villager09-MarmotGirl-Animated.blend) | [fbx](09-MarmotGirl/Villager09-MarmotGirl-Animated.fbx) | [glb](09-MarmotGirl/Villager09-MarmotGirl-Animated.glb) | 0.222 | 0.606 |
| 10 음악가 할아버지 | [blend](10-Musician/Villager10-Musician-Animated.blend) | [fbx](10-Musician/Villager10-Musician-Animated.fbx) | [glb](10-Musician/Villager10-Musician-Animated.glb) | 0.262 | 0.715 |

Blender의 장면 선택기에서 동작별 장면을 선택해 재생할 수 있다. 전체 장면에는 처음 144프레임에 기존 표정 6종이 들어 있다. GLB에는 00_All, 표정 6개, 전신 동작 7개가 들어 있다. 04_Angry와 05_Shout은 얼굴만 움직인다.

| 전신 동작 | 24fps 추출 구간 | 반복 | 내용 |
| --- | --- | --- | --- |
| Idle | 145–217 | 예 | 호흡, 시선 이동, 눈 감기 |
| Walk | 218–242 | 예 | 두 걸음 |
| Run | 243–259 | 예 | 화난 얼굴로 추격 |
| Detect | 260–308 | 아니요 | 의심하고 놀라서 점프 |
| Angry | 309–356 | 아니요 | 주먹을 쥐고 몸을 떨며 홍조가 올라옴 |
| Shout | 357–404 | 아니요 | 숨을 들이쉬고 몸을 숙여 고함 |
| GiveUp | 405–488 | 아니요 | 감속, 두 번 숨 고르기, 눈물 맺힌 체념 |

반복 구간 마지막 프레임은 첫 자세의 복제본이다. Blender 개별 장면에서는 해당 프레임을 제외했다. FBX를 Blender에 다시 가져올 때 Animation Offset을 0으로 설정하면 표와 일치한다. 기본값 1에서는 한 프레임씩 뒤로 밀린다. GiveUp은 Run의 끝 자세에서 시작한다. 영상은 대기 → 걷기 → 발견 → 분노 → 고함 → 달리기 → 포기 순으로 편집했다.

## 재생성과 검사

프로젝트 루트에서 실행한다. build.py는 이 폴더의 파생 모델을 덮어쓴다. build.py와 verify.py 명령 끝에 -- 1 9를 추가하면 1번과 9번만 처리한다.

    blender -b --factory-startup --python-exit-code 1 -P Models/Villagers-Animated/build.py
    blender -b --factory-startup --python-exit-code 1 -P Models/Villagers-Animated/verify.py
    blender -b --factory-startup --python-exit-code 1 -P Models/Villagers-Animated/preview.py
    blender -b --factory-startup --python-exit-code 1 -P Models/Villagers-Animated/preview.py -- movie

검사는 Blender에서 모델을 다시 열고 대표 프레임의 표정과 손, 발 높이, GLB의 반복 경계와 달리기에서 포기로 이어지는 자세를 확인한다. 영상은 미리보기용 저해상도 텍스처와 Workbench 조명을 사용한다. Unity Animator 및 AI 연결은 포함하지 않는다.
