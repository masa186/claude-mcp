#!/usr/bin/env python3
"""saved my bro（奈落でベッド1個）：最初から最後まで（48.33秒）出るドーナツのワイプと、差しかえ用の全画面の土台を作る。

本編＝This is how i saved my bro（49.33秒）の 1.0秒〜最後。頭を切るだけで、中は切らない・速さも変えない。
顔  ＝how did bro survive this（26.87秒・上の顔カメラ y0〜399）。声はAIの吹き替えなので使わない（音なし）。
      もう1本（how did he save himself）は、部屋も服もちがい、切り替わりが目立つので使わない。
      つなぎ目は3か所。どれもゲームの画が一気に変わるコマに置き、2〜4コマで溶かす。顔の形は変えない（時間と切り取りだけ）。
bro_wipe.mp4 ＝ ワイプだけ（720×480。1080×1920 では x0・y376・横402×高さ268 に置く）
bro_full.mp4 ＝ 全画面 1080×1920（黒＋ゲーム＋ワイプ＋曲）。字は無し。上の英語の題は黒でかくれる。
      曲：ナレーションの間（0〜2.85秒）だけ 0.30倍に下げ、0.55秒かけて戻す。全体を +6dB（元が −20.5 LUFS と小さいため）、割れない所で止める。
使い方: python3 -I tools/bro_full.py <ドーナツ.mp4> <本編の元.mp4> <出力フォルダ>
"""
import subprocess
import sys

import numpy as np

DD, SRC, OUT = sys.argv[1:4]
FPS, NF = 30, 1450                                  # 本編は1480コマ。頭の30コマを切る
HEAD = 1.0363                                       # 音の切り始め。元の動画は画が1コマ（0.033秒）おくれて始まるので、画とそろえる（＋音を止める物の3ミリ秒）
LEN = NF / FPS
# （この動画の始め, 終わり, ドーナツの始め, 終わり）。速さ＝間の長さで決まる
PARTS = [
    (0.0000, 3.4333, 20.04, 23.4733),               # そのまま：0.97〜1.14秒で口が大きく開く（ベッドがこわれる0.80秒の直後）
    (3.4333, 11.1000, 15.50, 20.50),                # 見ている顔（1.53倍ゆっくり）
    (11.1000, 20.8333, 13.90, 20.50),               # 「お…」の口（11.6〜13秒＝パールが届かなかった所）→ 見ている顔（1.47倍ゆっくり）
    (20.8333, 26.0500, 0.00, 3.40),                 # 見ている顔（1.53倍ゆっくり）
    (26.0500, LEN, 3.40, 3.40 + LEN - 26.05),       # そのまま：26.5秒でおどろく → 29.6〜30秒で大笑い（友達をメイスでなぐる29.65秒の直後）→ 43.7秒〜口が開く
]
JOINS = [1, 2, 3]                                   # 4つ目は同じ所の続き（つなぎではない）
MIX = {1: 4, 2: 4, 3: 2}                            # つなぎ目を溶かすコマ数（3は荷物の画面が開くコマ。顔の差が一番大きいので短く）
CX, CW, CH = 35, 600, 400                           # 顔カメラの切り取り（x35〜635・y0〜400）
OW, OH = 720, 480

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


p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (CW, CH), '-r', str(FPS), '-i', '-',
                      '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-map', '0:v', '-map', '1:a', '-shortest', '-vf', 'scale=%d:%d:flags=lanczos,setsar=1' % (OW, OH),
                      '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '64k', OUT + '/bro_wipe.mp4'],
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

subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-i', OUT + '/bro_wipe.mp4', '-filter_complex',
                "[0:v]fps=30,trim=start_frame=30:end_frame=%d,setpts=PTS-STARTPTS,crop=720:780:0:250,scale=1080:1170:flags=lanczos,setsar=1,"
                "pad=1080:1920:0:376:black[g];"
                "[1:v]scale=402:268:flags=lanczos,setsar=1[w];[g][w]overlay=0:376:eof_action=repeat,format=yuv420p[v];"
                "[0:a]atrim=start=%.3f:end=%.4f,asetpts=PTS-STARTPTS,afade=t=in:d=0.015,"
                "volume='if(lt(t,2.85),0.30,if(lt(t,3.40),0.30+0.70*(t-2.85)/0.55,1))':eval=frame,"
                "volume=6dB,alimiter=limit=0.89:attack=3:release=80:level=false[a]" % (30 + NF, HEAD, HEAD + LEN),
                '-map', '[v]', '-map', '[a]', '-t', '%.4f' % LEN, '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '256k', '-ar', '44100', '-movflags', '+faststart', OUT + '/bro_full.mp4'], check=True)
for f in ('bro_wipe', 'bro_full'):
    print(f, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,nb_frames:format=duration,size', '-of', 'csv=p=0',
                             OUT + '/' + f + '.mp4'], capture_output=True, text=True).stdout.replace('\n', ' '))
