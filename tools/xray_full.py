#!/usr/bin/env python3
"""透視中に友達と目が合った結果：編集の土台（1080×1920・60コマ・字は無し）を作る。長さは3通り。

本編＝Kajuto「We agree not to xray but..」。頭を切るだけで、中は切らない・速さも変えない・大きさも変えない。
  mid   14.617秒〜最後（21.50秒）。ダイヤの壁に着く → 横を向いたら友達がいる → 空を見てごまかす → …（12/28 から、これをすすめる）
  short 20.783秒〜最後（15.33秒）。遠くから見つめ合う所の途中から
  full  0秒〜最後（36.12秒）。切らない形（比べるため）
顔＝DrDonut Clips「farex caught using x-ray」の 33.20〜47.65秒（1度も切れていない所。同じ部屋・同じ姿勢）。
      本人がだまっている 33.25〜36.6秒の上を、とばずに行ったり来たりしてのばす（PATH）。ワイプの36.63秒から後は、そのままの速さ（声と口がずれない）。
声＝ドーナツ本人の英語を4つ。口が動く所には全部声を入れる（口パクにしない）。相手（Farex）の「What?」2つと、最後の大きな音は入れない。
音＝本編の曲。めたんの声の間と、ドーナツの声の間だけ下げて、なめらかに戻す。

使い方: <venv>/bin/python -I tools/xray_full.py <本編（1080×1920・60コマ）> <ワイプの画（顔カメラの所・720×422）> <ワイプの音> <出力.mp4> [mid|short|full]
"""
import subprocess
import sys

import cv2
import numpy as np

SRC, FACE, VOICE, OUT = sys.argv[1:5]
MODE = sys.argv[5] if len(sys.argv) > 5 else 'mid'
FPS, F0, F1 = 60, {'mid': 877, 'short': 1247, 'full': 0}[MODE], 2167
NF = F1 - F0
LEN = NF / FPS
GY, GH, PY = 360, 1200, 410                          # ゲームの画（元の360〜1559行）を、410行から置く
WX, WY, WW, WH = 0, 410, 402, 268                    # ワイプの場所と大きさ
FX, FY, FW, FH = 246, 138, 372, 248                  # 顔カメラの切り取り（紫の帯は387行から下なので入らない）
SHIFT = 11.51 + F0 / FPS                             # ワイプの秒 ＝ 元の秒 ＋ 11.51（声が場面に合う置き方）
KNEE = 36.627 - SHIFT                                # ここまでは、だまっている所を行ったり来たり
LO, HI, SOFT = 33.25, 36.45, .6
# ドーナツの声（ワイプの始め, 終わり, 何倍）
SAY = [(36.83, 37.98, 1.75), (39.90, 41.02, 1.75), (41.93, 44.14, 1.7), (46.17, 47.12, 1.9)]


def gain():
    """曲の大きさ（この動画の秒, 何倍）。声の 0.25秒前から下げて、終わって 0.4秒で戻す"""
    g = [(0, .30), (2.45, .30), (2.95, 1)]
    for a, b, _ in SAY:
        a, b = a - SHIFT, b - SHIFT
        up = min(1, .4 + (a - .25 - g[-1][0]) / .4 * .6) if g[-1][1] < 1 else 1
        if g[-1][1] < 1:
            g.append((g[-1][0] + .4, up))
        g += [(max(a - .25, g[-1][0] + .01), up), (a, .40), (b + .05, .40)]
    return g + [(LEN - .08, .9)]


GAIN = gain()
SR = 48000


def pcm(path, a, n):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(r, np.float32).reshape(-1, 2)
    i = int(round(a * SR))
    y = np.zeros((n, 2), np.float32)
    y[:len(x[i:i + n])] = x[i:i + n]
    return y


def planes(raw, w, h):
    a = np.frombuffer(raw, np.uint8)
    n, q = w * h, w * h // 4
    return a[:n].reshape(h, w), a[n:n + q].reshape(h // 2, w // 2), a[n + q:n + 2 * q].reshape(h // 2, w // 2)


N = int(round(LEN * SR))
t = np.arange(N) / SR
gx, gy = np.array(GAIN).T
mix = pcm(SRC, F0 / FPS, N) * np.interp(t, gx, gy)[:, None]
for a, b, g in SAY:
    m = int((b - a) * SR)
    s = pcm(VOICE, a, m) * g
    r = int(.025 * SR)
    s[:r] *= np.linspace(0, 1, r)[:, None]
    s[-r:] *= np.linspace(1, 0, r)[:, None]
    k = int(round((a - SHIFT) * SR))
    m = min(m, N - k)
    mix[k:k + m] += s[:m]
i = int(.015 * SR)
mix[:i] *= np.linspace(0, 1, i)[:, None]
mix[-i:] *= np.linspace(1, 0, i)[:, None]

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', FACE, '-vf', 'fps=60,crop=%d:%d:%d:%d,format=yuv420p' % (FW, FH, FX, FY), '-f', 'rawvideo', '-'],
                     capture_output=True, check=True).stdout
FB = FW * FH * 3 // 2
D = np.frombuffer(raw, np.uint8).reshape(-1, FB)
T = np.arange(NF) / FPS
k = max(1, round((KNEE - (36.627 - LO) / .85) / ((HI - LO) / .8) / 2) * 2) if KNEE > 5 else 0      # 行ったり来たりの回数（偶数）
if k:
    first = (KNEE - (36.627 - LO) / .9) / k
    X, W = [first * i for i in range(k + 1)] + [KNEE, LEN], [LO if i % 2 == 0 else HI for i in range(k + 1)] + [36.627, LEN + SHIFT]
else:
    X, W = [0, KNEE, LEN], [LO, 36.627, LEN + SHIFT]
q = np.arange(-18, 19) / 60
h = np.cos(q / SOFT * np.pi) ** 2
w = sum(np.interp(T + a, X, W) * c for a, c in zip(q, h)) / h.sum()
w = np.where(T > KNEE + .3, T + SHIFT, w)
print('道すじ', [(round(float(x), 2), round(float(y), 2)) for x, y in zip(X, W)], '1コマで進む一番大きい量 %.3f秒' % np.abs(np.diff(w)).max())
print('ワイプの使う所 %.2f〜%.2f秒' % (w.min(), w.max()), len(D))

TAG = ['-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']
src = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-an', '-vf', 'trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS,crop=1080:%d:0:%d' % (F0, F1, GH, GY),
                        '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], stdout=subprocess.PIPE)
snd = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-i', '-', '-af', 'alimiter=limit=0.89:attack=3:release=80:level=false:latency=1',
                        '-c:a', 'pcm_s16le', OUT + '.wav'], stdin=subprocess.PIPE)
snd.communicate(mix.astype(np.float32).tobytes())
out = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-s', '1080x1920', '-r', str(FPS)] + TAG[:2] + ['-i', '-', '-i', OUT + '.wav', '-map', '0:v', '-map', '1:a',
                        '-c:v', 'libx264', '-crf', '13', '-preset', 'veryfast'] + TAG + ['-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
Y, U, V = np.full((1920, 1080), 16, np.uint8), np.full((960, 540), 128, np.uint8), np.full((960, 540), 128, np.uint8)
GB = 1080 * GH * 3 // 2
for n in range(NF):
    g = src.stdout.read(GB)
    if len(g) < GB:
        print('足りないコマ', n)
        break
    f = D[min(int(round(w[n] * FPS)), len(D) - 1)]
    for A, p, s in zip((Y, U, V), planes(g, 1080, GH), (1, 2, 2)):
        A[PY // s:(PY + GH) // s] = p
    for A, p, s in zip((Y, U, V), planes(f, FW, FH), (1, 2, 2)):
        A[WY // s:(WY + WH) // s, WX // s:(WX + WW) // s] = cv2.resize(p, (WW // s, WH // s), interpolation=cv2.INTER_CUBIC)
    for A in (Y, U, V):
        out.stdin.write(A.tobytes())
out.stdin.close()
out.wait()
src.wait()
print(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,width,height,r_frame_rate,nb_frames:format=duration,size', '-of', 'csv=p=0', OUT],
                     capture_output=True, text=True).stdout.replace('\n', ' '))
