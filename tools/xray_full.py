#!/usr/bin/env python3
"""透視中に友達と目が合った結果：編集の土台（15.33秒・60コマ・字は無し）を作る。

本編＝Kajuto「We agree not to xray but..」の 20.783秒（1247コマ目。曲の拍の所）〜最後。頭を切るだけで、中は切らない・速さも変えない・大きさも変えない。
顔＝DrDonut Clips「farex caught using x-ray」の 33.20〜47.61秒（1度も切れていない所。同じ部屋・同じ姿勢で、口元は手でかくれている）。
      0〜4.51秒は、だまって見ている所を 0.80倍の速さで使う。4.51秒から後は、そのままの速さ（声と口がずれない）。
声＝ドーナツ本人の英語を3つだけ。相手（Farex）の「What?」2つと、最後の大きな音は入れない。
音＝本編の曲。めたんの声の間と、ドーナツの声の間だけ下げて、なめらかに戻す。

使い方: <venv>/bin/python -I tools/xray_full.py <本編（1080×1920・60コマ）> <ワイプの画（顔カメラの所・720×422）> <ワイプの音> <出力.mp4>
"""
import subprocess
import sys

import cv2
import numpy as np

SRC, FACE, VOICE, OUT = sys.argv[1:5]
FPS, F0, F1 = 60, 1247, 2167
NF = F1 - F0
LEN = NF / FPS
GY, GH, PY = 360, 1200, 410                          # ゲームの画（元の360〜1559行）を、410行から置く
WX, WY, WW, WH = 0, 410, 402, 268                    # ワイプの場所と大きさ
FX, FY, FW, FH = 246, 138, 372, 248                  # 顔カメラの切り取り（紫の帯は387行から下なので入らない）
KNEE, SHIFT, START = 4.507, 32.293, 33.20            # 4.51秒までゆっくり。そこから先は「ワイプの秒＝この動画の秒＋32.293」
# ドーナツの声（ワイプの始め, 終わり, 何倍）
SAY = [(36.83, 37.98, 1.75), (39.90, 41.02, 1.75), (46.17, 47.12, 1.9)]
# 曲の大きさ（この動画の秒, 何倍）
GAIN = [(0, .30), (2.45, .30), (2.95, 1), (4.27, 1), (4.50, .40), (5.70, .40), (6.07, 1), (7.32, 1), (7.57, .40), (8.77, .40), (9.17, 1),
        (13.54, 1), (13.84, .42), (14.84, .42), (15.22, .9)]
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
w = np.where(T < KNEE, START + T * (KNEE + SHIFT - START) / KNEE, T + SHIFT)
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
