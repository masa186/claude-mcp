"""恐怖の完成版（12/5・27.70秒）の今の画と、直した見本（ゲーム画面を196px 下げる・赤文字を足す）を並べる。

    python3 tools/fear_review_mock.py <元の動画 Even_the_Creator_felt_Fear.mp4> <完成版.mov> <出力の頭>

出力：<出力の頭>_layout.jpg（画面の位置）・<出力の頭>_text.jpg（岩盤と最後の赤文字）
完成版は、元の動画の頭を7.0691秒切ってある。上部タイトルの帯は0〜258px、小窓は x0〜311・y258〜441px。
"""
import subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SRC, FIN, OUT = sys.argv[1:4]
OFF = 7.0691                       # 完成版の秒 = 元の秒 - 7.0691
BAND, WIPE = 258, (0, 258, 312, 442)
FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'


def grab(path, t):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % t, '-i', path, '-frames:v', '1',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return Image.frombytes('RGB', (720, 1280), raw)


def fixed(t):
    """帯の下（258px）からゲーム画面を置き直し、小窓を同じ所に重ねる"""
    u, s = grab(FIN, t), grab(SRC, t + OFF)
    c = Image.new('RGB', (720, 1280), 'black')
    c.paste(s.crop((0, 160, 720, 1120)), (0, BAND))
    c.paste(u.crop((0, 0, 720, BAND)), (0, 0))
    c.paste(u.crop(WIPE), WIPE[:2])
    return c


def red(img, text, y, size=44):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, size)
    w = d.textlength(text, font=f)
    x = (720 - w) / 2
    d.text((x, y), text, font=f, fill=(255, 35, 35), stroke_width=6, stroke_fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=(255, 35, 35), stroke_width=1, stroke_fill=(255, 35, 35))
    return img


def sheet(tiles, path):
    cf = ImageFont.truetype(FONT, 22)
    W, H, CAP = 360, 640, 84
    out = Image.new('RGB', (W * len(tiles), H + CAP), 'white')
    d = ImageDraw.Draw(out)
    for i, (img, cap) in enumerate(tiles):
        out.paste(img.resize((W, H)), (i * W, CAP))
        for k, line in enumerate(cap.split('\n')):
            d.text((i * W + 8, 6 + k * 26), line, font=cf, fill='black')
        if i:
            d.line((i * W, 0, i * W, H + CAP), fill='white', width=6)
    out.save(path, quality=88)


if __name__ == '__main__':
    lay = [
        (grab(FIN, 22.2), '今 22.2秒\nノッチの目が帯の下'),
        (fixed(22.2), '直す（196px 下げる）\nおびえた顔が見える'),
        (grab(FIN, 19.9), '今 19.9秒\n「Notch」が小窓の下'),
        (fixed(19.9), '直す\n「Notch joined」が見える'),
        (grab(FIN, 17.0), '今 17.0秒\n名札の「S」が隠れる'),
        (fixed(17.0), '直す\n「Steve」が全部見える'),
    ]
    sheet(lay, OUT + '_layout.jpg')
    txt = [
        (grab(FIN, 13.2), '今 13.2秒\nツルハシを振る（文字なし）'),
        (red(fixed(14.3), '*岩盤です（なぜか壊れる）*', 760), '見本 14.3秒\nかけらが飛ぶ所'),
        (red(fixed(14.95), '*岩盤です（なぜか壊れる）*', 760), '見本 14.95秒\n外に出た所（同じ文字）'),
        (grab(FIN, 27.35), '今 27.35秒\n2行・0.57秒'),
        (red(fixed(27.35), '*ヒロブラインです*', 620), '見本 27.35秒\n1行・26.85秒から'),
    ]
    sheet(txt, OUT + '_text.jpg')
    print('ok')
