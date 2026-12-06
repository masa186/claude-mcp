"""Creeper Got Scared の完全版（12/6 夜に直した版）の見本。docs/creeper/final.md

    python3 tools/creeper_v3.py <元の動画.mp4> <ナレーションの wav> <作業フォルダ> <出力.mp4> [絵コンテ.jpg]
        [--wipe ドーナツの小窓.mp4] [--duck 4.20-4.85,5.70-6.62] [--cyan1 3.62-5.10] [--cyan2 5.78-7.20] [--red1 1.95-3.55]

12/6 16時の完全版から変えた所（ユーザー：「もう一度スローでとか変じゃね？先出しは？カットは？それでいくん？あとドーナツもいれたい」）
- スローのくり返しをやめる。赤文字「もう一度スローで」「回れ右」「足がバタバタ」もなくなる
- 途中で1回も切らない。切るのは頭の2.50秒（ドアの前に立っている所）と、最後の草原の0.62秒だけ
  - 2本目の案で詰めた「銃を構えたまま止まっている0.8秒」も戻す（ベリティ・犬と同じ、頭だけ切る作り）
- 先出しはしない（0秒に顔が要るなら、ドーナツの顔で足りる）
- ドーナツの小窓を左上に入れる。中身は DrDonut Reacts「how did he turn upside down??」（11/17・14秒）。
  別の動画（木を切りながら首を後ろへ倒して、画面が逆さまになる）を見て言った本物の声
  - --wipe なし：灰色の箱が小窓の場所（本人の顔と声は入らない）
  - --wipe あり：tools/creeper_wipe.py で作った小窓＋声の mp4 を 325×182 に縮めて重ね、声も入れる。
    --duck の所（この動画の秒）だけ、元の音（曲）を 40% に下げる
  - 水色の字幕・曲を下げる所の初めの値は、12/6 夜に届いた動画で測った秒（「Oh wait」3.64〜・「How did he」5.80〜）。
    --cyan1・--cyan2・--duck で直せる。--duck はいくつでも書ける
- 上部タイトルの2行目は「最後の1秒で全員笑う」（最後の1秒に、クリーパーが走って逃げる所が入る）
- 画面は 720×1280。上部タイトルの帯は 0〜258px。ゲーム画面だけを切り出す
- ナレーションの声は仮（Open JTalk）。本番は VOICEVOX 四国めたん。字幕の秒は声に合わせて直す
"""
import argparse
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('src')
ap.add_argument('narr')
ap.add_argument('work')
ap.add_argument('out')
ap.add_argument('board', nargs='?', default=None)
ap.add_argument('--wipe', default=None, help='creeper_wipe.py で作った小窓＋声の mp4')
ap.add_argument('--wipe-gain', type=float, default=1.0, help='小窓の声の大きさ（倍）')
ap.add_argument('--duck', default='4.20-4.85,5.70-6.62', help='曲を40%%に下げる所（この動画の秒）')
ap.add_argument('--cyan1', default='3.62-5.10')
ap.add_argument('--cyan2', default='5.78-7.20')
ap.add_argument('--red1', default='1.95-3.55')
o = ap.parse_args()
SRC, NARR, WORK, OUT, BOARD = o.src, o.narr, o.work, o.out, o.board


def span(s):
    a, b = s.split('-')
    return float(a), float(b)


os.makedirs(WORK, exist_ok=True)
FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
W, H = 720, 1280
BAND = 258
GAME_Y, GAME_H = 352, 1214        # 元のゲーム画面
SW, SH = 910, H - BAND            # 縮めた大きさ（910×1022）
CX = (SW - W) // 2                # 左右を切る量（95）

START, END = 2.50, 11.15          # 元の秒。この間は1回も切らない
total = END - START               # 8.65秒

# 元の秒 → この動画の秒は「元の秒 − 2.50」
#  2.6〜4.0 家の屋根を見上げて戻す → 0.10〜1.50
#  4.2〜5.3 家の正面で止まる / 5.35〜5.45 銃を構える / 5.5〜6.8 止まったまま（5.80〜6.75 は曲も止まる）→ 1.70〜4.30
#  6.9〜7.9 空を見上げる → 4.40〜5.40
#  7.95〜8.10 首を後ろへ倒して、上下が逆さまになる → 5.45〜5.60 / 8.05〜8.25 真後ろにクリーパー → 5.55〜5.75
#  8.25〜9.6 クリーパーが固まる（9.10〜10.45 は曲が止まる）→ 5.75〜7.10
#  9.75〜10.7 振り返って、足を開いて走って逃げる → 7.25〜8.20 / 10.75〜11.15 誰もいない草原 → 8.25〜8.65 → 頭へ

TOP1, TOP2 = 'クリーパーに背後を取られたら', '最後の1秒で全員笑う'
NARR_END = 1.95                    # 元の音を 25% に下げる区間
SUB_Y, RED_Y, CYAN_Y = 795, 1060, 1060
SUBS = [(0.00, 0.56, '真後ろに'), (0.56, 1.16, 'クリーパーが'), (1.16, 1.85, 'いるんですが…')]
# (始め, 終わり, 色, 文字)。赤と水色は同じ時に出さない
r1, c1, c2 = span(o.red1), span(o.cyan1), span(o.cyan2)
TEXTS = [(r1[0], r1[1], 'red', '*後ろ！後ろー！*'),            # 止まっている所。見ている人の声
         (c1[0], c1[1], 'cyan', 'え、待って…'),                 # ドーナツ「Oh wait, um...」
         (c2[0], c2[1], 'cyan', '今どうやって逆さまになったんだ…？'),  # 「how did he just turn around upside down like that?」
         (7.25, total, 'red', '*爆発どころじゃない*')]        # 走って逃げる所
WIPE = (0, BAND, 325, BAND + 182)  # ドーナツの小窓（左上・帯のすぐ下）
DUCK = [span(s) for s in o.duck.split(',')] if o.duck else []

COL = {'white': (255, 255, 255, 255), 'red': (255, 45, 45, 255), 'yellow': (255, 230, 0, 255),
       'cyan': (61, 232, 255, 255)}


def font(size):
    return ImageFont.truetype(FONT, size)


def fit(d, text, size, maxw):
    while d.textlength(text, font=font(size)) > maxw and size > 24:
        size -= 1
    return size


def save(name, draw_fn):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_fn(im, ImageDraw.Draw(im))
    p = os.path.join(WORK, name)
    im.save(p)
    return p


def band(im, d):
    d.rectangle([0, 0, W, BAND], fill=(0, 0, 0, 255))
    s1 = fit(d, TOP1, 54, W - 30)
    s2 = fit(d, TOP2, 62, W - 30)
    d.text((W // 2, 88), TOP1, font=font(s1), fill=COL['yellow'], anchor='mm', stroke_width=5, stroke_fill='black')
    d.text((W // 2, 184), TOP2, font=font(s2), fill=COL['red'], anchor='mm', stroke_width=6, stroke_fill='black')
    if not o.wipe:
        # 小窓の場所（本人の顔がない時だけ）
        x0, y0, x1, y1 = WIPE
        d.rectangle([x0, y0, x1, y1], fill=(60, 60, 60, 235), outline=(255, 255, 255, 255), width=3)
        d.text(((x0 + x1) // 2, (y0 + y1) // 2 - 18), 'ドーナツの顔', font=font(30), fill='white', anchor='mm')
        d.text(((x0 + x1) // 2, (y0 + y1) // 2 + 22), '（小窓）', font=font(26), fill='white', anchor='mm')


def sub(text):
    def f(im, d):
        size = fit(d, text, 50, W - 40)
        d.text((W // 2, SUB_Y), text, font=font(size), fill=COL['white'], anchor='mm', stroke_width=6, stroke_fill='black')
    return f


def colored(color, text):
    def f(im, d):
        y = RED_Y if color == 'red' else CYAN_Y
        size = fit(d, text, 44 if color == 'cyan' else 40, W - 40)
        d.text((W // 2, y), text, font=font(size), fill=COL[color], anchor='mm', stroke_width=6, stroke_fill='black')
    return f


overlays = [(save('band.png', band), 0, total)]
for i, (s, e, text) in enumerate(SUBS):
    overlays.append((save('s%02d.png' % i, sub(text)), s, e))
for i, (s, e, color, text) in enumerate(TEXTS):
    overlays.append((save('t%02d.png' % i, colored(color, text)), s, e))

# 元の音：ナレーションの所は25%。ドーナツが話す所は40%（曲が止まっている所は、もともと無音）。
# 切り替えは0.08秒かけて（いきなり変えると、曲がプツッと鳴る）
RAMP = 0.08


def win(a, b):
    """a〜b で1、前後 RAMP 秒で0へ"""
    return 'clip((t-%.3f)/%.3f,0,1)*clip((%.3f-t)/%.3f,0,1)' % (a - RAMP, RAMP, b + RAMP, RAMP)


narr_w = 'clip((%.3f-t)/%.3f,0,1)' % (NARR_END + RAMP, RAMP)       # 0〜1.95秒で1、そのあと0.08秒で0
duck_w = '0'
if o.wipe:
    for a, b in DUCK:                     # ffmpeg の max は2つずつしか取れないので、重ねていく
        duck_w = win(a, b) if duck_w == '0' else 'max(%s,%s)' % (duck_w, win(a, b))
src_vol = '1-max(0.75*%s,0.6*%s)' % (narr_w, duck_w)

fc = ['[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,crop=1080:%d:0:%d,scale=%d:%d,'
      'crop=%d:%d:%d:0,pad=%d:%d:0:%d:black,fps=30,format=yuv420p,setsar=1[vc]'
      % (START, END, GAME_H, GAME_Y, SW, SH, W, SH, CX, W, H, BAND),
      '[0:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,'
      "volume='%s':eval=frame[src]" % (START, END, src_vol),
      '[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=1.6[na]']
last = 'vc'
for j, (p, s, e) in enumerate(overlays):
    nxt = 'o%d' % j
    fc.append("[%s][%d:v]overlay=0:0:enable='between(t,%.3f,%.3f)'[%s]" % (last, j + 2, s, e, nxt))
    last = nxt
cmd = ['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-i', NARR]
for p, _, _ in overlays:
    cmd += ['-i', p]
if o.wipe:
    wi = len(overlays) + 2
    x0, y0, x1, y1 = WIPE
    cmd += ['-i', o.wipe]
    fc.append('[%d:v]scale=%d:%d:flags=lanczos,setsar=1,format=yuv420p[wp]' % (wi, x1 - x0, y1 - y0))
    fc.append('[%s][wp]overlay=%d:%d:eof_action=pass[vw]' % (last, x0, y0))
    last = 'vw'
    fc.append('[%d:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=%.3f[wa]' % (wi, o.wipe_gain))
    fc.append('[src][na][wa]amix=inputs=3:duration=first:normalize=0[aout]')
else:
    fc.append('[src][na]amix=inputs=2:duration=first:normalize=0[aout]')
cmd += ['-filter_complex', ';'.join(fc), '-map', '[%s]' % last, '-map', '[aout]',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-c:a', 'aac', '-b:a', '160k',
        '-movflags', '+faststart', '-t', '%.3f' % total, OUT]
r = subprocess.run(cmd, capture_output=True, text=True)
if r.returncode:
    print(r.stderr[-3000:])
    sys.exit(1)
print('出来た：%s（%.2f秒。元の %.2f〜%.2f秒を切らずに。小窓：%s）' % (OUT, total, START, END, o.wipe or '灰色の箱'))

if BOARD:
    import numpy as np
    shots = [(0.00, '0.00 1コマ目'), (0.80, '0.80 屋根を見上げる'), (1.60, '1.60「いるんですが…」'),
             (2.90, '2.90 銃を構えて止まる'), (4.00, '4.00「え、待って…」'), (4.95, '4.95 空を見上げる'),
             (5.52, '5.52 裏返る'), (6.00, '6.00 真後ろにクリーパー'), (6.80, '6.80 固まる'),
             (7.45, '7.45 振り返る'), (7.90, '7.90 最後の1秒：逃げる'), (8.50, '8.50 草原→頭へ')]
    th = []
    for t, lab in shots:
        rr = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % t, '-i', OUT, '-frames:v', '1',
                             '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
        im = Image.fromarray(np.frombuffer(rr.stdout, np.uint8).reshape(H, W, 3)).resize((288, 512))
        th.append((lab, im))
    cols = 6
    rows = (len(th) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 300 + 10, rows * 560 + 10), 'white')
    d = ImageDraw.Draw(sheet)
    for k, (lab, im) in enumerate(th):
        x, y = 10 + (k % cols) * 300, 10 + (k // cols) * 560
        d.text((x, y + 4), lab, font=font(20), fill='black')
        sheet.paste(im, (x, y + 38))
    sheet.save(BOARD, quality=86)
    print('絵コンテ：%s %s' % (BOARD, sheet.size))
