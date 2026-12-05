"""Creeper Got Scared の見本（2つ目の案）。ピッコロショート型の上部タイトルと、動かない所を詰めた版。

    python3 tools/creeper_hook_v2.py <元の動画.mp4> <ナレーションの wav> <作業フォルダ> <出力.mp4> [A|B] [絵コンテ.jpg]

- A：5.67秒。元の 5.30〜5.55秒（銃を構える）と、6.35秒〜最後をつなぐ
  - 元の 5.55〜6.35秒は、銃を構えたまま画が止まっている所（コマの差 0.0〜0.6）。ここを詰める
  - 裏返るのが 2.65秒 → 1.85秒になる。ナレーションの言い終わり（約1.75秒）のすぐあと
- B：9.91秒。A に、裏返る所と逃げる所のスロー（最後の何もない草原の前）を足す
  - 逃げる時、クリーパーの足が大きく開く（元の 10.37〜10.50秒・8コマ）。ふつうの速さだと 0.13秒で見えない
- 画面は 720×1280。上部タイトルの帯は 0〜258px。ゲーム画面だけを切り出す（tools/creeper_sample.py と同じ）
  - スローの所は 1.3倍に寄せる。下の端をそろえるので、体力・ホットバーは残る
- ナレーションの声は仮（Open JTalk）。本番は VOICEVOX 四国めたん。字幕の秒は声に合わせて直す
"""
import os, sys, subprocess
from PIL import Image, ImageDraw, ImageFont

SRC, NARR, WORK, OUT = sys.argv[1:5]
MODE = sys.argv[5] if len(sys.argv) > 5 else 'A'
BOARD = sys.argv[6] if len(sys.argv) > 6 else None
os.makedirs(WORK, exist_ok=True)
FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
W, H = 720, 1280
BAND = 258
GAME_Y, GAME_H = 352, 1214        # 元のゲーム画面
SW, SH = 910, H - BAND            # 縮めた大きさ（910×1022）
CX = (SW - W) // 2                # 左右を切る量（95）
END = 11.774

# (元の始め, 元の終わり, 速さ, 寄せ)
MAIN = [(5.30, 5.55, 1.0, 1.0),    # 銃を構える
        (6.35, 10.75, 1.0, 1.0)]   # 見上げる → 1.85秒に裏返る → 固まる → 逃げる
REPLAY = [(7.85, 8.45, 0.5, 1.0),  # 裏返る所をもう一度（半分の速さ）
          (9.55, 10.30, 0.5, 1.3),  # 振り返る
          (10.30, 10.62, 0.25, 1.3),  # 足が開いて、走り出す（4分の1の速さ）
          (10.62, 10.75, 0.5, 1.3)]
TAIL = [(10.75, END, 1.0, 1.0)]    # 誰もいない草原 → 頭へループ
SEGS = MAIN + (REPLAY if MODE == 'B' else []) + TAIL

# 自分のチャンネルで当たった「エンチャントが現実に／存在したら…」（3.57倍）と同じ形。前の案は「取られると起こること」
TOP1, TOP2 = 'クリーパーに背後を', '取られたら…'
NARR_END = 1.95                    # 元の音を 25% に下げる区間
SUB_Y = 795
SUBS = [(0.00, 0.56, '真後ろに'), (0.56, 1.16, 'クリーパーが'), (1.16, 1.85, 'いるんですが…')]
RED_Y, LABEL_Y = 1060, 1006
t_main = sum((e - s) / v for s, e, v, z in MAIN)
total = sum((e - s) / v for s, e, v, z in SEGS)
# (始め, 終わり, 役の名前 or None, 赤文字)
REDS = [(2.20, 3.55, None, '*首が真後ろに曲がってる*'),
        (3.60, t_main if MODE == 'B' else total, 'クリーパー：', '*爆発どころじゃない*')]
if MODE == 'B':
    r0 = t_main
    r1 = r0 + (8.45 - 7.85) / 0.5
    r2 = r1 + (10.30 - 9.55) / 0.5
    r3 = r2 + (10.62 - 10.30) / 0.25 + (10.75 - 10.62) / 0.5
    REDS += [(r0, r1, None, '*もう一度スローで*'),
             (r1, r2, 'クリーパー：', '*回れ右*'),
             (r2, r3, 'クリーパー：', '*足がバタバタ*')]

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
    s1 = fit(d, TOP1, 54, W - 30)
    s2 = fit(d, TOP2, 62, W - 30)
    d.text((W // 2, 88), TOP1, font=font(s1), fill=COL['yellow'], anchor='mm', stroke_width=5, stroke_fill='black')
    d.text((W // 2, 184), TOP2, font=font(s2), fill=COL['red'], anchor='mm', stroke_width=6, stroke_fill='black')


def sub(text):
    def f(im, d):
        size = fit(d, text, 50, W - 40)
        d.text((W // 2, SUB_Y), text, font=font(size), fill=COL['white'], anchor='mm', stroke_width=6, stroke_fill='black')
    return f


def red(label, text):
    def f(im, d):
        if label:
            d.text((W // 2, LABEL_Y), label, font=font(30), fill=COL['white'], anchor='mm', stroke_width=5, stroke_fill='black')
        size = fit(d, text, 40, W - 40)
        d.text((W // 2, RED_Y), text, font=font(size), fill=COL['red'], anchor='mm', stroke_width=6, stroke_fill='black')
    return f


overlays = [(save('band.png', band), 0, total)]
for i, (s, e, text) in enumerate(SUBS):
    overlays.append((save('s%02d.png' % i, sub(text)), s, e))
for i, (s, e, label, text) in enumerate(REDS):
    overlays.append((save('r%02d.png' % i, red(label, text)), s, e))

fc = []
vparts, aparts = [], []
for k, (s, e, v, z) in enumerate(SEGS):
    cw, ch = int(round(1080 / z / 2) * 2), int(round(GAME_H / z / 2) * 2)
    cx, cy = (1080 - cw) // 2, GAME_Y + GAME_H - ch          # 下の端をそろえて寄せる
    fc.append('[0:v]trim=start=%.3f:end=%.3f,setpts=(PTS-STARTPTS)/%.3f,crop=%d:%d:%d:%d,scale=%d:%d,'
              'crop=%d:%d:%d:0,pad=%d:%d:0:%d:black,fps=30,format=yuv420p,setsar=1[v%d]'
              % (s, e, v, cw, ch, cx, cy, SW, SH, W, SH, CX, W, H, BAND, k))
    tempo = []
    sp = v
    while sp < 0.5 - 1e-6:
        tempo.append('atempo=0.5'); sp /= 0.5
    tempo.append('atempo=%.4f' % sp)
    fc.append('[0:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,'
              '%s,afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.02[a%d]'
              % (s, e, ','.join(tempo), max(0, (e - s) / v - 0.02), k))
    vparts.append('[v%d]' % k); aparts.append('[a%d]' % k)
fc.append('%sconcat=n=%d:v=1:a=0[vc]' % (''.join(vparts), len(SEGS)))
fc.append('%sconcat=n=%d:v=0:a=1[ac]' % (''.join(aparts), len(SEGS)))
# 音：元の音はナレーションの間だけ 25%
fc.append("[ac]volume='if(lt(t,%.2f),0.25,1)':eval=frame[src]" % NARR_END)
fc.append('[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=1.6[na]')
fc.append('[src][na]amix=inputs=2:duration=first:normalize=0[aout]')
last = 'vc'
for j, (p, s, e) in enumerate(overlays):
    nxt = 'o%d' % j
    fc.append("[%s][%d:v]overlay=0:0:enable='between(t,%.3f,%.3f)'[%s]" % (last, j + 2, s, e, nxt))
    last = nxt
cmd = ['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-i', NARR]
for p, _, _ in overlays:
    cmd += ['-i', p]
cmd += ['-filter_complex', ';'.join(fc), '-map', '[%s]' % last, '-map', '[aout]',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-c:a', 'aac', '-b:a', '160k',
        '-movflags', '+faststart', '-t', '%.3f' % total, OUT]
r = subprocess.run(cmd, capture_output=True, text=True)
if r.returncode:
    print(r.stderr[-3000:])
    sys.exit(1)
print('出来た：%s（%s・%.2f秒。本編 %.2f秒）' % (OUT, MODE, total, t_main))

if BOARD:
    import numpy as np
    shots = [(0.00, '0.00 1コマ目'), (0.15, '0.15 銃を構える'), (0.90, '0.90 見上げ始める'),
             (1.60, '1.60「いるんですが…」'), (1.90, '1.90 裏返る'), (2.40, '2.40 真後ろにクリーパー'),
             (3.30, '3.30 固まる'), (3.95, '3.95 振り返る'), (4.35, '4.35 足が開いて走る'), (5.20, '5.20 いない→頭へ')]
    if MODE == 'B':
        shots = shots[:9] + [(t_main + 0.6, '%.2f スロー：裏返る' % (t_main + 0.6)),
                             (t_main + 2.6, '%.2f スロー：振り返る' % (t_main + 2.6)),
                             (t_main + 3.4, '%.2f スロー：足がバタバタ' % (t_main + 3.4)),
                             (total - 0.5, '%.2f いない→頭へ' % (total - 0.5))]
    th = []
    for t, lab in shots:
        rr = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % t, '-i', OUT, '-frames:v', '1',
                             '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
        im = Image.fromarray(np.frombuffer(rr.stdout, np.uint8).reshape(H, W, 3)).resize((288, 512))
        th.append((lab, im))
    cols = 5 if len(th) <= 10 else 7
    rows = (len(th) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 300 + 10, rows * 560 + 10), 'white')
    d = ImageDraw.Draw(sheet)
    for k, (lab, im) in enumerate(th):
        x, y = 10 + (k % cols) * 300, 10 + (k // cols) * 560
        d.text((x, y + 4), lab, font=font(22), fill='black')
        sheet.paste(im, (x, y + 38))
    sheet.save(BOARD, quality=86)
    print('絵コンテ：%s %s' % (BOARD, sheet.size))
