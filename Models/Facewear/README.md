# 얼굴 장식 9종

SampleScene에서 F로 다음 얼굴 장식을 선택하고 Shift + F로 이전 장식으로 돌아간다. 맨얼굴도 선택할 수 있다. H와 Shift + H는 머리 장식만 바꾼다. 선택은 플레이 중에만 유지된다. 두 플레이어는 같은 빌드를 사용한다. Marmot.Pose.8에 얼굴과 머리 장식 번호가 따로 들어간다.

[얼굴 장식](Preview.png) · [비만 체형](Obese.png) · [머리 장식 조합](Pairs.png) · [Blender 원본](Facewear.blend)

| 번호 | 장식 | 모델 |
| --- | --- | --- |
| 01 | 동그란 금테 안경 | Scholar |
| 02 | 검은 선글라스 | Shades |
| 03 | 사슬 달린 외알안경 | Monocle |
| 04 | 하트 안경 | Hearts |
| 05 | 스노클과 물안경 | Diver |
| 06 | 갈매기 눈썹 | Frown |
| 07 | 말린 콧수염 | Moustache |
| 08 | 별 볼터치와 광대 코 | Clown |
| 09 | 계란 프라이 안경 | SunnySide |

MarmotFacewear가 체형에 따라 장식의 폭과 높이를 보정한다. 눈썹은 주기적으로 움직인다. 눈썹과 콧수염, 광대 코는 식사 중 Nibble 값에 반응한다.

Blender에서 Source_로 시작하는 장식의 뷰포트와 렌더 표시를 바꿔 착용을 확인한다. Unity에서는 Assets/Marmot08/Resources/Headwear/Faces.fbx의 메시를 하나씩 선택해 Head에 붙인다. 머리 장식과 같은 Palette.mat를 사용한다.

프로젝트 루트에서 다음 명령을 실행하면 Facewear.blend, Faces.fbx, Preview.png를 다시 만든다. 직접 편집한 데이터는 먼저 따로 보관한다. 공통 도형 및 내보내기 코드는 Models/wearable.py에 있다.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b Models/Himalayan08-Rig-v4/Marmot08.blend --python-exit-code 1 -P Models/Facewear/build.py
```
