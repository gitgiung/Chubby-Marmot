# 두 번째 시범

[영상](Shatter.mp4) · [Blender](Shatter.blend) · [장면 GLB](ShatterScene.glb) · [수련가 FBX](Shatter.fbx) · [수련가 GLB](Shatter.glb)

앞 장면 [작은 돌에 박치기하는 마멋](FirstTry.md)의 마지막 자세를 이어받은 24fps, 144프레임짜리 동작이다. 반복 재생하지 않는다. 카메라, 조명과 함께 편집하려면 Blender 장면을 사용한다. 장면 GLB에는 두 캐릭터와 바위, 파편의 움직임이 하나의 클립으로 들어 있다. 수련가만 내보낸 파일에는 파편이 없다.

| Blender 프레임 | 연출 |
| --- | --- |
| 1–24 | 마멋에서 화면을 넓히며 수련가가 내려다본다. |
| 25–45 | 한쪽 눈을 가늘게 뜨고 마멋을 살핀다. |
| 46–84 | 큰 바위를 향해 돌아서서 몸을 젖히고 기합을 넣는다. |
| 85–90 | 몸을 던져 이마의 혹으로 바위를 친다. |
| 91–110 | 38개 돌조각과 54개 작은 파편이 튀고 마멋이 움찔한다. |
| 111–144 | 수련가가 몸을 일으키고 다시 마멋을 본다. |

수련가만 게임에 연결할 때는 시작 후 89/24초에 타격 효과를 재생하고 90/24초에 바위를 파편으로 전환한다. Blender 장면의 파편은 시뮬레이션을 키프레임으로 저장했으므로 재생 시 물리 캐시가 필요 없다.

## 재생성

Blender 5.3으로 이 폴더에서 아래 명령을 실행하면 결과 파일을 덮어쓴다. 첫 명령은 FirstTry.blend를 읽는다. 두 번째 명령은 카메라와 조명을 제외하고 장면을 내보낸다.

```text
blender -b --factory-startup -P shatter.py -- export movie
blender -b --factory-startup Shatter.blend -P export_shatter_scene.py
```
