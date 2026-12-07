"""メテオTNT の頭を作り直した見本（docs/meteor/plan.md 13節）。今までの10本と同じ形にする。

    python3 -I tools/meteor_hook_v2.py <元の動画.mp4> <作業フォルダ> <出力.mp4>
        [--start 1.30] [--pre 6.37-7.17] [--narr 声.wav --cuts 0.73,1.25] [--count 5]
        [--wipe ドーナツ.mp4 --wipe-at 3.0 | --dd 小窓.mp4] [--board 絵コンテ.jpg]

- C（この案）：元の START 秒から最後まで。先出しはしない。頭の 0〜START 秒（外のドア・入口）を切る
  - 1.30 から始めると、0.30秒に TNT が友達の目の前に置かれ、0.45秒に消える
- B（くらべる用）：--pre a-b を付けると、元の a〜b 秒（TNT が空から落ちてくる所）を音ごと0秒に置き、そのあと C と同じ
- 画面は元の動画の位置のまま（ゲーム画面 y240〜1039）。上の 0〜239 を黒でかくし（元の英語の題が消える）、
  上部タイトル2行（黄・赤）を置く。下の黒（1040〜1279）もそのまま
- ドーナツの小窓：x0〜325・y240〜420。--wipe の動画の上 720×400 を音なしで置き、「仮」と出す。無ければ灰色の箱
  - --dd：本番の小窓（DrDonut「bro got hit my meteor」の 4.58〜16.81秒を切らずに。声は本人の「Oh my gosh」だけ。
    `tools/creeper_wipe.py build ... --offset 4.58 --crop 0,0,720,400 --voice 10.40-11.62 --total 12.23` で作る）。
    本人の動画は別の人の動画への反応。叫んでいる声（Oh my God・You're kidding・I'm dead など）はその動画の人の声で、
    本人は口を開けたまま黙っている（m の所で唇が閉じない・口を閉じたまま声が出ている。plan.md 8節）。水色は「なんてこった」だけ
- 字の大きさと位置は、今までの10本を測った値（plan.md 13-2）
  - 白字幕：字の高さ約56px・中心 y752・0.07秒から（9本とも0.07秒に出ている）
  - 上部タイトル：1行目 黄・字の高さ約47px・中心 y140 ／ 2行目 赤・約58px・中心 y207
  - 赤文字：中心 y780・字の高さ約38px
- 太い字の書体が入っていないので、IPAゴシックを同じ色のふちで太らせている。本番は編集アプリのいつもの書体で
- ナレーションの声は仮（Open JTalk）。本番は VOICEVOX 四国めたん。字幕の秒は声に合わせて直す
"""
import argparse
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('src')
ap.add_argument('work')
ap.add_argument('out')
ap.add_argument('--start', type=float, default=1.30, help='元の何秒から始めるか')
ap.add_argument('--pre', default=None, help='先出し（くらべる用 B）：元の a-b 秒を音ごと0秒に置く')
ap.add_argument('--narr', default=None, help='ナレーションの wav（頭の無音は切っておく）')
ap.add_argument('--cuts', default='0.73,1.25', help='声の中で、白字幕を切り替える秒（2つ）')
ap.add_argument('--count', type=int, default=None, help='「N秒後」の N（無ければ、穴に切り替わる秒から決める）')
ap.add_argument('--wipe', default=None, help='ドーナツの小窓にする動画（見本では仮の顔）')
ap.add_argument('--wipe-at', type=float, default=3.0)
ap.add_argument('--dd', default=None, help='本番のドーナツの小窓（720×402・声つき。本人の 4.58秒＝この動画の0秒）')
ap.add_argument('--board', default=None)
ap.add_argument('--top1', default='友達の家にTNTを1個置いたら')
ap.add_argument('--top2', default='最後の2秒で友情崩壊')
o = ap.parse_args()
os.makedirs(o.work, exist_ok=True)

FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
W, H = 720, 1280
GY = 240                       # 元の動画のゲーム画面の上の端
FACE = (0, GY, 325, 181)       # 小窓 x, y, 幅, 高さ
END = 13.53                    # 元の画の終わり
IMPACT = 7.17                  # 元の秒：TNT が家に落ちて、穴の画に切り替わる
NA = 0.07                      # ナレーションと1枚目の白字幕を出す秒
if o.pre:
    P0, P1 = [float(v) for v in o.pre.split('-')]
    PL = P1 - P0
else:
    PL = 0.0


def new(t):
    """元の秒 → この動画の秒"""
    return t - o.start + PL


DUR = new(END)
COUNT = o.count or int(new(IMPACT))
NLEN = 2.38
if o.narr:
    NLEN = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', o.narr],
                                capture_output=True, text=True).stdout)
NEND = NA + NLEN               # 声の終わり。ここまで元の音を30%に
c1, c2 = [float(v) for v in o.cuts.split(',')]
SUBS = [(NA, NA + c1, '%d秒後' % COUNT),
        (NA + c1, NA + c2, 'この家が'),
        (NA + c2, NEND + 0.08, '跡形もなく消えます')]
# 赤文字（元の秒）。SMP の型：赤は「編集者の声」。見せ場（落ちてくる〜穴に切り替わる）は文字を消す
DD_OFF = 4.58                  # --dd の小窓：本人の秒 − この動画の秒（先出しなし）
# 水色（本人の秒・本人が言った言葉の訳だけ）。書き起こしは faster-whisper の medium・large-v3-turbo・small で3回
CYANS = [(10.50, 11.48, 'なんてこった')]        # Oh my gosh.（穴に切り替わった直後。唇が m で閉じて開く＝本人）
# 入れない声（本人の秒）：12.04〜16.70 の Oh my God・Oh, you're kidding・You're actually kidding me・I'm gonna lie・I'm dead・Oh my God。
# 本人が反応している元の動画の人の声。本人の口は開いたまま（m で閉じない）か、閉じたまま（plan.md 8-1）
# 声は約6.9秒で終わり、そこから最後まで無音なので、赤の「シーン…」「恐竜もこれで滅んだ」を戻す（水色と重ならない秒に）
REDS_DD = [(None, 4.90, '*TNTどこ行った？*'),
           (5.20, 6.20, '*上から何か来てる*'),
           (8.28, 8.92, '*シーン…*'),             # この動画の6.98秒〜。「なんてこった」のあとの無音
           (8.98, 11.30, '*恐竜もこれで滅んだ*'),   # 穴の全体。本人は口を開けたまま固まっている
           (11.60, END, '*これは許してない顔*')]    # 友達の顔。本人は目を閉じる → 口を手でおさえる
REDS = [(None, 4.90, '*TNTどこ行った？*'),        # 声のすぐあと〜外に出る所。0.45秒に TNT が消えたのを思い出させる
        (5.20, 6.20, '*上から何か来てる*'),       # 空だけの1秒。5.4秒に小さな点
        (7.75, 8.85, '*シーン…*'),               # 7.7秒から最後まで無音
        (8.95, 11.30, '*恐竜もこれで滅んだ*'),    # 穴の全体（たとえる）
        (11.60, END, '*これは許してない顔*')]     # 友達の顔。上部2行目「最後の2秒で友情崩壊」の答え

if o.dd:
    REDS = REDS_DD
else:
    CYANS = []

COL = {'white': (255, 255, 255, 255), 'red': (255, 45, 45, 255), 'yellow': (255, 230, 0, 255), 'black': (0, 0, 0, 255),
       'cyan': (61, 232, 255, 255)}


def font(size):
    return ImageFont.truetype(FONT, size)


def fit(d, text, size, maxw):
    while d.textlength(text, font=font(size)) > maxw and size > 24:
        size -= 1
    return size


def heavy(d, xy, text, size, fill, out=8, thick=2):
    """太い字：外に黒いふち、中を同じ色のふちで太らせる"""
    f = font(size)
    d.text(xy, text, font=f, fill=COL['black'], anchor='mm', stroke_width=out + thick, stroke_fill=COL['black'])
    d.text(xy, text, font=f, fill=fill, anchor='mm', stroke_width=thick, stroke_fill=fill)


def save(name, fn):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fn(im, ImageDraw.Draw(im))
    p = os.path.join(o.work, name)
    im.save(p)
    return p


def band(im, d):
    d.rectangle([0, 0, W - 1, GY - 1], fill=COL['black'])
    s1 = fit(d, o.top1, 52, 640)
    s2 = fit(d, o.top2, 62, 660)
    heavy(d, (W // 2, 140), o.top1, s1, COL['yellow'], out=0, thick=2)
    heavy(d, (W // 2, 207), o.top2, s2, COL['red'], out=0, thick=2)
    if not o.wipe and not o.dd:
        x, y, w, h = FACE
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=(90, 90, 90, 255), outline=COL['white'], width=2)
        d.text((x + w // 2, y + h // 2), 'ドーナツの小窓', font=font(30), fill=COL['white'], anchor='mm')
    print('上部タイトル：1行目 %dpx（横%d）・2行目 %dpx（横%d）' % (
        s1, d.textlength(o.top1, font=font(s1)), s2, d.textlength(o.top2, font=font(s2))))


def tag(im, d):
    x, y, w, h = FACE
    d.rectangle([x + 4, y + h - 34, x + 64, y + h - 4], fill=(0, 0, 0, 200))
    d.text((x + 34, y + h - 19), '仮', font=font(24), fill=COL['white'], anchor='mm')


def sub(text):
    def f(im, d):
        heavy(d, (W // 2, 752), text, fit(d, text, 60, W - 60), COL['white'], out=8, thick=2)
    return f


def red(text):
    def f(im, d):
        heavy(d, (W // 2, 780), text, fit(d, text, 42, W - 60), COL['red'], out=6, thick=1)
    return f


def cyan(text):
    def f(im, d):
        heavy(d, (W // 2, 780), text, fit(d, text, 46, W - 60), COL['cyan'], out=6, thick=1)
    return f


overlays = [(save('band.png', band), 0, DUR)]
if o.wipe:
    overlays.append((save('tag.png', tag), 0, DUR))
for i, (s, e, text) in enumerate(SUBS):
    overlays.append((save('s%02d.png' % i, sub(text)), s, e))
for i, (s, e, text) in enumerate(REDS):
    s = NEND + 0.12 if s is None else new(s)
    overlays.append((save('r%02d.png' % i, red(text)), s, new(e)))
for i, (s, e, text) in enumerate(CYANS):
    overlays.append((save('c%02d.png' % i, cyan(text)), s - DD_OFF + PL, e - DD_OFF + PL))

segs = ([(P0, P1)] if o.pre else []) + [(o.start, END)]
fc, vp, apart = [], [], []
for k, (s, e) in enumerate(segs):
    fc.append('[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,fps=30,format=yuv420p,setsar=1[v%d]' % (s, e, k))
    fc.append('[0:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo[a%d]'
              % (s, e, k))
    vp.append('[v%d]' % k)
    apart.append('[a%d]' % k)
fc.append('%sconcat=n=%d:v=1:a=0[vc]' % (''.join(vp), len(segs)))
fc.append("%sconcat=n=%d:v=0:a=1,volume='if(lt(t,%.2f),0.30,1)':eval=frame[src]" % (''.join(apart), len(segs), NEND))
inputs = ['-i', o.src]
if o.narr:
    inputs += ['-i', o.narr]
    fc.append('[1:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay=%d:all=1,volume=1.6[na]' % int(NA * 1000))
    fc.append('[src][na]amix=inputs=2:duration=first:normalize=0[aout]')
else:
    fc.append('[src]anull[aout]')
if o.dd:
    di = len(inputs) // 2
    inputs += ['-i', o.dd]
    fc[-1] = fc[-1].replace('[aout]', '[amain]')
    fc.append('[%d:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay=%d:all=1[dv]' % (di, int(PL * 1000)))
    fc.append('[amain][dv]amix=inputs=2:duration=first:normalize=0[aout]')
last = 'vc'
if o.wipe:
    wi = len(inputs) // 2
    inputs += ['-i', o.wipe]
    x, y, w, h = FACE
    fc.append('[%d:v]trim=start=%.3f,setpts=PTS-STARTPTS,fps=30,crop=720:400:0:0,scale=%d:%d,setsar=1[wp]' % (wi, o.wipe_at, w, h))
    fc.append("[vc][wp]overlay=%d:%d:eof_action=repeat[vw]" % (x, y))
    last = 'vw'
if o.dd:
    x, y, w, h = FACE
    fc.append('[%d:v]scale=%d:%d:flags=lanczos,setsar=1,tpad=start_duration=%.3f:start_mode=clone[wp]' % (di, w, h, PL))
    fc.append("[vc][wp]overlay=%d:%d:eof_action=repeat[vw]" % (x, y))
    last = 'vw'
base = len(inputs) // 2
for j, (p, s, e) in enumerate(overlays):
    nxt = 'o%d' % j
    fc.append("[%s][%d:v]overlay=0:0:enable='between(t,%.3f,%.3f)'[%s]" % (last, j + base, s, e, nxt))
    last = nxt
cmd = ['ffmpeg', '-v', 'error', '-y'] + inputs
for p, _, _ in overlays:
    cmd += ['-i', p]
cmd += ['-filter_complex', ';'.join(fc), '-map', '[%s]' % last, '-map', '[aout]',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-c:a', 'aac', '-b:a', '160k',
        '-movflags', '+faststart', '-t', '%.3f' % DUR, o.out]
r = subprocess.run(cmd, capture_output=True, text=True)
if r.returncode:
    print(r.stderr[-3000:])
    sys.exit(1)
print('出来た：%s（%.2f秒。元の %.2f秒から%s。「%d秒後」・穴に切り替わるのは %.2f秒）' % (
    o.out, DUR, o.start, '' if not o.pre else '、先出し 元の %.2f〜%.2f秒' % (P0, P1), COUNT, new(IMPACT)))
for s, e, t in SUBS:
    print('  白 %.2f〜%.2f %s' % (s, e, t))
for p, s, e in overlays:
    if os.path.basename(p).startswith('r'):
        print('  赤 %.2f〜%.2f %s' % (s, e, REDS[int(os.path.basename(p)[1:3])][2]))
    if os.path.basename(p).startswith('c'):
        print('  水色 %.2f〜%.2f %s' % (s, e, CYANS[int(os.path.basename(p)[1:3])][2]))

if o.board:
    import numpy as np
    story = [(new(1.60), 'TNTを置く'), (new(1.80), 'TNTが消える'), (new(2.90), '友達が走り回る'), (new(4.60), '外へ'),
             (new(5.70), '空に点'), (new(6.95), '落ちてくる'), (new(7.40), '穴・こっちを見る'), (new(8.40), 'シーン…'),
             (new(9.80), '穴の全体'), (new(12.40), '許してない顔'), (DUR - 0.08, '→ 頭へループ')]
    if o.dd:
        story = [(new(1.60), 'TNTを置く'), (new(1.80), 'TNTが消える'), (new(2.90), '友達が走り回る'), (new(4.60), '外へ'),
                 (new(5.70), '空に点'), (new(6.95), '落ちてくる'), (6.40 + PL, 'なんてこった'),
                 (7.30 + PL, 'シーン…'), (8.30 + PL, '口を開けたまま'), (10.70 + PL, '目を閉じる'),
                 (11.80 + PL, '口をおさえる'), (DUR - 0.08, '→ 頭へループ')]
    if o.pre:
        first = [(0.00, '0秒：先出し'), (0.40, '先出し'), (PL + 0.05, '本編へ'), (1.00, '1秒')]
    else:
        first = [(0.00, '0秒の1コマ目'), (1.00, '1秒')]
    shots = sorted(first + story)
    th = []
    for t, lab in shots:
        rr = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % t, '-i', o.out, '-frames:v', '1',
                             '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
        im = Image.fromarray(np.frombuffer(rr.stdout, np.uint8).reshape(H, W, 3)).resize((288, 512))
        th.append(('%.2f %s' % (t, lab), im))
    cols = 7
    rows = (len(th) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 300 + 10, rows * 560 + 10), 'white')
    d = ImageDraw.Draw(sheet)
    for k, (lab, im) in enumerate(th):
        x, y = 10 + (k % cols) * 300, 10 + (k // cols) * 560
        d.text((x, y + 4), lab, font=font(22), fill='black')
        sheet.paste(im, (x, y + 38))
    sheet.save(o.board, quality=86)
    print('絵コンテ：%s %s' % (o.board, sheet.size))
