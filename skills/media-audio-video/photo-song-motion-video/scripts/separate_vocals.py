#!/usr/bin/env python3
"""보컬과 반주를 나눈다(CPU, 메모리 3GB쯤).  python3 separate_vocals.py song.wav out  → out_voc.wav, out_inst.wav

모델(Kim_Vocal_2, MDX-Net)은 처음 한 번 허깅페이스에서 받는다. 이미 있으면 --model 파일.
오래 걸리므로(2코어에서 노래 길이의 2배 안팎) 배경으로 돌리되, 명령 안에 &를 넣지 말 것(껍데기가 끝나며 함께 죽는다).
"""
import argparse
import os
import pathlib
import subprocess
import tempfile
import urllib.request

import numpy as np
import onnxruntime as ort
import soundfile as sf

URL = "https://huggingface.co/seanghay/uvr_models/resolve/main/Kim_Vocal_2.onnx"
a = argparse.ArgumentParser()
a.add_argument("song")
a.add_argument("out")
a.add_argument("--model", default=str(pathlib.Path.home() / ".cache" / "Kim_Vocal_2.onnx"))
o = a.parse_args()
if not os.path.exists(o.model):
    os.makedirs(os.path.dirname(o.model) or ".", exist_ok=True)
    urllib.request.urlretrieve(URL, o.model + ".part")
    os.rename(o.model + ".part", o.model)
N, HOP, F, T = 7680, 1024, 3072, 256
win = np.hanning(N + 1)[:-1].astype("f4")
so = ort.SessionOptions()
so.enable_cpu_mem_arena = so.enable_mem_pattern = False  # 켜 두면 8GB 환경에서 메모리 부족으로 죽는다
s = ort.InferenceSession(o.model, so, providers=["CPUExecutionProvider"])
name = s.get_inputs()[0].name
with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", o.song, "-ar", "44100", "-ac", "2", "-c:a", "pcm_f32le", tmp.name], check=True)
    x, sr = sf.read(tmp.name)
x = x.T
L = HOP * (T - 1)
trim = N // 2
gen = L - 2 * trim
n = x.shape[1]
pad = gen - n % gen
mix = np.concatenate([np.zeros((2, trim)), x, np.zeros((2, pad + trim))], 1)
w2 = np.zeros(L + N)
for t in range(T):
    w2[t * HOP:t * HOP + N] += win ** 2
out = []
for i in range(0, n + pad, gen):
    p = np.pad(mix[:, i:i + L], ((0, 0), (trim, trim)), mode="reflect")
    X = np.fft.rfft(np.stack([p[:, t * HOP:t * HOP + N] for t in range(T)], 1) * win, axis=-1).transpose(0, 2, 1)[:, :F]
    r = s.run(None, {name: np.stack([X[0].real, X[0].imag, X[1].real, X[1].imag]).astype("f4")[None]})[0][0]
    r[:, :3] = 0
    Z = np.zeros((2, N // 2 + 1, T), "c16")
    Z[0, :F], Z[1, :F] = r[0] + 1j * r[1], r[2] + 1j * r[3]
    fr = np.fft.irfft(Z.transpose(0, 2, 1), n=N, axis=-1) * win
    v = np.zeros((2, L + N))
    for t in range(T):
        v[:, t * HOP:t * HOP + N] += fr[:, t]
    out.append((v / np.maximum(w2, 1e-8))[:, trim:trim + L][:, trim:-trim])
    print(f"{min(i + gen, n) / sr:.0f}/{n / sr:.0f}초", flush=True)
v = np.concatenate(out, 1)[:, :n] * 1.009
sf.write(o.out + "_voc.wav", v.T, sr, subtype="FLOAT")
sf.write(o.out + "_inst.wav", (x - v).T, sr, subtype="FLOAT")
