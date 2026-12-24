#!/usr/bin/env python3
"""saved my bro（奈落でベッド1個）：最初から最後まで（48.33秒）出るドーナツのワイプ（本人の声つき）と、差しかえ用の全画面の土台を作る。

本編＝This is how i saved my bro（49.33秒）の 1.0秒〜最後。頭を切るだけで、中は切らない・速さも変えない。
顔・声＝how did bro survive this（26.83秒・英語の声の版。上の顔カメラ y0〜399）。
      声は、本人だと確かめた所だけ（VOICE）。ほかは無音。いっしょに入っている、ゲームの人の声と曲は使わない。
      つなぎ目は4か所。どれもゲームの画が一気に変わるコマに置き、2〜4コマで溶かす。顔の形は変えない（時間と切り取りだけ）。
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
# （この動画の始め, 終わり, ドーナツの始め, 終わり）。速さ＝間の長さで決まる
PARTS = [
    (0.0000, 3.4000, 20.0067, 23.4067),             # そのまま：1.0〜1.1秒で口が大きく開く（ベッドがこわれる0.80秒の直後）
    (3.4000, 10.9667, 12.3000, 19.8667),            # そのまま：声①。開いた口のまま話し出す → じっと見る
    (10.9667, 20.8333, 13.8667, 20.4667),           # 「お…」の口（11.6〜13秒＝パールが届かなかった所）→ 見ている顔（1.5倍ゆっくり）
    (20.8333, 26.4000, 0.0000, 3.3667),             # 見ている顔（1.65倍ゆっくり）
    (26.4000, 34.5667, 3.3667, 11.5333),            # そのまま：26.8秒でおどろく（クモの巣）→ 29.7秒で大笑い（友達をメイスでなぐる29.65秒）→ 声②
    (34.5667, 43.0500, 15.4667, 20.3667),           # 見ている顔（1.73倍ゆっくり）。元のこのあとは話している口なので、ここで切り替える
    (43.0500, LEN, 20.3667, 20.3667 + LEN - 43.05),  # そのまま：43.7秒〜口が開く（友達が見えた所）
]
JOINS = [1, 2, 3, 5]                                # 4・6 は同じ所の続き（つなぎではない）
MIX = {1: 4, 2: 4, 3: 2, 5: 3}                      # つなぎ目を溶かすコマ数
# 本人の声（ドーナツの始め, 終わり, 何番目の部分か, 足すdB）。口の動きと言葉が合う事を1コマずつ見て確かめた所だけ
VOICE = [
    (12.355, 13.720, 1, 7.0),                       # How are you gonna… you're not gonna survive.
    (6.620, 8.920, 4, 2.4),                         # 笑い声 → Hey, GG's, bro.
    (9.430, 10.360, 4, 4.6),                        # Hey, GG's, bro.
]
# 曲を下げる所（始め, 終わり, 何倍, 下げるのにかける秒, 戻すのにかける秒）
DUCK = [(0.0, 4.90, 0.30, 0.0, 0.55), (30.00, 33.42, 0.36, 0.30, 0.50)]
CX, CW, CH = 35, 600, 400                           # 顔カメラの切り取り（x35〜635・y0〜400）
OW, OH = 720, 480
SR = 48000

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', DD, '-vf', 'fps=%d,crop=%d:%d:%d:0' % (FPS, CW, CH, CX), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                     capture_output=True, check=True).stdout
src = np.frombuffer(raw, np.uint8).reshape(-1, CH, CW, 3)


def at(k, t):
    """k 番目の部分で、この動画の t 秒に出すドーナツの画（ゆっくりの所は、となりのコマと混ぜる）"""
    a, b, s0, s1 = PARTS[k]
    sp = (s1 - s0) / (b - a)
    s = min(max((s0 + (t - a) * sp) * FPS, 0), len(src) - 1)
    if abs(sp - 1) < 1e-3:
        return src[int(round(s))].astype(np.float32)
    i, f = int(s), s - int(s)
    return src[i] * (1 - f) + src[min(i + 1, len(src) - 1)] * f


snd = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', DD, '-vn', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                                   capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
voice = np.zeros((int(round(LEN * SR)), 2), np.float32)
for v0, v1, k, gain in VOICE:
    a, b, s0, s1 = PARTS[k]
    assert abs((b - a) - (s1 - s0)) < 1e-3, '声の所は、速さを変えない部分に置く'
    x = snd[int(round(v0 * SR)):int(round(v1 * SR))].mean(1, keepdims=True).repeat(2, 1) * 10 ** (gain / 20)
    n0, n1 = int(.012 * SR), int(.05 * SR)
    x[:n0] *= np.linspace(0, 1, n0)[:, None]
    x[-n1:] *= np.linspace(1, 0, n1)[:, None]
    i = int(round((a + v0 - s0) * SR))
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

p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (CW, CH), '-r', str(FPS), '-i', '-',
                      '-i', VW, '-map', '0:v', '-map', '1:a', '-shortest', '-vf', 'scale=%d:%d:flags=lanczos,setsar=1' % (OW, OH),
                      '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', OUT + '/bro_wipe.mp4'],
                     stdin=subprocess.PIPE)
starts = [round(x[0] * FPS) for x in PARTS] + [NF]
for n in range(NF):
    k = max(i for i in range(len(PARTS)) if starts[i] <= n)
    im = at(k, n / FPS)
    if k in JOINS and n - starts[k] < MIX[k]:
        w = (n - starts[k] + 1) / (MIX[k] + 1)
        im = at(k - 1, n / FPS) * (1 - w) + im * w
    p.stdin.write(np.clip(im + 0.5, 0, 255).astype(np.uint8).tobytes())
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
