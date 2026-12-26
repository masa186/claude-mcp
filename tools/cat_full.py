#!/usr/bin/env python3
"""猫が奈落に取り残された結果：編集の土台（38.27秒・字は無し）と、ワイプだけの動画を作る。

本編＝Voidlay「How i saved my cat in my hardcore world」の 4.400秒（132コマ目）〜最後。頭を切るだけで、中は切らない・速さも変えない。
      最初の0.77秒だけ、猫に寄せて（1.7倍）から元の大きさまで引く（ZOOM）。寄せの中心は猫について行く（CAT）。
顔＝DrDonut Clips「how did he save himself」の 18.3〜27.7秒（1度も切れていない所。この間、本人は話していない）。
      14.4〜16.0秒は、ゲームの人の「nie, nie…」に合わせて口が動くので使わない（声なしで使うと口パクに見える）。
      その時間の上を、とばずに動く（PATH）。見ているだけの所はゆっくり・行ったり来たりさせてのばす。顔の形・明るさは変えない。
音＝本編の音だけ。めたんの声の間だけ下げて（GAIN）、なめらかに戻す。切らない。全体を足す（元が −20.6 LUFS と小さい）。

使い方: <venv>/bin/python -I tools/cat_full.py <本編の画（1080×1920）> <本編の音の入った物> <ドーナツ.mp4> <出力フォルダ> [<犬1> <犬2> <声.wav>]
        （venv には numpy と opencv がいる）→ cat_full.mp4・cat_wipe.mp4
差しこみ（12/26 夕方・3つ目の土台）：猫と会えてから、ポータルに着くまで（27.267〜34.300秒）は「His dog was waiting for him...」の顔にする。
      前と後ろは、画面全体が切りかわる所とぴったり同じコマ（818・1029）。まん中の切りかわり（881）で、話す所 → だまって笑う所に替える。
        犬1（27.267〜29.367秒）：元の23.667秒から、そのままの速さ。本人の声「He's been there forever」つき
        犬2（29.367〜34.300秒）：元の15.45〜18.20秒。だまって笑って見ている（0.8倍の速さで進んで、もどる）
      作り方（犬.mp4 は 720×1280・60コマ）：
        ffmpeg -ss 23   -t 2.8 -i 犬.mp4 -an -vf fps=30,crop=560:404:60:0 犬1.mkv
        ffmpeg -ss 15.4 -t 2.9 -i 犬.mp4 -an -vf fps=60,crop=560:404:60:0 犬2.mkv
        声.wav：犬の動画から曲を取りのぞいた物（torchaudio の HDEMUCS の vocals）の、23.667秒から2.1秒ぶん
      ねらい：前の土台は、25〜35秒の10秒間、口を開けたままに見えた（じっとした所をのばしすぎた）。
"""
import subprocess
import sys

import cv2
import numpy as np

SRC, SND, DD, OUT = sys.argv[1:5]
DOG1, DOG2, VOICE2 = sys.argv[5:8] if len(sys.argv) > 7 else (None, None, None)
FPS, F0, NF = 30, 132, 1148                          # 本編は1280コマ。頭の132コマを切る
LEN = NF / FPS
GY, GH, PY = 374, 1172, 410                          # 本編のゲームの画（元の374〜1545行）を、410行から置く（上は題の黒い所）
WX, WY, WW, WH = 0, 376, 402, 268                    # ワイプの場所と大きさ
FX, FY, FW, FH = 190, 140, 396, 264                  # 顔カメラ（上の y0〜407）の切り取り
ZOOM = (1.7, 3, 23)                                  # 何倍から・何コマ目から引き始め・何コマ目で元の大きさ（ベッドがこわれるのは30コマ目）
# 寄せの中心（画面の割合）。猫の場所をコマごとに目で測った。頭の9コマは、下の鎧のアイコンがのぞかないように少し上
CAT = [(.475, .515), (.47, .505), (.47, .485), (.465, .48), (.465, .49), (.47, .505), (.475, .53), (.485, .56), (.50, .58), (.515, .58), (.545, .57), (.57, .565),
       (.605, .555), (.64, .555), (.67, .575), (.69, .605), (.72, .65), (.75, .70), (.77, .79), (.78, .85), (.775, .86), (.775, .86), (.775, .86)]
# 道すじ（この動画の秒, ドーナツの秒）。となりの点とつながっているので、顔が急に飛ぶ所は無い
PATH = [
    (0.00, 23.10), (0.95, 23.60), (1.75, 25.25),     # 見る → 1.0秒にベッドがこわれて、口が開く
    (3.30, 25.00), (6.30, 22.00),                    # 口を開けたまま → 閉じる
    (8.90, 22.60), (9.50, 22.20),                    # パールを見る
    (11.90, 19.80), (13.40, 18.30),                  # 届かない → 目をそらす → 真顔
    (14.90, 19.80), (17.85, 22.75),                  # 猫をもう一度見る所 → 身を乗り出す
    (18.90, 25.20), (20.70, 24.95),                  # 17.93秒：猫を置いて飛ぶ → 口が開く
    (23.70, 22.50), (25.00, 23.50),                  # 石をほる所を見る
    (27.20, 25.55), (28.30, 26.30),                  # 橋がとどく → 27.27秒：猫と会えて、笑う
    (30.60, 25.95), (32.60, 26.35), (34.40, 26.05),  # 笑ったまま見る
    (36.20, 27.10), (LEN, 27.70),                    # 一緒に帰る → 大きな笑顔
]
SOFT = 0.6                                           # 折り返しの角を丸める秒
LO, HI = 16.05, 27.74                                # ここから外へ出ない（前は口パクになる所・後ろは動画の終わり）
# 曲の大きさ（この動画の秒, 何倍）と、全体に足す dB
GAIN, UP = [(0.0, .30), (2.40, .30), (2.90, 1.0)], 5.8
SR = 48000
INS = (818, 881, 1029)                               # 犬1の始まり・犬2の始まり・元の顔にもどるコマ（どれも画面全体が切りかわる所）
INS_UP = 8.0                                         # 本人の声に足す dB
CROP2 = (34, 98, 456, 304)                           # 犬の顔の切り取り（頭の大きさと場所を、元の顔に合わせた）
PATH2 = [(29.367, 15.47), (32.75, 18.18), (34.30, 16.94)]   # 犬2の道すじ
if DOG1:
    GAIN += [(27.30, 1.0), (27.50, .30), (29.12, .30), (29.42, 1.0)]
    PATH = [q for q in PATH if q[0] <= 27.2] + [(34.20, 26.62), (36.20, 27.15), (LEN, 27.70)]   # もどった所は、はじめから笑顔


def planes(raw, w, h):
    a = np.frombuffer(raw, np.uint8)
    n, q = w * h, w * h // 4
    return a[:n].reshape(h, w), a[n:n + q].reshape(h // 2, w // 2), a[n + q:n + 2 * q].reshape(h // 2, w // 2)


def straight(t, path=None):
    x, y = np.array(path or PATH).T
    r = np.interp(t, x, y)
    r = np.where(t < x[0], y[0] + (t - x[0]) * (y[1] - y[0]) / (x[1] - x[0]), r)
    return np.where(t > x[-1], y[-1] + (t - x[-1]) * (y[-1] - y[-2]) / (x[-1] - x[-2]), r)


w = np.arange(-30, 31) / 30 * SOFT / 2
k = np.cos(w / SOFT * np.pi) ** 2
pos = sum(straight(np.arange(NF) / FPS + a) * b for a, b in zip(w, k)) / k.sum()
pos = np.clip(pos, LO, HI)
print('ドーナツの使う所 %.2f〜%.2f秒・1コマで進む一番大きい量 %.3f秒' % (pos.min(), pos.max(), np.abs(np.diff(pos)).max()))

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', DD, '-vf', 'fps=30,crop=%d:%d:%d:%d,format=yuv420p' % (FW, FH, FX, FY), '-f', 'rawvideo', '-'],
                     capture_output=True, check=True).stdout
FB = FW * FH * 3 // 2
D = np.frombuffer(raw, np.uint8).reshape(-1, FB)
speed = np.abs(np.gradient(pos)) * FPS


def dog(f, fps):
    x, y, a, b = CROP2
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'crop=%d:%d:%d:%d,scale=%d:%d:flags=area,format=yuv420p' % (a, b, x, y, FW, FH), '-fps_mode', 'passthrough',
                        '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, FB)


F2 = {}
if DOG1:
    d1, d2 = dog(DOG1, 30), dog(DOG2, 60)
    for n in range(INS[0], INS[1]):
        F2[n] = d1[n - INS[0] + 20]                  # 23.0 + 20/30 = 23.667秒から
    for n in range(INS[1], INS[2]):
        q = sum(float(straight(np.array([n / FPS + a]), PATH2)[0]) * b for a, b in zip(w / 2, k)) / k.sum()
        F2[n] = d2[min(max(int(round((q - 15.4) * 60)), 0), len(d2) - 1)]


def face(n):
    """この動画の n コマ目の顔。ゆっくりの所だけ、となりのコマと混ぜる（速い所で混ぜると二重に見える）"""
    if n in F2:
        return F2[n]
    s = pos[n] * FPS
    if speed[n] > .7:
        return D[min(int(round(s)), len(D) - 1)]
    i, f = int(s), s % 1
    return (D[i] * (1 - f) + D[min(i + 1, len(D) - 1)] * f + .5).astype(np.uint8)


c = np.array([1, 2, 3, 2, 1]) / 9
cat = np.array(CAT)
cat = np.stack([np.convolve(np.r_[[v[0]] * 2, v, [v[-1]] * 2], c, 'valid') for v in cat.T], 1)


def zoom(P, n):
    """猫に寄せる。明るさと色の面を別々に広げるので、色は変わらない"""
    z0, a, b = ZOOM
    u = min(max((n - a) / (b - a), 0), 1)
    z = z0 - (z0 - 1) * u * u * (3 - 2 * u)
    if z < 1.0005:
        return P
    x = min(max(cat[min(n, len(cat) - 1), 0] - .5 / z, 0), 1 - 1 / z)
    y = min(max(cat[min(n, len(cat) - 1), 1] - .5 / z, 0), 1 - 1 / z)
    return [cv2.warpAffine(p, np.float32([[z, 0, -x * z * p.shape[1]], [0, z, -y * z * p.shape[0]]]), (p.shape[1], p.shape[0]),
                           flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE) for p in P]


vol = '%.3f' % GAIN[-1][1]
for (a, g), (b, h) in reversed(list(zip(GAIN, GAIN[1:]))):
    vol = 'if(lt(t,%.3f),%.4f+%.4f*(t-%.3f),%s)' % (b, g, (h - g) / (b - a), a, vol)
TAG = ['-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']
src = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-vf', "trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS,crop=1080:%d:0:%d" % (F0, F0 + NF, GH, GY),
                        '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], stdout=subprocess.PIPE)
music = ("[1:a]aresample=%d,atrim=start=%.4f:end=%.4f,asetpts=PTS-STARTPTS,afade=t=in:d=0.015,volume='%s':eval=frame,volume=%.2fdB,"
         "alimiter=limit=0.89:attack=3:release=80:level=false" % (SR, F0 / FPS, F0 / FPS + LEN, vol, UP))
if VOICE2:
    ms = round(INS[0] / FPS * 1000)
    music += ("[m];[2:a]aresample=%d,aformat=channel_layouts=stereo,afade=t=in:d=0.09,afade=t=out:st=1.90:d=0.18,volume=%.1fdB,adelay=%d|%d[v];"
              "[m][v]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:attack=2:release=60:level=false:latency=1" % (SR, INS_UP, ms, ms))
out = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-s', '1080x1920', '-r', str(FPS)] + TAG[:2] + ['-i', '-', '-i', SND] + (['-i', VOICE2] if VOICE2 else []) +
                       ['-filter_complex', music + '[a]', '-map', '0:v', '-map', '[a]', '-t', '%.4f' % LEN, '-c:v', 'libx264', '-crf', '14', '-preset', 'medium'] + TAG +
                       ['-c:a', 'aac', '-b:a', '256k', '-ar', str(SR), '-movflags', '+faststart', OUT + '/cat_full.mp4'], stdin=subprocess.PIPE)
wip = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-s', '%dx%d' % (FW, FH), '-r', str(FPS)] + TAG[:2] + ['-i', '-', '-vf',
                        'scale=%d:%d:flags=lanczos,setsar=1' % (FW * 2, FH * 2), '-c:v', 'libx264', '-crf', '15', '-preset', 'fast'] + TAG +
                       ['-movflags', '+faststart', OUT + '/cat_wipe.mp4'], stdin=subprocess.PIPE)
Y, U, V = np.full((1920, 1080), 16, np.uint8), np.full((960, 540), 128, np.uint8), np.full((960, 540), 128, np.uint8)
GB = 1080 * GH * 3 // 2
for n in range(NF):
    P = zoom(planes(src.stdout.read(GB), 1080, GH), n)
    f = face(n)
    wip.stdin.write(f.tobytes())
    Y[PY:PY + GH], U[PY // 2:(PY + GH) // 2], V[PY // 2:(PY + GH) // 2] = P
    for A, p, s in zip((Y, U, V), planes(f.tobytes(), FW, FH), (1, 2, 2)):
        A[WY // s:(WY + WH) // s, WX // s:(WX + WW) // s] = cv2.resize(p, (WW // s, WH // s), interpolation=cv2.INTER_CUBIC)
    for A in (Y, U, V):
        out.stdin.write(A.tobytes())
    Y[WY:PY], U[WY // 2:PY // 2], V[WY // 2:PY // 2] = 16, 128, 128
for p in (out, wip):
    p.stdin.close()
    p.wait()
src.wait()
for f in ('cat_full', 'cat_wipe'):
    print(f, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,nb_frames:format=duration,size', '-of', 'csv=p=0',
                             OUT + '/' + f + '.mp4'], capture_output=True, text=True).stdout.replace('\n', ' '))
