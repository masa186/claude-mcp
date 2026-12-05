"""テクノブレード追悼の完成版（12/5・44.70秒）の「今／直すと」見本画像を作る（docs/techno/review_1205.md の見本①〜⑥）。

    python3 tools/techno_review_mock.py <完成版.mov> <出力.jpg>

- 完成版は 720×1278。白字幕・赤文字は y≈795（完成版の字幕と同じ高さ）に、白は42px・赤は40px で書く
- ② は 27.9秒の同じ所を貼って、今の赤文字を消してから「もう限界でした」を書く
- ⑤ は 38.3秒（英語が出る前）の上の帯 258〜322px（小窓より右）を貼る
- ⑥ は小窓（0〜222, 258〜383）を 6.21秒前の顔（元の動画の31.80秒から）に替える
"""
import subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1:3]
W, H = 720, 1278
FP = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
WHITE, RED = (255, 255, 255), (255, 40, 40)


def font(s):
    return ImageFont.truetype(FP, s)


def frame(t):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % t, '-i', SRC, '-frames:v', '1',
                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
    return Image.fromarray(np.frombuffer(r.stdout, np.uint8).reshape(H, W, 3))


def put(im, text, color, size, y=795):
    """太字の代わりに、同じ色のふち1px＋黒いふち7px"""
    d = ImageDraw.Draw(im)
    f = font(size)
    d.text((W // 2, y), text, font=f, fill='black', anchor='mm', stroke_width=7, stroke_fill='black')
    d.text((W // 2, y), text, font=f, fill=color, anchor='mm', stroke_width=1, stroke_fill=color)
    return im


rows = []
a = frame(15.8)
rows.append(("① 15.8秒（「I'm dead」のあと、字幕なし1.9秒）", a, put(a.copy(), '*がんのため23歳で死去*', RED, 40), (0, 680, 720, 910)))
a, b = frame(29.4), frame(29.4)
b.paste(frame(27.9).crop((0, 760, 720, 835)), (0, 760))
rows.append(('② 29.4秒（父「done」の所）', a, put(b, 'もう限界でした', WHITE, 42), (0, 680, 720, 910)))
a = frame(31.5)
rows.append(('③ 31.5秒（「done」のあと、字幕なし3.5秒）', a, put(a.copy(), '*王冠は彼の象徴*', RED, 40), (0, 680, 720, 910)))
a = frame(35.6)
rows.append(('④ 35.6秒（「eight」と「hours」の間）', a, put(a.copy(), 'それから8時間ほど生きて', WHITE, 42), (0, 680, 720, 910)))
a = frame(40.0)
b = a.copy()
b.paste(frame(38.3).crop((222, 258, 720, 322)), (222, 258))
rows.append(('⑤ 40.0秒（上に英語「On our Heart」とハート）', a, b, (0, 256, 720, 470)))
a = frame(34.2)
b = a.copy()
b.paste(frame(34.2 - 6.21).crop((0, 258, 222, 383)), (0, 258))
rows.append(('⑥ 34.2秒（顔の小窓。両手を広げる）', a, b, (0, 250, 360, 400)))

S = 0.75
PW = int(720 * S)
hs = [int((r[3][3] - r[3][1]) * (S if r[3][2] == 720 else 1.5)) for r in rows]
sheet = Image.new('RGB', (PW * 2 + 30, sum(h + 64 for h in hs) + 50), 'white')
d = ImageDraw.Draw(sheet)
d.text((PW // 2, 25), '今', font=font(30), fill='black', anchor='mm')
d.text((PW + 30 + PW // 2, 25), '直すと', font=font(30), fill=(200, 0, 0), anchor='mm')
y = 50
for (title, a, b, box), h in zip(rows, hs):
    d.text((8, y + 8), title, font=font(26), fill='black')
    for k, im in enumerate((a, b)):
        cr = im.crop(box)
        sc = S if box[2] == 720 else 1.5
        cr = cr.resize((int(cr.width * sc), int(cr.height * sc)))
        sheet.paste(cr, (k * (PW + 30) + (PW - cr.width) // 2, y + 44))
    y += h + 64
sheet.save(OUT, quality=86)
print('出来た：%s %s' % (OUT, sheet.size))
