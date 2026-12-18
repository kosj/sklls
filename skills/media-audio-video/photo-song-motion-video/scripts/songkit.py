"""노래 도구들이 함께 쓰는 부품: 16kHz 읽기, 위스퍼, 강제 정렬, 음절 수."""
import os
import re
import subprocess

import numpy as np

MODEL = os.environ.get("WHISPER_MODEL", "deepdml/faster-whisper-large-v3-turbo-ct2")


def load16(path):
    """ffmpeg로 직접 풀어 넘긴다(받아쓰기 라이브러리의 디코더가 깨지는 환경이 있다)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ar", "16000", "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def whisper(threads=2):
    from faster_whisper import WhisperModel
    return WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=threads)


def hear(m, y, a, b, lang="ko"):
    """a~b초만 잘라 받아쓴다. 긴 노래를 통째로 넣으면 전주에서 없는 말을 지어낸다."""
    seg, _ = m.transcribe(y[int(a * 16000):int(b * 16000)], language=lang, beam_size=5, condition_on_previous_text=False)
    return [(a + s.start, a + s.end, s.text.strip(), s.avg_logprob) for s in seg]


def align(m, y, a, b, text, lang="ko"):
    """a~b초에서 text를 불렀다고 보고 낱말 시각을 잰다. (점수, [[낱말, 시작, 끝], ...]). 점수는 0에 가까울수록 잘 들린다."""
    from faster_whisper.tokenizer import Tokenizer
    tok = Tokenizer(m.hf_tokenizer, True, task="transcribe", language=lang)
    f = m.feature_extractor(y[int(a * 16000):int(b * 16000)])
    n = min(f.shape[-1], 3000)
    f = np.pad(f[:, :3000], ((0, 0), (0, 3000 - n)))
    t = tok.encode(" " + text)
    r = m.model.align(m.encode(f), tok.sot_sequence, [t], [n], median_filter_width=7)[0]
    words, wt = tok.split_to_word_tokens(t + [tok.eot])
    ti, tm = np.array(r.alignments).T
    starts = tm[np.pad(np.diff(ti), (1, 0), constant_values=1).astype(bool)] / 50
    bd = np.pad(np.cumsum([len(w) for w in wt[:-1]]), (1, 0))
    at = lambda k: round(float(a + starts[min(k, len(starts) - 1)]), 2)
    out = [[w.strip(), at(bd[i]), at(bd[i + 1])] for i, w in enumerate(words[:-1])]
    return float(np.mean(np.log(np.array(r.text_token_probs) + 1e-9))), out


def syllables(w):
    """부를 때의 음절 수. 2026년 → 이천이십육년 = 6."""
    def num(m):
        s, n = m[0], 0
        for i, d in enumerate(s):
            u = len(s) - 1 - i
            if d != "0":
                n += (0 if d == "1" and u else 1) + (1 if u else 0)
        return "가" * max(1, n)
    w = re.sub(r"\d{1,4}", num, w)
    return max(1, len(re.findall(r"[가-힣]", w)) or len(re.findall(r"[aeiouy]+", w.lower())))
