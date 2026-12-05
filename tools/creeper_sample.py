"""Creeper Got Scared（元 11.77秒・1080×1920・60fps）の見本動画と、秒ごとの見本画像を作る。

    python3 tools/creeper_sample.py <元の動画.mp4> <ナレーションの wav> <作業フォルダ> <出力.mp4> [絵コンテ.jpg]

- 画面は 720×1280。上部タイトルの帯は 0〜258px
- 元の動画は、上の 0〜351px が黒い帯と英語の題（Creeper Got Scared 😨🙏）、352〜1565px がゲーム画面、その下は黒
  - ゲーム画面（1080×1214）だけを切り出し、高さ 1022 に縮めて（910×1022）、左右を 95px ずつ切って 720 にする
  - 左右で切れるのは、元の x 0〜112・968〜1080（家の端と、腕の外側）。体力・ホットバー（元の x 234〜846）は全部残る
  - ホットバーは画面の一番下（1214〜1280px）
- 切るのは頭だけ（元の 0〜5.30秒）。この動画の秒 = 元の秒 − 5.30。終わりは元の最後まで
- ナレーションの声は仮（Open JTalk）。本番は VOICEVOX 四国めたん
"""
import os, sys, subprocess
from PIL import Image, ImageDraw, ImageFont

SRC, NARR, WORK, OUT = sys.argv[1:5]
BOARD = sys.argv[5] if len(sys.argv) > 5 else None
os.makedirs(WORK, exist_ok=True)
FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
W, H = 720, 1280
BAND = 258
START = 5.30                      # 元の動画の頭をここまで切る（5.35秒から銃を構える）
END = 11.774                      # 元の最後まで
GAME_Y, GAME_H = 352, 1214        # 元のゲーム画面
SW, SH = 910, H - BAND            # 縮めた大きさ（910×1022）
CX = (SW - W) // 2                # 左右を切る量（95）
NARR_END = 1.95                   # 元の音を下げる区間（ナレーションの終わり＋少し）

TOP1, TOP2 = '背後を取られたと思ったら..', 'クリーパーの方が逃げた'

# (始め, 終わり, 文)  白字幕。秒は仮の声で測った値。本番は四国めたんの声に合わせる
SUBS = [
    (0.00, 1.08, '真後ろにクリーパーが'),
    (1.08, 1.95, 'いるんですが…'),
]
SUB_Y = 795                       # いつもの白字幕の高さ
# (始め, 終わり, 文, 高さ)  SMP の型の赤文字。クリーパー（画面の真ん中）にかからない高さ
REDS = [
    (3.00, 4.40, '*首が真後ろに曲がってる*', 1060),   # 元 8.30〜9.70：目が合って、固まる所
    (4.45, END - START, '*爆発どころじゃない*', 1060),  # 元 9.75〜：逃げていく所から最後まで
]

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
    s1 = fit(d, TOP1, 46, W - 30)
    s2 = fit(d, TOP2, 60, W - 30)
    d.text((W // 2, 88), TOP1, font=font(s1), fill=COL['yellow'], anchor='mm', stroke_width=5, stroke_fill='black')
    d.text((W // 2, 182), TOP2, font=font(s2), fill=COL['red'], anchor='mm', stroke_width=6, stroke_fill='black')


def sub(text):
    def f(im, d):
        size = fit(d, text, 44, W - 40)
        d.text((W // 2, SUB_Y), text, font=font(size), fill=COL['white'], anchor='mm', stroke_width=5, stroke_fill='black')
    return f


def red(text, y):
    def f(im, d):
        size = fit(d, text, 40, W - 40)
        d.text((W // 2, y), text, font=font(size), fill=COL['red'], anchor='mm', stroke_width=6, stroke_fill='black')
    return f


total = END - START
overlays = [(save('band.png', band), 0, total)]
for i, (s, e, text) in enumerate(SUBS):
    overlays.append((save('s%02d.png' % i, sub(text)), s, e))
for i, (s, e, text, y) in enumerate(REDS):
    overlays.append((save('r%02d.png' % i, red(text, y)), s, e))

fc = [
    '[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,crop=1080:%d:0:%d,scale=%d:%d,crop=%d:%d:%d:0,'
    'pad=%d:%d:0:%d:black,fps=30,format=yuv420p,setsar=1[v0]' % (START, END, GAME_H, GAME_Y, SW, SH, W, SH, CX, W, H, BAND),
    # 音：元の音はナレーションの間だけ 25% に下げる（いつものやり方）
    "[0:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
    "volume='if(lt(t,%.2f),0.25,1)':eval=frame[src]" % (START, END, NARR_END),
    '[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=1.6[na]',
    '[src][na]amix=inputs=2:duration=first:normalize=0[aout]',
]
last = 'v0'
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
print('出来た：%s（%.2f秒。切るのは頭の %.2f 秒だけ）' % (OUT, total, START))

if BOARD:
    # 絵コンテ：(この動画の秒, 説明)
    shots = [
        (0.00, '0.00 1コマ目'),
        (0.20, '0.20 銃を構える'),
        (1.20, '1.20「いるんですが…」'),
        (2.10, '2.10 空を見上げる'),
        (2.75, '2.75 視界が裏返る'),
        (3.10, '3.10 真後ろにクリーパー'),
        (3.90, '3.90 無音・固まる'),
        (4.70, '4.70 逃げ出す'),
        (5.20, '5.20 遠くへ'),
        (6.20, '6.20 いなくなる→頭へ'),
    ]
    import numpy as np
    th = []
    for t, lab in shots:
        rr = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % t, '-i', OUT, '-frames:v', '1',
                             '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
        im = Image.fromarray(np.frombuffer(rr.stdout, np.uint8).reshape(H, W, 3)).resize((288, 512))
        th.append((lab, im))
    cols = 5
    rows = (len(th) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 300 + 10, rows * 560 + 10), 'white')
    d = ImageDraw.Draw(sheet)
    for k, (lab, im) in enumerate(th):
        x, y = 10 + (k % cols) * 300, 10 + (k // cols) * 560
        d.text((x, y + 4), lab, font=font(22), fill='black')
        sheet.paste(im, (x, y + 38))
    sheet.save(BOARD, quality=86)
    print('絵コンテ：%s %s' % (BOARD, sheet.size))
