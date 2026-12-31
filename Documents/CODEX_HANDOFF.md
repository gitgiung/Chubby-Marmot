# 배부른 마멋 | 캐릭터와 플레이 인수인계

## 먼저 읽기 — 2026-12-31, main 기준 d393f9c

**사용자 지정 원칙 — 별도 지시가 없으면 [SampleScene](../Assets/Scenes/SampleScene.unity)에서 작업한다.** 현재 빌드 설정에서 활성화된 유일한 씬도 SampleScene이다. [BuildingTest](../Assets/Scenes/BuildingTest.unity)는 이번 인수인계에서 마을 배치와 박치기 상호작용을 확인한 기준 씬이다. 두 씬의 배치가 다르므로 SampleScene에서 작업할 때 필요한 대상과 참조가 있는지 먼저 확인한다.

**나무 관련 작업은 사용자 요청으로 보류한다.** 팀원 작업을 병합한 뒤 고사목과 일반 나무의 충돌, 흔들림·낙엽 동기화, 회전을 다시 확인한다. 병합으로 해결될 가능성이 있으며 아직 해결 여부는 확인하지 않았다.

Unity 6000.7.1f1, URP 17.7.0, Input System 6.7.0. 박치기 애니메이션과 기존 멀티 검증은 `d393f9c`까지의 기록이다. **이번 폭식 NPC와 수업은 그 이후의 미커밋 작업이다. 사용자가 폭식 2인 검증을 나중으로 미뤘다. 재개 요청 전에는 실행하지 않는다.** 작업 전 `git status -sb`와 `git log -1 --oneline`을 확인하고 아래 Unity 빌드·테스트 원칙을 따른다.

### 폭식 수업 — SampleScene에서 이어갈 작업

1. [SampleScene](../Assets/Scenes/SampleScene.unity)의 박치기 스승 오른쪽에 [GluttonyTrainer](../Assets/Gluttony/GluttonyTrainer.prefab)를 배치했다. 위치는 `(3.25, 0, -1.6)`, Y 회전은 180°다. 씬 인스턴스의 `player`는 Marmot08이다. BuildingTest에는 배치하지 않았다.
2. 시작 지점의 바게트를 먼저 먹으면 음식은 소모되고 체중은 0으로 유지되며 수업 안내가 나온다. 지면에서 식사·탑승·다른 수업 중이 아닐 때 식탁 중심 2.1m 안에 들어가면 [9초 영상](../Assets/StreamingAssets/GluttonyLesson.mp4)이 자동 재생된다. 중단 시 입력이 복구되고 범위를 벗어났다가 돌아오면 다시 시작한다.
3. 정상 종료 시 [GluttonyLesson](../Assets/Gluttony/GluttonyLesson.cs)이 `HasGluttony`를 켜고 `Hungry`를 `Satisfied`로 교체한다. 이때 마멋은 그대로다. 식탁 앞 `(3.25, 0, -2.88)`으로 옮긴 기존 쿠키를 E로 줍고 Enter나 좌클릭으로 먹으면 살이 찐다. 식탁 위 음식은 장식이다. 네트워크 음식은 고유 이름을 가진 기존 6개를 유지했다.
4. [MarmotMovement.GainWeight](../Assets/Marmot08/MarmotMovement.cs)는 스승이 등록된 씬에서만 습득 여부를 검사한다. 감량은 수업을 초기화하지 않는다. 씬을 다시 시작하면 초기화되며 영구 저장은 없다. [MarmotLesson](../Assets/Script/MarmotLesson.cs)은 박치기와 폭식의 접근 판정·입력 잠금·영상 재생·오류 복구를 공유한다. [MarmotHeadbutt](../Assets/Script/MarmotHeadbutt.cs)도 수업 중 공격을 막는다.

#### 모델과 영상 수정

- **미해결 — 비만 모델 뒤쪽 민소매 밑단과 피부 경계 보정.** [사용자 제공 후면 이미지](../References/NPC-Concepts/GluttonyTrainer-Back-Hem.png)에서 화면 왼쪽 허리의 흰색 옷 주름이 등 중앙으로 갈수록 살색에 섞여 사라진다. V4의 겨드랑이 보정과 별개로 남은 작업이다. 메시와 텍스처를 함께 확인해 말려 올라간 옷단의 두께와 주름이 등 뒤까지 자연스럽게 이어지고 피부와 구분되도록 수정한다. 팔을 들었을 때와 배를 두드릴 때 후면·양쪽 사선에서 확인한다.
- **편집 기준은 Blender 5.3.1의 [Feast-v4.blend](../Models/GluttonyTrainer/Feast-v4.blend)** 다. [전체 영상](../Models/GluttonyTrainer/Feast-v4.mp4)은 768×432, 24fps, 216프레임, 무음이다. [측면 영상](../Models/GluttonyTrainer/Feast-v4-side.mp4)은 팔 확인용으로 화분을 숨긴 145~216프레임이다. [컨셉](../References/NPC-Concepts/GluttonyTrainer-Concept.png)과 [두 체형의 A포즈](../References/Villagers-APose/12-GluttonyTrainer/)도 보관한다.
- 사용자가 요청한 흩어진 빵·쿠키 배치와 원본 비만 체형을 유지한다. 마른 모델과 비만 모델은 정점 구성이 달라 `Obese`로 부풀다가 값 0.86 이상에서 원본 기반 비만 메시로 교체한다. 144→145프레임을 천천히 보면 전환이 보인다. V3에서는 눈앞 구체를 얼굴 표면에 맞춘 눈꺼풀로 교체하고 손목을 보정했다. V4에서는 양팔을 손목까지 연속된 메시로 만들고 겨드랑이의 피부 조각을 셔츠 주름으로 교체했다. 수정 후 146·156·172프레임과 172·184·196프레임의 배 두드리기를 측면에서도 확인한다.
- Unity 월드에는 수업 전후의 **정적 모델 2개**를 사용한다. Blender에서 수정한 뒤 [export_lesson.py](../Models/GluttonyTrainer/export_lesson.py)를 실행하면 1·216프레임에서 `Assets/Gluttony/Hungry.fbx`, `Satisfied.fbx`, `Feast.png`를 다시 만든다. 재임포트 후 [Feast.mat](../Assets/Gluttony/Feast.mat)와 프리팹 양쪽 메시 참조를 확인한다. 영상은 별도로 렌더링해 `Assets/StreamingAssets/GluttonyLesson.mp4`에 복사한다. 인수인계 시점에는 V4 영상과 해시가 같다. 이전 버전 생성 스크립트는 해당 단계의 파일을 덮어쓰므로 V4 직접 수정본을 먼저 보존한다.

#### 검증 결과와 보류 사항

- Unity 에디터 싱글 플레이에서 바게트 섭취 후 체중 0, 영상 5프레임에서 중단 후 재접근·완주, NPC 교체, 쿠키 선택 및 섭취 후 체중 1, 체중을 0으로 직접 재설정한 뒤 수업 재발동 방지, 이어서 박치기 습득까지 통과했다. 위치와 섭취 시작은 임시 검사 코드로 제어했다. 이번 검사에서 캣 휠로 직접 감량하지는 않았다. 임시 검사 코드는 제거했고 로컬 기록은 `Temp/FeastValidation.txt`에 있다.
- Windows 로컬 페어용 별도 빌드 `Builds/GluttonyCheck/Builds/LocalPair/Marmot.exe`는 오류 0·경고 1로 성공했다. **두 플레이어를 실행하지 않았다.** 이전 날짜의 2인 통과 기록은 폭식 수업을 포함하지 않는다. 루트 [Test-PairFood.ps1](../Test-PairFood.ps1)은 `Builds/LocalPair`를 사용하므로 재개 시 최신 빌드 경로부터 확인한다.
- [PairFood](../Assets/Marmot08/PairFood.cs)는 음식을 먹은 로컬 플레이어만 체중 증가를 판정하고 상대는 [MarmotPose](../Assets/Marmot08/MarmotPose.cs)의 체중을 반영한다. [PairFoodCheck](../Assets/Marmot08/PairFoodCheck.cs)는 영상 없는 자동 검사를 위해 습득 상태로 시작한다. 재개 시 자동 검사와 별개로 한쪽만 수업을 마친 상태에서 양쪽의 입력·NPC 표시·음식 전달·섭취자 체중 동기화와 캣 휠 감량을 확인한다.
- 커밋 전 새 `Assets/Gluttony/`, `Assets/Script/MarmotLesson.cs`, 수업 MP4와 각 Unity `.meta` 누락에 주의한다. `Models/GluttonyTrainer/`와 새 레퍼런스도 미추적 상태다. `.blend1`은 백업이다. TextMesh Pro 폰트와 ProjectSettings의 변경은 폭식 기능과 구분해 diff를 확인한다.

### 박치기 습득과 사용

- BuildingTest와 SampleScene 모두 [HeadbuttTrainer](../Assets/Headbutt/HeadbuttTrainer.prefab)의 `player`가 해당 씬의 마멋에 연결돼 있다. [HeadbuttLesson](../Assets/Headbutt/HeadbuttLesson.cs)은 반경 1.8m 안에서 활성 플레이어가 지면에 있고 식사·탑승·수업 중이 아니면 [영상](../Assets/StreamingAssets/HeadbuttLesson.mp4)을 자동 재생한다. 2인에서는 각자 시청하며 상대 시뮬레이션은 계속된다.
- 영상이 정상 종료되면 `MarmotMovement.HasHeadbutt`가 true가 된다. 스승 앞의 돌이 잔해로 바뀌고 스승은 Train 첫 프레임에 멈춘다. 이 전환은 수업 연출이다. 기술 영구 저장은 미구현이다.
- [BreakableWall.Install](../Assets/Script/BreakableWall.cs)이 씬 로드 시 활성 마멋에 [MarmotHeadbutt](../Assets/Script/MarmotHeadbutt.cs)를 자동으로 붙인다. 씬 이름이나 파괴 가능한 벽의 존재 여부와 무관하다. 프리팹에 컴포넌트가 없어도 플레이 중에는 동작한다.
- **수업을 마친 뒤 지면에서 빈손으로 마우스 좌클릭 또는 게임패드 서쪽 버튼을 누르면 박치기한다.** [Player/Attack](../Assets/InputSystem_Actions.inputactions)을 먹기와 공유한다. 음식을 들었거나 먹는 중이면 박치기는 발동하지 않는다. 카메라가 마우스를 다시 잡는 첫 클릭도 제외한다.
- 0.12초 동안 전방으로 최대 0.35m 돌진한 뒤 타격하고 0.12초 동안 복귀한다. 재사용 대기시간은 발동 시점부터 0.6초다. 돌진 전 반경 0.10m의 구를 전방으로 쏴 장애물까지의 거리에 맞춰 돌진을 줄인다. 접촉 시 몸 중심보다 0.025m 낮고 전방 0.24m인 지점에서 반경 0.115m 안의 첫 `BreakableWall` 하나를 타격한다. 해당 대상이 없으면 일반 나무와 밀밭 반응을 검사한다.

### BuildingTest의 박치기 대상과 2인 동작

| 대상 | 반응과 구현 위치 |
| --- | --- |
| 마을 벽과 상자 | [VillageImport](../Assets/Resource/Building/Editor/VillageImport.cs)의 `BreakableWallImport`가 모델 임포트 시 컴포넌트를 붙인다. 개구멍 벽(`Wall_DogHole`)은 3회, 파괴 가능한 상자(`Crate_Breakable`, 씬에 37개)는 2회에 부서진다. 상자는 첫 타격에 파손된 모습으로 바뀐다. |
| 강가의 고사목 | [FellableTree](../Assets/Script/FellableTree.cs)는 유효 타격 1·2회에 밑동 균열을 바꾸고 3회째에 나무를 쓰러뜨린다. 아래 검사에서 기본 설정의 `Standing` 충돌체가 타격을 막았다. |
| 일반 지형 나무 | [TreeShake](../Assets/Script/TreeShake.cs)가 나무를 흔들고 잎을 떨어뜨린다. 타격한 플레이어 화면에서만 보인다. |
| 밀밭 2곳 | [WheatField](../Assets/Script/WheatField.cs)가 타격 지점 주변의 밀을 베고 짚을 날린다. 아래 SampleScene의 밀알 18개 수집과는 별개다. |

2인에서는 벽·상자·고사목의 누적 타격 수(`Wall.Hits.1`)와 밀을 벤 위치(`Wheat.Cut.1`)를 공유한다. 호스트는 나중에 들어온 플레이어에게도 기존 상태를 보낸다.

### 12월 31일 추가 — 박치기 애니메이션

- [Headbutt.anim](../Assets/Marmot08/Headbutt.anim)은 Unity에서 편집하는 50fps, 0.42초짜리 단발 클립이다. [기본 속도](../Models/Himalayan08-Rig-v4/Headbutt.gif)와 [1/3 속도](../Models/Himalayan08-Rig-v4/Headbutt-Slow.gif) 미리보기는 Unity 메시와 클립을 이용해 돌진 거리를 재현한 것이다.
- [Marmot08.controller](../Assets/Marmot08/Marmot08.controller)의 `Base Layer.Headbutt`를 `MarmotMovement.PlayHeadbutt`에서 재생한다. 엎드리기·포복·복귀 중에는 낮은 자세와 충돌체를 유지하고 기존 돌진 판정만 적용한다. 위치 이동은 MarmotHeadbutt가 담당한다. 처음 0.035초는 몸을 낮추고 0.12초에 타격한 뒤 0.24초까지 원위치로 돌아온다. 뒷발과 꼬리가 뒤따라 안정되며 이동 입력에 맞춰 Idle, Walk, Run으로 전환한다.
- Unity 에디터에서 SampleScene을 미리보기로 열고 실제 `PlayHeadbutt`를 호출했다. 대기·걷기·달리기에서 0.12초 타격 자세와 각 상태로의 복귀, 클립 자체 이동량 0, 포복 자세 유지를 확인했다. 컴파일 오류는 없었다.
- [MarmotPose](../Assets/Marmot08/MarmotPose.cs)는 실제 위치와 함께 박치기 방향·거리와 진행 비율을 전달한다. [LocalMarmotPair](../Assets/Marmot08/LocalMarmotPair.cs)는 돌진분을 제외하고 위치를 보간한 뒤 상대의 애니메이션 시점에 맞춰 돌진분을 더한다. 수평 돌진 중 바닥 접촉이 다음 프레임의 절벽 미끄러짐으로 이어지지 않도록 처리했다.
- Windows SampleScene 검사 빌드에서 호스트·게스트가 수업을 각각 끝낸 뒤 Input System 좌클릭으로 번갈아 타격했다. 원본 씬에 파괴 대상이 없어 검사 중에만 BuildingTest의 상자 모델을 생성했다. 상자 앞면 기준 설정 거리 1.14m, 0.90m, 0.73m에서는 빗나갔고 0.62m에서는 첫 타격에 손상, 두 번째에 파괴됐다. 양쪽 상태와 카메라 렌더를 확인했다. 최대 전진 거리의 화면 간 차이는 첫 타격 약 1.0mm, 두 번째 약 1.2mm였다. 같은 PC의 2프로세스 측정이며 Steam 실기나 지연 환경은 미검증이다.

- 검사 전용 상자와 스크립트를 제거한 Windows LocalPair 일반 빌드도 성공했다. 수업용 돌 2개의 충돌 메시 사전 처리 경고 1건이 남았다. Test-LocalPair.ps1에서 양쪽 12개 이동 상태를 확인했고 Test-PairFood.ps1의 밀알, 음식 6종, 캣 휠, 재접속 검사도 통과했다.

### 12월 31일 — 벽·나무·밀밭 로컬 2인 검사

같은 PC에서 Windows 호스트와 게스트를 실행했다. SampleScene 검사 빌드에만 BuildingTest의 대상들을 임시 배치하고, 양쪽 모두 수업을 마친 뒤 Input System 좌클릭으로 번갈아 공격했다. 양쪽 카메라 화면과 런타임 상태를 비교했다. 검사 전용 스크립트와 리소스는 프로젝트에서 제거했다. 원본 씬과 게임 코드는 이 검사에서 변경하지 않았다.

| 대상 | 양쪽에서 확인한 결과 |
| --- | --- |
| 개구멍 벽 | 누적 타격 수가 양쪽 모두 1 → 2 → 3으로 일치했다. 세 번째에 벽이 무너지고 파괴 구간의 활성 메시 충돌체가 10개에서 0개로 줄었다. |
| 밀밭 | `35_WheatField_DogHole`의 서로 다른 두 지점을 한 번씩 쳤다. 남은 그루터기가 양쪽 모두 누적 38개 → 76개였고 좌표 합계가 일치했다. 양쪽에서 밀짚이 날렸다. |
| 고사목 기본 설정 | 정면과 측면 모두 타격 수가 0에 머물렀다. 통행을 막는 `Standing` 충돌체가 돌진을 먼저 막아 밑동이 타격 범위에 들어오지 않았다. |
| 고사목 원인 확인용 비교 검사 | 검사 중에만 `Standing` 충돌체를 껐다. 양쪽 모두 첫 번째와 두 번째 균열이 순서대로 나타났고 세 번째 타격 후 나무가 쓰러지며 `Fallen` 다리 바닥 충돌체가 활성화됐다. 기본 설정에서의 통과로 간주하지 않는다. |
| 일반 지형 나무 | 포플러를 호스트와 게스트가 각각 쳤다. 상대 마멋의 박치기 자세는 보였지만 흔들림과 낙엽은 공격자에게만 나타났다. 공격자 화면에서 나무가 일시적으로 옆으로 누워 보이는 현상도 관찰했다. |

**병합 후 재검증할 때** 고사목의 통행 차단을 유지한 상태에서 밑동 타격과 다리 전환을 확인한다. 일반 나무는 양쪽 화면에서 흔들림, 낙엽, 원래 방향으로의 복귀를 비교한다. 충돌 수정 여부와 효과 동기화 여부는 따로 기록한다.

### 다음 검증

- SampleScene에서 음식을 들었을 때 먹기와 카메라 복귀 클릭을 구분해 확인한다. 월드 대상에 대한 2인 동시 타격, 재접속 후 파괴·수확 상태, Steam 두 PC 실기는 미검증이다.
- 다음 검증에서 영상 중 입력 제한과 종료 후 조작 복귀, 재진입 시 중복 방지, 실패 후 범위 밖으로 나갔다 돌아왔을 때 재시도, 2인 중 한 명만 시청하는 경우를 확인한다. 재생 대기 제한은 최초 15초, 프레임 갱신 후 10초다. 기존 자동 검사 통과 기록은 이 수업을 보증하지 않는다.

### 작업별 진입점과 남은 연결

| 작업 | 현재 구현과 확인할 곳 |
| --- | --- |
| 캐릭터 | [MarmotMovement](../Assets/Marmot08/MarmotMovement.cs)에서 이동, 기립, C 포복, 사다리, 섭취, 체형, 탑승 상태를 처리한다. [MarmotCamera](../Assets/Marmot08/MarmotCamera.cs)는 시점과 커서를 담당한다. Attack 입력을 수정할 때는 MarmotHeadbutt의 발동 조건도 함께 확인한다. |
| 음식과 절도 | [FoodCarry](../Assets/Marmot08/FoodCarry.cs)와 [PairFood](../Assets/Marmot08/PairFood.cs)의 획득 성공 경로를 구분한다. [RancherChase.TryProvoke](../Assets/Rancher04/RancherChase.cs)는 호출처가 없다. 추격을 연결할 때 목격 범위와 차폐, 내려놓은 음식 재획득, 다른 플레이어의 전달을 구분할 규칙이 필요하다. 아이 2명은 인사만 한다. |
| 월드 | [VillageImport](../Assets/Resource/Building/Editor/VillageImport.cs), [PhysicsDoor](../Assets/Script/PhysicsDoor.cs), [Ladder](../Assets/Script/Ladder.cs)를 참고한다. 마을 리소스 제작과 빌드 씬 전체 배치 검증은 별개다. NPC와 물리 문은 2인 동기화 범위 밖이다. |
| 2인 | [LocalMarmotPair](../Assets/Marmot08/LocalMarmotPair.cs), [MarmotPose](../Assets/Marmot08/MarmotPose.cs), PairFood, SteamPairLobby와 SteamPairTransport가 진입점이다. 자세·장식과 공유 물건의 소유권을 구분한다. [Steam 테스트 절차](SteamPair.md)는 같은 빌드의 두 PC에서 확인한다. |
| 성장과 보상 | 밀알 18개와 무료 장식 28종이 있다. 포만도, 가격, 구매, 영구 저장, 승패 조건은 미확정이다. 아래 밀알 소유권과 게스트 재접속 규칙을 보존한다. |

후속 후보는 Steam 두 PC에서 박치기 재생 검증, 절도 목격과 추격, 도주 결과와 보상이다. 팀이 확정한 일정은 아니다. 이동 변경 시 [Test-LocalPair.ps1](../Test-LocalPair.ps1), 음식·밀알·운동 변경 시 [Test-PairFood.ps1](../Test-PairFood.ps1)을 참고한다. 새 검증 결과에는 씬과 빌드 기준, 싱글, 로컬 2인, Steam 실기 중 확인한 범위를 기록한다.

## Unity 빌드·테스트 원칙 (사용자 지정)

기존 `Library`와 셰이더 캐시를 재사용할 수 있도록 원본 프로젝트에서 작업한다. 빌드 전에 이 프로젝트가 Unity에 열려 있는지 확인한다.

- **열려 있으면** 현재 에디터에서 직접 빌드하고 테스트한다. 같은 프로젝트에 배치 모드 에디터를 추가로 실행하지 않는다.
- **닫혀 있으면** 원본 프로젝트 경로를 `-projectPath`로 지정해 배치 모드로 빌드하고 테스트한다.
- **임시 사본은** 원본 에셋이나 설정을 손상시킬 위험이 큰 작업에만 사용한다. 에디터가 열려 있다는 이유만으로 사본을 만들지 않는다. 새 사본에서는 리소스 임포트와 셰이더 컴파일에 시간이 오래 걸릴 수 있다.

## 2026-12-30 현재 상태와 이어갈 작업

[SampleScene](../Assets/Scenes/SampleScene.unity)이 빌드 설정에서 활성화된 유일한 씬이다. 12월 29일 장식(`127b0d6`)과 밀 알(`3551387`) 커밋을 씬, 리소스, 스크립트와 대조했다. 아래 날짜별 기록의 미구현 표시와 체크리스트는 작성 당시 기준이다.

### 밀 알

- 시작 지점 주변에 18알이 있다. 마멋이 바닥 기준점에서 0.48m 안에 들어가면 버튼 없이 한 알당 1개를 얻는다. 음식을 든 상태에서도 획득할 수 있고 캣 휠 탑승 중에는 획득하지 않는다. 오른쪽 위에는 내 보유량만 표시한다. 여러 알을 연달아 얻어도 각 알이 따로 카운터로 날아가도록 수정했다.
- [WheatSeeds](../Assets/Marmot08/WheatSeeds.cs)가 씬의 `Wheat Seeds` 아래에 [Kernel.fbx, Amber.mat, Grain.png](../Assets/Marmot08/Resources/Wheat/)를 이용해 밀 알과 HUD를 만든다. [Blender 원본](../Models/Wheat/Wheat.blend)과 [생성 스크립트](../Models/Wheat/build.py)가 있다. 재생성하면 원본, FBX, 아이콘을 덮어쓴다. 재질은 장식의 Dyes와 Finish를 참조한다.
- 배치는 `points`의 로컬 X·Z 좌표로 정한다. 배열 순서가 양쪽의 공통 ID다. 현재 1~32개를 지원한다. 수량이나 순서를 바꾸면 양쪽 빌드와 [검사 코드](../Assets/Marmot08/PairFoodCheck.cs)의 배치 가정을 함께 갱신한다.
- 싱글은 [MarmotMovement](../Assets/Marmot08/MarmotMovement.cs), 2인은 호스트의 [PairFood](../Assets/Marmot08/PairFood.cs)가 판정한다. 같은 틱에 두 마멋이 닿으면 가까운 쪽이 얻고 동거리면 호스트가 얻는다. 한쪽이 얻은 밀 알은 양쪽 화면에서 사라진다. `Wheat.State.1`으로 전체 획득 상태와 게스트 소유분을 보낸다. 게스트 퇴장 시 게스트 몫만 다시 생성한다. 재접속한 게스트는 0개부터 시작한다.
- 보유량은 `MarmotMovement.SeedCount`로 읽는다. 씬을 다시 시작하거나 방을 초기화하면 0개가 된다. 장식 구매, 가격, 영구 저장은 아직 정해지지 않았다. 장식 전환은 무료로 유지한다.

### 장식 28종

| 부위 | 다음 / 이전 | 종류 | Unity 메시 |
| --- | --- | ---: | --- |
| [머리](../Models/Headwear/README.md) | H / Shift + H | 9 | Hats.fbx |
| [얼굴](../Models/Facewear/README.md) | F / Shift + F | 9 | Faces.fbx |
| [등](../Models/Backwear/README.md) | B / Shift + B | 10 | Backs.fbx |

세 부위는 독립적으로 순환하며 0번은 해제다. [MarmotHeadwear](../Assets/Marmot08/MarmotHeadwear.cs)가 머리·얼굴을, [MarmotBackwear](../Assets/Marmot08/MarmotBackwear.cs)가 등을 담당한다. [공용 리소스](../Assets/Marmot08/Resources/Headwear/)를 읽고 체형과 자세에 맞춰 장식을 움직인다. [MarmotPose](../Assets/Marmot08/MarmotPose.cs)가 세 번호를 전달한다. 현재 자세 메시지는 `Marmot.Pose.9`, Steam 로비 프로토콜은 `Chubby-Marmot/headbutt-1`이다. 두 PC 모두 같은 빌드를 사용한다.

### 12월 30일 검증과 실행 방법

- Unity 6000.7.1f1 프로젝트 사본에서 Windows LocalPair를 빌드했다. [Test-PairFood.ps1](../Test-PairFood.ps1)은 싱글부터 검사하고 호스트·게스트·재접속 순으로 진행한다. 싱글에서 18알 전부 획득, 두 알 동시 획득, 중복 방지와 초기화를 통과했다. 같은 틱의 거리 우선·동거리 판정은 두 위치를 수집 함수에 직접 전달해 검사했다.
- 실제 로컬 2프로세스에서 서로 다른 밀 알의 소유권과 숨김, 게스트 퇴장 시 복원, 재접속 시 호스트 소유분 유지와 게스트 0개를 확인했다. 음식 6종의 획득·전달·섭취 및 바게트와 쿠키 섭취 후 캣 휠 감량 검사도 통과했다.
- 이 PC에서 `Builds/LocalPair/Marmot.exe`를 직접 열면 싱글, [Play-LocalPair.cmd](../Play-LocalPair.cmd)를 실행하면 2인이다. 빌드는 Git에서 제외된다. 다른 PC에서는 Unity의 Tools → Marmot → Build Local Pair (Windows)로 다시 빌드한다.
- 그래픽을 켠 800×500 싱글 자동 검사도 통과했다. 다음에는 HUD로 날아가는 두 아이콘과 장식 조합을 화면에서 직접 확인하고 실제 Steam 두 PC에서 같은 밀 알을 향해 이동해 본다. 이번 검사에는 실기 Steam 통신과 화면 육안 검토가 포함되지 않았다.

## 비만 마멋과 캣 휠

- SampleScene에서는 먼저 박치기 스승 오른쪽의 식탁(3.25, 0, -1.6)에 2.1m 이내로 접근한다. [폭식 수업](../Assets/Gluttony/GluttonyLesson.cs) 영상이 정상 종료되면 해당 플레이어가 폭식을 습득하고 NPC가 비만 모습으로 바뀐다. 식탁 앞 쿠키로 바로 시험할 수 있다. 수업 전에도 인간 음식은 소모되지만 살이 찌지 않는다. 감량해도 습득 상태는 유지되고 씬을 다시 시작하면 초기화된다.
- 박치기와 폭식은 [MarmotLesson](../Assets/Script/MarmotLesson.cs)의 영상 재생과 입력 잠금을 공유한다. 영상 중단 후에는 범위 밖으로 나갔다가 다시 접근한다. 2인 음식 자동 검사는 영상 없이 습득한 상태로 시작한다. 실제 두 플레이어의 독립적인 수업 진행은 별도 검증이 필요하다.

- 비만 상태에서는 걷기·기어가기·사다리 속도와 점프 높이가 절반으로 줄고 질주가 잠긴다. SampleScene에서 보행은 1.1m/s, 점프 높이는 0.35m다. 캣 휠의 자동 달리기는 유지하며 감량을 마치고 하차하면 원래 이동 능력이 돌아온다.

- SampleScene에서 쿠키나 바게트를 E로 줍고 Enter 또는 마우스 왼쪽 버튼으로 먹는다. 폭식을 습득한 뒤에는 식사가 끝나면 약 0.5초 동안 살이 찐다. 새 인간 음식은 FoodPickup의 Human Food를 켠다.
- 시작 지점 오른쪽, 황금 사과 옆 캣 휠 앞에서 빈손으로 땅에 서서 E 또는 게임패드 북쪽 버튼을 누른다. 자동으로 탑승해 걷고 달리며 감량한 뒤 약 12.5초 만에 내려온다. [탑승 직후](../Models/CatWheel/Unity-Before.png)와 [감량 완료](../Models/CatWheel/Unity-After.png)는 Windows 플레이어에서 촬영했다.
- [마멋 메시](../Assets/Marmot08/Marmot08-Sploot.asset)에 기존 포복용 셰이프 키와 Obese, Nibble을 함께 넣었다. 식사 중에도 메시를 유지한다. [캣 휠 프리팹](../Assets/CatWheel/CatWheel.prefab)은 [Blender 주행 장면](../Models/CatWheel/WheelSlim.blend)의 30fps 골격 동작과 360프레임의 위치, 회전, 감량 데이터를 사용한다. Blender 수정은 Unity에 자동 반영되지 않는다.
- 두 PC는 같은 버전으로 빌드한다. Marmot.Pose.9로 체형을 보내고 한 번에 한 명만 호스트 승인으로 탑승한다. Test-PairFood.ps1에서 호스트와 게스트의 감량 및 하차를 검사한다.

2026-12-29 · Chubby-Marmot · Unity 6000.7.1f1 · URP · Input System · Blender 5.3.1

## 2026-12-29 엎드린 채 기어가기

- [v4 Blender 원본](../Models/Himalayan08-Rig-v4/Marmot08.blend)은 이제 Crawl 1프레임에서 열린다. 30fps의 1–17프레임 제자리 루프다. 양쪽 앞발이 번갈아 바닥을 당기고 대각선 뒷발이 밀며 꼬리가 뒤따른다. [이동 미리보기](../Models/Himalayan08-Rig-v4/Marmot08-Crawl.mp4)에서만 전진을 추가했다.
- Unity의 [Crawl.anim](../Assets/Marmot08/Crawl.anim)은 Rounded를 100으로 유지한다. 이동은 MarmotMovement가 담당하며 앞발 보폭과 0.67 배율에 맞춰 초속 0.322m로 설정했다. 엎드린 상태에서 WASD나 스틱으로 이동하면 낮은 캡슐 그대로 기어가고, 멈추면 Sploot로 돌아간다. Shift와 사다리 접근은 기립을 유발하지 않는다. 공간이 있으면 C 또는 게임패드 동쪽 버튼으로 복귀할 수 있다.
- Blender에서 한 주기를 64시점으로 나눠 메시 교차를 확인했다. Unity의 17프레임에서 Blender 최근접 정점까지 최대 거리 0.18mm 이내, 시작·끝 정점 일치를 확인했다. Windows LocalPair의 Test-LocalPair.ps1에서 호스트·게스트 모두 12개 상태, 낮은 천장 아래와 열린 공간의 연속 이동, 정지 후 엎드림, 복귀와 충돌체 검사를 통과했다.

## 2026-12-29 Unity 엎드리기

- 별도 차렷 자세와 전용 보정은 폐기했다.
- SampleScene에서 빈손으로 지상에 멈춰 C 또는 게임패드 동쪽 버튼(B/○)을 누르면 엎드린다. 한 번 더 누르면 복귀한다. 엎드린 동안 자동 기립을 멈춘다. 복귀할 공간이 있으면 점프·음식 줍기가 우선한다.
- Rounded 블렌드 셰이프에 따라 CharacterController 높이를 0.56에서 0.254로 낮춘다. 씬 배율 0.67에서 약 37.5cm → 17cm다. 바닥 위치를 유지하고 반지름은 높이의 절반 이하로 제한한다. 원래 캡슐이 들어가지 않으면 기립·점프·줍기를 막고 기어서 빠져나올 수 있게 했다. Test-LocalPair.ps1에서 양쪽 모두 충돌체 축소, 낮은 천장 아래 기립 차단, 천장 제거 후 높이·반지름·중심 복구를 확인했다.
- 기존 FBX와 Avatar, 재질을 유지하고 SampleScene의 스킨 메시만 [Marmot08-Sploot.asset](../Assets/Marmot08/Marmot08-Sploot.asset)으로 교체했다. FBX 정점 위치에 맞춰 Blender의 `Sploot_Rounded`, `Sploot_Down_Corrective`, `Sploot_Up_Corrective`를 각각 Rounded, Down, Up 블렌드 셰이프로 변환했다. 중복 정점의 노멀은 같은 위치의 삼각형을 함께 계산했다. Animator의 SplootDown → Sploot → SplootUp 상태와 진행도를 기존 MarmotPose로 전송한다. 두 PC 모두 새 빌드를 사용한다.
- Unity 6000.7.1f1에서 두 클립 총 56프레임의 BakeMesh 정점과 Blender의 최근접 정점 거리는 모델 기준 최대 0.012mm였다. 꼬리의 목표 회전은 바인드 포즈에서 얻었다. 프로젝트 사본으로 Windows LocalPair 빌드 후 Test-LocalPair.ps1에서 양쪽 11개 상태와 복귀 시 Rounded 초기화를 확인했다. Test-PairFood.ps1에서도 Host와 Rejoin이 통과했다. 실제 Steam 통신과 게임패드는 미검증이다.
- Blender를 수정해도 변환한 메시와 클립은 자동 갱신되지 않는다. 아래 기록은 작업 당시 상태다.

## 2026-12-29 기립 자세 가슴 보정

기존 기립 자세는 `Rise` 31프레임에서 확인한다. [기립 가슴 확대](../Models/Himalayan08-Rig-v4/Stand-Chest.png)에서 턱 아래와 앞발 사이를 확인할 수 있다. `StandSmooth`가 기립과 복귀 중 심 병합 및 가슴·어깨 부분의 Smooth 강도를 제어한다. `Look`에서도 유지한다. 기립·살피기·복귀 123프레임에서 상체 앞부분의 메시 교차가 없었고 다른 6개 액션은 각 3개 표본 프레임의 정점 좌표가 이전과 같았다. 꼬리와 엉덩이 쪽의 기존 겹침은 별도 과제다. Unity와 내보내기 파일에는 미반영이다.

## 2026-12-29 엎드리기와 복귀

- 기존 [Marmot08.blend](../Models/Himalayan08-Rig-v4/Marmot08.blend)에 `Sploot_Down`(1–31프레임, 1초)과 `Sploot_Up`(1–25프레임, 0.8초)을 추가했다. [동작 미리보기](../Models/Himalayan08-Rig-v4/Marmot08-Sploot.mp4)는 두 동작 사이에 1초 동안 엎드린 자세를 유지한다. 파일은 기존처럼 `Sploot_Rounded`에서 열린다.
- `MarmotRig`에서 액션을 바꿔 확인한다. `Sploot_Rounded`에 전환별 `_Corrective` 셰이프 키를 더해 앞다리와 뒷발의 겹침을 해소했다. 리그의 동명 전환 속성이 각 보정 키의 값을 제어한다. 전환 양끝에서 보정량은 0이다.
- 파일을 다시 열어 두 액션의 정수 프레임 56개를 검사했다. 중복 정점을 합쳐 검사한 메시에서 인접하지 않은 삼각형의 교차가 없었다. 양끝은 `Idle` 1프레임과 `Sploot_Rounded`에 각각 0.000001m 이내로 일치했다.
- 뒤쪽 사선에서 엎드리기 직전 뒷발에 각진 음영이 보여, `Sploot_Rounded` 값이 0.00001을 넘으면 뷰포트와 렌더에서 보정 모디파이어를 켜도록 수정했다. 30프레임에서 음영이 개선됐고 기존 대기 자세에서는 보정이 꺼진다.
- 다음으로 외형과 속도를 검토하고, 정점 수가 바뀌는 음영 보정을 내보내기에서 어떻게 재현할지 시험한다. FBX·GLB·Unity에는 아직 반영하지 않았다. 아래 12월 28일 기록은 전환 제작 전 상태다.

## 2026-12-28 작업 요약

| 범위 | 오늘 반영한 내용 | 다음 확인 |
| --- | --- | --- |
| 마멋 08 | 기존 [Marmot08.blend](../Models/Himalayan08-Rig-v4/Marmot08.blend)에 엎드린 자세 2개 추가. 파일은 `Sploot_Rounded` 1프레임에서 열린다. | 아래 최종 외형 검토 후 전환 동작과 Unity 전달 방식 결정 |
| 2인 플레이 | 커밋 `dbc31eb`에 로컬 2인 이동, Steam 초대 개발 빌드, 음식 6종 동기화와 자동 검사 반영 | [Steam 두 PC 절차](SteamPair.md)로 실제 초대부터 재접속까지 확인 |
| 적용 범위 | 게임에서 쓸 수 있는 동작은 기존 Unity 자산 기준이다. 오늘 엎드린 자세는 Blender에만 있다. | 편집 원본과 FBX·GLB·게임 빌드의 상태를 구분할 것 |

## 마멋 08 엎드린 자세

**이어서 편집할 대상은 기존 v4 파일의 `Sploot_Rounded`다.** 별도 모델이나 버전 폴더를 만들지 않는다. `.blend1`은 백업이다. `MarmotRig`를 선택하고 Action Editor에서 동작을 바꾼다. 최초의 납작한 자세 `Sploot`는 비교용으로 보존한다.

| [전체](../Models/Himalayan08-Rig-v4/Sploot-angle.png) | [위에서 본 윤곽](../Models/Himalayan08-Rig-v4/Sploot-top.png) |
| --- | --- |
| ![엎드린 마멋](../Models/Himalayan08-Rig-v4/Sploot-angle.png) | ![볼과 앞다리가 이어지는 윤곽](../Models/Himalayan08-Rig-v4/Sploot-top.png) |

### 수정 경위와 유지할 모습

1. 실물 사진 두 장을 기준으로 턱·배·네 발·꼬리가 바닥에 닿게 했다. 앞발은 양옆으로 길게 뻗고 뒷발은 몸에 더 가깝게 둔다. 최초 `Sploot`에서는 네 다리와 꼬리 윗면까지 눌려 보였다.
2. `Sploot_Rounded`에서는 접지면을 평평하게 유지하고 꼬리 길이와 윗면 두께, 다리 볼륨을 복원했다. 앞다리가 날개처럼 퍼지지 않게 옆구리와 팔 사이를 좁히고, 어깨·팔꿈치부터 발목까지 둥글게 이어지도록 했다. 발목에서 살짝 좁아져 앞발이 구분된다.
3. 어깨뼈처럼 솟은 부분을 낮추고 뒤통수부터 엉덩이까지 하나의 둥근 등선을 만들었다. 사용자가 등은 괜찮다고 확인했다. 이 곡선을 유지한다.
4. 한때 볼과 앞다리 사이로 위에서 바닥이 보이도록 깊이 팠으나 사용자가 어색하다고 판단했다. **최신 기준은 표시한 선처럼 볼에서 앞다리로 부드럽게 이어지는 얕은 곡선**이다. 깊은 홈이나 얇게 늘어난 막을 다시 만들지 않는다.
5. 양쪽 어깨와 뒷발에 표시된 날카로운 접힘을 완화하고 정점 간격과 음영을 정리했다. [볼·어깨 확대](../Models/Himalayan08-Rig-v4/Sploot-detail.png)와 [뒷발 확대](../Models/Himalayan08-Rig-v4/Sploot-foot.png)는 마지막 수정본이다. 최종 외형에 대한 사용자 확인은 남아 있다.

### Blender 구성과 확인 결과

- `Himalayan08-Quadruped`의 셰이프 키는 `Basis`, `Sploot`, `Sploot_Rounded`다. 리그의 같은 이름 사용자 속성이 드라이버로 키 값을 제어한다. 두 새 액션은 각각 30fps, 1–61프레임 동안 자세를 유지한다. 엎드리거나 일어나는 전환 클립은 없다. 기존 `Lower`는 두 발 기립에서 사족으로 복귀하는 동작이다.
- 원본은 정점 11,700개, 삼각형 19,998개, 뼈 28개다. `Skin` 뒤의 Geometry Nodes 모디파이어 `Sploot_Rounded • Smooth seams`가 겹친 정점을 병합하고 커스텀 노멀과 날카로운 면·모서리 표시를 제거해 음영을 부드럽게 한다. 이 자세에서만 뷰포트·렌더에 켜지며 평가 결과는 정점 10,001개다. 원본 메시에 영구 적용하지 않는다.
- 저장 후 다시 열어 7개 액션을 전환했다. `Sploot`의 정점 좌표가 보존됐고, `Idle`, `Walk`, `Rise`, `Look`, `Lower`에서는 두 자세 키가 0이며 보정 모디파이어도 꺼진다. 완성 자세에서 턱·배·네 발·꼬리의 최저 높이가 지면에 근접하고 서로 맞닿지 않는 삼각형끼리의 교차가 없음을 확인했다. 이는 전환 전 구간이나 Unity의 검증 결과가 아니다.

## 2026-12-28 당시 체크리스트

아래 순서는 권장 진행 순서다. 입력 방식과 게임 규칙 등 미확정 사항은 구현 전에 결정한다.

### 엎드린 자세를 게임에 연결할 때

- [ ] Blender에서 위·양측면·낮은 사선과 실제 게임 카메라에 가까운 각도로 볼과 어깨의 경계, 두 앞발과 뒷발, 발톱, 꼬리 뿌리를 확인한다. 특히 반사광에서 삼각형 모양 음영과 늘어난 털결이 남는지 살핀다.
- [ ] 진입 조건과 해제 방식부터 정한다. 수동 입력, 자동 휴식, 기절 연출 중 용도는 미정이다. 기존 4초 대기 후 기립, 우클릭, 이동·점프, 음식 운반·섭취와 동시에 요청됐을 때 우선순위도 정한다.
- [x] 사족 대기에서 엎드리기와 복귀를 제작하고 중간 프레임의 메시 교차를 검사한다.
- [ ] 게임 카메라 각도에서 발의 접지와 모디파이어 전환 시 음영 변화를 확인한다.
- [ ] 내보내기 전에 정점 수가 바뀌는 보정과 셰이프 키의 호환성을 시험한다. 리그 속성·드라이버·Geometry Nodes 효과가 그대로 전달된다고 가정하지 않는다. 고정된 정점 순서로 변형과 음영을 재현하고 필요한 키 값을 클립에 기록한다. 테스트 FBX·GLB를 다시 열어 자세, 기존 5개 동작, UV와 노멀을 비교한다.
- [ ] Unity 반영 시 [현재 FBX](../Assets/Marmot08/Marmot08.fbx)의 `.meta`, Avatar, 재질, 기존 클립 참조를 유지한다. [컨트롤러](../Assets/Marmot08/Marmot08.controller)와 [이동 코드](../Assets/Marmot08/MarmotMovement.cs)를 연결하고 SampleScene에서 캐릭터 충돌 높이, 일어설 공간, 경사면, 카메라와 그림자를 확인한다. 달리기·점프·먹기·기립도 다시 검사한다.
- [ ] 2인 플레이에서 [MarmotPose](../Assets/Marmot08/MarmotPose.cs)의 상태와 진행도만으로 상대 자세가 재현되는지 확인한다. 전환 중 접속·재접속과 복귀 후 키 초기화를 시험한다. 패킷 형식이 바뀔 경우에만 호환성 및 프로토콜 변경을 검토한다.

### 멀티플레이와 기존 플레이 과제

- [ ] 두 계정과 두 PC에서 동일한 최신 빌드로 Steam 초대 수락·Join, F6 오버레이와 F7 대체 경로, 실제 인터넷 이동·음식 동기화, 게스트 F10 퇴장·재초대, 호스트 종료·방 재생성을 확인한다. 동시에 같은 음식을 집기, 전달, 마지막 한입 전후 이탈, 소비한 음식의 재접속 상태도 대조한다.
- [ ] 빌드 전 Standalone의 `STEAMWORKS_NET` 정의와 [빌드 스크립트](../Assets/Editor/MarmotPairBuild.cs)가 별도로 지정하는 `MARMOT_STEAM_PAIR`·`MARMOT_LOCAL_PAIR` 분기를 확인한다. 12월 28일 문서 갱신 중 [ProjectSettings.asset](../ProjectSettings/ProjectSettings.asset)에 해당 정의가 추가된 로컬 변경을 관찰했다. 일반 싱글·LocalPair·SteamPair를 다시 빌드해 각각의 시작 경로를 점검한다. 정식 배포 시 App ID 480 교체와 개발용 파일 제외 절차는 아래 Steam 항목을 따른다.
- [ ] 같은 종류의 음식 여러 개를 배치하기 전 고유 ID를 설계한다. NPC와 문 등 월드 물리의 동기화 범위 및 호스트 판정 기준을 정한다. 마멋이 물리 문을 밀 수 있는지 BuildingTest에서 확인한다.
- [ ] 음식 줍기 성공 시 절도 목격자 판정을 붙이고 추격을 연결한다. Play 모드에서 성인 시선·추격·포기, 아이 인사·재인사, 벽과 시야 차단, 두 플레이어 중 추격 대상 선정을 확인한다. NPC 우회 이동, 고함 음성, 의상 물리, 주민 손 소품은 미구현이다.
- [ ] 포만도 초기값·감소율·회복 시점, 섭취 취소와 잔량 저장 여부를 정한다. 싱글 재시작, 멀티 기절·부활, 인간 음식과 비만 효과, 캣 휠, 황금 사과 엔딩은 아래 기획 기록과 대조한다. 실물 게임패드와 화면에서 섭취·외곽선도 재검증한다.
- [ ] 기존 보행 개선은 보류 상태다. 주민 애니메이션을 재생성할 때는 누락된 `Models/Villagers-Expressions` 입력 원본부터 복원한다. 세부 수치와 당시 검증 범위는 아래 날짜별 기록을 유지한다.

## 2026-12-28 2인 음식 상호작용

- 오늘 저장된 LocalPair·SteamPair 로그를 다시 대조했다. 두 빌드 모두 Host와 Rejoin에 `Food passed=True`가 기록됐고, Host와 Guest·Rejoin을 합친 기록에서 최초 획득·내려놓기·소비가 각각 6건씩 대응했다. LocalPair 양쪽에는 후방 음식 미강조·요청 거부 기록도 있다. SteamPair에서도 이 검사는 로컬 전송을 사용했다. 로그 재확인 당시 빌드나 테스트를 새로 실행하지 않았다.

- 12월 28일 당시 Steam 프로토콜은 `Chubby-Marmot/food-2`였다. 줍기 배속을 상대에게 전달하므로 두 PC 모두 새 빌드로 교체한다. [두 PC 사용법](SteamPair.md)을 참고한다.
- 마멋의 로컬 -X를 기준으로 수평 좌우 60도까지 선택하고 호스트에서도 같은 조건을 확인한다. 음식을 집을 때만 음식 이동과 기립 전환을 2배로 재생한다. 빈손 기립, 이동과 먹기 클립은 원래 속도다.
- [PairFood](../Assets/Marmot08/PairFood.cs)는 6종의 고유한 초기 오브젝트 이름을 정렬해 음식 ID를 정한다. 같은 이름으로 여러 개를 놓는 경우 먼저 고유 ID를 부여해야 한다. 호스트가 소유권, 이전 상태 번호, 거리와 시야, 바닥을 확인하고 변경을 신뢰성 있는 메시지로 보낸다. 접속 시 전체 상태를 다시 보낸다.
- E로 줍거나 내려놓는다. 다른 마멋이 내려놓은 음식을 E로 집어 전달받는다. 왼쪽 클릭 또는 Enter로 먹는다. 호스트 시간에 맞춰 세 번 베어 먹고 112프레임에 소비한다. 방을 초기화할 수 있게 멀티에서는 소비한 오브젝트를 숨긴다. 싱글에서는 기존처럼 삭제한다.
- 게스트가 나가면 세 번째 한입 전 음식은 마지막 위치의 바닥으로 돌아간다. 바닥이 없으면 마지막으로 주운 위치에 놓인다. 씹는 중 이미 소비한 음식은 복원되지 않는다. 방을 나가서 새 방을 만들면 처음 배치로 돌아간다.
- [Test-PairFood.ps1](../Test-PairFood.ps1)은 한 PC에서 동시 획득 요청, 6종의 달리기·내려놓기·전달·섭취, 게스트 종료·재접속을 검사한다. `-SteamBuild`는 Steam 빌드에서 로컬 전송 경로를 실행한다. `-Graphics`는 당근 운반·섭취 화면도 남긴다. 테스트 중 위치를 옮기고 같은 사과 ID로 요청을 보낸다. 이후 조작은 가상 키보드를 쓴다. `Logs/*Pair-food-*.log`에서 확인한다. NPC와 월드 물리 동기화, 포만도는 별도 작업이다.

## 2026-12-28 Steam 친구 초대 개발 빌드

- [두 PC 실행 안내](SteamPair.md) · Unity 메뉴 **Tools → Marmot → Build Steam Pair (Windows, App 480)** · 출력 경로 `Builds/SteamPair/Marmot.exe`. 배포용 테스트 압축에는 `Marmot_BackUpThisFolder_ButDontShipItWithYourGame` 폴더를 제외한다. 일반 Play 및 기존 로컬 테스트의 시작 방법은 그대로다.
- [SteamPairLobby](../Assets/Marmot08/SteamPairLobby.cs)가 비공개 2인 로비와 초대를 관리한다. F6으로 Steam 오버레이를 열고 F7로 인게임 친구 목록을 연다. 게스트는 같은 빌드의 메뉴에서 Steam 초대를 수락하거나 Join을 누른다. F10으로 방을 나간다. 공용 App ID 480을 사용하므로 두 PC에서 게임을 먼저 실행한다. 정식 전환 시 App ID 검사, 초대 필터와 빌드 설정을 함께 변경하고 개발용 steam_appid.txt를 배포에서 제외한다.
- [SteamPairTransport](../Assets/Marmot08/SteamPairTransport.cs)는 Steamworks.NET 2025.165.0의 Steam Networking Sockets를 NGO에 연결한다. [LocalMarmotPair](../Assets/Marmot08/LocalMarmotPair.cs)는 전송 방식과 무관하게 두 마멋의 이동·회전·애니메이션과 음식 동기화를 처리한다.
- Windows 64비트 빌드와 같은 실행 파일의 로컬 2프로세스 자동 검사(양방향 동작 8종)를 통과했다. Steam 설치 후 기존 빌드에서 로그인 및 비공개 방 생성과 게스트 대기를 확인했다.
- 별도 검증 빌드에서 App ID 480, 로비 소유자·정원 2명·프로토콜, 호스트 수신 대기, F7 친구 목록, F10 퇴장과 방 재생성을 확인했다. Steam 릴레이 상태는 Current였다. 이 실행에서 오버레이는 비활성으로 보고됐고 F6은 게임 내 친구 목록을 열었다. Steam 로컬 소켓 쌍으로 ReliableSequenced와 UnreliableSequenced를 양방향 검사했다. 로컬 로그는 `Logs/steam-hostcheck.log`다. 실제 초대는 전송하지 않았다. 두 계정에서 초대 수락, 인터넷 연결과 동기화, 게스트 퇴장 후 재초대, 호스트 종료는 미검증이다.

## 2026-12-28 한 PC에서 2인 이동 테스트

- Unity의 **Tools → Marmot → Build Local Pair (Windows)** 로 SampleScene 테스트 빌드를 만든다. 빌드 폴더는 Git에서 제외된다. 프로젝트 루트의 [Play-LocalPair.cmd](../Play-LocalPair.cmd)를 실행하면 호스트(P1)와 게스트(P2)가 창 모드로 열린다. 일반 Play 및 일반 빌드는 싱글플레이를 유지한다.
- 두 창에 Connected가 뜨면 한 창에서 WASD, Shift, Space, 정지 중 우클릭을 시험한다. 상대 마멋 머리 위에 P1 또는 P2가 표시된다. Esc로 커서를 풀고 다른 창을 클릭해 역할을 바꾼다. 두 창은 백그라운드에서도 계속 실행된다. 종료할 때는 두 창을 모두 닫는다.
- [LocalMarmotPair](../Assets/Marmot08/LocalMarmotPair.cs)는 Netcode for GameObjects와 Unity Transport를 사용한다. 테스트 빌드에서만 `-marmotHost` 또는 `-marmotGuest`로 시작한다. UDP 127.0.0.1 포트 17777 전용이다. 호스트가 살아 있으면 게스트를 같은 인자로 다시 실행해 참가할 수 있다. 연결 실패 시 Builds/LocalPair의 host.log와 guest.log를 확인한다.
- 각 창이 자기 마멋의 이동을 결정하고 [MarmotPose](../Assets/Marmot08/MarmotPose.cs)로 위치, 회전, 애니메이션 상태와 진행도를 교환한다. 상대는 충돌과 입력을 끈 표시용 복제본이다. NPC와 물리 오브젝트는 각 창에서 따로 작동한다. Steam 초대에는 위의 Steam 빌드를 사용한다.
- 자동 확인은 수동 테스트 창을 닫고 프로젝트 루트 PowerShell에서 `./Test-LocalPair.ps1`을 실행한다. 두 프로세스에서 가상 키보드를 사용한다. 로그는 Builds/LocalPair/smoke-Host.log와 smoke-Guest.log에 남는다.

## 2026-12-24 싱글플레이 기준 동작

**[SampleScene](../Assets/Scenes/SampleScene.unity)이 현재 열린 씬이며 [빌드 설정](../ProjectSettings/EditorBuildSettings.asset)에서 유일하게 활성화된 씬이다.** 초지에 마멋 08, 음식 6종, 목장 주인 04와 주민 10명이 배치돼 있다. 주민 10명 모두 Animator와 행동 스크립트가 연결돼 있다. 목장 주인을 포함한 NPC 11명의 `target`은 씬의 `Marmot08`이다.

### 조작과 NPC 반응

- [MarmotMovement](../Assets/Marmot08/MarmotMovement.cs)는 카메라 방향을 기준으로 WASD 이동, Shift 달리기, Space 점프를 처리한다. E로 음식 한 개를 줍거나 내려놓는다. **지상에서 음식을 들거나 입에 문 채 왼쪽 클릭 또는 Enter를 누르면 멈춰서 먹는다.** 게임패드에서는 서쪽 버튼이다. 기존 `Player/Attack`을 사용하며 Esc로 커서를 풀었을 때 첫 클릭은 시점 복귀용이다. 빈손으로 지면에 멈춰 있으면 Idle 4초 후 일어서서 주변을 살핀다. 마우스 시점 조작 중에는 정지 상태에서 우클릭을 누르고 있어도 일어선다.
- [MarmotCamera](../Assets/Marmot08/MarmotCamera.cs)는 마우스나 게임패드 스틱으로 시점을 돌리고 휠로 거리를 조절한다. Esc로 커서를 풀고 좌클릭으로 시점 조작을 재개한다.
- 목장 주인과 [성인 주민 8명](../Assets/Villagers/)은 [RancherChase](../Assets/Rancher04/RancherChase.cs)를 쓴다. 성인 주민은 Baker, Shopkeeper, Herbalist, Carpenter, TeaKeeper, Postman, Weaver, Musician이다. 마멋이 시야에 들어오면 [NpcGaze](../Assets/NpcGaze.cs)로 바라본다.
- [아이 2명](../Assets/Children/)은 CarrotBoy와 MarmotGirl이다. [ChildGreeting](../Assets/Children/ChildGreeting.cs)이 전방 120°·5m 안에서 마멋이 보이면 시선을 맞추고 Idle에서 한 번 인사하도록 `Greet`를 보낸다. 1초 이상 보이지 않다가 다시 보이면 재인사할 수 있다. 아이에게는 추격 스크립트가 없다. [아이 인사 원본](../Models/ChildGreetings/)은 당근 소년의 손 흔들기와 마멋 소녀의 뛰어오르기로 나뉜다. [인사 영상](../Models/ChildGreetings/Greetings.mp4)

**추격 시작 조건은 아직 게임플레이에 연결되지 않았다.** 성인 NPC는 시야에 마멋이 들어오거나 마멋이 음식을 집어도 자동으로 쫓지 않는다. 현재 `TryProvoke()`를 호출하는 곳이 없다. 이 메서드 자체는 절도 목격 여부를 검사하지 않으므로, 절도에 반응시킬 때는 호출하는 쪽에서 누가 목격했는지 판정해야 한다.

### 다음 작업과 검증 범위

1. 절도 목격 조건과 반응할 NPC를 정한 뒤 [FoodCarry](../Assets/Marmot08/FoodCarry.cs)의 줍기 성공 시점에 추격을 연결한다. 시야 밖이나 장애물 뒤에서 집었을 때도 확인한다.
2. 포만도 초기값·감소량과 회복 시점(한입마다 또는 마지막 한입)을 정한다. 현재는 세 번째 한입에 음식만 소비한다.
3. Play 모드에서 성인의 시선, 아이의 인사·재인사, 추격 시작과 포기를 확인한다. **12월 24일에는 Unity 편집 모드의 Hierarchy·Scene·Game 뷰와 저장된 씬, 프리팹, 코드를 대조했다.** 아래의 이전 Play 모드 검증 기록은 각 작업 당시의 결과다.

## 2026-12-23~24 음식 6종과 플레이어 운반·섭취

**실제 플레이는 [SampleScene](../Assets/Scenes/SampleScene.unity)에서 시작한다.** 마멋 앞의 `Food Pickups`에 음식 6종이 있다. 사용자는 먼저 음식을 훔쳐 도망가는 플레이를 원했다. 현재 **E는 줍기와 내려놓기**에 사용한다. 12월 24일에 시연용 먹기 애니메이션을 플레이어에 연결했다. 포만도와 엔딩은 아직 연결하지 않았다.

### 씬과 확인 순서

| 씬 | 용도 |
| --- | --- |
| [SampleScene](../Assets/Scenes/SampleScene.unity) | 빌드 설정에 등록된 기본 씬. 플레이어 조작과 음식 운반·섭취를 여기서 확인한다. [운반 영상](../References/Marmot-Pickup.mp4) |
| [BuildingTest](../Assets/Scenes/BuildingTest.unity) | 마을 주택, 목장 주인 집, 상점 소품과 문을 배치한 별도 테스트 씬. 기본 플레이 씬에는 이 마을이 배치돼 있지 않다. |
| [FoodPreview](../Assets/Scenes/FoodPreview.unity) | 마멋 앞에 6종을 반원으로 배치한 크기·색감 비교용 씬. [기본 시점](../References/FoodGlowDefault.png) · [확대 시점](../References/FoodGlowClose.png) |
| [FoodEating](../Assets/Scenes/FoodEating.unity) | 여섯 마멋이 각자 음식을 세 번 베어 먹는 동작을 반복한다. [6종 비교 영상](../References/Marmot-FoodEating.mp4) |
| [CarrotEating](../Assets/Scenes/CarrotEating.unity) | 당근 동작과 앞발·입의 접촉을 가까이서 확인한다. [최종 당근 영상](../References/Marmot-CarrotThirds.mp4) |

[VillageImport](../Assets/Resource/Building/Editor/VillageImport.cs)는 파일명에 `Door`가 들어가고 대응하는 텍스처 폴더가 있는 모델을 가져올 때 [PhysicsDoor](../Assets/Script/PhysicsDoor.cs)를 붙인다. 문은 물리 충돌로 열리고 스프링으로 닫히도록 설계됐다. 마멋의 `CharacterController`가 문을 밀도록 하는 `OnControllerColliderHit` 처리는 현재 없다. 마멋으로 문을 여는 동작은 미검증이다.

### 음식 운반·섭취 확인 순서

1. `SampleScene`에서 Play를 누르고 WASD로 접근한다. 지면에 서서 장애물 없이 닿는 음식 중 가장 가까운 하나에 노란 외곽선이 나타난다. `MarmotMovement.pickupReach` 기본값은 0.76m다.
2. E를 짧게 누르면 한 개를 집는다. 멈추면 두 발로 서서 앞발로 들고, 걷거나 Shift로 달리면 입에 문다. 멈추면 다시 앞발로 든다.
3. 지면에서 E를 다시 누르면 전방 약 0.55m 지점에 내려놓는다. 앞이 막혔거나 착지할 바닥이 없으면 계속 들고 있다. 내려놓은 음식은 다시 집을 수 있다.
4. 음식을 든 채 왼쪽 클릭 또는 Enter로 먹는다. 이동 중에는 먼저 앞발로 옮긴다. 먹는 동안 이동·점프·다른 상호작용을 막고, 세 번째 한입에 해당 물체를 한 번만 소비한다. 씹는 동작을 마치면 다시 조작할 수 있다.

### 플레이어의 먹기 동작과 소비 시점

> 이후 플레이어는 Marmot08-Sploot의 Nibble을 사용한다. 아래 먹기용 메시 교체와 nibbleMesh 연결 설명은 12월 24일 버전에만 해당한다.

구현 커밋은 `5720645`다. [MarmotMovement](../Assets/Marmot08/MarmotMovement.cs)의 `IsEating`은 먹기 입력을 받아들인 순간부터 씹기를 마칠 때까지 참이다. **음식이 사라진 후에도 약 1.77초 동안 조작 제한이 이어진다.** 이 구간에는 `HeldFood`가 비어 있으므로 먹는 중인지 판단할 때는 `IsEating`을 확인한다.

| 시점 | 플레이어 동작 | 음식 상태 |
| --- | --- | --- |
| 입력 직후 | 지상에서 멈추고 앞발로 든다. `HoldFood` 전환이 끝나면 클립을 시작한다. | 들고 있던 월드 물체를 그대로 사용한다. |
| 34프레임 · 1.13초 | 첫 번째 한입 | `TwoThirds` 메시로 바뀌어 ⅔가 보인다. |
| 71프레임 · 2.37초 | 두 번째 한입 | `OneThird` 메시로 바뀌어 ⅓이 보인다. |
| 112프레임 · 3.73초 | 세 번째 한입 | [FoodCarry.Consume()](../Assets/Marmot08/FoodCarry.cs)이 물체를 삭제하고 `HeldFood`를 비운다. |
| 5.50초 | 마멋의 원래 메시를 복원하고 `Lower`로 전환하며 조작을 다시 허용한다. | 빈손으로 돌아온다. |

시간은 먹기 클립 시작 기준이다. 첫 두 한입은 외형만 바뀌며 남은 양을 별도로 저장하지 않는다. 먹는 동안에도 카메라는 돌릴 수 있다. 이동 입력으로는 취소되지 않는다. 마지막 한입 전에 `MarmotMovement`를 비활성화하면 `OnDisable`에서 음식의 원래 이름과 온전한 모습을 복원한다. 소비가 끝난 음식은 복원하지 않는다.

### 코드와 프리팹 연결

- [MarmotMovement.cs](../Assets/Marmot08/MarmotMovement.cs)가 [FoodCarry.cs](../Assets/Marmot08/FoodCarry.cs)를 생성한다. 현재 대상은 `NearbyFood`, 운반 중인 물체는 `HeldFood`로 조회한다. [Player/Interact](../Assets/InputSystem_Actions.inputactions)는 E와 게임패드 북쪽 버튼에 바인딩돼 있다. Hold 설정이 있어도 `WasPressedThisFrame()`으로 누르는 순간 한 번만 처리한다.
- [FoodPickup.cs](../Assets/Resource/Food/FoodPickup.cs)는 월드 프리팹 루트의 트리거 `SphereCollider`, 외곽선, 손·입의 회전과 크기, 내려놓을 때 복원할 부모와 변환을 관리한다. 집으면 같은 물체를 플레이어 자식으로 옮기고 트리거와 외곽선을 끈다. 새 음식을 배치할 때는 [음식 프리팹](../Assets/Resource/Food/)을 사용한다. FBX만 놓으면 상호작용 설정이 빠진다.
- [Marmot08.controller](../Assets/Marmot08/Marmot08.controller)의 `Rise`에서 [HoldFood](../Assets/Marmot08/HoldFood.anim)로 전환한다. 리그 정면은 로컬 **-X**다. `LateUpdate`에서 `FrontPaw.L`, `FrontPaw.R`, `Head`를 따라가며 손과 입 사이를 보간한다. 화면 밖에서도 뼈가 갱신되도록 플레이어 Animator는 `AlwaysAnimate`로 설정했다.
- `SM_<이름>/PickupOutline`은 음식별 `*Outline.asset`과 [FoodOutline.mat](../Assets/Resource/Food/FoodOutline.mat), [FoodOutline.shader](../Assets/Resource/Food/FoodOutline.shader)를 사용한다. 모델 형태가 바뀌면 외곽선 메시와 트리거 중심, `GripPoint`, 손·입 위치를 함께 확인한다.

### 음식 리소스와 먹기 동작

[디자인 시안](../References/Food-Concepts-01.png) · [Blender 원본과 개별 렌더](../Models/Food/) · [통합 렌더](../Models/Food/FoodCollection.png) · [Unity 적용본](../Assets/Resource/Food/)

| 음식 | Unity 이름 | 본체 삼각형 수 | 기획서상 효과 |
| --- | --- | ---: | --- |
| 건초 묶음 | HayBundle | 1,378 | 주식 +10 |
| 당근 | Carrot | 1,500 | 간식 +30 |
| 사과 | Apple | 870 | 간식 +30 |
| 초코칩 쿠키 | Cookie | 984 | 인간 음식 +50, 비만 |
| 바게트 | Baguette | 1,580 | 인간 음식 +50, 비만 |
| 황금 사과 | GoldenApple | 870 | 엔딩 목표. 회복량 미정 |

- 건초는 3,670개 삼각형의 원본에서 [경량 버전](../Models/Food/Lite/HayBundle_Lite.blend)으로 교체했다. 일반 5종은 [FoodPalette.png](../Assets/Resource/Food/FoodPalette.png) 128×128 텍스처의 36색과 [FoodShared.mat](../Assets/Resource/Food/FoodShared.mat)를 공유한다. Unity용 FBX에는 팔레트 UV가 들어 있어 원본 FBX로 덮어쓰면 색상이 달라질 수 있다.
- 월드 프리팹 기준 쿠키는 1.2배, 황금 사과는 1.25배다. 황금 사과는 [전용 재질](../Assets/Resource/Food/GoldenApple.mat)의 금속광·실시간 발광과 `GoldGlow`, `GoldSparkles`를 사용한다. 운반 중 크기는 프리팹의 `handScale`로 별도 조절한다.
- [Eating 폴더](../Assets/Marmot08/Eating/)에 음식별 `Marmot<이름>.prefab`, `Eat<이름>.controller`, `Eat<이름>.anim`이 있다. 시연 씬에서는 5.5초, 30fps 클립을 반복 재생한다. 사용자가 선택한 최종 방식은 **두께를 유지하며 한입에 길이의 ⅓씩 없어지는 연출**이다. 0부터 세어 34·71프레임에 각각 `TwoThirds`·`OneThird` 메시로 교체하고, 112프레임에 렌더러를 끈다. 황금 사과의 효과도 이때 꺼진다. 다음 루프에서 음식이 복원된다.
- 먹기 전용 [MarmotNibble.asset](../Assets/Marmot08/Eating/MarmotNibble.asset)의 `Nibble` 블렌드셰이프가 턱과 볼을 움직인다. 클립은 `Held<이름>/SM_<이름>` 경로에 바인딩돼 있다. 플레이어의 `MarmotMovement.nibbleMesh`에 이 메시를 연결한다. 각 월드 프리팹에는 `FoodPickup.eatingClip`과 `eatingRoot`를 지정한다. 당근의 경우 각각 `EatCarrot.anim`과 `HeldCarrot`이다. `MarmotMovement`는 HoldFood 전환이 끝나면 실제 음식의 이름과 마멋의 메시를 먹기용으로 바꾸고, 운반 위치 갱신 대신 클립을 한 번만 재생한다.

### 검증 범위와 이어갈 작업

12월 24일에는 Unity 6000.7.1f1 사본의 SampleScene에서 가상 키보드·마우스·게임패드로 Play 모드 검사를 진행했다. 6종 모두 정지 또는 달리기 중 먹기, 단계별 메시 교체, Nibble 표정 변화, 중복 입력 차단, 소비 후 원래 메시 복귀를 확인했다. 빈손 입력, 사과 내려놓기·다시 줍기, 당근 섭취 도중 컴포넌트 비활성화 후 복원도 확인했다. 화면 렌더링과 실물 게임패드는 검증하지 않았다.

이전 Unity 프로젝트 복사본의 Play 모드에서 6종의 외곽선 선택, E 줍기, 앞발로 들기, 달리기, E 내려놓기를 확인했다. 먹기 시연에서는 단계별 메시 교체, 마지막 숨김, 반복 복원과 황금 사과 효과를 확인했다. 배치 실행 중 Unity Editor의 `SearchDatabase`에서 인덱스 예외가 기록됐으나 위 동작 검사는 완료됐다. 독립 실행 빌드와 게임패드 실기 검증은 하지 않았다.

1. 플레이어는 112프레임에 `FoodCarry.Consume()`을 호출한다. 클립의 마지막 한입 타이밍을 바꾸면 이 시점도 함께 맞춘다. 시연 씬은 기존처럼 반복한다.
2. [기획서](배부른%20마멋%20기획서.docx) 기준 포만도는 0~100, 시간에 따라 감소한다. 싱글은 0이면 처음부터 다시 시작하고 멀티는 기절 후 부활초 또는 다른 플레이어의 포만도 절반 전달로 부활한다. 초기값과 초당 감소량은 미정이다. 위 표의 회복량, 인간 음식의 비만·점프력 감소·좁은 통로 제한, 캣 휠 해소와 황금 사과 엔딩은 아직 미구현이다. 캣 휠 소모량 50은 잠정값이다.

### 섭취 위험도 논의 · 미확정

사용자는 음식을 먹을 때 위험을 감수하게 만들고 싶어 한다. 현재는 **4안의 이동·점프·상호작용 제한만 적용**돼 있다. 주민이 먹는 마멋을 잡는 처리는 아직 연결되지 않았다.

- 운반 중 걷기·달리기 감속(1안)과 달리기 중 스태미너가 바닥나면 음식을 흘리는 방식(2안)을 논의했다.
- 추격 중 섭취를 막고 “지금은 먹을 수 없습니다!”를 표시하는 방식(3안)과 추격 중에도 먹되 그 자리에서 잡힐 위험을 감수하는 방식(4안)을 검토했다.
- 이동 입력으로 먹기를 취소하는 방식(5안)과 한입마다 소리가 나서 주민이 알아차리는 방식(6안)도 후보에 있다.

이동으로 취소할 때 남은 음식을 떨어뜨리고 다시 줍는 방식과 한입마다 포만도를 회복하는 방식은 제안 단계다. 채택한다면 남은 양을 음식에 저장해 다시 집었을 때 이미 먹은 부분이 복원되거나 회복 효과가 중복되지 않도록 한다.

## 2026-12-22 캐릭터 제작 기록

**원본 파일 주의** — 아래 제작 기록 중 `Models/` 아래의 Villagers, Villagers-Rig, Villagers-Expressions, Rancher-04, Himalayan08-Quadruped, Clay07-Quadruped, Stylized 폴더는 현재 체크아웃에 없다. 해당 경로는 과거 기록으로 남겼다. 현재 편집 기준은 [주민 최종본](../Models/Villagers-Animated/), [목장 주인 리그](../Models/Rancher-04-Rig/), [마멋 v4](../Models/Himalayan08-Rig-v4/)다.

플레이어 캐릭터는 08번 리그 v4가 기준이며, 목장 주인 NPC는 **Unity SampleScene에 4번 리그를 배치하고 Animator 행동 7종과 감지·추격·포기 AI를 연결**했다. 현재 프로젝트 에디터 버전은 Unity 6.7.1(6000.7.1f1)이다. [ProjectVersion.txt](../ProjectSettings/ProjectVersion.txt)

**주민 10명은 전신 리깅, 표정 6종씩, 동작 7종씩을 완료했다.** 모델 편집에는 [주민별 최종 파일 및 이동 속도표](../Models/Villagers-Animated/README.md)를 사용한다. 현재 Unity의 성인과 아이 행동은 문서 상단을 참고한다. [10명 동작 영상](../Models/Villagers-Animated/Villagers.mp4) · 표정 60종 비교 `Models/Villagers-Expressions/Expressions.png`

### 주민 10명 제작 범위와 파일

목장 주인 04의 둥근 눈, 작은 동공, 무광 클레이 질감과 고산지대 의상을 이어갔다. 사용자 요청에 따라 [추가 목장 주인 3명](../References/NPC-Concepts/Ranchers-New.png)은 시안까지만 남기고 이후 작업에서 제외했다. 기존 목장 주인 04는 계속 사용한다.

- [주민 01–05 시안](../References/NPC-Concepts/Villagers-01-05.png) 순서대로 빵집 아주머니, 상점 주인, 약초 할머니, 목수, 찻집 주인이다.
- [주민 06–10 시안](../References/NPC-Concepts/Villagers-06-10.png) 순서대로 우체부, 직조공, 당근 소년, 마멋 소녀, 음악가 할아버지다.

| 단계 | 파일과 확인할 사항 |
| --- | --- |
| 사면도 | [Villagers-APose](../References/Villagers-APose/)에 주민별 빈손 A포즈를 저장했다. Turnaround.png와 Front·Back·Left·Right PNG가 있다. Left와 Right는 코가 향하는 화면 방향이다. |
| 정적 모델 | Tripo 모델 ID와 삼각형 수 `Models/Villagers/README.md` · 렌더 `Models/Villagers/Lineup.png`. HD v3.5 사면도 입력으로 제작했다. 정적 모델당 삼각형 19,104–19,990개, 재질 1개, 4K PBR이다. 정면 축은 목장 주인과 맞췄고 아이도 높이 1m로 저장했다. |
| 전신 리그 | Villagers-Rig `Models/Villagers-Rig/README.md` · 관절 테스트 `Models/Villagers-Rig/Lineup.png`. VillagerRig는 RancherRig와 뼈 22개의 이름과 계층이 같다. 체형별로 관절과 가중치를 조정하고 소매 이음새를 보정했다. HalfGrip과 Fist는 양손에 함께 적용되며 기본값은 모두 0이다. |
| 표정 리그 | Villagers-Expressions `Models/Villagers-Expressions/README.md`. 원래 눈과 입의 흔적을 사본에서 보정했다. Expressions에 의심·놀람·분노·고함·체념과 Blink가 있다. 모두 0이면 무표정이다. Flush의 Angry·Shout과 주민별 HeatRamp.png가 홍조를 제어한다. |
| 최종 애니메이션 | [Villagers-Animated](../Models/Villagers-Animated/). 주민별로 이름이 `-Animated`로 끝나는 BLEND가 편집 기준이고 FBX는 전체 시퀀스, GLB는 전체와 표정 6개, 전신 동작 7개를 합쳐 14개 클립이다. Blender는 Idle 시작인 145프레임에서 열린다. |

### 주민 검증과 재작업

- 목장 주인과 동일한 24fps 구간을 사용한다. 1–144프레임은 표정, 145–488프레임은 전신 동작이다. [추출 구간표](../Models/Villagers-Animated/README.md)에서 반복 끝 프레임을 확인한다. Blender에서 FBX를 다시 읽을 때 Animation Offset을 0으로 두면 표와 일치한다. 기본값 1이면 한 프레임씩 밀린다.
- Blender 5.3.1에서 주민 최종 파일 30개를 다시 열었다. BLEND와 FBX에서 눈 감기·놀람·분노·고함·체념 및 주먹 키를 확인했고, BLEND에서 발 접지와 점프 높이를 검사했다. GLB에서 Idle·Walk·Run의 반복 경계와 Run 끝 → GiveUp 시작 자세가 일치했다. [발견](../Models/Villagers-Animated/Detect.png) · [추격](../Models/Villagers-Animated/Run.png) · [고함](../Models/Villagers-Animated/Shout.png) · [체념](../Models/Villagers-Animated/GiveUp.png)
- 주민 애니메이션 재생성에는 `Models/Villagers-Expressions`의 주민별 BLEND가 필요하다. 현재 이 폴더가 없어 아래 `build.py` 명령은 입력 원본을 복원한 뒤에만 실행할 수 있다. 해당 단계의 기존 산출물을 덮어쓰므로 수동 편집분을 먼저 보존한다. 애니메이션만 수정할 때는 프로젝트 루트에서 아래 명령을 사용한다. 끝의 `-- 1 9`는 01번과 09번만 처리하는 예시다. 생략하면 10명 모두 처리한다.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P Models/Villagers-Animated/build.py -- 1 9
& $blender -b --factory-startup --python-exit-code 1 -P Models/Villagers-Animated/verify.py -- 1 9
```

- 전체 미리보기는 [preview.py](../Models/Villagers-Animated/preview.py)를 같은 방식으로 실행한다. 인수 없이 실행하면 대표 이미지 4장, `-- movie`를 붙이면 MP4를 갱신한다.
- Tripo 업로드 중 Windows에서 `curl.exe` 메모리 쓰기 오류가 반복됐다. 충돌 원인은 특정하지 못했다. .NET HttpClient로 전환해 업로드와 다운로드를 완료했다.

### 주민 모델을 교체하거나 조정할 때

1. 주민별 최종 FBX를 가져와 Generic Avatar, URP 재질, 표정 블렌드셰이프와 프리팹을 확인한다. FBX에서 금속성·거칠기 맵이 연결되지 않으면 정적 모델 폴더 `Models/Villagers/`의 주민별 `MetallicRoughness.jpg`를 사용한다. 선형 데이터로 읽고 금속성은 B, 매끄러움은 1−G로 변환한다.
2. 성인 프리팹의 추격 속도는 주민별로 0.647~0.728m/s다. 크기나 재생 배속을 바꾸면 제자리 Walk·Run의 기준 속도에 모델 배율과 재생 배속을 곱해 이동 속도를 조정한다. Play 모드에서 발 미끄러짐, 옷단 관통, 표정·홍조 전환을 확인한다.
3. 가방·모자·앞치마 등 착용 소품은 모델에 포함했다. 빵·주판·바구니·망치·주전자·편지·털실·당근·마멋 인형·악기는 아직 제작하지 않았다. 한 손 소품은 손 뼈에 연결하고 양손 소품은 반대 손을 IK로 맞추는 방식이 제안된 상태다.

### 목장 주인 디자인 및 3D 모델

- 사용자 스케치의 둥근 눈, 작은 동공, U자 코와 작은 입을 유지하고 약 3.5등신, 무광 클레이 질감, 히말라야 고산지대 의상으로 제작했다.
- 일반 아저씨, 대머리, 살찐 아저씨, 살찐 대머리 중 **4번 살찐 대머리**를 선택했다. 눈썹은 없으며 회색 옆머리, 검은 콧수염, 붉은 허리띠와 방한화를 유지한다. 배가 옷 밖으로 드러나지 않게 한다. [4종 비교](../References/NPC-Concepts/Rancher-Variations.png)
- 표정은 무표정, 의심, 놀람, 분노, 고함, 체념 6종이다. 분노와 고함은 동일한 사선 눈꺼풀과 붉어진 두피를 사용하고 입 모양으로 구분한다. 체념 시 눈물 한 방울을 표현한다. [최종 표정 시안](../References/NPC-Concepts/Rancher-04-Expressions-Shout.png)
- 무표정 A포즈의 정면·후면·양측면을 Tripo HD v3.5에 입력했다. 모델 ID는 `01a29b4c-cdf5-78a3-8033-0c6dc4bf7e08`이다. 정적 원본은 삼각형 19,992개, 높이 1m, 재질 1개, 4K PBR 텍스처다. [사면도](../References/Rancher-04-APose/Turnaround.png) · [방향별 이미지](../References/Rancher-04-APose/) · 정적 Blender 원본 `Models/Rancher-04/Rancher04.blend` · 원본 렌더 `Models/Rancher-04/Preview.png`

### 목장 주인 04 최종 리그 및 파일

| 파일 | 용도 |
| --- | --- |
| [Rancher04-Rig.blend](../Models/Rancher-04-Rig/Rancher04-Rig.blend) | 편집 기준 파일. 현재 GiveUp 시작 프레임(405)에서 열린다. |
| [Rancher04-Rig.fbx](../Models/Rancher-04-Rig/Rancher04-Rig.fbx) | 텍스처 내장, 뼈대 및 전체 애니메이션 시퀀스 |
| [Rancher04-Rig.glb](../Models/Rancher-04-Rig/Rancher04-Rig.glb) | 전체 시퀀스, 표정 6종 및 전신 동작 7종의 개별 클립 |
| [Rancher04-Expressions.mp4](../Models/Rancher-04-Rig/Rancher04-Expressions.mp4) | 최신 Run → GiveUp 시연 영상 |
| [README.md](../Models/Rancher-04-Rig/README.md) | 재생 구간, 속도, 편집 방법 |
| [build.py](../Models/Rancher-04-Rig/build.py) | 정적 원본에서 리그와 애니메이션을 재생성하는 스크립트. 실행하면 기존 리그 파일을 덮어쓴다. |

- RancherRig는 뼈 22개를 사용한다. Expressions의 Shape Keys로 눈꺼풀, 동공, 입, 눈물과 Blink를 움직이며 Rancher04의 HalfGrip/Fist로 주먹을 쥔다. Flush의 Angry/Shout 키와 HeatRamp 텍스처로 홍조를 제어한다.
- 사용자 피드백에 따라 측면에서 눈이 두 겹으로 보이던 현상을 수정했다. 원본 흰자 자국을 지우고 새 눈의 가장자리를 안쪽까지 연결했다. 사선 눈꺼풀과 6종 표정을 유지한다.
- 분노 시 붉은색이 정수리에서 끊기던 부분을 보정해 뒷머리 두피까지 이어지게 했다. 회색 머리카락은 기존 색을 유지한다. 분노, 고함, 추격에 공통 적용했다.
- 어깨 스키닝과 옷단 변형도 보정했다. 손가락 개별 뼈와 독립 의상 물리는 미구현이다.

### 전신 애니메이션 7종

24fps 기준이다. Blender의 장면 선택에서 동작을 확인한다. Idle, Walk, Run은 반복용이고 나머지는 단발성 동작이다.

| 클립 | 길이 | Blender 재생 구간 | 추출 구간 | 동작 |
| --- | --- | --- | --- | --- |
| Idle | 3초 | 145–216 | 145–217 | 호흡, 눈 깜빡임, 주변 살피기 |
| Walk | 1초 | 218–241 | 218–242 | 뒤뚱거리는 두 걸음 |
| Run | 2/3초 | 243–258 | 243–259 | 붉어진 머리와 이 악문 표정으로 추격 |
| Detect | 2초 | 260–308 | 260–308 | 의심하다가 양팔을 벌리고 펄쩍 뛰며 놀람 |
| Angry | 약 2초 | 309–356 | 309–356 | 주먹을 쥐고 두 차례 몸을 떨며 분노 |
| Shout | 약 2초 | 357–404 | 357–404 | 숨을 들이쉬고 상체를 약 40도 숙이며 고함 |
| GiveUp | 약 3.5초 | 405–488 | 405–488 | 추격을 멈추고 두 번 헐떡인 뒤 홍조가 가라앉으며 체념 |

GLB의 표정 클립은 `01_Neutral`, `02_Suspicious`, `03_Surprised`, `04_Angry`, `05_Shout`, `06_Resigned`이다. 전신 동작 `Angry`, `Shout`과 이름을 구분한다. FBX는 1–488프레임 전체 시퀀스로 내보냈으며 가져올 때 시작 프레임 오프셋을 확인한다.

### 검증 결과 및 Unity에서 이어갈 작업

- Blender 5.3.1에서 BLEND·FBX·GLB를 다시 열어 뼈대, 4K 재질, 표정 키 및 애니메이션을 확인했다. Idle·Walk·Run의 시작과 끝 자세가 일치하고 Walk의 발 접지, Detect의 점프와 착지, Angry·Shout의 발 고정을 검증했다. Detect → Angry, Angry → Shout, Run → GiveUp의 연결 자세도 수치로 확인했다.
- Walk와 Run은 루트 이동이 없는 제자리 동작이다. 현재 키 1m에서 배속 1의 기준 이동 속도는 각각 0.264m/s, 0.72m/s이며 실제 NPC 크기와 재생 배속에 비례해 조정한다.
- [SampleScene](../Assets/Scenes/SampleScene.unity)에 [Rancher04 프리팹](../Assets/Rancher04/Rancher04.prefab)을 배치하고 마멋과 목장 주인이 함께 보이도록 카메라와 테스트용 초지를 설정했다. 프리팹에 Generic Avatar, URP 재질과 [Animator Controller](../Assets/Rancher04/Rancher04.controller)를 연결했다. 리그를 수정하면 [Unity용 FBX](../Assets/Rancher04/Rancher04.fbx)도 교체하고 기존 .meta와 클립 구간을 유지한다.
- 기본 상태는 Idle이다. `Walk`(Bool)로 Idle과 Walk를 전환한다. 두 상태에서 `Detect`(Trigger)를 실행하면 Detect → Angry → Shout → Run으로 이어진다. Run은 반복하며 `GiveUp`(Trigger)을 받으면 GiveUp → Idle로 복귀한다. `Walk`가 켜져 있으면 다시 걷는다.
- [RancherChase](../Assets/Rancher04/RancherChase.cs)의 시야 기본값은 정면 120°와 5m다. 현재는 Idle 또는 Walk에서 전환 중이 아닐 때 `TryProvoke()`가 성공해야 Detect 연출이 시작된다.
- 목장 주인은 0.72m/s로 접근해 0.65m 앞에 도달하거나, 시야를 잃은 채 1.25초가 지나거나, 달리기 8초가 지나면 포기한다. 추격 중에는 뒤로 돌아간 마멋도 장애물 없이 7m 이내에 있으면 추적한다. 포기 후 3초간 새 추격 요청을 받지 않는다.
- 12월 22일 당시 프로젝트 사본에서 Unity Play 모드로 접근·복귀, 후방과 벽의 감지 차단, 재감지, 이동 표적 추적, 시야 상실과 시간 초과를 확인했다. 배치 실행 중 UnityEditor.Search.SearchDatabase 예외가 기록됐으나 행동 검사는 통과했다.
- 현재는 평지 직선 이동이다. 장애물을 통과하지 않도록 앞을 검사하며 우회 경로 탐색은 없다. 캐릭터에 콜라이더를 추가하면 두 캐릭터의 레이어를 Obstacles에서 제외한다. 고함 음성과 의상 물리는 미구현이다.
- **사용자 요청에 따라 추가 수정은 기존 Models/Rancher-04-Rig의 파일에 반영한다. 새 버전 폴더나 중복 산출물을 만들지 않는다.** 원본 A포즈 모델은 보존한다.

## 2026-12-16 마멋 기립 리그 기준 상태

**기립 기준은 마지막 손목·엉덩이 보정을 되돌린 [08번 리그 v4](../Models/Himalayan08-Rig-v4/README.md)다.** 12월 28일 이후 [Blender](../Models/Himalayan08-Rig-v4/Marmot08.blend)의 시작 자세는 `Sploot_Rounded`다. 당시 사족 시작 자세는 Rise 첫 프레임, 기립 자세는 Look 첫 프레임과 [전환 영상](../Models/Himalayan08-Rig-v4/Marmot08-Motion.mp4)에서 확인한다.

- 실사 기립 사진에 맞춰 v2에서 앞발 간격과 목·가슴·배의 변형을 조정했다. v3에서 앞다리 각도와 엉덩이 높이, 뒷발과 꼬리의 측면 윤곽을 수정했다. v4에서는 팔꿈치와 손목의 개별 이동을 없애고 가슴을 채웠다. 꼬리를 누르던 Plume 보조 뼈 3개도 제거했다. 이전 리그 폴더는 정리됐으며 v4의 Before 이미지는 v3 기준이다.
- 이후 손목 정점을 연결하고 골반과 꼬리 움직임을 조정했으나 사용자 요청으로 해당 변경을 취소했다. **[손목 굴곡](../Models/Himalayan08-Rig-v4/After-Chest.png)과 [엉덩이 아래 접힘](../Models/Himalayan08-Rig-v4/After-Rear.png)은 남아 있다.** 취소한 보정을 다시 적용하지 않는다.
- 복원 후 백업과 비교해 정점 11,700개의 좌표와 다섯 동작 209개 프레임의 뼈 28개 변환이 일치했다. [FBX](../Models/Himalayan08-Rig-v4/Marmot08.fbx)와 [GLB](../Models/Himalayan08-Rig-v4/Marmot08.glb)를 다시 내보내 Blender에서 Idle, Walk, Rise, Look, Lower를 확인했다. 비교 이미지와 영상도 갱신했다.
- 당시 에디터 버전은 6000.7.0f1이었다. 이후 Unity 6000.7.1f1에서 마멋의 Idle과 목장 주인의 추격 대상을 확인했다.
- **사용자 요청에 따라 수정할 때마다 새 파일이나 버전 폴더를 만들지 않고 기존 v4 파일에 반영한다.** 기립 자세 검토 중이며 보행 개선은 보류했다.

리깅에는 4K 털결 텍스처를 사용했다. [실제 털 가닥이 있는 별도 Blender 파일](../Models/Himalayan08-Fur/Marmot08-Fur.blend)은 정적 렌더링용이다.

## 08번 원본

07번이 카피바라나 웜뱃처럼 보인다는 피드백에 따라 짙은 이마와 콧등, 황갈색 볼, 작은 앞니와 짙은 꼬리 끝을 살렸다. [08번 시안](../References/Marmot-Concepts/08-Himalayan-Quadruped.png)에서 만든 [사면도](../References/Himalayan08-Quadruped/)를 Tripo HD v3.5에 입력했다. 모델 ID는 `01a27c6d-cd3a-743d-8ff0-fdc2d5324322`이다.

Blender `Models/Himalayan08-Quadruped/Himalayan08-Quadruped.blend` · GLB `Models/Himalayan08-Quadruped/Himalayan08-Quadruped.glb` · FBX `Models/Himalayan08-Quadruped/Himalayan08-Quadruped.fbx` · 정면 렌더 `Models/Himalayan08-Quadruped/Himalayan08-Quadruped-Front.png` · 사선 렌더 `Models/Himalayan08-Quadruped/Himalayan08-Quadruped-Preview.png`

삼각형 19,998개, 재질 1개, 길이 1m의 정적 메시다. 세 형식을 Blender에서 재확인했다. Blender 파일에는 4K PBR 맵을 내장했고 재질 미리보기로 열린다. Unity에서 FBX를 쓸 때는 Marmot08_basecolor.jpg, Marmot08_normal.jpg, Marmot08_MetallicSmoothness.png를 연결한다. 마지막 맵은 sRGB를 끄고 R 채널을 금속성, 알파를 매끄러움으로 사용한다. 리깅과 애니메이션, Unity 실행 검증은 미진행이다.

## 이전 07번 사족 모델

[사면도](../References/Clay07-Quadruped/)로 Tripo HD v3.5에서 생성했다. 모델 ID는 `01a27c5c-2a42-7efd-a419-6d7dac22607b`이다. 보정한 GLB `Models/Clay07-Quadruped/Clay07-Quadruped.glb`, Blender `Models/Clay07-Quadruped/Clay07-Quadruped.blend`, FBX `Models/Clay07-Quadruped/Clay07-Quadruped.fbx`, 미리보기 `Models/Clay07-Quadruped/Clay07-Quadruped-Preview.png`를 저장했다.

삼각형 19,546개, 재질 1개, 4K PBR, 전체 길이 1m다. 세 파일을 Blender에서 다시 열어 확인했다. 모델은 아직 리깅 전이다. [일어선 자세](../References/Marmot-Concepts/07-Clay-Stand-Alert.png)는 동작 참고용이다. Unity용 FBX에는 MarmotQuadruped_basecolor.png(눈 보정본), MarmotQuadruped_normal.jpg, MarmotQuadruped_MetallicSmoothness.png를 사용한다. 마지막 맵은 sRGB를 끄고 R 채널은 금속성, 알파는 매끄러움으로 연결한다. Unity 실행 검증은 하지 않았다.

## 이전 직립 모델

직립 사면도 네 장을 Tripo HD v3.5에 입력했다. [원본 GLB](../Models/Clay07/Clay07.glb), [Blender 파일](../Models/Clay07/Clay07.blend), [FBX](../Models/Clay07/Clay07.fbx), [렌더](../Models/Clay07/Clay07-Preview.png)를 저장했다. Tripo 모델 ID는 `01a27c50-cc08-72e6-b885-6017b3fb2f48`이다.

삼각형 19,528개, 재질 1개, 4K PBR 텍스처를 사용한다. 세 형식을 Blender에서 다시 열어 확인했다. Unity용 FBX에는 같은 폴더의 Marmot07_basecolor.jpg, Marmot07_normal.jpg, Marmot07_MetallicSmoothness.png를 연결한다. 마지막 맵은 sRGB를 끄고 R 채널은 금속성, 알파는 매끄러움으로 사용한다. Unity 실행 검증은 하지 않았다.

직립 모델은 앞발이 배에 밀착한 정적 메시다. 리깅·애니메이션은 없다.

## 먼저 볼 이미지

| 07번 정면 | 07번 사족보행 |
| --- | --- |
| ![정면](../References/Marmot-Concepts/07-Clay-Front.png) | ![걷는 모습](../References/Marmot-Concepts/07-Clay-Walk.png) |

- 서 있는 자세의 [좌측면](../References/Marmot-Concepts/07-Clay-Left.png) · [우측면](../References/Marmot-Concepts/07-Clay-Right.png) · [후면](../References/Marmot-Concepts/07-Clay-Back.png)
- 실제 마멋의 [직립 사면도](../References/Himalayan-Marmot-4Views/turnaround.png) · [사족 자세 사면도](../References/Himalayan-Marmot-Quadruped/turnaround.png). 각 폴더에 방향별 PNG도 있다. 체형과 관절 위치를 참고한다.
- 별도 [게임 기획서](배부른%20마멋%20기획서.docx)가 있다. 이 문서는 캐릭터 제작 대화와 산출물을 정리한 기록이다.

## 디자인에서 유지할 점

- 원본의 작은 머리, 털에 묻힌 듯한 귀, 양옆으로 떨어진 작은 눈, 길고 어두운 콧등, 볼과 몸통이 이어지는 실루엣을 살린다. 입은 작고 무심하게 다문다.
- **입가와 턱은 주변과 이어지는 갈색**으로 유지한다. 원본 사진의 흰 털을 다시 넣지 않는다. 등은 밤색, 배와 볼은 황갈색이며 꼬리 끝은 짙은 갈색이다.
- 얼굴과 몸 모두 매끈한 무광 클레이 질감과 부드러운 곡면을 쓴다. 통통한 배, 짧은 다리, 작은 갈색 발톱을 유지한다. 서 있을 때는 앞발이 배 앞을 향한다.
- 사용자는 초기 4K 모델이 원숭이처럼 보인다고 지적했다. 과장된 머리와 눈, 튀어나온 귀, 짧아진 주둥이, 사람처럼 벌린 팔을 피한다. Party Animals와 Untitled Goose Game은 초기 참고작이다. 현재 외형은 08번 이미지를 우선한다.
- 실사에 가까운 잔털 표현도 선호하지 않았다. [03번](../References/Marmot-Concepts/03-LowPoly.png)의 표정과 [05번](../References/Marmot-Concepts/05-Clay.png)의 체형을 조합하는 과정에서 [06번](../References/Marmot-Concepts/06-LowPoly-Clay-Front.png)은 얼굴만 각져 보여 거절됐다. 07번은 긴 콧등과 표정을 부드러운 곡면으로 다시 표현한 결과다.

## 다음 작업의 판단 기준

1. 당시 테스트용 Walk는 0.8초 주기였다. 현재 게임의 기립·주변 살피기·음식 들기 전환은 [MarmotMovement.UpdateScouting](../Assets/Marmot08/MarmotMovement.cs)에서 처리한다.
2. 사족 중립 자세의 사면도와 모델링은 완료했다. 추가 리깅 시 실제 사족 사진에서 등선과 다리 길이를 참고하고 배가 지면에 닿지 않는지 확인한다.
3. Tripo 진행 시에는 같은 자세의 정면·후면·양측면을 묶어 멀티뷰 입력으로 사용하는 방안을 우선 검토한다. 걷는 사선 이미지는 한 발이 들려 있어 직립 사면도와 한 세트로 섞지 않는다. 07번 이미지는 각 방향을 따로 생성했으므로 높이, 발 위치, 꼬리 연결을 대조한다. Left는 코가 화면 왼쪽, Right는 오른쪽을 향한다. 입력 슬롯의 방향 기준을 확인한다.
4. 게임용 **4K 텍스처**는 기존 사용자 요청이다. 추가 생성 시 Tripo 스킬과 당시 지원 옵션 및 크레딧 기준을 확인한다.
5. 두 자세를 하나의 캐릭터로 구현한다면 리깅 전에 어깨와 골반의 가동 범위를 검토한다. 척추를 굽힐 때 배가 눌리거나 앞다리가 몸통을 뚫는지, 네 발과 꼬리가 지면을 통과하는지 시험한다.

## 이전 모델과 검증 범위

| 산출물 | 상태 |
| --- | --- |
| [초기 로우폴리 GLB](../Models/HimalayanMarmot.glb) | 삼각형 2,316개, 2K, 리깅 없음. 입가 갈색 보정 완료. |
| 초기 4K 모델 폴더 `Models/Stylized/` | Marmot4K.blend, FBX, GLB 및 텍스처. 삼각형 13,814개, 본 16개, 재질 1개. 사용자가 외형을 거절한 버전이다. |

초기 4K 모델은 Blender에서 FBX와 GLB 재임포트 및 기본 포즈 변형을 확인했다. Unity 재질 설정 메모 `Models/Stylized/README.md`가 있으나 Unity 실행 검증은 하지 않았다. 애니메이션 클립과 충돌체는 없다.

다른 PC나 새 체크아웃에서 이어갈 경우 Models/Clay07 폴더와 시안 파일이 실제로 있는지 먼저 확인한다.
