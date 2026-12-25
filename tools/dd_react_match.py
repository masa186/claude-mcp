#!/usr/bin/env python3
"""ある映像に、ドーナツが反応した動画があるかを「画」で探す（docs/material_1225.md 7節）

題では見つからない反応が見つかる（例：「Chicken jokey behind the scenes...」123.5万回）。
使い方（opencv・numpy・Pillow がいる）
  1) list   <置き場>                           4チャンネルの全動画の一覧（YouTube の回数を約270使う）
  2) frames <置き場>                           25・50・75%のコマを集める（1.3万本で2分ほど。回数は使わない）
  3) match  <置き場> <出力.jpg> <元の番号,…>   元の映像が小さく写っているコマを探す（1.3万本で2〜4分）

- 本物の反応は 0.85〜0.99 だった。空と地面だけのような単純な画だと、関係ない動画でも 0.9 になる。必ず画を見て決める。
- 顔が写っているかも必ず見る（元の作者の別の版を、反応とまちがえた事がある）。
"""
import concurrent.futures as cf
import json
import multiprocessing as mp
import os
import sys
import urllib.error
import urllib.request

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
CH = {'Clips': 'UCldCI5K_HmwS_iQX7xqIlPg', 'Reacts': 'UCXWUNMX7ng2ZIsy3sgHpGdQ', 'C&R': 'UCrrNBe0RPtfrbZAEEgKUhqQ'}
MAIN_VIDEO = 'VtGKRPGtT6U'                      # 本人のチャンネルの番号を調べるための動画
KIND = ['hq1', 'hq2', 'hq3']
W, H = 36, 64                                   # 照らす時の画の大きさ
SCALES = (24, 28, 32, 36, 41)                   # 幅36に対して、元の画がこの幅で写っている時
STOP = []


def api():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import clips
    clips.load_env()
    return clips


def make_list(out):
    c = api()
    ch = dict(CH, main=c.get('videos', part='snippet', id=MAIN_VIDEO)['items'][0]['snippet']['channelId'])
    got = {}
    for name, cid in ch.items():
        tok, pages = None, 0
        while pages < 420:
            a = dict(part='snippet', playlistId='UU' + cid[2:], maxResults=50)
            if tok:
                a['pageToken'] = tok
            r = c.get('playlistItems', **a)
            pages += 1
            for x in r['items']:
                s = x['snippet']
                got[s['resourceId']['videoId']] = [name, s['title'], s['publishedAt'][:10]]
            tok = r.get('nextPageToken')
            if not tok or (name == 'main' and pages >= 10):     # 本人の方は長い動画が多いので、新しい500本だけ
                break
        print(name, pages, 'ページ', sum(v[0] == name for v in got.values()), '本', flush=True)
    os.makedirs(out, exist_ok=True)
    json.dump(got, open(out + '/list.json', 'w'), ensure_ascii=False)


def get(a):
    out, v, k = a
    p = '%s/im/%s_%s.jpg' % (out, v, k)
    if os.path.exists(p):
        return 1
    if STOP:
        return 0
    try:
        b = urllib.request.urlopen(f'https://i.ytimg.com/vi/{v}/{k}.jpg', timeout=20).read()
        open(p, 'wb').write(b)
        return 1
    except urllib.error.HTTPError as e:
        if e.code in (403, 407, 429):           # 断られたら、やり直さずに止める
            STOP.append(e.code)
    except Exception:
        pass
    return 0


def frames(out):
    os.makedirs(out + '/im', exist_ok=True)
    ids = list(json.load(open(out + '/list.json')))
    with cf.ThreadPoolExecutor(32) as ex:
        n = sum(ex.map(get, [(out, v, k) for v in ids for k in KIND]))
    print('動画', len(ids), 'コマ', n, '断られた' if STOP else '', STOP[:1] or '')


def tall(im):
    h, w = im.shape[:2]
    if w / h > .7:
        n = int(round(h * 9 / 16))
        im = im[:, (w - n) // 2:(w - n) // 2 + n]
    return im


def templates(vids):
    """元の画の、上の題と下の透かしをさけた真ん中を、いくつかの大きさにする"""
    out = []
    for v in vids:
        for k in ('frame0', 'oar1', 'oar2', 'oar3'):
            try:
                b = urllib.request.urlopen(f'https://i.ytimg.com/vi/{v}/{k}.jpg', timeout=20).read()
            except Exception:
                continue
            im = tall(cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR))
            h, w = im.shape[:2]
            im = im[int(h * .30):int(h * .70), int(w * .20):int(w * .80)]
            for s in SCALES:
                tw = int(round(s * .60))
                t = cv2.resize(im, (tw, int(round(tw * im.shape[0] / im.shape[1]))), interpolation=cv2.INTER_AREA)
                if t.std() > 9 and t.shape[0] <= H and t.shape[1] <= W:     # 真っ黒などは使わない
                    out.append((v, t))
    return out


def one(a):
    p, tm = a
    im = cv2.imread(p)
    if im is None:
        return None
    im = cv2.resize(tall(im), (W, H), interpolation=cv2.INTER_AREA)
    best = {}
    for v, t in tm:
        m = float(cv2.matchTemplate(im, t, cv2.TM_CCOEFF_NORMED).max())
        if m > best.get(v, 0):
            best[v] = m
    return os.path.basename(p)[:11], best


def part(a):
    cv2.setNumThreads(1)
    paths, tm = a
    return [r for r in (one((p, tm)) for p in paths) if r]


def match(out, jpg, vids, top=8):
    ids = json.load(open(out + '/list.json'))
    paths = [p for v in ids for k in KIND if os.path.exists(p := '%s/im/%s_%s.jpg' % (out, v, k))]
    tm = templates(vids)
    n = os.cpu_count() or 2
    with mp.Pool(n) as pool:
        res = [r for x in pool.map(part, [(paths[i::n * 4], tm) for i in range(n * 4)]) for r in x]
    f = ImageFont.truetype(FONT, 12)
    w, h = 78, 139
    sheet = Image.new('RGB', (top * (3 * w + 8), len(vids) * (h + 34)), 'white')
    d = ImageDraw.Draw(sheet)
    for y, v in enumerate(vids):
        best = {}
        for vid, b in res:
            best[vid] = max(best.get(vid, 0), b.get(v, 0))
        rank = sorted(best.items(), key=lambda q: -q[1])[:top]
        print('■', v)
        for i, (vid, s) in enumerate(rank):
            c, title, day = ids[vid][:3]
            print('   %.2f %s %s %s %s' % (s, vid, c, day, title[:60]))
            x = i * (3 * w + 8)
            d.text((x + 2, y * (h + 34) + 2), '%.2f %s %s' % (s, vid, day), font=f, fill='red' if s >= .85 else 'black')
            d.text((x + 2, y * (h + 34) + 16), title[:34], font=f, fill=(0, 0, 160))
            for j, k in enumerate(KIND):
                p = '%s/im/%s_%s.jpg' % (out, vid, k)
                if os.path.exists(p):
                    im = cv2.cvtColor(tall(cv2.imread(p)), cv2.COLOR_BGR2RGB)
                    sheet.paste(Image.fromarray(im).resize((w, h)), (x + 2 + j * w, y * (h + 34) + 32))
    sheet.save(jpg, quality=85)
    print(jpg, sheet.size, 'コマ', len(res))


if __name__ == '__main__':
    a = sys.argv
    if len(a) == 3 and a[1] == 'list':
        make_list(a[2])
    elif len(a) == 3 and a[1] == 'frames':
        frames(a[2])
    elif len(a) == 5 and a[1] == 'match':
        match(a[2], a[3], a[4].split(','))
    else:
        print(__doc__)
