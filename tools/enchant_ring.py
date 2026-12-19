"""最強エンチャント：細い赤い丸の素材（すける PNG・1080×1920）を作る。
    python3 -I tools/enchant_ring.py <出力フォルダ>
- ring_spear.png  ：飛んでいく槍（2.90〜3.37秒）。槍にそった、ななめのだ円。下の字幕（上のはし y1113）にかからない
- ring_friend.png ：殴る前の友達（7.35〜7.95秒）。丸
線：赤12px＋黒いふち3px。画面いっぱいに重ねれば、場所は合う。
12/20 直し：前の版は線を短い線分のつなぎで描いていて、つなぎ目に細いすき間（すける所）ができていた。
            今の版は、外側と内側の輪かくを作って中をぬりつぶす（すき間は出ない）。
"""
import sys, math
from PIL import Image, ImageDraw
W, H, SS = 1080, 1920, 4                      # SS＝なめらかにするための倍率
RED, BLK = (255, 30, 30), (0, 0, 0)

def band_mask(cx, cy, a, b, deg, width, n=1440):
    """だ円の線から内と外へ width/2 ずつ広げた帯（幅は一定）を、ぬりつぶしで作る"""
    t = math.radians(deg); ct, st = math.cos(t), math.sin(t)
    outer, inner = [], []
    for i in range(n):
        k = 2 * math.pi * i / n
        ex, ey = a * math.cos(k), b * math.sin(k)            # だ円の上の点
        tx, ty = -a * math.sin(k), b * math.cos(k)           # 進む向き
        ln = math.hypot(tx, ty); nx, ny = ty / ln, -tx / ln   # 外向き
        for pts, s in ((outer, 1), (inner, -1)):
            x, y = ex + s * nx * width / 2, ey + s * ny * width / 2
            pts.append(((cx + x * ct - y * st) * SS, (cy + x * st + y * ct) * SS))
    m = Image.new('L', (W * SS, H * SS), 0)
    d = ImageDraw.Draw(m)
    d.polygon(outer, fill=255); d.polygon(inner, fill=0)
    return m

def ring(cx, cy, a, b, deg=0, red=12, edge=3):
    mb = band_mask(cx, cy, a, b, deg, red + 2 * edge)
    mr = band_mask(cx, cy, a, b, deg, red)
    im = Image.new('RGB', (W * SS, H * SS), BLK)
    im.paste(RED, (0, 0), mr)
    im = im.resize((W, H), Image.LANCZOS)
    im.putalpha(mb.resize((W, H), Image.LANCZOS))
    return im

if __name__ == '__main__':
    out = sys.argv[1].rstrip('/')
    ring(550, 944, 205, 85, -43).save(out + '/ring_spear.png')
    ring(533, 952, 70, 70).save(out + '/ring_friend.png')
    print('ok', out)
