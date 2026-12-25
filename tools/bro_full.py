#!/usr/bin/env python3
"""saved my bro（奈落でベッド1個）：最初から最後まで（48.33秒）出るドーナツのワイプ（本人の声つき）と、差しかえ用の全画面の土台を作る。

本編＝This is how i saved my bro（49.33秒）の 1.0秒〜最後。頭を切るだけで、中は切らない・速さも変えない。
顔・声＝how did bro survive this（26.83秒・英語の声の版。上の顔カメラ y0〜399）。
      声は、本人だと確かめた所だけ（VOICE）。ほかは無音。いっしょに入っている、ゲームの人の声と曲は使わない。
      **切れ目は0か所。** 元の動画には 13.883秒に編集のカットが1つある。その前（0〜13.87秒）の1本だけを使い、
      その時間の上を、とばずに動く（PATH）。笑う・おどろく所はそのままの速さ、じっと見ている所は少しゆっくりにして、
      行ったり来たりさせてのばす。顔の形は変えない（時間と切り取りだけ）。
bro_wipe.mp4 ＝ ワイプだけ（720×480・本人の声入り。1080×1920 では x0・y376・横402×高さ268 に置く）
bro_full.mp4 ＝ 全画面 1080×1920（黒＋ゲーム＋ワイプ＋曲＋本人の声）。字は無し。上の英語の題は黒でかくれる。
      曲：声の間だけ下げて（DUCK）、なめらかに戻す。切らない。全体を +6dB（元が −20.5 LUFS と小さいため）、割れない所で止める。
使い方: python3 -I tools/bro_full.py <ドーナツ（英語の声の版）.mp4> <本編の元.mp4> <出力フォルダ>
"""
import os
import subprocess
import sys
import wave

import numpy as np

DD, SRC, OUT = sys.argv[1:4]
FPS, NF = 30, 1450                                  # 本編は1480コマ。頭の30コマを切る
HEAD = 1.0363                                       # 音の切り始め。元の動画は画が1コマ（0.033秒）おくれて始まるので、画とそろえる（＋音を止める物の3ミリ秒）
LEN = NF / FPS
# 道すじ（この動画の秒, ドーナツの秒）。間はまっすぐ進む。となりの点とつながっているので、顔が急に飛ぶ所は無い
CUT = 13.87                                         # 元の動画の編集のカット（13.883秒）の手前。ここをこえない
PATH = [
    (0.00, 2.65),                                   # そのままの速さ：1.0秒で口が開く（ベッドがこわれる0.80秒の直後）
    (1.75, 4.40), (2.90, 3.88), (3.38, 3.40),       # 口を開けたまま → 閉じる（めたんの声が終わるころ）
    (7.30, 0.35), (10.88, 3.40),                    # じっと見る
    (11.88, 4.40), (13.00, 3.88), (13.48, 3.40),    # 口が開く（パールが届かない11.1秒）→ 閉じる
    (17.30, 0.35), (21.10, 3.35), (23.75, 1.20),    # じっと見る
    (26.40, 26.40 - 23.0 - 1 / 30),                 # ここから、そのままの速さ：おどろく → 29.65秒で大笑い（友達をメイスでなぐる）→ おつかれ×3
    (34.3333, 11.30),
    (37.20, 12.25), (40.10, 11.35), (43.00, 12.25), (45.90, 11.35),   # 笑顔で見る（3分の1の速さ）
    (LEN, 12.10),
]
SOFT = 0.6                                          # 折り返しの角を丸める秒（まっすぐな所は変わらない）
# 本人の声（ドーナツの始め, 終わり, 足すdB）。口の動きと言葉が合う事を1コマずつ見て確かめた所だけ
VOICE = [
    (6.620, 8.920, 2.4),                            # 笑い声 → Hey, GG's, bro.
    (9.430, 10.360, 4.6),                           # Hey, GG's, bro.
    (10.580, 11.285, 8.0),                          # Hey, GG's, bro.（このすぐ後に、ゲームの人の声が始まる）
]
# 曲を下げる所（始め, 終わり, 何倍, 下げるのにかける秒, 戻すのにかける秒）
DUCK = [(0.0, 2.85, 0.30, 0.0, 0.55), (30.00, 34.35, 0.36, 0.30, 0.50)]
CX, CW, CH = 35, 600, 400                           # 顔カメラの切り取り（x35〜635・y0〜400）
OW, OH = 720, 480
SR = 48000

FS = 60                                             # ドーナツの動画のコマの数（1秒）
FB = CW * CH * 3 // 2
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', DD, '-vf', 'fps=%d,crop=%d:%d:%d:0,format=yuv420p' % (FS, CW, CH, CX), '-f', 'rawvideo', '-'],
                     capture_output=True, check=True).stdout
NS = len(raw) // FB


def straight(t):
    """道すじ：この動画の t 秒 → ドーナツの秒（両はしは、そのままの向きにのばす）"""
    x, y = np.array(PATH).T
    r = np.interp(t, x, y)
    r = np.where(t < x[0], y[0] + (t - x[0]) * (y[1] - y[0]) / (x[1] - x[0]), r)
    return np.where(t > x[-1], y[-1] + (t - x[-1]) * (y[-1] - y[-2]) / (x[-1] - x[-2]), r)


w = np.arange(-30, 31) / 30 * SOFT / 2
k = np.cos(w / SOFT * np.pi) ** 2
pos = sum(straight(np.arange(NF) / FPS + a) * b for a, b in zip(w, k)) / k.sum()
assert pos.max() < CUT, '元の動画のカットをこえている'
print('1コマで進む一番大きい量 %.3f秒（とびが無ければ0.034以下）' % np.abs(np.diff(pos)).max())
F = np.frombuffer(raw, np.uint8).reshape(NS, FB)


def face(s):
    """ドーナツの s 秒の画。ゆっくりの所だけ、となりのコマ（60分の1秒）と混ぜる"""
    i, f = int(np.floor(s * FS + 1e-6)), (s * FS + 1e-6) % 1
    if f < .02:
        return F[i].tobytes()
    return (F[i] * (1 - f) + F[i + 1] * f + .5).astype(np.uint8).tobytes()


snd = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', DD, '-vn', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                                   capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
voice = np.zeros((int(round(LEN * SR)), 2), np.float32)
for v0, v1, gain in VOICE:
    # そのままの速さで進む所のうち、この声が入っている所（同じ秒を2回通る時は、あとの方）
    t0 = [a + v0 - s0 for (a, s0), (b, s1) in zip(PATH, PATH[1:]) if abs((s1 - s0) / (b - a) - 1) < 1e-3 and s0 <= v0 and v1 <= s1][-1]
    x = snd[int(round(v0 * SR)):int(round(v1 * SR))].mean(1, keepdims=True).repeat(2, 1) * 10 ** (gain / 20)
    n0, n1 = int(.012 * SR), int(.05 * SR)
    x[:n0] *= np.linspace(0, 1, n0)[:, None]
    x[-n1:] *= np.linspace(1, 0, n1)[:, None]
    i = int(round(t0 * SR))
    voice[i:i + len(x)] += x
    print('声 %.2f〜%.2f秒' % (i / SR, (i + len(x)) / SR))
VW = OUT + '/_voice.wav'
with wave.open(VW, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(voice, -.98, .98) * 32767).astype('<i2').tobytes())

vol = '1'
for a, b, g, fi, fo in reversed(DUCK):
    vol = 'if(between(t,%.3f,%.3f),%.3f+%.3f*(t-%.3f)/%.3f,%s)' % (b, b + fo, g, 1 - g, b, fo, vol)
    vol = 'if(between(t,%.3f,%.3f),%.3f,%s)' % (a, b, g, vol)
    if fi:
        vol = 'if(between(t,%.3f,%.3f),1-%.3f*(t-%.3f)/%.3f,%s)' % (a - fi, a, 1 - g, a - fi, fi, vol)

p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', '%dx%d' % (CW, CH), '-r', str(FPS), '-i', '-',
                      '-i', VW, '-map', '0:v', '-map', '1:a', '-shortest', '-vf', 'scale=%d:%d:flags=lanczos,setsar=1' % (OW, OH),
                      '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', OUT + '/bro_wipe.mp4'],
                     stdin=subprocess.PIPE)
for q in pos:
    p.stdin.write(face(q))
p.stdin.close()
p.wait()

subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-i', OUT + '/bro_wipe.mp4', '-i', VW, '-filter_complex',
                "[0:v]fps=30,trim=start_frame=30:end_frame=%d,setpts=PTS-STARTPTS,crop=720:780:0:250,scale=1080:1170:flags=lanczos,setsar=1,"
                "pad=1080:1920:0:376:black[g];"
                "[1:v]scale=402:268:flags=lanczos,setsar=1[w];[g][w]overlay=0:376:eof_action=repeat,format=yuv420p[v];"
                "[0:a]atrim=start=%.4f:end=%.4f,asetpts=PTS-STARTPTS,afade=t=in:d=0.015,aresample=%d,volume='%s':eval=frame,volume=6dB[m];"
                "[m][2:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89:attack=3:release=80:level=false[a]"
                % (30 + NF, HEAD, HEAD + LEN, SR, vol),
                '-map', '[v]', '-map', '[a]', '-t', '%.4f' % LEN, '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '256k', '-ar', '44100', '-movflags', '+faststart', OUT + '/bro_full.mp4'], check=True)
os.remove(VW)
for f in ('bro_wipe', 'bro_full'):
    print(f, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,nb_frames:format=duration,size', '-of', 'csv=p=0',
                             OUT + '/' + f + '.mp4'], capture_output=True, text=True).stdout.replace('\n', ' '))
