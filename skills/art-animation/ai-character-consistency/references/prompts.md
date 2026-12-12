# 프롬프트 틀

모두 영어로 쓴다. 이미지 편집 모델(VARCO의 `gpt-image-2.5-flare` 기준)은 영어 지시를 가장 잘 따른다.
나이는 항상 숫자로, 인물은 캐릭터 시트와 같은 묘사로 쓴다. 글자는 깨져 나오므로 마지막에 글자 금지를 붙인다.

## 1. 캐릭터 시트 (인물 × 나이대)

```
Character reference sheet of [이름 대신 묘사: a Korean man about 42 with thin rectangular glasses],
[화풍: same 3D animated feature film style as the source image].
Front view and three-quarter view, neutral expression, plain light background.
[얼굴형·피부·머리: youthful full face, smooth healthy skin, black hair with a little light gray only at the temples and sideburns, top of the head black].
[고유 소품: black wrist brace on the right wrist]. No text or letters.
```

- 다음 나이대 시트는 **이전 나이대 시트를 원본으로** 편집해 만든다. 얼굴이 같은 사람으로 이어진다.
- 후보를 2~4장 만들고, 상대역이 함께 나오는 장면 2장에 시험 편집한 뒤 사용자가 고른다.
- 나이를 흰머리 양으로만 표현하지 않는다. 얼굴형·피부·머리색을 함께 적어야 '젊은 얼굴에 흰머리'가 되지 않는다.

## 2. 새 장면·컷

원본 장면(같은 장소의 기준 그림)을 `sourceImage`로, 캐릭터 시트를 `reference`로 넣는다.

```
Same 3D animated feature film style, character designs and warm cinematic lighting as the source image.
New shot: [장소], [시간·빛]. [누가: 나이를 숫자로, 시트와 같은 묘사] [무엇을 하는지], [표정]. [소품].
No text or letters.
```

## 3. 한 군데만 고치기

```
Keep this exact image unchanged: same composition, framing, characters, faces, poses, lighting and every object in the same place.
Fix only one detail: [고칠 것 하나를 구체적으로]. Nothing else changes. No text or letters.
```

- 손·좌우처럼 헷갈리는 수정은 화면 기준으로 쓴다: "his LEFT arm (on the right side of the image) ends in a left hand, palm up, thumb toward the viewer".
- 헷갈리는 수정은 표현을 달리한 프롬프트 두 개를 동시에 돌려 나은 쪽을 고른다.
- 결과는 그대로 쓰지 않고 `compose.py`로 고친 곳만 원본에 합성한다.

## 4. 여러 장면에서 한 인물의 모습 바꾸기 (나이 맞추기)

모든 장면에 **같은 시트, 같은 문장**을 쓰고, 인물을 가리키는 부분(WHO)만 장면마다 바꾼다.

```
Keep this exact image unchanged: composition, framing, lighting, colors, background, every other person and every object.
Change only the father, WHO: redraw his hair and face to match the man in the reference sheet -
about 42, youthful full face, smooth healthy skin, black hair with a little light gray only at the temples and sideburns,
top of the head black. Keep his pose, expression, glasses, clothes and hands. Do not change anyone else. No text.
```

WHO 예시 (위치·옷·행동으로 특정하고, 헷갈릴 사람은 괄호로 제외):

| 장면 | WHO |
| --- | --- |
| 기본 | the Korean man with thin rectangular glasses |
| 두 사람 | the man with glasses in the navy hoodie on the left (not the young man without glasses) |
| 병원 | the man with glasses lying in the hospital bed on the right |
| 결혼식 | the groom with glasses in the navy suit |
| 노인과 함께 | the man with glasses in the navy hoodie on the right (not the white-haired grandfather) |
| 거울 | the man in the light blue shirt, both his back view on the left and his reflection in the mirror on the right |
| 유리창 | the man with glasses whose reflection is seen in the window glass on the left (not the man in the dark suit inside the shop) |

- 다른 사람이 흰머리 노인이면 반드시 제외한다. 모델이 '나이 든 사람'을 잘못 고른다.
- 표정 얼굴 세트(16종)도 같은 시트로 다시 만든다. 장면만 바꾸면 대사창 얼굴과 장면 속 얼굴이 달라진다.
