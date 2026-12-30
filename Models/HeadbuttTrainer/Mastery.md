# 마멋의 박치기 성공

[전체 영상](HeadbuttLesson.mp4) · [마지막 장면](Mastery.mp4) · [Blender 편집본](Mastery.blend) · [장면 GLB](MasteryScene.glb)

수련가의 [두 번째 시범](Shatter.md)이 끝난 직후부터 6초 동안 이어지는 장면이다. 카메라와 조명은 Blender 편집본에 있다. GLB에는 두 캐릭터와 파편이 한 클립으로 들어 있다.

| 프레임 | 장면 시작 후 | 동작 |
| --- | --- | --- |
| 1–12 | 0초 | 누운 채 앞발과 뒷발을 당겨 몸을 웅크린다. |
| 13–24 | 0.50초 | 몸을 일으켜 두 뒷발로 착지한다. |
| 41 | 1.67초 | 눈매를 좁히고 작은 돌에 집중한다. |
| 64 | 2.63초 | 이마가 작은 돌에 닿는다. |
| 65 | 2.67초 | 돌이 19조각으로 갈라지고 작은 파편 26개가 튄다. |
| 98 | 4.04초 | 마멋이 수련가를 올려다본다. |
| 111 | 4.58초 | 수련가가 눈을 감고 끄덕인다. |
| 129 | 5.33초 | 마멋이 고개를 숙여 답한다. |

## 캐릭터별 파일

[마멋 FBX](MasteryMarmot.fbx)에는 28개 뼈와 눈매를 조절하는 Determined 셰이프 키가 있다. [수련가 FBX](MasteryTrainer.fbx)에는 22개 뼈와 표정이 있다. 두 파일 모두 캐릭터의 로컬 좌표로 내보냈다. 두 클립을 24fps에서 동시에 시작한다. Blender 장면에서 마멋의 배율은 0.67, 수련가는 1이다. 작은 돌과 파편은 장면 파일에만 포함된다.

## 다시 만들기

Blender 5.3으로 이 폴더에서 실행한다. 입력은 FirstTry.blend와 Shatter.blend다. 마지막 명령은 첫 실패, 수련가의 시범, 마멋의 성공 영상을 차례로 합친다. 기존 결과 파일을 덮어쓴다.

```text
blender -b --factory-startup -P mastery.py -- movie
blender -b --factory-startup Mastery.blend -P export_mastery.py
blender -b --factory-startup -P join_lesson.py
```
