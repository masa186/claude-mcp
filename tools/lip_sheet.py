#!/usr/bin/env python3
"""ワイプの口を、最初から最後まで大写しで並べる。声のある所は下に赤い棒。渡す前に必ず全部見る。

見る事は2つ：声があるのに口が動いていない（腹話術）／口が動いているのに声が無い（口パク）。
使い方: <venv>/bin/python -I tools/lip_sheet.py <動画> <出力.jpg> <口のまわり 幅:高さ:左:上> <声の秒 始め-終わり,…> [何秒おき 0.2] [始め 0] [終わり]
"""
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

src, out, crop, say = sys.argv[1:5]
step = float(sys.argv[5]) if len(sys.argv) > 5 else .2
a = float(sys.argv[6]) if len(sys.argv) > 6 else 0
b = float(sys.argv[7]) if len(sys.argv) > 7 else 1e9
say = [tuple(map(float, x.split('-'))) for x in say.split(',') if x]
W = 168
H = int(W * int(crop.split(':')[1]) / int(crop.split(':')[0])) // 2 * 2
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-i', src, '-vf', 'fps=%g,crop=%s,scale=%d:%d:flags=lanczos' % (1 / step, crop, W, H),
                      '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
f = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)[:max(1, int((min(b, 1e6) - a) / step))]
C, font = 11, ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', 15)
s = Image.new('RGB', (C * (W + 3), ((len(f) + C - 1) // C) * (H + 32)), 'white')
d = ImageDraw.Draw(s)
for n, g in enumerate(f):
    t, x, y = a + n * step, (n % C) * (W + 3), (n // C) * (H + 32)
    s.paste(Image.fromarray(g), (x, y + 17))
    d.text((x + 2, y + 1), '%.1f' % t, font=font, fill='black')
    if any(p <= t < q for p, q in say):
        d.rectangle([x, y + H + 18, x + W, y + H + 28], fill=(220, 40, 40))
s.save(out, quality=90)
print(out, s.size, len(f), '枚')
