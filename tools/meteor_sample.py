"""メテオTNT（bro will never play with me after this…）の見本（docs/meteor/plan.md）。

    python3 tools/meteor_sample.py <元の動画.mp4> <作業フォルダ> <出力.mp4> [ナレーションの wav] [絵コンテ.jpg]

- 画だけの先出し：0秒〜CUT は、元の PRE 秒からのクレーター。CUT からあとは元の動画のまま（新しい秒＝元の秒）
  - 音は切らない。元の音を0秒から最後まで流す（曲が飛ばない）。長さは元の画と同じ 13.53秒
- 画面は 720×1280。上部タイトルの帯は 0〜258px。元のゲーム画面（y 240〜1039・720×800）を
  1.2775倍（920×1022）にして、左右を100pxずつ切る。下の端までゲーム画面で、体力・ホットバーは残る
  - 元の英語の題（y 133〜229）と、右の端の自分の腕は入らない
- ナレーションの声は仮（Open JTalk を切ってつないだ物）。本番は VOICEVOX 四国めたん。字幕の秒は声に合わせて直す
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

SRC, WORK, OUT = sys.argv[1:4]
NARR = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != '-' else None
BOARD = sys.argv[5] if len(sys.argv) > 5 else None
PRE = float(os.environ.get('PRE', '8.95'))    # 先出しに使う元の秒（クレーターの全体。縁まで見える）
CUT = float(os.environ.get('CUT', '0.75'))    # ここで元の動画に戻る（「さっきまで」の「さ」）
os.makedirs(WORK, exist_ok=True)
FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
W, H = 720, 1280
BAND = 258
GY, GH = 240, 800                 # 元のゲーム画面
SW, SH = 920, H - BAND            # 大きくした大きさ（920×1022）
CX = (SW - W) // 2                # 左右を切る量（100）
END = 13.53                       # 元の画の終わり（音は 13.62 まであるが、画に合わせて切る）

TOP1 = os.environ.get('TOP1', '友達の家にTNTを1個置いたら')
TOP2 = os.environ.get('TOP2', 'もう二度と遊んでくれない')
NARR_END = 2.45                   # 元の音を 30% に下げる区間（ナレーションの間）
SUB_Y = int(os.environ.get('SUB_Y', '1000'))
RED_Y = int(os.environ.get('RED_Y', '1040'))
SUBS = [(0.00, CUT - 0.02, 'この穴、'), (CUT, 1.45, 'さっきまで'), (1.45, NARR_END, '友達の家でした')]
# (始め, 終わり, 赤文字)。新しい秒＝元の秒（CUT のあと）
# SMP の型（../docs/smp_writing.md）：赤は「編集者の声」。何も起きない所は1枚を長く、見せ場（6.2〜7.75）は文字を消す
REDS = [(2.50, 3.95, '*TNTどこ行った？*'),      # 1.8秒に TNT が消える。友達が走り回る
        (5.20, 6.20, '*上から何か来てる*'),     # 空だけの1秒。5.4秒に小さな点（6.2秒から落ちてくるのが見える）
        (7.75, 8.85, '*シーン…*'),             # 7.7秒から最後まで無音。友達がこちらを見ている
        (8.95, 11.30, '*恐竜もこれで滅んだ*'),  # クレーターの全体（たとえる）
        (11.60, END, '*これは許してない顔*')]   # 友達の顔 → 頭のクレーターへループ

COL = {'white': (255, 255, 255, 255), 'red': (255, 45, 45, 255), 'yellow': (255, 230, 0, 255)}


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
    s1 = fit(d, TOP1, 56, W - 28)
    s2 = fit(d, TOP2, 64, W - 28)
    d.text((W // 2, 84), TOP1, font=font(s1), fill=COL['yellow'], anchor='mm', stroke_width=5, stroke_fill='black')
    d.text((W // 2, 180), TOP2, font=font(s2), fill=COL['red'], anchor='mm', stroke_width=6, stroke_fill='black')
    print('上部タイトル：1行目 %dpx（横%d）・2行目 %dpx（横%d）' % (
        s1, d.textlength(TOP1, font=font(s1)), s2, d.textlength(TOP2, font=font(s2))))


def sub(text):
    def f(im, d):
        size = fit(d, text, 58, W - 40)
        d.text((W // 2, SUB_Y), text, font=font(size), fill=COL['white'], anchor='mm', stroke_width=7, stroke_fill='black')
    return f


def red(text):
    def f(im, d):
        size = fit(d, text, 50, W - 40)
        d.text((W // 2, RED_Y), text, font=font(size), fill=COL['red'], anchor='mm', stroke_width=7, stroke_fill='black')
    return f


overlays = [(save('band.png', band), 0, END)]
for i, (s, e, text) in enumerate(SUBS):
    overlays.append((save('s%02d.png' % i, sub(text)), s, e))
for i, (s, e, text) in enumerate(REDS):
    overlays.append((save('r%02d.png' % i, red(text)), s, e))

# 画：先出し（PRE から CUT 秒）＋元の CUT 秒から最後まで
SEGS = [(PRE, PRE + CUT), (CUT, END)]
fc, vparts = [], []
for k, (s, e) in enumerate(SEGS):
    fc.append('[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,crop=%d:%d:0:%d,scale=%d:%d,'
              'crop=%d:%d:%d:0,pad=%d:%d:0:%d:black,fps=30,format=yuv420p,setsar=1[v%d]'
              % (s, e, W, GH, GY, SW, SH, W, SH, CX, W, H, BAND, k))
    vparts.append('[v%d]' % k)
fc.append('%sconcat=n=%d:v=1:a=0[vc]' % (''.join(vparts), len(SEGS)))
# 音：元の音を0秒から切らずに。ナレーションの間だけ 30%
fc.append("[0:a]atrim=start=0:end=%.3f,asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
          "volume='if(lt(t,%.2f),0.30,1)':eval=frame[src]" % (END, NARR_END))
inputs = ['-i', SRC]
if NARR:
    inputs += ['-i', NARR]
    fc.append('[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=1.6[na]')
    fc.append('[src][na]amix=inputs=2:duration=first:normalize=0[aout]')
else:
    fc.append('[src]anull[aout]')
base = len(inputs) // 2
last = 'vc'
for j, (p, s, e) in enumerate(overlays):
    nxt = 'o%d' % j
    fc.append("[%s][%d:v]overlay=0:0:enable='between(t,%.3f,%.3f)'[%s]" % (last, j + base, s, e, nxt))
    last = nxt
cmd = ['ffmpeg', '-v', 'error', '-y'] + inputs
for p, _, _ in overlays:
    cmd += ['-i', p]
cmd += ['-filter_complex', ';'.join(fc), '-map', '[%s]' % last, '-map', '[aout]',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-c:a', 'aac', '-b:a', '160k',
        '-movflags', '+faststart', '-t', '%.3f' % END, OUT]
r = subprocess.run(cmd, capture_output=True, text=True)
if r.returncode:
    print(r.stderr[-3000:])
    sys.exit(1)
print('出来た：%s（%.2f秒。先出し：元の %.2f〜%.2f秒を 0〜%.2f秒に）' % (OUT, END, PRE, PRE + CUT, CUT))

if BOARD:
    import numpy as np
    shots = [(0.00, '0.00 1コマ目：クレーター'), (0.40, '0.40「この穴、」'), (CUT + 0.05, '%.2f 友達の家' % (CUT + 0.05)),
             (1.65, '1.65 目の前にTNT'), (2.10, '2.10 TNTが消える'), (3.20, '3.20 TNTどこ行った？'),
             (4.60, '4.60 自分だけ外へ'), (5.80, '5.80 空に点'), (6.85, '6.85 落ちてくる'),
             (7.40, '7.40 無音・こっちを見る'), (8.40, '8.40 シーン…'), (9.80, '9.80 クレーター'),
             (12.40, '12.40 許してない顔'), (13.45, '13.45 → 頭へループ')]
    th = []
    for t, lab in shots:
        rr = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % t, '-i', OUT, '-frames:v', '1',
                             '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
        im = Image.fromarray(np.frombuffer(rr.stdout, np.uint8).reshape(H, W, 3)).resize((288, 512))
        th.append((lab, im))
    cols = 7
    rows = (len(th) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 300 + 10, rows * 560 + 10), 'white')
    d = ImageDraw.Draw(sheet)
    for k, (lab, im) in enumerate(th):
        x, y = 10 + (k % cols) * 300, 10 + (k // cols) * 560
        d.text((x, y + 4), lab, font=font(22), fill='black')
        sheet.paste(im, (x, y + 38))
    sheet.save(BOARD, quality=86)
    print('絵コンテ：%s %s' % (BOARD, sheet.size))
