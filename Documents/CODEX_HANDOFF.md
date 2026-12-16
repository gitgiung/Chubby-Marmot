# 배부른 마멋 | 캐릭터 제작 인수인계

2026-12-16 · Chubby-Marmot · 히말라야 마멋 플레이어 캐릭터

## 2026-12-16 작업 및 최종 상태

**현재 기준은 마지막 손목·엉덩이 보정을 되돌린 [08번 리그 v4](../Models/Himalayan08-Rig-v4/README.md)다.** [Blender](../Models/Himalayan08-Rig-v4/Marmot08.blend)는 Rise 첫 프레임에서 열린다. 기립 자세는 Look 첫 프레임과 [전환 영상](../Models/Himalayan08-Rig-v4/Marmot08-Motion.mp4)에서 확인한다.

- 실사 기립 사진에 맞춰 v2에서 앞발 간격과 목·가슴·배의 변형을 조정했다. v3에서 앞다리 각도와 엉덩이 높이, 뒷발과 꼬리의 측면 윤곽을 수정했다. v4에서는 팔꿈치와 손목의 개별 이동을 없애고 가슴을 채웠다. 꼬리를 누르던 Plume 보조 뼈 3개도 제거했다. 이전 리그 폴더는 정리됐으며 v4의 Before 이미지는 v3 기준이다.
- 이후 손목 정점을 연결하고 골반과 꼬리 움직임을 조정했으나 사용자 요청으로 해당 변경을 취소했다. **[손목 굴곡](../Models/Himalayan08-Rig-v4/After-Chest.png)과 [엉덩이 아래 접힘](../Models/Himalayan08-Rig-v4/After-Rear.png)은 남아 있다.** 취소한 보정을 다시 적용하지 않는다.
- 복원 후 백업과 비교해 정점 11,700개의 좌표와 다섯 동작 209개 프레임의 뼈 28개 변환이 일치했다. [FBX](../Models/Himalayan08-Rig-v4/Marmot08.fbx)와 [GLB](../Models/Himalayan08-Rig-v4/Marmot08.glb)를 다시 내보내 Blender에서 Idle, Walk, Rise, Look, Lower를 확인했다. 비교 이미지와 영상도 갱신했다.
- 저장소에 Unity 6.7 프로젝트가 있다. [에디터 버전](../ProjectSettings/ProjectVersion.txt)은 6000.7.0f1이다. 마멋의 Unity 실행 검증은 아직 하지 않았다.
- **사용자 요청에 따라 수정할 때마다 새 파일이나 버전 폴더를 만들지 않고 기존 v4 파일에 반영한다.** 기립 자세 검토 중이며 보행 개선은 보류했다.

리깅에는 4K 털결 텍스처를 사용했다. [실제 털 가닥이 있는 별도 Blender 파일](../Models/Himalayan08-Fur/Marmot08-Fur.blend)은 정적 렌더링용이다.

## 08번 원본

07번이 카피바라나 웜뱃처럼 보인다는 피드백에 따라 짙은 이마와 콧등, 황갈색 볼, 작은 앞니와 짙은 꼬리 끝을 살렸다. [08번 시안](../References/Marmot-Concepts/08-Himalayan-Quadruped.png)에서 만든 [사면도](../References/Himalayan08-Quadruped/)를 Tripo HD v3.5에 입력했다. 모델 ID는 `01a27c6d-cd3a-743d-8ff0-fdc2d5324322`이다.

[Blender](../Models/Himalayan08-Quadruped/Himalayan08-Quadruped.blend) · [GLB](../Models/Himalayan08-Quadruped/Himalayan08-Quadruped.glb) · [FBX](../Models/Himalayan08-Quadruped/Himalayan08-Quadruped.fbx) · [정면 렌더](../Models/Himalayan08-Quadruped/Himalayan08-Quadruped-Front.png) · [사선 렌더](../Models/Himalayan08-Quadruped/Himalayan08-Quadruped-Preview.png)

삼각형 19,998개, 재질 1개, 길이 1m의 정적 메시다. 세 형식을 Blender에서 재확인했다. Blender 파일에는 4K PBR 맵을 내장했고 재질 미리보기로 열린다. Unity에서 FBX를 쓸 때는 Marmot08_basecolor.jpg, Marmot08_normal.jpg, Marmot08_MetallicSmoothness.png를 연결한다. 마지막 맵은 sRGB를 끄고 R 채널을 금속성, 알파를 매끄러움으로 사용한다. 리깅과 애니메이션, Unity 실행 검증은 미진행이다.

## 이전 07번 사족 모델

[사면도](../References/Clay07-Quadruped/)로 Tripo HD v3.5에서 생성했다. 모델 ID는 `01a27c5c-2a42-7efd-a419-6d7dac22607b`이다. [보정한 GLB](../Models/Clay07-Quadruped/Clay07-Quadruped.glb), [Blender](../Models/Clay07-Quadruped/Clay07-Quadruped.blend), [FBX](../Models/Clay07-Quadruped/Clay07-Quadruped.fbx), [미리보기](../Models/Clay07-Quadruped/Clay07-Quadruped-Preview.png)를 저장했다.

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
- 별도 [게임 기획서](배부른%20마멋%20기획.docx)가 있다. 이 문서는 캐릭터 제작 대화와 산출물을 정리한 기록이다.

## 디자인에서 유지할 점

- 원본의 작은 머리, 털에 묻힌 듯한 귀, 양옆으로 떨어진 작은 눈, 길고 어두운 콧등, 볼과 몸통이 이어지는 실루엣을 살린다. 입은 작고 무심하게 다문다.
- **입가와 턱은 주변과 이어지는 갈색**으로 유지한다. 원본 사진의 흰 털을 다시 넣지 않는다. 등은 밤색, 배와 볼은 황갈색이며 꼬리 끝은 짙은 갈색이다.
- 얼굴과 몸 모두 매끈한 무광 클레이 질감과 부드러운 곡면을 쓴다. 통통한 배, 짧은 다리, 작은 갈색 발톱을 유지한다. 서 있을 때는 앞발이 배 앞을 향한다.
- 사용자는 초기 4K 모델이 원숭이처럼 보인다고 지적했다. 과장된 머리와 눈, 튀어나온 귀, 짧아진 주둥이, 사람처럼 벌린 팔을 피한다. Party Animals와 Untitled Goose Game은 초기 참고작이다. 현재 외형은 08번 이미지를 우선한다.
- 실사에 가까운 잔털 표현도 선호하지 않았다. [03번](../References/Marmot-Concepts/03-LowPoly.png)의 표정과 [05번](../References/Marmot-Concepts/05-Clay.png)의 체형을 조합하는 과정에서 [06번](../References/Marmot-Concepts/06-LowPoly-Clay-Front.png)은 얼굴만 각져 보여 거절됐다. 07번은 긴 콧등과 표정을 부드러운 곡면으로 다시 표현한 결과다.

## 다음 작업의 판단 기준

1. **게임 내 동작 전환 조건은 미정이다.** 현재 테스트용 Walk는 0.8초 주기다. 멈춘 뒤 뒷발로 서서 주변을 살피는 방식은 시연용이며, 게임에서의 사용 시점은 사용자가 확정하지 않았다.
2. 사족 중립 자세의 사면도와 모델링은 완료했다. 추가 리깅 시 실제 사족 사진에서 등선과 다리 길이를 참고하고 배가 지면에 닿지 않는지 확인한다.
3. Tripo 진행 시에는 같은 자세의 정면·후면·양측면을 묶어 멀티뷰 입력으로 사용하는 방안을 우선 검토한다. 걷는 사선 이미지는 한 발이 들려 있어 직립 사면도와 한 세트로 섞지 않는다. 07번 이미지는 각 방향을 따로 생성했으므로 높이, 발 위치, 꼬리 연결을 대조한다. Left는 코가 화면 왼쪽, Right는 오른쪽을 향한다. 입력 슬롯의 방향 기준을 확인한다.
4. 게임용 **4K 텍스처**는 기존 사용자 요청이다. 추가 생성 시 Tripo 스킬과 당시 지원 옵션 및 크레딧 기준을 확인한다.
5. 두 자세를 하나의 캐릭터로 구현한다면 리깅 전에 어깨와 골반의 가동 범위를 검토한다. 척추를 굽힐 때 배가 눌리거나 앞다리가 몸통을 뚫는지, 네 발과 꼬리가 지면을 통과하는지 시험한다.

## 이전 모델과 검증 범위

| 산출물 | 상태 |
| --- | --- |
| [초기 로우폴리 GLB](../Models/HimalayanMarmot.glb) | 삼각형 2,316개, 2K, 리깅 없음. 입가 갈색 보정 완료. |
| [초기 4K 모델 폴더](../Models/Stylized/) | Marmot4K.blend, FBX, GLB 및 텍스처. 삼각형 13,814개, 본 16개, 재질 1개. 사용자가 외형을 거절한 버전이다. |

초기 4K 모델은 Blender에서 FBX와 GLB 재임포트 및 기본 포즈 변형을 확인했다. [Unity 재질 설정 메모](../Models/Stylized/README.md)가 있으나 Unity 실행 검증은 하지 않았다. 애니메이션 클립과 충돌체는 없다.

다른 PC나 새 체크아웃에서 이어갈 경우 Models/Clay07 폴더와 시안 파일이 실제로 있는지 먼저 확인한다.
