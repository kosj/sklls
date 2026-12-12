# VARCO로 많은 장면을 한 번에 편집하기

VARCO 커넥터(`mcp__VARCO_3D__*`) 기준이다. 다른 이미지 편집 API도 '그림마다 작업 하나, 묶어서 실행, 상태 확인, 끝까지 받기'는 같다.

## 시작 전에

- `get_node_catalog`, `get_account_and_pricing`으로 노드와 남은 포인트를 본다. `EditImage` 1장에 약 50포인트다.
- 작업할 플로의 id를 정하고 **모든 호출에 `flowId`를 준다**. 생략하면 사용자가 브라우저에서 마지막으로 연 다른 플로에 노드가 생긴다.
- 대상 목록을 파일로 만든다: `todo.json` = `[{"k": 장면이름, "url": "/api/objects/<원본 hash>.png", "who": "WHO 문구"}, ...]`.
  원본은 '지금 게임에 들어 있는 그림을 만든 바로 그 편집 원본'이어야 한다. 로컬 그림과 원본 PNG의 상관이 1.0에 가까운지 확인한다.

## 노드 만들기

`sourceImage`는 값 하나만 받는다(여러 개를 넣으면 'must be a single value'). 그림마다 노드를 하나씩 만든다.

```json
{
  "flowId": "<flow id>",
  "nodeType": "EditImage",
  "x": 37600, "y": 0,
  "intrinsic": {
    "count": [{"type": "int", "value": 1}],
    "aspectRatio": [{"type": "string", "value": "16:9"}],
    "model": [{"type": "string", "value": "gpt-image-2.5-flare"}],
    "sourceImage": [{"type": "image", "url": "/api/objects/<원본 hash>.png"}],
    "reference": [{"type": "image", "url": "/api/objects/<캐릭터 시트 hash>.png"}],
    "referenceText": [{"type": "string", "value": "<prompts.md 4번 문장, WHO만 바꿈>"}]
  }
}
```

- 15개씩 만들고(세로로 y += 700, 묶음마다 x += 800) 받은 노드 id를 바로 `ids.json`(`{"장면이름": "노드 id"}`)에 더한다.
- 15개를 한 번의 `run_flow(scope=[...])`로 돌린다. 기다리는 동안 다음 15개를 만든다.

## 상태 확인과 받기

- 플로가 크면 `get_flow_graph` 결과가 파일로 저장된다. 그 경로를 그대로 쓴다.
  ```bash
  python3 scripts/varco_results.py <저장된 결과 파일> ids.json urls.json --download raw/
  ```
- 'running'은 정상이다. 몇 분 뒤 다시 본다(1장에 1~3분).
- 실패한 노드는 출력된 id 목록으로 `run_flow`를 다시 부른다(새 노드를 만들지 않는다). 재실행 비용도 장당 같다.
- 받은 PNG는 끝까지 열어 확인한다. 중간에 끊긴 파일은 크기가 그럴듯해도 합성 단계에서 'Truncated File Read'로 실패한다. `varco_results.py`는 잘린 파일을 다시 받는다.
- 결과 주소는 `https://3d.varco.ai/api/objects/<hash>.png`다.

## 합성과 검수

```bash
python3 scripts/compose.py src/<k>.png raw/<k>.png comp/<k>.jpg --focus --base game/images/bg_<k>.jpg
python3 scripts/review_pairs.py game/images comp review/r.jpg --before-prefix bg_ --per-sheet 24
```

- `src/<k>.png`는 편집에 넣은 원본(`todo.json`의 url)을 받은 것이다. 차이는 원본과 편집본으로 계산하고, 합성은 지금 게임 그림(`--base`) 위에 한다.
- 출력의 '전체 평균 차이'가 3~7이면 정렬이 맞다. 훨씬 크면 편집본이 밀린 것이니 다시 생성한다.
- 검수표는 모두 본다. 이번 작업 137장에서 실제로 걸린 것은 거울에 비친 모습 한 곳이었다(`--focus`가 뒷모습만 잡음 → `--box`로 한 번 더).
- 합성 결과를 게임 폴더에 넣기 **전에** 검수표와 비교 이미지를 만든다. 넣은 뒤에는 '전' 그림이 덮여 git에서 꺼내야 한다.

## 이번 규모 (참고)

장면 137장 + 시트 후보 4장 + 표정 시트 2장, 약 7,150포인트. 15장씩 9번 실행, 실패 2장은 같은 노드 재실행으로 해결.
