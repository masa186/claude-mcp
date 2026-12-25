"""切り抜きの見本（切り方・上部タイトル・ナレーション・字幕）を、設定ファイル1つで作る。

    python3 -I tools/clip_hook.py <設定.json> <元の動画.mp4> <作業フォルダ> <出力.mp4> [--narr 声.wav] [--board 絵コンテ.jpg]
        [--wipe 小窓.mp4]

設定ファイル（秒は全部「この動画の秒」。切った後の秒）
    {
      "segments": [[0.0, 15.35]],            # 元の動画のどこを使うか（元の秒）。並べた順につなぐ
      "band": 240,                           # 上を黒でかくす高さ（元の英語の題が消える所まで）
      "top": ["また馬を殺された男", "最後の1秒で吹っ飛ぶ"], "top_y": [140, 207],
      "narr_at": 0.07,                       # ナレーションの始まり
      "texts": [[0.07, 1.20, "white", "馬を殺された恨みで、"], ...],   # 色：white（ナレーション）・red（編集者の声）・yellow（登場キャラの声の訳）・cyan（ドーナツの声の訳）
      "y": {"white": 760, "red": 860, "yellow": 900},               # 色ごとの字の中心の高さ（texts の5つ目に数字を書くと、その1枚だけ別の高さ）
      "duck": [[0.0, 2.6, 0.5]],             # 元の音を下げる所（倍）
      "duck_fade": [0.08, 0.5],              # 下げる時・もどす時にかける秒（なければ急に変わる）
      "plates": [[2.21, 5.45, 790, 935, 0.8]],  # 字幕の後ろの黒い帯（英語のチャットを消す）：始め・終わり・上・下・濃さ
      "rings": [[0.0, 0.7, 368, 640, 52, 7]],   # 見落とす物を囲む赤い丸：始め・終わり・中心x・中心y・半径・太さ（7つ目にたての半径を足すと、だ円）
      "labels": [[0.8, 2.35, "yellow", "↓奈落", 118, 492, 50]],  # 画の中の物を指す小さい字：始め・終わり・色・文・中心x・中心y・大きさ（字幕と同じ時に出してよい）
      "wipe": {"at": 2.14, "from": 4.97, "x": 0, "y": 240, "w": 325, "h": 182, "gain": 2.0},
                                             # ドーナツの小窓（--wipe の mp4）：at＝小窓の0秒を置く秒（声も同じ）・from＝画を見せ始める秒（なければ at）・to＝画を消す秒（声は続く。なければ最後まで）・置く所・大きさ・声の倍
                                             # hide＝途中で画だけ消す区間のリスト（例 [[19.85, 20.25]]。声はそのまま）
      "board": [[0.0, "0秒"], ...]            # 絵コンテに並べる秒と説明
    }

- 字の重なりは許さない：同じ時に2つの字幕が出ていたら止まる（赤と水色・赤と黄も、同時に出さない決まり）
- 太い字の書体が入っていないので、IPAゴシックを同じ色のふちで太らせている。本番は編集アプリのいつもの書体で
- ナレーションの声は仮（Open JTalk）。本番は VOICEVOX 四国めたん。字幕の秒は声に合わせて直す
- 出力の mp4 はリポジトリに入れない（絵コンテの jpg だけ入れる）
"""
import argparse
import json
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('conf')
ap.add_argument('src')
ap.add_argument('work')
ap.add_argument('out')
ap.add_argument('--narr', default=None)
ap.add_argument('--board', default=None)
ap.add_argument('--wipe', default=None, help='ドーナツの顔の小窓＋本人の声の mp4（tools/creeper_wipe.py build で作る）')
o = ap.parse_args()
os.makedirs(o.work, exist_ok=True)
C = json.load(open(o.conf, encoding='utf-8'))

FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
W, H = 720, 1280
COL = {'white': (255, 255, 255, 255), 'red': (255, 45, 45, 255), 'yellow': (255, 230, 0, 255), 'black': (0, 0, 0, 255),
       'cyan': (61, 232, 255, 255)}
SIZE = {'white': 60, 'red': 46, 'yellow': 52, 'cyan': 48}
YS = {'white': 760, 'red': 860, 'yellow': 900, 'cyan': 860}
YS.update(C.get('y', {}))
SIZE.update(C.get('size', {}))                      # 字の大きさ（720幅で）。例 {"red": 53}
SEGS = [(float(a), float(b)) for a, b in C['segments']]
DUR = sum(b - a for a, b in SEGS)
BAND = int(C.get('band', 240))
TOP = C.get('top', ['', ''])
TOPY = C.get('top_y', [140, 207])
NA = float(C.get('narr_at', 0.07))
# 字幕は [始め, 終わり, 色, 文] か [始め, 終わり, 色, 文, 中心の高さ]。5つ目が無ければ色ごとの高さ（y）を使う
TEXTS = [(float(r[0]), float(r[1]), r[2], r[3]) for r in C.get('texts', [])]
TEXT_Y = [int(r[4]) if len(r) > 4 else None for r in C.get('texts', [])]
DUCK = [(float(s), float(e), float(v)) for s, e, v in C.get('duck', [])]

# 字幕が同じ時に2つ出ていないか
for i, (s1, e1, c1, t1) in enumerate(TEXTS):
    for s2, e2, c2, t2 in TEXTS[i + 1:]:
        if s1 < e2 and s2 < e1:
            raise SystemExit('字幕が重なる：%s（%.2f〜%.2f・%s）と %s（%.2f〜%.2f・%s）' % (t1, s1, e1, c1, t2, s2, e2, c2))
    if e1 > DUR + 0.01:
        raise SystemExit('字幕が動画の終わり（%.2f秒）より後まで出る：%s' % (DUR, t1))


def font(size):
    return ImageFont.truetype(FONT, size)


def fit(d, text, size, maxw):
    while d.textlength(text, font=font(size)) > maxw and size > 24:
        size -= 1
    return size


def heavy(d, xy, text, size, fill, out=8, thick=2):
    f = font(size)
    if out:
        d.text(xy, text, font=f, fill=COL['black'], anchor='mm', stroke_width=out + thick, stroke_fill=COL['black'])
    d.text(xy, text, font=f, fill=fill, anchor='mm', stroke_width=thick, stroke_fill=fill)


def save(name, fn):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fn(im, ImageDraw.Draw(im))
    p = os.path.join(o.work, name)
    im.save(p)
    return p


def band(im, d):
    d.rectangle([0, 0, W - 1, BAND - 1], fill=COL['black'])
    if TOP[0]:
        heavy(d, (W // 2, TOPY[0]), TOP[0], fit(d, TOP[0], 54, 650), COL['yellow'], out=0, thick=2)
    if len(TOP) > 1 and TOP[1]:
        heavy(d, (W // 2, TOPY[1]), TOP[1], fit(d, TOP[1], 62, 670), COL['red'], out=0, thick=2)


def text_png(color, text, y=None):
    def f(im, d):
        heavy(d, (W // 2, YS[color] if y is None else y), text, fit(d, text, SIZE[color], W - 50), COL[color],
              out=8 if color == 'white' else 6, thick=2 if color == 'white' else 1)
    return f


overlays = [(save('band.png', band), 0.0, DUR)]
# 字幕の後ろの黒い帯（元の動画の英語のチャットを消す）。[始め, 終わり, 上のy, 下のy, 濃さ]
for i, (s, e, y0, y1, a) in enumerate(C.get('plates', [])):
    def plate(im, d, y0=int(y0), y1=int(y1), a=float(a)):
        d.rectangle([0, y0, W - 1, y1], fill=(0, 0, 0, int(255 * a)))
    overlays.append((save('p%02d.png' % i, plate), float(s), float(e)))
# 赤い丸（黒いふちつき）。[始め, 終わり, 中心x, 中心y, 半径, 太さ]
# 7つ目（たての半径）があれば、たて長・よこ長の丸になる
for i, rg in enumerate(C.get('rings', [])):
    s, e, cx, cy, r, wd = rg[:6]
    ry = rg[6] if len(rg) > 6 else r
    def ring(im, d, cx=int(cx), cy=int(cy), r=int(r), ry=int(ry), wd=int(wd)):
        d.ellipse([cx - r - 3, cy - ry - 3, cx + r + 3, cy + ry + 3], outline=COL['black'], width=wd + 6)
        d.ellipse([cx - r, cy - ry, cx + r, cy + ry], outline=COL['red'], width=wd)
    overlays.append((save('r%02d.png' % i, ring), float(s), float(e)))
for i, (s, e, c, t) in enumerate(TEXTS):
    overlays.append((save('t%02d.png' % i, text_png(c, t, TEXT_Y[i])), s, e))
for i, (s, e, c, t, cx, cy, sz) in enumerate(C.get('labels', [])):
    def label(im, d, c=c, t=t, cx=int(cx), cy=int(cy), sz=int(sz)):
        heavy(d, (cx, cy), t, sz, COL[c], out=7, thick=1)
    overlays.append((save('l%02d.png' % i, label), float(s), float(e)))

# 画と音を切ってつなぐ（つなぎ目の音は 20ms で絞る）
fc = []
for k, (a, b) in enumerate(SEGS):
    fc.append('[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,fps=30,format=yuv420p,setsar=1[v%d]' % (a, b, k))
    fade = ''
    if len(SEGS) > 1:
        fade = ',afade=t=in:st=0:d=0.02,afade=t=out:st=%.3f:d=0.02' % (b - a - 0.02)
    fc.append('[0:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo%s[a%d]'
              % (a, b, fade, k))
fc.append('%sconcat=n=%d:v=1:a=1[vc][ac]' % (''.join('[v%d][a%d]' % (k, k) for k in range(len(SEGS))), len(SEGS)))
vol = '1'
DF = C.get('duck_fade')                              # [下げる秒, もどす秒]。あれば、元の音の大きさをなめらかに変える（例 [0.08, 0.5]）
for s, e, v in DUCK:
    if DF:
        fi, fo = max(float(DF[0]), 0.001), max(float(DF[1]), 0.001)
        vol = 'if(between(t,%.3f,%.3f),%.3f+%.3f*(t-%.3f)/%.3f,%s)' % (e, e + fo, v, 1 - v, e, fo, vol)
        vol = 'if(between(t,%.3f,%.3f),1-%.3f*(t-%.3f)/%.3f,%s)' % (s - fi, s, 1 - v, s - fi, fi, vol)
    vol = 'if(between(t,%.3f,%.3f),%.3f,%s)' % (s, e, v, vol)
fc.append("[ac]volume='%s':eval=frame[src]" % vol)
inputs = ['-i', o.src]
mix = ['[src]']
if o.narr:
    inputs += ['-i', o.narr]
    fc.append('[1:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay=%d:all=1,volume=1.6[na]' % int(NA * 1000))
    mix.append('[na]')
WP = C.get('wipe') if o.wipe else None
if WP:
    inputs += ['-i', o.wipe]
    wi = len(inputs) // 2 - 1
    fc.append('[%d:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay=%d:all=1,volume=%.2f[wa]' % (wi, int(float(WP['at']) * 1000), float(WP.get('gain', 1.0))))
    mix.append('[wa]')
    fc.append('[%d:v]scale=%d:%d:flags=lanczos,setpts=PTS-STARTPTS+%.3f/TB[wv]' % (wi, int(WP['w']), int(WP['h']), float(WP['at'])))
    wen = "gte(t,%.3f)" % float(WP.get('from', WP['at']))
    if 'to' in WP:                                   # to＝画を消す秒（声はそのまま続く）。無ければ最後まで出す
        wen += "*lt(t,%.3f)" % float(WP['to'])
    for ha, hb in WP.get('hide', []):                # hide＝途中で画だけ消す区間（主役が小窓の下に入る時など。声はそのまま）
        wen += "*(1-between(t,%.3f,%.3f))" % (float(ha), float(hb))
    fc.append("[vc][wv]overlay=%d:%d:eof_action=pass:enable='%s'[vw]" % (int(WP['x']), int(WP['y']), wen))
if len(mix) > 1:
    fc.append('%samix=inputs=%d:duration=first:normalize=0[aout]' % (''.join(mix), len(mix)))
else:
    fc.append('[src]anull[aout]')
last = 'vw' if WP else 'vc'
base = len(inputs) // 2
for k, (p, s, e) in enumerate(overlays):
    inputs += ['-i', p]
    fc.append("[%s][%d:v]overlay=0:0:enable='gte(t,%.3f)*lt(t,%.3f)'[o%d]" % (last, base + k, s, e, k))
    last = 'o%d' % k
cmd = ['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', ';'.join(fc), '-map', '[%s]' % last,
                                                  '-map', '[aout]', '-t', '%.3f' % DUR, '-c:v', 'libx264', '-crf', '18',
                                                  '-preset', 'fast', '-c:a', 'aac', '-b:a', '192k', o.out]
subprocess.run(cmd, check=True)
print('長さ %.2f秒（%s）' % (DUR, ' + '.join('元の%.2f〜%.2f' % ab for ab in SEGS)))
starts = np.cumsum([0] + [b - a for a, b in SEGS])
for k, (a, b) in enumerate(SEGS):
    print('  この動画の %.2f〜%.2f ＝ 元の %.2f〜%.2f' % (starts[k], starts[k + 1], a, b))
for s, e, c, t in TEXTS:
    print('  %-6s %.2f〜%.2f %s' % (c, s, e, t))

if o.board:
    TW, TH = 240, 427
    items = C.get('board', [])
    cols = min(6, max(1, len(items)))
    rows = (len(items) + cols - 1) // cols
    f1, f2 = font(22), font(17)
    img = Image.new('RGB', (cols * (TW + 6), rows * (TH + 80)), 'white')
    d = ImageDraw.Draw(img)
    for i, (t, note) in enumerate(items):
        t = min(float(t), DUR - 0.02)
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % t, '-i', o.out, '-frames:v', '1', '-vf',
                              'scale=%d:%d' % (TW, TH), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        x, y = (i % cols) * (TW + 6), (i // cols) * (TH + 80)
        img.paste(Image.fromarray(np.frombuffer(raw, np.uint8).reshape(TH, TW, 3)), (x, y + 28))
        d.text((x + 4, y + 2), '%.2f秒' % t, font=f1, fill='black')
        for j in range(0, min(len(note), 39), 13):
            d.text((x + 4, y + TH + 32 + (j // 13) * 19), note[j:j + 13], font=f2, fill=(40, 40, 40))
    img.save(o.board, quality=86)
    print('絵コンテ', o.board, img.size)
