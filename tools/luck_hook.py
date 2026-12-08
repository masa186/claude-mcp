"""運がいいのか悪いのか（スポーン直後に1兆分の1のエンドポータルに落ちる動画）の頭の見本（docs/luck/plan.md）。

    python3 -I tools/luck_hook.py <元の動画.mp4> <作業フォルダ> <出力.mp4>
        [--start 2.55] [--pre 7.60-8.55] [--narr 声.wav] [--chunks 'このポータル、|絶対に|入ってはいけません']
        [--cuts 0.88,1.45] [--top1 ...] [--top2 ...] [--noreds]
        [--wipe 小窓.mp4] [--duck 9.70-12.50] [--duck-level 0.25]

    案A2（12/8 1〜2回目の本命）：--start 2.55 --pre 7.85-8.55（足元が抜けるのは2.75秒）
    案A3（12/8 3回目の本命）　　：--start 4.60 --pre 7.85-8.55（砂漠を見回す所を切り、砂が抜けるのを0.95〜1.2秒に。docs/luck/plan.md 16節）

- 元の動画（720×1280・60fps・17.67秒）：英語の題 y146〜231、ゲーム画面 y257〜1023。0〜2.55秒はロード画面
- --start：元の何秒から始めるか（頭を切る）。2.55 でロード画面が全部消える
- --pre a-b：画だけの先出し（cover/results.md 12-5 ②）。0〜(b−a)秒の画を、元の a〜b 秒に差しかえる。
  音は --start から切らずに流れ、(b−a)秒からは画と音がそろう（頭の (b−a)秒ぶんの画は使わない）
- 上の 0〜256 を黒でかくし（英語の題が消える）、上部タイトル2行（黄・赤）を置く
- ドーナツの小窓：x0〜325・y257〜438（--wipe なしは灰色の箱）
- --wipe：tools/creeper_wipe.py で作った小窓＋声の mp4（DrDonut Clips「cant tell if im lucky」の 2.45〜14.93秒を
  この動画の 0〜12.48秒に。本人の秒 − この動画の秒 = 2.45。A3 は 4.50〜14.93秒を 0〜10.43秒に・ずれ 4.50）。
  325×181 に縮めて重ね、声も入れる。
  小窓はエンドの後ろ姿に切り替わる所（A2 12.48秒・A3 10.43秒）で終わり、そのあとは出さない。--duck の所だけ元の音を --duck-level（25%）に下げる。
  --wipe ありの時は、赤文字を水色（本人の声の訳）とぶつからない並びにする（docs/luck/plan.md 7節・9節）
- 白字幕：字の高さ約56px・中心 y752・0.07秒から。赤文字：中心 y780。赤と白は同時に出さない
- 太い字の書体が入っていないので、IPAゴシックを同じ色のふちで太らせている。本番は編集アプリのいつもの書体で
- ナレーションの声は仮（Open JTalk）。本番は VOICEVOX 四国めたん。字幕の秒は声に合わせて直す
"""
import argparse
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('src')
ap.add_argument('work')
ap.add_argument('out')
ap.add_argument('--start', type=float, default=2.55)
ap.add_argument('--pre', default=None, help='画だけの先出し：元の a-b 秒（本命は 7.85-8.55）')
ap.add_argument('--narr', default=None)
ap.add_argument('--chunks', default='このポータル、|絶対に|入ってはいけません')
ap.add_argument('--cuts', default='0.88,1.45', help='声の始まりから、白字幕を切り替える秒')
ap.add_argument('--top1', default='スポーン6秒でエンド直行！？')
ap.add_argument('--top2', default='最後の4秒で絶望')
ap.add_argument('--noreds', action='store_true')
ap.add_argument('--wipe', default=None, help='creeper_wipe.py で作った小窓＋声の mp4（この動画の0秒から）')
ap.add_argument('--duck', default=None, help='--wipe の時、元の音を下げる所（この動画の秒）。なしなら本人の声の所（元の12.15〜15.05秒）')
ap.add_argument('--duck-level', type=float, default=0.25,
                help='下げた時の元の音の大きさ（倍）。この元の音はエンドで約 −13 LUFS と大きいので、40%%では声（−19）との差が3dBしかない')
o = ap.parse_args()
os.makedirs(o.work, exist_ok=True)

FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
W, H = 720, 1280
GY = 257                        # 元の動画のゲーム画面の上の端
FACE = (0, GY, 325, 181)        # 小窓 x, y, 幅, 高さ
END = 17.66                     # 元の画の終わり
NA = 0.07
if o.pre:
    P0, P1 = [float(v) for v in o.pre.split('-')]
    PL = P1 - P0
else:
    PL = 0.0


def new(t):
    """元の秒 → この動画の秒（先出しは画の差しかえなので、秒はずれない）"""
    return t - o.start


DUR = new(END)
NLEN = 2.45
if o.narr:
    NLEN = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', o.narr],
                                capture_output=True, text=True).stdout)
NEND = NA + NLEN
texts = o.chunks.split('|')
cuts = [float(v) for v in o.cuts.split(',')]
bounds = [NA] + [NA + c for c in cuts] + [NEND + 0.08]
SUBS = [(bounds[i], bounds[i + 1], t) for i, t in enumerate(texts)]
# 赤文字（元の秒）。赤は「編集者の声」。見せ場（ポータルに落ちる所）は文字を消す
REDS = [(5.30, 6.60, '*え、足元が…*'),                   # 砂が抜ける → 縦穴
        (6.70, 8.10, '*真下に1兆分の1のポータル*'),   # 洞窟を落ちていく。下に緑の光（目が12個全部入っている）
        (8.62, 9.28, '*入っちゃった…*'),               # ロード画面（エンドへ）
        (9.60, 11.40, '*持ち物ゼロ*'),                 # エンド。ホットバーが空
        (11.50, 13.30, '*素手でエンドラ戦*'),          # エンダードラゴンの体力バー
        (13.45, 14.95, '*考えるのをやめた*'),          # ブラックホールの画
        (15.20, END, '*だから入るなって言ったのに*')]  # エンドを見つめる後ろ姿
# 水色（ドーナツの声の訳）。本人が言ったことだけ。赤と同じ時に出さない。秒は元の秒（この動画の秒 = 元の秒 − start）
CYANS = []
if o.wipe:
    # 本人の声「That's not real.」・「No way, that is not real.」は、元の秒で 12.25〜13.19・13.61〜14.93 に来る
    # （本人の秒 = 元の秒 − 0.10）。エンド → ブラックホールに重なるので、赤をずらし、「考えるのをやめた」をやめる
    if o.start < 4.0:   # 案A2
        REDS = [(5.30, 6.60, '*え、足元が…*'),
                (6.70, 8.10, '*真下に1兆分の1のポータル*'),
                (8.62, 9.28, '*入っちゃった…*'),
                (9.60, 10.80, '*持ち物ゼロ*'),
                (10.90, 12.20, '*素手でエンドラ戦*'),
                (15.20, END, '*だから入るなって言ったのに*')]
    else:               # 案A3：足元が抜ける所はナレーションの最中なので、赤「え、足元が…」は出さない
        REDS = [(7.40, 8.45, '*真下に1兆分の1のポータル*'),
                (8.62, 9.20, '*入っちゃった…*'),
                (9.30, 10.50, '*持ち物ゼロ*'),
                (10.60, 12.20, '*素手でエンドラ戦*'),
                (15.20, END, '*だから入るなって言ったのに*')]
    CYANS = [(new(12.25), new(13.50), 'ありえない…'),               # That's not real.
             (new(13.60), new(15.00), 'いや、こんなの現実じゃない')]  # No way, that is not real.
    if o.duck is None:
        o.duck = '%.2f-%.2f' % (new(12.15), new(15.05))
if o.noreds:
    REDS = []

COL = {'white': (255, 255, 255, 255), 'red': (255, 45, 45, 255), 'yellow': (255, 230, 0, 255), 'black': (0, 0, 0, 255),
       'cyan': (61, 232, 255, 255)}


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
    d.rectangle([0, 0, W - 1, GY - 1], fill=COL['black'])
    s1 = fit(d, o.top1, 52, 640)
    s2 = fit(d, o.top2, 62, 660)
    heavy(d, (W // 2, 140), o.top1, s1, COL['yellow'], out=0, thick=2)
    heavy(d, (W // 2, 207), o.top2, s2, COL['red'], out=0, thick=2)
    if not o.wipe:
        x, y, w, h = FACE
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=(90, 90, 90, 255), outline=COL['white'], width=2)
        d.text((x + w // 2, y + h // 2), 'ドーナツの小窓', font=font(30), fill=COL['white'], anchor='mm')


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
        heavy(d, (W // 2, 780), text, fit(d, text, 44, W - 60), COL['cyan'], out=6, thick=1)
    return f


overlays = [(save('band.png', band), 0, DUR)]
for i, (s, e, text) in enumerate(SUBS):
    overlays.append((save('s%02d.png' % i, sub(text)), s, e))
for i, (s, e, text) in enumerate(REDS):
    s2, e2 = max(new(s), NEND + 0.12), new(e)
    if e2 > s2:
        overlays.append((save('r%02d.png' % i, red(text)), s2, e2))
for i, (s, e, text) in enumerate(CYANS):
    overlays.append((save('c%02d.png' % i, cyan(text)), s, e))
# 赤と水色が同じ時に出ていないか確かめる
_red = [(max(new(s), NEND + 0.12), new(e)) for s, e, _ in REDS]
for cs, ce, ct in CYANS:
    for rs, re_ in _red:
        if cs < re_ and rs < ce:
            raise SystemExit('赤と水色が重なる：%s（%.2f〜%.2f）と赤 %.2f〜%.2f' % (ct, cs, ce, rs, re_))

fc = []
if o.pre:
    fc.append('[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,fps=30,format=yuv420p,setsar=1[v0]' % (P0, P1))
    fc.append('[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,fps=30,format=yuv420p,setsar=1[v1]'
              % (o.start + PL, END))
    fc.append('[v0][v1]concat=n=2:v=1:a=0[vc]')
else:
    fc.append('[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,fps=30,format=yuv420p,setsar=1[vc]' % (o.start, END))
RAMP = 0.08
duck = '0'
if o.wipe and o.duck:
    for span in o.duck.split(','):
        a, b = [float(v) for v in span.split('-')]
        w_ = 'clip((t-%.3f)/%.3f,0,1)*clip((%.3f-t)/%.3f,0,1)' % (a - RAMP, RAMP, b + RAMP, RAMP)
        duck = w_ if duck == '0' else 'max(%s,%s)' % (duck, w_)
fc.append("[0:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
          "volume='if(lt(t,%.2f),0.30,1-%.3f*(%s))':eval=frame[src]" % (o.start, END, NEND, 1 - o.duck_level, duck))
inputs = ['-i', o.src]
mix = ['[src]']
if o.narr:
    inputs += ['-i', o.narr]
    fc.append('[1:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay=%d:all=1,volume=1.6[na]' % int(NA * 1000))
    mix.append('[na]')
if o.wipe:
    wi = len(inputs) // 2
    inputs += ['-i', o.wipe]
    fc.append('[%d:a]aformat=sample_rates=48000:channel_layouts=stereo[wa]' % wi)
    mix.append('[wa]')
if len(mix) > 1:
    fc.append('%samix=inputs=%d:duration=first:normalize=0[aout]' % (''.join(mix), len(mix)))
else:
    fc.append('[src]anull[aout]')
last = 'vc'
base = len(inputs) // 2
for k, (p, s, e) in enumerate(overlays):
    inputs += ['-i', p]
    fc.append('[%s][%d:v]overlay=0:0:enable=\'gte(t,%.3f)*lt(t,%.3f)\'[o%d]' % (last, base + k, s, e, k))
    last = 'o%d' % k
if o.wipe:
    x, y, w, h = FACE
    fc.append('[%d:v]scale=%d:%d:flags=lanczos,setsar=1,format=yuv420p[wp]' % (wi, w, h))
    fc.append('[%s][wp]overlay=%d:%d:eof_action=pass[vw]' % (last, x, y))
    last = 'vw'
cmd = ['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', ';'.join(fc), '-map', '[%s]' % last,
                                                  '-map', '[aout]', '-t', '%.3f' % DUR, '-c:v', 'libx264', '-crf', '18',
                                                  '-preset', 'fast', '-c:a', 'aac', '-b:a', '192k', o.out]
subprocess.run(cmd, check=True)
print('長さ %.2f秒・声 %.2f秒（%.2f〜%.2f）' % (DUR, NLEN, NA, NEND))
for s, e, t in SUBS:
    print('  白 %.2f〜%.2f %s' % (s, e, t))
for s, e, t in REDS:
    print('  赤 %.2f〜%.2f %s' % (max(new(s), NEND + 0.12), new(e), t))
for s, e, t in CYANS:
    print('  水色 %.2f〜%.2f %s' % (s, e, t))
