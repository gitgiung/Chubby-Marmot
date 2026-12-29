# 등 장식 10종

SampleScene에서 B로 다음 장식, Shift + B로 이전 장식을 고른다. 10번 다음은 장착 해제다. H로 머리 장식, F로 얼굴 장식을 독립적으로 선택할 수 있다. 선택은 플레이 중에만 유지되며 이동 능력과 충돌 범위는 그대로다. 두 플레이어는 Marmot.Pose.8을 사용하는 같은 버전으로 빌드한다.

[기본](Preview.png) · [기립](Stand.png) · [포복](Crawl.png) · [비만](Obese.png)

| 번호 | 장식 | 움직임 |
| --- | --- | --- |
| 01 | 해바라기 책가방 | 걸음에 맞춰 들썩임 |
| 02 | 침낭을 묶은 등산 배낭 | 걸음에 맞춰 들썩임 |
| 03 | 천사 날개 | 대기 중 가볍게 움직이고 점프할 때 날갯짓 |
| 04 | 거북 등껍질 | 등을 따라 고정 |
| 05 | 물방울무늬 리본 | 달리면 좌우로 흔들림 |
| 06 | 가죽끈 바게트 | 걸음에 맞춰 들썩임 |
| 07 | 쌍둥이 로켓 팩 | 등을 따라 고정 |
| 08 | 새우초밥 | 달리거나 뛰면 새우 꼬리가 까딱임 |
| 09 | 황금 태엽 | 이동할 때 회전 속도가 빨라짐 |
| 10 | 튜브 탄 오리 | 튜브 위에서 고개를 돌리며 몸이 들썩임 |

## 편집과 확인

[Blender 원본](Backwear.blend)에서 Source_ 다음에 같은 번호가 붙은 부품을 함께 표시한다. 03, 08, 09, 10번은 각각 두 부품이다. Backs.fbx는 Unity에서 MarmotBackwear가 읽는 공용 메시 모음이다. 머리 및 얼굴 장식과 같은 Palette.mat를 사용한다.

등 장식은 Spine 아래에서 움직인다. MarmotBackwear.Fit은 Marmot08-Sploot 메시의 중심선 근처 정점 782, 2781, 2787을 참고해 등 표면을 계산한다. Pelvis, Spine, Chest의 스키닝 가중치와 체형 및 포복 보정값을 사용한다. 일어설 때는 어깨 쪽으로 이동한다. 원본의 체형이나 리그가 달라지면 이 수치와 preview.py의 위치 계산을 함께 확인한다. 캣 휠에서는 탑승 동작을 적용한 후 장식 위치를 갱신한다.

프로젝트 루트에서 아래 명령을 실행하면 Backwear.blend, Assets/Marmot08/Resources/Headwear/Backs.fbx, Preview.png를 교체한다. 직접 편집한 모델은 별도로 보관한다.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b Models/Himalayan08-Rig-v4/Marmot08.blend --python-exit-code 1 -P Models/Backwear/build.py
```
