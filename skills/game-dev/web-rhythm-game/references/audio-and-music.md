# 오디오 엔진·음악·효과음·음성

## 오디오 엔진 (`scripts/audio-engine.js`, `AudioEngine`)

| 메서드 | 하는 일 |
|---|---|
| `ensure()` | AudioContext 만들기·재개(첫 사용자 탭에서 부른다) |
| `decode(ab)` / `loadSample(name, url)` / `playSample(name, vol)` | 곡·효과음 불러오기 |
| `start(buffer, preroll)` / `stop()` / `pause()` / `resume()` | 곡 재생(시작 전 여유 시간) |
| `now()` | 지금 귀에 들리는 곡 위치(초). 출력 지연(최대 0.4초)을 뺀다 |
| `songTimeAt(perfMs)` | 입력 이벤트 시각(performance 시계)을 곡 위치로 |
| `setVolumes(music, sfx)` | 음악·효과음 볼륨 |
| `tone()` / `noise()` | 합성 재료(엔벌로프 포함) |
| `hit(g, judge, combo)` 등 | 타격·미스·콤보 끊김·UI·카운트다운·콤보 고지·연속·등급 상승·도장·틱·신기록·팡파르 합성음 |
| `clickAt(songT, accent)` | 곡 시간에 맞춘 메트로놈(보정용) |
| `voice(name, vol, prio)` | 아나운서 음성: 우선순위·음악 줄이기 |
| `preview(url, offset)` / `stopPreview()` | 곡 선택 미리듣기(스트리밍, 디코딩 없음) |

- 효과음은 대부분 합성이라 파일이 필요 없다. 타격음은 콤보에 따라 5음 음계로 오르게 하면 연속 타격이 멜로디처럼 들린다.
- 큰 환호 같은 실제 녹음은 샘플 파일로(MP3, 60KB 안팎).

## 음악 확보

1. **자작(`scripts/synth.py`)**: numpy로 킥·스네어·클랩·하이햇·베이스·플럭·패드·리드를 합성해 WAV로. 템포와 첫 박 위치를 정확히 알기 때문에 채보가 가장 정확하다. 곡은 `TRACKS` 사전에 코드 진행·패턴으로 추가. 결과 WAV는 `ffmpeg -i x.wav -b:a 160k x.mp3`.
2. **생성 AI 음원(VARCO Sound 등)**:
   - 음악 생성은 작업을 걸고(약 2분) 상태를 20~30초 간격으로 확인, 한 번에 하나씩. 결과는 MP3.
   - 효과음은 영어 프롬프트가 잘 된다("stadium crowd cheering").
   - 음성(TTS)은 목소리 목록에서 밝고 젊은 목소리를 골라 감정(happy/surprised)을 지정, 짧은 영어 외침으로.
   - 다운로드 주소는 1시간 뒤 만료된다(fileId는 영구). 작업 환경에서 다운로드가 막히면 링크를 사용자에게 바로 전달해 받아 첨부해 달라고 하고, 게임은 파일이 없어도 동작하게(매니페스트 방식) 만든다.
   - 생성 음원을 보여 줄 때는 "Powered by VARCO Sound"를 적는다.
   - **상업적 이용은 요금제에 따른다**(유료 플랜만 허용되는 경우가 많다). 판매 전에 이용약관과 생성 당시 요금제를 확인한다.
3. **무료 음원**: CC0 또는 CC-BY(출처 표기). 재배포 허용 범위를 확인하고 `THIRD_PARTY_NOTICES.md`에 적는다.
4. **사용자 음악**: 파일 선택 → 브라우저에서 `analyze()` → 채보 생성. 파일은 서버로 보내지 않는다(배포 문제 없음).

## 음원 형식·크기

- MP3 160kbps(곡), 96~112kbps(효과음). 곡 앞 무음은 분석에 문제없지만 `offset`이 커진다.
- 디코딩한 곡은 하나만 메모리에(`performance-mobile.md`).
