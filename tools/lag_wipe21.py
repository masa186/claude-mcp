#!/usr/bin/env python3
"""Lag aura：最初から最後まで（21.0秒）出るドーナツの小窓と、差しかえ用の全画面の土台を作る。

顔＝DrDonut Clips「biggest build in minecraft」（11.33秒・本人は話していない・顔カメラは元の y0〜399）。
  動く所はそのままの速さ。じっとしている所（まばたきも無い）だけをゆっくりにして、21秒に伸ばす。切らない・止めない・くり返さない。
  衝撃（4.87秒）→ 口が開く（5.0秒〜）→ 両手が頭へ（5.7〜6.1秒）→ 街が出る（6.54秒）→ 友達が飛び始める所（13.07秒）で両手が口へ。
  音は入れない。下に「※別の動画への反応」の字を焼き込む。
lag_wipe21.mp4 ＝ 小窓だけ（720×480。横340にして x0・y441 に置く）
lag_full21.mp4 ＝ 全画面 1080×1920（黒＋ゲームの画＋小窓）。元の動画と同じ置き方なので、編集アプリで差しかえるだけ。
  頭は元の 9.527秒。ナレーションの間（0〜3.15秒）だけ曲を 0.30倍に下げ、0.55秒かけて戻す。あとは元の大きさのまま。中は切らない。
使い方: lag_wipe21.py <ドーナツ1番.mp4> <Lag aura の元.mp4> <出力フォルダ>
"""
import subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

DD, SRC, OUT = sys.argv[1:4]
FPS, LEN, HEAD = 30, 21.0, 9.5267
# 出来上がりの秒 → ドーナツの元の秒（間はまっすぐつなぐ）
MAP = [(0.00, 0.00), (4.63, 1.93), (6.50, 3.80), (13.00, 7.45), (14.35, 8.80), (21.00, 11.27)]
W, H, LAB = 720, 400, 80

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', DD, '-vf', 'fps=%d,crop=%d:%d:0:0' % (FPS, W, H), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                     capture_output=True, check=True).stdout
src = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
lab = Image.new('RGB', (W, LAB), (0, 0, 0))
ImageDraw.Draw(lab).text((W // 2, LAB // 2), '※別の動画への反応', font=ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', 58),
                         fill=(255, 255, 255), anchor='mm', stroke_width=1, stroke_fill=(255, 255, 255))
lab = np.asarray(lab)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H + LAB), '-r', str(FPS), '-i', '-',
                      '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-map', '0:v', '-map', '1:a', '-shortest', '-c:v', 'libx264', '-crf', '15',
                      '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '64k', OUT + '/lag_wipe21.mp4'], stdin=subprocess.PIPE)
xs, ys = zip(*MAP)
for n in range(int(LEN * FPS)):
    s = min(float(np.interp(n / FPS, xs, ys)) * FPS, len(src) - 1)
    i, f = int(s), s - int(s)
    j = min(i + 1, len(src) - 1)
    moving = 1.93 * FPS <= s < 3.80 * FPS or 7.45 * FPS <= s < 8.80 * FPS
    im = src[int(round(s))] if moving else np.clip(src[i] * (1 - f) + src[j] * f + 0.5, 0, 255).astype(np.uint8)
    p.stdin.write(np.vstack([im, lab]).tobytes())
p.stdin.close(); p.wait()
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(HEAD), '-i', SRC, '-i', OUT + '/lag_wipe21.mp4', '-filter_complex',
                "[0:v]crop=720:726:0:277,scale=1080:1089:flags=lanczos,setsar=1,fps=30,pad=1080:1920:0:416:black[g];"
                "[1:v]scale=340:226:flags=lanczos[w];[g][w]overlay=0:441:eof_action=repeat,format=yuv420p[v];"
                "[0:a]volume='if(lt(t,3.15),0.30,if(lt(t,3.70),0.30+0.70*(t-3.15)/0.55,1))':eval=frame[a]",
                '-map', '[v]', '-map', '[a]', '-t', str(LEN), '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-c:a', 'aac', '-b:a', '256k', '-ar', '44100',
                OUT + '/lag_full21.mp4'], check=True)
for f in ('lag_wipe21', 'lag_full21'):
    print(f, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,nb_frames:format=duration', '-of', 'csv=p=0',
                             OUT + '/' + f + '.mp4'], capture_output=True, text=True).stdout.replace('\n', ' '))
