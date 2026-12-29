#!/usr/bin/env python3
"""顔のワイプ（または元の動画）の中に、急に飛ぶ所（カット・つなぎ目）が無いかを、1コマごとに全部測る。

使い方: python3 -I tools/jump_check.py <動画.mp4> [切り取り 例 600:400:35:0]
まわりの動きの何倍かを大きい順に出す。最後に、画が止まっている一番長い所も出す（1秒より長ければ、止まった画になっている合図。さわっていない元の動画でも、じっと見ている所は0.5秒くらいある）。3倍より大きい所は、目で見て確かめる（はげしい笑いなども出る）。
"""
import subprocess
import sys

import numpy as np

f, crop = sys.argv[1], ('crop=%s,' % sys.argv[2]) if len(sys.argv) > 2 else ''
n, d = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=avg_frame_rate', '-of', 'csv=p=0', f],
                      capture_output=True, text=True, check=True).stdout.strip().strip(',').split('/')
fps = int(n) / int(d)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', crop + 'scale=180:120', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'],
                     capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, 120, 180).astype(np.int16)
m = np.abs(np.diff(v, axis=0)).mean((1, 2))
w = max(3, int(fps * .2))
r = m / (np.array([np.median(m[max(0, i - w):i + w + 1]) for i in range(len(m))]) + .25)
for i in np.argsort(r)[::-1][:8]:
    print('%.3f秒 まわりの%.1f倍（動き %.1f）' % ((i + 1) / fps, r[i], m[i]))
still = max(map(len, ''.join('0' if x < .12 else '1' for x in m).split('1'))) / fps
print('止まっている一番長い所 %.2f秒%s' % (still, '  ← 顔が止まっている。必ず目で見る' if still > 1 else ''))
