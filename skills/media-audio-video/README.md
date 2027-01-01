# 영상·오디오 (`media-audio-video`)

> 이 파일은 `scripts/build_index.py`가 만듭니다. 카테고리 설명은 `categories.yaml`에서 고치세요.

영상 편집과 제작, 음성 합성, 음악·효과음, 자막, 썸네일.

**찾는 단어:** 영상, video, 오디오, audio, 음성, tts, 음악, music, 효과음, sfx, 자막, subtitle, ffmpeg, 썸네일

## 스킬

| 스킬 | 설명 | 태그 | 상태 |
|---|---|---|---|
| [photo-song-motion-video](photo-song-motion-video/SKILL.md) | 모임·여행·가족 사진 여러 장으로 모션그래픽 영상을 만들고 AI 자작곡과 노래방 자막을 넣을 때 사용. 송년회·동창회·결혼·졸업·회고 영상, 사진 슬라이드쇼 영상, 뮤직비디오형 사진 영상, 박자에 맞춘 컷 편집, AI 노래 길이 줄이기, 잘못 부른 구절 지우기, 보컬 분리, 가사 싱크. photo slideshow video, motion graphics, year-end party or reunion video, AI song with vocals (VARCO Sound), karaoke captions, beat-synced editing, vocal separation, lyric alignment, HTML canvas to mp4. | photo-video, 사진영상, 송년회, 동창회, motion-graphics, 모션그래픽, karaoke, 노래방자막, ai-music, 자작곡, varco-sound, beat-sync, vocal-separation, 보컬분리, whisper, lyric-alignment, canvas, playwright, ffmpeg, pixel-art | stable |
| [pn-game-audio](pn-game-audio/SKILL.md) | 게임 효과음·기합·배경음을 생성 또는 편집하고 Unreal에 연결해 실제 재생과 음량을 검수한다. 후보 선정, 정확한 기합 발음과 부분 피치 편집, 명중 이벤트 연결, BGM 루프·전환, 무음 녹음과 저장 실패 진단에 사용한다. | unreal, audio, sfx, 효과음, 기합, bgm, elevenlabs, varco, loudness | stable |
| [web-fight-sound](web-fight-sound/SKILL.md) | 웹 브라우저 액션 게임의 타격음·검 부딪치는 소리·휘두르는 소리·기합·대사·배경음을 만들고 섞을 때 사용. "검 소리가 종소리 같다", "소리가 바뀌지 않았다", "휴대폰에서 안 들린다", "캐릭터 목소리가 없다" 같은 지적을 재서 고치기, 쇠울림 제거, 한 사람 목소리로 맞추기, WebAudio 믹서와 리미터, 소리 파일 캐시까지. web audio, sword clash, metal ringing, parry sound, hit sound, voice grunts, loudness, mobile speaker, OfflineAudioContext, VARCO Sound, ElevenLabs. | webaudio, 타격음, 효과음, 기합, 목소리, 종소리, 리미터, 믹서, 휴대폰, 캐시, sfx, varco, python, scipy | stable |
| [web-game-film](web-game-film/SKILL.md) | 브라우저에서 도는 3D 게임이나 웹 캐릭터를 유튜브·포트폴리오·스토어용 고해상도 영상으로 찍을 때 사용. 그래픽 카드가 없는 컴퓨터에서 1440p 60프레임 영상을 한 장씩 그려 만들기, 영상용 카메라와 콘티, 게임 소리를 시간에 맞춰 넣기, 장면 이어 붙이기, 전후 비교 사진 찍기까지. web game trailer, gameplay capture, offline rendering, headless Chromium, deterministic frame capture, SwiftShader, three.js video, youtube 1440p60, 게임 영상 촬영, 트레일러. | 영상, 트레일러, youtube, three.js, webgl, playwright, headless, swiftshader, ffmpeg, 60fps, 콘티, 카메라, 전후비교 | stable |
