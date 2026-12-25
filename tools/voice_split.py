#!/usr/bin/env python3
"""2人の声が重なっている所を、機械（SepFormer）で2つに分ける。

使い方: <venv>/bin/python tools/voice_split.py <動画> <始めの秒> <終わりの秒> <出力の頭>
  → <出力の頭>_0.wav と _1.wav（16kHz）。どちらが本人かは、書き起こしか目で決める（順番は毎回ちがう事がある）。
準備: python3 -m venv <venv>
      <venv>/bin/pip install --index-url https://download.pytorch.org/whl/cpu torch torchaudio
      <venv>/bin/pip install speechbrain soundfile
だれの声かの見分け方: 左右の音の差（下の数）。本人のマイクは左右が同じなので小さく（−30dBより下）、見ている動画の中の声は大きい。
"""
import subprocess
import sys

import numpy as np
import soundfile as sf
import torch
from speechbrain.inference.separation import SepformerSeparation

f, a, b, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]


def sound(ch, sr):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-t', str(b - a), '-i', f, '-vn', '-f', 'f32le', '-ac', str(ch), '-ar', str(sr), '-'],
                       capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, ch).copy()


s = sound(2, 44100).astype(np.float64)
h = 4410
for i in range(0, len(s) - h, h):
    m, d = s[i:i + h].mean(1), (s[i:i + h, 0] - s[i:i + h, 1]) / 2
    e = 10 * np.log10((m ** 2).mean() + 1e-12)
    if e > -26:
        print('%.1f秒 大きさ %.0f 左右の差 %.0f dB' % (a + i / 44100, e, 10 * np.log10((d ** 2).mean() + 1e-12) - e))
x = sound(1, 16000)[:, 0]
with torch.no_grad():
    y = SepformerSeparation.from_hparams('speechbrain/sepformer-whamr16k', savedir=out + '_model').separate_batch(torch.from_numpy(x)[None])[0].numpy()
g = np.linalg.lstsq(y, x[:len(y)], rcond=None)[0]
for k in range(2):
    sf.write('%s_%d.wav' % (out, k), y[:, k] * g[k], 16000, subtype='FLOAT')
