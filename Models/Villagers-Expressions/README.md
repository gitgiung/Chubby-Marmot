# 주민 10명 표정 리그

[전체 60종 비교](Expressions.png) · [기존 전신 리그](../Villagers-Rig/README.md)

| 주민 | 편집 원본 | 연속 시퀀스 | 개별 클립 포함 | 분노 확인 |
| --- | --- | --- | --- | --- |
| 01-Baker | [blend](01-Baker/Villager01-Baker-Rig.blend) | [fbx](01-Baker/Villager01-Baker-Rig.fbx) | [glb](01-Baker/Villager01-Baker-Rig.glb) | [사선](01-Baker/Angle.png) |
| 02-Shopkeeper | [blend](02-Shopkeeper/Villager02-Shopkeeper-Rig.blend) | [fbx](02-Shopkeeper/Villager02-Shopkeeper-Rig.fbx) | [glb](02-Shopkeeper/Villager02-Shopkeeper-Rig.glb) | [사선](02-Shopkeeper/Angle.png) |
| 03-Herbalist | [blend](03-Herbalist/Villager03-Herbalist-Rig.blend) | [fbx](03-Herbalist/Villager03-Herbalist-Rig.fbx) | [glb](03-Herbalist/Villager03-Herbalist-Rig.glb) | [사선](03-Herbalist/Angle.png) |
| 04-Carpenter | [blend](04-Carpenter/Villager04-Carpenter-Rig.blend) | [fbx](04-Carpenter/Villager04-Carpenter-Rig.fbx) | [glb](04-Carpenter/Villager04-Carpenter-Rig.glb) | [사선](04-Carpenter/Angle.png) |
| 05-TeaKeeper | [blend](05-TeaKeeper/Villager05-TeaKeeper-Rig.blend) | [fbx](05-TeaKeeper/Villager05-TeaKeeper-Rig.fbx) | [glb](05-TeaKeeper/Villager05-TeaKeeper-Rig.glb) | [사선](05-TeaKeeper/Angle.png) |
| 06-Postman | [blend](06-Postman/Villager06-Postman-Rig.blend) | [fbx](06-Postman/Villager06-Postman-Rig.fbx) | [glb](06-Postman/Villager06-Postman-Rig.glb) | [사선](06-Postman/Angle.png) |
| 07-Weaver | [blend](07-Weaver/Villager07-Weaver-Rig.blend) | [fbx](07-Weaver/Villager07-Weaver-Rig.fbx) | [glb](07-Weaver/Villager07-Weaver-Rig.glb) | [사선](07-Weaver/Angle.png) |
| 08-CarrotBoy | [blend](08-CarrotBoy/Villager08-CarrotBoy-Rig.blend) | [fbx](08-CarrotBoy/Villager08-CarrotBoy-Rig.fbx) | [glb](08-CarrotBoy/Villager08-CarrotBoy-Rig.glb) | [사선](08-CarrotBoy/Angle.png) |
| 09-MarmotGirl | [blend](09-MarmotGirl/Villager09-MarmotGirl-Rig.blend) | [fbx](09-MarmotGirl/Villager09-MarmotGirl-Rig.fbx) | [glb](09-MarmotGirl/Villager09-MarmotGirl-Rig.glb) | [사선](09-MarmotGirl/Angle.png) |
| 10-Musician | [blend](10-Musician/Villager10-Musician-Rig.blend) | [fbx](10-Musician/Villager10-Musician-Rig.fbx) | [glb](10-Musician/Villager10-Musician-Rig.glb) | [사선](10-Musician/Angle.png) |

## 재생과 편집

Blender에서 24fps로 1–144프레임을 재생한다. FBX에는 전체 시퀀스가 들어 있다. GLB의 00_All은 전체 표정이며 개별 클립은 무표정에서 0.25초 동안 목표 표정으로 전환된다.

| 표정 | 프레임 | 대표 프레임 | GLB |
| --- | --- | --- | --- |
| 무표정 | 1–24 | 7 | 01_Neutral |
| 의심 | 25–48 | 31 | 02_Suspicious |
| 놀람 | 49–72 | 55 | 03_Surprised |
| 분노 | 73–96 | 79 | 04_Angry |
| 고함 | 97–120 | 103 | 05_Shout |
| 체념 | 121–144 | 127 | 06_Resigned |

Expressions의 Shape Keys에서 모든 값을 0으로 두면 무표정이다. Blink는 눈 감기 전용이다. 표정을 섞을 때 가중치 합계를 1 이하로 유지하고 Angry와 Shout은 Flush에도 같은 값으로 지정한다. 홍조는 주민별 피부에 맞춘 HeatRamp.png를 쓴다. 몸의 HalfGrip과 Fist는 기존과 같다. GLB를 Blender로 다시 불러오면 실제 표정 메시 이름은 ExpressionMesh와 BlushMesh일 수 있다.

## 재생성 및 검사

프로젝트 루트에서 실행한다. build.py는 기존 전신 리그에서 이 폴더의 캐릭터 파일과 개별 렌더를 다시 만든다. 전체 비교 이미지는 별도다. 명령 뒤에 -- 4 10을 추가하면 4번과 10번만 처리한다.

    blender -b --factory-startup --python-exit-code 1 -P Models/Villagers-Expressions/build.py
    blender -b --factory-startup --python-exit-code 1 -P Models/Villagers-Expressions/verify.py

Blender 5.3에서 뼈 수, 손 키, 얼굴 리그 연결, 대표 프레임의 표정과 홍조 값을 검사한다. GLB는 개별 클립과 전체 클립의 가중치도 읽는다. Unity 연결과 전신 동작은 포함하지 않는다.
