#!/usr/bin/env python3
"""saved my bro の完成版の音を直す（docs/savedbro/plan.md 10節）。完成版の音から元の曲を引いて、声と効果音だけを取り出し、並べ直す。

使い方： python3 -I tools/bro_audio.py <完成版.mp4> <本編の元.mp4> <bro_wipe.mp4> <出力.wav> [つめる秒（無ければ 0.22）]

- 完成版の曲は、元の曲とぴったり同じ波（大きさだけ違う）なので、引けば声だけが残る。残りが小さいか（−45dBより下か）を必ず見る
- めたんの声の間（0.77〜1.19秒の無音）を少しつめる。0.39秒つめたら間が0.05秒になり、持ち主に「間隔早すぎん？」と言われた。0.22秒つめて、間を0.22秒残す。曲は中を切らず、最初から最後まで1本のまま
"""
import subprocess
import sys

import numpy as np

SR = 44100
OFFSET = 1.2                                                     # 完成版の0秒 ＝ 元の1.2秒
OLD = (.2988, .6983, 2.72, 2.74)                                 # 完成版の曲の倍率：声の間・そのほか・もどる秒
MUSIC, NARR, SFX, DONUT = 2.05, 1.42, .80, .90                   # 新しい大きさ
CLOSE = float(sys.argv[5]) if len(sys.argv) > 5 else .22         # つめる秒
SFX_BACK = .35 if CLOSE else 0                                   # 効果音を早める秒
GAIN = np.array([(0, .30), (2.89 - CLOSE, .30), (3.39 - CLOSE, 1), (27.30, 1), (27.60, .42), (29.30, .42), (29.42, .62), (29.70, .62),
                 (29.95, .36), (34.55, .36), (35.05, 1)]).T      # 声の間だけ曲を下げる（29.4〜29.7秒はメイスの音を少し残す）


def audio(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vn', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                       capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2).astype(np.float64)


def fit(x, n):
    return np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]


fin, src, wipe, dst = sys.argv[1:5]
X = audio(fin)
n = len(X)
t = np.arange(n) / SR
Y = fit(audio(src)[int(round(OFFSET * SR)):], n)
Z = fit(audio(wipe), n)
R = X - np.interp(t, [OLD[2], OLD[3]], OLD[:2])[:, None] * Y     # 声と効果音だけ
left = 10 * np.log10((R[6 * SR:26 * SR] ** 2).mean() + 1e-12)
print('曲を引いた残り（声の無い6〜26秒） %.0fdB' % left)
if left > -45:
    raise SystemExit('引けていない。OFFSET と OLD を測り直す')
out = Y * np.interp(t, *GAIN)[:, None] * MUSIC


def put(a, b, at, gain, fade_in=.006, fade_out=.02):
    x = R[int(a * SR):int(b * SR)].copy()
    i, o = int(fade_in * SR), int(fade_out * SR)
    x[:i] *= np.linspace(0, 1, i)[:, None]
    x[-o:] *= np.linspace(1, 0, o)[:, None]
    k = int(round(at * SR))
    out[k:k + len(x)] += x * gain


put(.03, .795, .03, NARR)                                        # 奈落の上で
put(1.185, 2.90, 1.185 - CLOSE, NARR)                            # ベッド1個に2人取り残されて
put(3.015, 3.62, 3.015 - SFX_BACK, SFX, .004, .06)               # 持ち主の効果音
out += Z * DONUT                                                 # ドーナツ本人の声
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-i', '-', '-af',
                'alimiter=limit=0.89:attack=3:release=80:level=false:latency=1', '-c:a', 'pcm_s16le', dst],
               input=out.astype(np.float32).tobytes(), check=True)
print('できた', dst, '%.2f秒' % (n / SR))
