#!/usr/bin/env python3
"""日本でもう出ていないかを、題ではなく「画」で照らす（docs/material_1225.md 6節）

使い方（numpy と Pillow がいる）
  1) frames <日本の動画.json> <置き場>        日本の動画の表紙・25・50・75%のコマを集めて、小さい色の格子にする
        日本の動画.json は {番号: [チャンネル, 題, 日付, …]}（番号のならび [..] でもよい）
        約2.3万本で、集めるのに5分、格子にするのに10秒ほど。検索の回数は使わない
  2) match  <置き場> <出力.jpg> <候補の番号,…>  候補の4コマに近い日本のコマを、近い順に並べた画を作る
        0.9 以上が「ほぼ同じ画」の目安。0.8台は、たいてい色が似ているだけ。必ず目で見て決める

- 上の題と下の字をさけて真ん中の帯だけを比べる。上下のずれと、1.35倍までの拡大は見こんである。
- カメラが動くゲーム画面は、コマの時刻がずれると見のがす。題での確かめ（決まりF）もいっしょにする。
"""
import concurrent.futures as cf
import io
import json
import os
import sys
import urllib.error
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
JP = ['mqdefault', 'mq1', 'mq2', 'mq3']
SRC = ['frame0', 'oar1', 'oar2', 'oar3']
BAND = 12                                   # 32段のうち、比べる帯の高さ
STOP = []


def get(vid, kind):
    if STOP:
        return None
    try:
        return urllib.request.urlopen(f'https://i.ytimg.com/vi/{vid}/{kind}.jpg', timeout=20).read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 407, 429):       # 断られたら、やり直さずに止める
            STOP.append(e.code)
    except Exception:
        pass
    return None


def tall(im):
    """横の画なら、真ん中のたて長だけにする"""
    im = im.convert('RGB')
    w, h = im.size
    if w / h > .7:
        n = int(round(h * 9 / 16))
        im = im.crop(((w - n) // 2, 0, (w - n) // 2 + n, h))
    return im


def grid(im):
    return np.asarray(im.resize((18, 32), Image.BOX), np.uint8)


def norm(x):
    x = x.reshape(len(x), -1).astype(np.float32)
    x -= x.mean(1, keepdims=True)
    n = np.linalg.norm(x, axis=1, keepdims=True)
    flat = n[:, 0] / np.sqrt(x.shape[1]) < 10   # 真っ黒など、のっぺりした画は比べない
    x /= np.maximum(n, 1e-3)
    x[flat] = 0
    return x


def frames(src, out):
    ids = list(json.load(open(src)))
    os.makedirs(out + '/im', exist_ok=True)

    def one(a):
        p = '%s/im/%s_%s.jpg' % (out, *a)
        if not os.path.exists(p):
            b = get(*a)
            if not b:
                return None
            open(p, 'wb').write(b)
        try:
            return a, grid(tall(Image.open(p)))
        except Exception:
            return None
    with cf.ThreadPoolExecutor(32) as ex:
        r = [x for x in ex.map(one, [(v, k) for v in ids for k in JP]) if x]
    np.savez(out + '/grid.npz', n=np.array(['%s_%s' % a for a, _ in r]), g=np.stack([g for _, g in r]))
    print('動画', len(ids), 'コマ', len(r), '断られた' if STOP else '', STOP[:1] or '')


def match(out, jpg, vids, top=12):
    z = np.load(out + '/grid.npz')
    names, g = z['n'], z['g']
    rows = [norm(g[:, r:r + BAND]) for r in range(3, 32 - BAND - 2)]
    f = ImageFont.truetype(FONT, 12)
    w, h = 101, 180
    sheet = Image.new('RGB', ((top + 1) * (w + 6), len(vids) * (h + 24)), 'white')
    d = ImageDraw.Draw(sheet)
    for y, v in enumerate(vids):
        cand, own = [], None
        for k in SRC:
            b = get(v, k)
            if not b:
                continue
            im = tall(Image.open(io.BytesIO(b)))
            if own is None or k == 'oar1':       # 並べる時の見本は25%のコマ
                own = im
            W, H = im.size
            for sc in (1.0, 1.15, 1.35):
                for cy in (.42, .5, .58):
                    y0 = min(max(0, H * cy - H / sc / 2), H - H / sc)
                    q = grid(im.crop((int((W - W / sc) / 2), int(y0), int((W + W / sc) / 2), int(y0 + H / sc))))
                    cand += [q[s:s + BAND] for s in ((7, 10, 13) if sc == 1 else (8, 12))]
        if not cand:
            print(v, '画が取れない')
            continue
        c = norm(np.stack(cand))
        best = np.max([(x @ c.T).max(1) for x in rows], axis=0)
        seen = {}
        for i in np.argsort(-best):
            n = str(names[i])
            if n[:11] not in seen and n[:11] != v:
                seen[n[:11]] = (float(best[i]), n)
            if len(seen) >= top:
                break
        d.text((2, y * (h + 24) + 4), v, font=f, fill='red')
        sheet.paste(own.resize((w, h)), (2, y * (h + 24) + 20))
        for i, (j, (s, n)) in enumerate(seen.items()):
            x = (i + 1) * (w + 6)
            d.text((x, y * (h + 24) + 4), '%.2f %s' % (s, j), font=f, fill='black')
            sheet.paste(tall(Image.open('%s/im/%s.jpg' % (out, n))).resize((w, h)), (x, y * (h + 24) + 20))
        print(v, ' '.join('%s=%.2f' % (j, s) for j, (s, _) in list(seen.items())[:5]))
    sheet.save(jpg, quality=85)
    print(jpg, sheet.size)


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'frames':
        frames(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 5 and sys.argv[1] == 'match':
        match(sys.argv[2], sys.argv[3], sys.argv[4].split(','))
    else:
        print(__doc__)
