# 주민 10명 전신 리그

[관절 테스트 모음](Lineup.png) · [정적 원본](../Villagers/README.md)

VillagerRig의 뼈 22개는 목장 주인 RancherRig와 이름 및 부모 관계가 같다. 체형별로 뼈 길이와 기본 각도가 달라 기존 동작을 옮길 때 손발 위치와 옷단을 확인한다. 모두 1m 기준 빈손 A포즈로 열린다. Blender에서 오버레이를 켜면 뼈가 보인다. Pose Mode에서 관절을 회전하고 메시의 Shape Keys에서 HalfGrip 또는 Fist 하나만 0~1로 조절한다. 두 키 모두 양손에 적용된다.

| 주민 | 편집용 | FBX | GLB | 관절 테스트 |
| --- | --- | --- | --- | --- |
| 01-Baker | [blend](01-Baker/Villager01-Baker-Rig.blend) | [fbx](01-Baker/Villager01-Baker-Rig.fbx) | [glb](01-Baker/Villager01-Baker-Rig.glb) | [정면](01-Baker/Bend0.png) · [사선](01-Baker/Bend1.png) |
| 02-Shopkeeper | [blend](02-Shopkeeper/Villager02-Shopkeeper-Rig.blend) | [fbx](02-Shopkeeper/Villager02-Shopkeeper-Rig.fbx) | [glb](02-Shopkeeper/Villager02-Shopkeeper-Rig.glb) | [정면](02-Shopkeeper/Bend0.png) · [사선](02-Shopkeeper/Bend1.png) |
| 03-Herbalist | [blend](03-Herbalist/Villager03-Herbalist-Rig.blend) | [fbx](03-Herbalist/Villager03-Herbalist-Rig.fbx) | [glb](03-Herbalist/Villager03-Herbalist-Rig.glb) | [정면](03-Herbalist/Bend0.png) · [사선](03-Herbalist/Bend1.png) |
| 04-Carpenter | [blend](04-Carpenter/Villager04-Carpenter-Rig.blend) | [fbx](04-Carpenter/Villager04-Carpenter-Rig.fbx) | [glb](04-Carpenter/Villager04-Carpenter-Rig.glb) | [정면](04-Carpenter/Bend0.png) · [사선](04-Carpenter/Bend1.png) |
| 05-TeaKeeper | [blend](05-TeaKeeper/Villager05-TeaKeeper-Rig.blend) | [fbx](05-TeaKeeper/Villager05-TeaKeeper-Rig.fbx) | [glb](05-TeaKeeper/Villager05-TeaKeeper-Rig.glb) | [정면](05-TeaKeeper/Bend0.png) · [사선](05-TeaKeeper/Bend1.png) |
| 06-Postman | [blend](06-Postman/Villager06-Postman-Rig.blend) | [fbx](06-Postman/Villager06-Postman-Rig.fbx) | [glb](06-Postman/Villager06-Postman-Rig.glb) | [정면](06-Postman/Bend0.png) · [사선](06-Postman/Bend1.png) |
| 07-Weaver | [blend](07-Weaver/Villager07-Weaver-Rig.blend) | [fbx](07-Weaver/Villager07-Weaver-Rig.fbx) | [glb](07-Weaver/Villager07-Weaver-Rig.glb) | [정면](07-Weaver/Bend0.png) · [사선](07-Weaver/Bend1.png) |
| 08-CarrotBoy | [blend](08-CarrotBoy/Villager08-CarrotBoy-Rig.blend) | [fbx](08-CarrotBoy/Villager08-CarrotBoy-Rig.fbx) | [glb](08-CarrotBoy/Villager08-CarrotBoy-Rig.glb) | [정면](08-CarrotBoy/Bend0.png) · [사선](08-CarrotBoy/Bend1.png) |
| 09-MarmotGirl | [blend](09-MarmotGirl/Villager09-MarmotGirl-Rig.blend) | [fbx](09-MarmotGirl/Villager09-MarmotGirl-Rig.fbx) | [glb](09-MarmotGirl/Villager09-MarmotGirl-Rig.glb) | [정면](09-MarmotGirl/Bend0.png) · [사선](09-MarmotGirl/Bend1.png) |
| 10-Musician | [blend](10-Musician/Villager10-Musician-Rig.blend) | [fbx](10-Musician/Villager10-Musician-Rig.fbx) | [glb](10-Musician/Villager10-Musician-Rig.glb) | [정면](10-Musician/Bend0.png) · [사선](10-Musician/Bend1.png) |

Blender 5.3에서 세 형식을 다시 열어 부모 관계, 정점당 최대 4개 가중치와 합계, 양팔·다리 관절 변형 및 손 키를 검사했다. FBX용 금속성·거칠기 맵은 정적 원본 폴더에 있다. 테스트 자세는 렌더에만 적용했다. 얼굴 표정, 손가락별 뼈, 의상 물리, 애니메이션과 Unity 연결은 포함하지 않는다.

프로젝트 루트에서 Blender 5.3으로 아래 명령을 실행한다. build.py는 기존 리그와 개별 테스트 이미지를 덮어쓴다. 특정 주민만 다시 만들 때는 명령 끝에 -- 3 6처럼 번호를 붙인다.

    blender -b --factory-startup --python-exit-code 1 -P Models/Villagers-Rig/build.py
    blender -b --factory-startup --python-exit-code 1 -P Models/Villagers-Rig/verify.py
