"""最強エンチャント：細い赤い丸の素材（すける PNG・1080×1920）を作る。
    python3 -I tools/enchant_ring.py <出力フォルダ>
- ring_spear.png  ：飛んでいく槍（2.90〜3.37秒）。槍にそった、ななめのだ円。下の字幕（上のはし y1113）にかからない
- ring_friend.png ：殴る前の友達（7.35〜7.95秒）。丸
- *_green.png     ：すける PNG が使えない時の、緑の背景の版（クロマキーで抜く）
線：赤10px＋黒いふち3px（持ち主が試した丸は赤62px）。画面いっぱいに重ねれば、場所は合う。
"""
import sys, math
from PIL import Image, ImageDraw
W, H, SS = 1080, 1920, 4                      # SS＝なめらかにするための倍率
RED, BLK = (255, 30, 30, 255), (0, 0, 0, 255)

def ellipse_pts(cx, cy, a, b, deg, n=720):
    t = math.radians(deg)
    return [((cx + a * math.cos(k) * math.cos(t) - b * math.sin(k) * math.sin(t)) * SS,
             (cy + a * math.cos(k) * math.sin(t) + b * math.sin(k) * math.cos(t)) * SS)
            for k in (2 * math.pi * i / n for i in range(n + 1))]

def ring(cx, cy, a, b, deg=0, red=10, edge=3):
    im = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = ellipse_pts(cx, cy, a, b, deg)
    d.line(p, fill=BLK, width=(red + 2 * edge) * SS, joint='curve')
    d.line(p, fill=RED, width=red * SS, joint='curve')
    return im.resize((W, H), Image.LANCZOS)

def save(im, path):
    im.save(path)
    g = Image.new('RGBA', (W, H), (0, 255, 0, 255)); g.alpha_composite(im)
    g.convert('RGB').save(path.replace('.png', '_green.png'))

if __name__ == '__main__':
    out = sys.argv[1].rstrip('/')
    save(ring(550, 944, 205, 85, -43), out + '/ring_spear.png')
    save(ring(533, 952, 70, 70), out + '/ring_friend.png')
    print('ok', out)
