"""テクノブレード追悼（We miss you technoblade・49.85秒）の見本動画と、秒ごとの見本画像を作る。

    python3 tools/techno_sample.py <元の動画.mp4> <ナレーションの wav> <作業フォルダ> <出力.mp4>

- 画面は 720×1280（ユーザーの完成版と同じ）。上部タイトルの帯は 0〜258px
- 元の動画（608×1080。上 0〜312 がドーナツの顔、その下がゲーム）を、帯の下に 575×1022 で置く（左右 72px は黒）
  - 元を横いっぱい（720）にすると高さが 1279px になり、帯でドーナツの頭が隠れるか、下のホットバーが切れる
- 切るのは頭だけ（元の 0〜5.15 秒）。この動画の秒 = 元の秒 − 5.15
- 日本語の字幕は、元の英語の字幕の所（元の y318〜450。最後の4行だけ y318〜505）に、半透明の黒い箱で重ねて英語を隠す
- 元の 38.05〜44.00 秒（この動画の 32.90〜38.85）は、ドーナツの顔だけ元の 31.80〜37.75 秒の顔に差し替える
  （元のままだと「8時間ほどで息を引き取った」の所で、両手を上げて笑う）
- ナレーションの声は仮（Open JTalk）。本番は VOICEVOX 四国めたん
"""
import os, sys, subprocess
from PIL import Image, ImageDraw, ImageFont

SRC, NARR, WORK, OUT = sys.argv[1:5]
os.makedirs(WORK, exist_ok=True)
FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
W, H = 720, 1280
BAND = 258
START = 5.15                      # 元の動画の頭をここまで切る
END = 49.85                       # 元の動画の終わり（最後まで使う）
SCALE = (H - BAND) / 1080         # 0.9463
SW, SH = 576, 1022                # 元を縮めた大きさ（偶数にそろえる）
X0 = (W - SW) // 2                # 72
FACE_H = 296                      # 元の顔の部分（0〜312）を縮めた高さ


def sy(y):
    """元の動画の y を、この画面の y に直す"""
    return BAND + y * SCALE


TOP1, TOP2 = '亡くなる8時間前に書き終えた手紙', '100回生まれ変わっても…'

# (始め, 終わり, 文, 種類)  秒はこの動画の秒（= 元の秒 − 5.15）
SUBS = [
    (0.00, 1.10, '『これを見ているなら、', 'narr'),    # 引用だと分かるように『』（ナレーションの人が死んでいるのではない）
    (1.10, 2.45, '僕はもう死んでいる』', 'narr'),
    (2.45, 5.43, 'どうも、\nテクノブレードの父です', 'dad'),                  # 元 7.62〜10.06（英語は元 10.3 まで残る）
    (5.45, 8.90, '息子がメッセージを書いて\n皆さんに読むよう頼まれました', 'dad'),  # 元 10.60〜13.56（英語は元 14.0 まで）
    (9.65, 12.10, 'みんな、\nテクノブレードだ', 'dad'),                      # 元 14.80〜16.90（英語は元 17.2 まで）
    (12.15, 14.90, 'これを見ているなら、\n僕はもう死んでいる', 'dad'),        # 元 17.30〜19.78
    (16.33, 19.20, 'だから座って、\n最後の話をしよう', 'dad'),               # 元 21.48〜23.88（英語は元 24.3 まで）
    (19.27, 21.35, 'もし、あと100回\n生まれ変われても', 'dad'),              # 元 24.42〜26.30
    (21.37, 24.49, '僕は毎回、また\nテクノブレードを選ぶと思う', 'dad'),       # 元 26.52〜29.64
    (24.49, 30.50, 'それを書き終えて、\nもう限界でした', 'dad'),             # 元 29.64〜34.54（英語「Done」は元 35.6 まで）
    (32.99, 38.80, 'それから8時間ほど生きて、\n息を引き取りました', 'dad'),     # 元 38.14〜43.12（英語は元 43.9 まで）
    (38.85, 42.85, 'テクノブレードは死なない\n本物の伝説は死なない\nみんなの心で生き続ける', 'end'),  # 元 44.0〜48.0（英語の文字）
]
# (始め, 終わり, 文, 高さ)  SMP の型の赤文字
REDS = [
    (9.65, 11.75, '*本人の代わりに父が読んでいる*', 905),
    (14.63, 16.33, '*がんのため23歳で死去*', 940),
    (27.85, 30.40, '*王冠のブタは彼のアイコン*', 1065),
]
FACE_SWAP = (32.90, 38.85, 31.80)   # この動画の秒の区間と、差し替える元の顔の始めの秒

COL = {'white': (255, 255, 255, 255), 'red': (255, 45, 45, 255), 'yellow': (255, 230, 0, 255)}


def font(size):
    return ImageFont.truetype(FONT, size)


def fit(d, text, size, maxw):
    while max(d.textlength(x, font=font(size)) for x in text.split('\n')) > maxw and size > 24:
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


def sub(text, kind):
    def f(im, d):
        lines = text.split('\n')
        size = fit(d, text, 44 if kind == 'narr' else 38, SW - 24)
        lh = int(size * 1.32)
        top = int(sy(318))                        # 元の英語の字幕の上の端
        bottom = int(sy(505 if kind == 'end' else 450))
        bottom = max(bottom, top + lh * len(lines) + 20)
        box = Image.new('RGBA', (SW, bottom - top), (0, 0, 0, 245))   # 濃くしないと英語が透ける
        im.alpha_composite(box, (X0, top))
        cy = (top + bottom) / 2 - lh * (len(lines) - 1) / 2
        for i, line in enumerate(lines):
            d.text((W // 2, cy + i * lh), line, font=font(size), fill=COL['white'], anchor='mm',
                   stroke_width=5, stroke_fill='black')
    return f


def red(text, y):
    def f(im, d):
        size = fit(d, text, 36, SW - 10)
        d.text((W // 2, y), text, font=font(size), fill=COL['red'], anchor='mm', stroke_width=6, stroke_fill='black')
    return f


total = END - START
overlays = [(save('band.png', band), 0, total)]
for i, (s, e, text, kind) in enumerate(SUBS):
    overlays.append((save('s%02d.png' % i, sub(text, kind)), s, e))
for i, (s, e, text, y) in enumerate(REDS):
    overlays.append((save('r%02d.png' % i, red(text, y)), s, e))

fs, fe, forig = FACE_SWAP
fc = [
    '[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,scale=%d:%d,pad=%d:%d:%d:%d:black,fps=30,format=yuv420p,setsar=1[base]'
    % (START, END, SW, SH, W, H, X0, BAND),
    # 差し替える顔：元の顔の部分（0〜312）だけを切り出して、同じ大きさ・同じ所に重ねる。終わりは0.3秒で元の顔に戻す
    '[1:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS+%.3f/TB,crop=608:312:0:0,scale=%d:%d,fps=30,format=rgba,'
    'fade=t=out:st=%.3f:d=0.3:alpha=1[face]' % (forig, forig + (fe - fs), fs, SW, FACE_H, fe - 0.3),
    '[base][face]overlay=%d:%d:eof_action=pass:enable=\'between(t,%.3f,%.3f)\'[v0]' % (X0, BAND, fs, fe),
    # 音：元の音はナレーションの間（〜2.45秒）だけ 25% に下げる
    "[0:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
    "volume='if(lt(t,2.45),0.25,1)':eval=frame[src]" % (START, END),
    '[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=1.6[na]',
    '[src][na]amix=inputs=2:duration=first:normalize=0[aout]',
]
last = 'v0'
for j, (p, s, e) in enumerate(overlays):
    nxt = 'o%d' % j
    fc.append("[%s][%d:v]overlay=0:0:enable='between(t,%.3f,%.3f)'[%s]" % (last, j + 3, s, e, nxt))
    last = nxt
cmd = ['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-i', SRC, '-i', NARR]
for p, _, _ in overlays:
    cmd += ['-i', p]
cmd += ['-filter_complex', ';'.join(fc), '-map', '[%s]' % last, '-map', '[aout]',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-c:a', 'aac', '-b:a', '160k',
        '-movflags', '+faststart', '-t', '%.3f' % total, OUT]
r = subprocess.run(cmd, capture_output=True, text=True)
if r.returncode:
    print(r.stderr[-3000:])
    sys.exit(1)
print('出来た：%s（%.2f秒。切るのは頭の %.2f 秒だけ）' % (OUT, total, START))
