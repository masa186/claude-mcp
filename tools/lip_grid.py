"""反応動画の声が「本人の声」か「反応している元の動画の人の声」かを、本人の唇で確かめる画を作る。

    python3 -I tools/lip_grid.py <本人の動画.mp4> <出力.jpg> --mouth X,Y,W,H \
        --row "10.82-11.20:本人？ Oh my gosh" --row "12.42-12.80:Oh my God@290,260,120,80" [--fps 30] [--max 12]

- 行ごとに、a〜b 秒のコマ（既定 30fps）から唇のまわり（--mouth。行ごとに @X,Y,W,H で変えられる）を切り出して並べる
- 見る所
  - m・b・p の音（my・me・I'm など）で、唇が一度閉じるか。閉じなければ、その声は本人ではない
  - 声が出ているのに、唇が閉じたまま動かないか。動かなければ、その声は本人ではない
- DrDonut の反応動画は、下に別の人の動画が流れていて、その人の声も入っている。声を分ける（Kim_Vocal_2）と、
  両方の声が残るので、書き起こしだけでは区別できない（メテオTNT の小窓で間違えた：docs/meteor/plan.md 8-1）
"""
import argparse
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'


def frames(mp4, a, b, fps, box):
    x, y, w, h = box
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % a, '-i', mp4, '-t', '%.3f' % (b - a),
                        '-vf', 'fps=%d,crop=%d:%d:%d:%d' % (fps, w, h, x, y), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True)
    n = len(r.stdout) // (w * h * 3)
    return [Image.fromarray(f) for f in np.frombuffer(r.stdout[:n * w * h * 3], np.uint8).reshape(n, h, w, 3)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mp4')
    ap.add_argument('out')
    ap.add_argument('--mouth', required=True, help='唇のまわり X,Y,W,H（本人の動画のピクセル）')
    ap.add_argument('--row', action='append', required=True, help='"a-b:見出し" または "a-b:見出し@X,Y,W,H"')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--max', type=int, default=12, help='1行に並べるコマの数の上限')
    ap.add_argument('--scale', type=float, default=1.5)
    o = ap.parse_args()
    base = [int(v) for v in o.mouth.split(',')]
    f_head, f_t = ImageFont.truetype(FONT, 22), ImageFont.truetype(FONT, 16)
    rows = []
    for spec in o.row:
        rng, lab = spec.split(':', 1)
        box = base
        if '@' in lab:
            lab, b = lab.rsplit('@', 1)
            box = [int(v) for v in b.split(',')]
        a, b = [float(v) for v in rng.split('-')]
        fs = frames(o.mp4, a, b, o.fps, box)
        step = max(1, int(np.ceil(len(fs) / o.max)))
        fs = [(a + i / o.fps, im) for i, im in enumerate(fs)][::step]
        tw, th = int(box[2] * o.scale), int(box[3] * o.scale)
        row = Image.new('RGB', (len(fs) * (tw + 4), th + 56), 'white')
        d = ImageDraw.Draw(row)
        d.text((4, 2), lab, fill='black', font=f_head)
        for i, (t, im) in enumerate(fs):
            row.paste(im.resize((tw, th), Image.LANCZOS), (i * (tw + 4), 52))
            d.text((i * (tw + 4) + 3, 30), '%.2f' % t, fill=(90, 90, 90), font=f_t)
        rows.append(row)
    W = max(r.width for r in rows)
    out = Image.new('RGB', (W, sum(r.height + 10 for r in rows)), 'white')
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height + 10
    out.save(o.out, quality=88)
    print('出来た：%s %s（%d行）' % (o.out, out.size, len(rows)))


if __name__ == '__main__':
    main()
