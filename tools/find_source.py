#!/usr/bin/env python3
"""次に出す素材（元が3,000万回以上の短い動画）を探す道具。docs/material_1225.md で使った。

    python3 -I tools/find_source.py scan  <置き場>                検索35回 → 大きい作者 → 1人ずつ「人気のショート上位50本」。all.json を作る（約4,300ユニット）
    python3 -I tools/find_source.py list  <置き場> [万回]         all.json から、75秒以下で何万回以上の物を出す
    python3 -I tools/find_source.py sheet <置き場> <出力.jpg> <ID,ID,…>   4コマずつの一覧（自分の目で見る）
    python3 -I tools/find_source.py own   <置き場>                みんくらの公開中の全部を3コマずつ並べる（決まりJ。必ず見る）
    python3 -I tools/find_source.py com   <置き場> <ID,ID,…>      コメントの上位（何が起きた動画かが分かる）

- 「人気のショート」は、再生リストの番号を 'UUPS' + チャンネルIDの3文字目から にすると、1ユニットで50本取れる。
- 動画のページは見に行かない（アクセスが多いと断られる）。API と、公開のサムネイルだけを使う。
"""
import collections
import concurrent.futures as cf
import json
import os
import re
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clips  # noqa: E402

clips.load_env()
MINE = 'UCNs6xlQ_QoCuZdy0kMoHMNg'
FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
WORDS = ['minecraft', 'minecraft hardcore', 'minecraft bro friend', 'minecraft smp betrayal', 'minecraft pov']


def row(v):
    s, t = v['snippet'], v['statistics']
    return dict(ch=s['channelTitle'], cid=s['channelId'], title=s['title'], at=s['publishedAt'][:10], desc=s.get('description', '')[:160],
                sec=clips.iso_sec(v['contentDetails'].get('duration')), views=int(t.get('viewCount', 0)), likes=int(t.get('likeCount', 0)))


def details(ids):
    ids, out = list(dict.fromkeys(ids)), {}
    f = lambda c: clips.get('videos', part='snippet,statistics,contentDetails', id=','.join(c)).get('items', [])
    with cf.ThreadPoolExecutor(8) as ex:
        for r in ex.map(f, [ids[i:i + 50] for i in range(0, len(ids), 50)]):
            out.update({v['id']: row(v) for v in r})
    return out


def popular(cid):
    try:
        r = clips.get('playlistItems', part='contentDetails', playlistId='UUPS' + cid[2:], maxResults=50)
        return [i['contentDetails']['videoId'] for i in r.get('items', [])]
    except Exception:
        return []


def scan(d):
    import datetime
    now = datetime.date.today()
    edge = [now - datetime.timedelta(days=90 * k) for k in range(7, -1, -1)]
    jobs = [(q, a, b) for q in WORDS for a, b in zip(edge, edge[1:])]

    def one(j):
        r = clips.get('search', part='id', q=j[0], type='video', maxResults=50, order='viewCount', videoDuration='short',
                      publishedAfter='%sT00:00:00Z' % j[1], publishedBefore='%sT00:00:00Z' % j[2])
        return [i['id']['videoId'] for i in r.get('items', [])]
    with cf.ThreadPoolExecutor(6) as ex:
        found = details([v for l in ex.map(one, jobs) for v in l])
    best = collections.Counter()
    for v in found.values():
        best[v['cid']] = max(best[v['cid']], v['views'])
    big = [c for c, n in best.items() if n >= 8_000_000]
    with cf.ThreadPoolExecutor(10) as ex:
        found.update(details([v for l in ex.map(popular, big) for v in l]))
    json.dump(found, open(d + '/all.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('作者', len(big), '動画', len(found), '3,000万回以上・75秒以下', sum(v['views'] >= 3e7 and 0 < v['sec'] <= 75 for v in found.values()))


def frame(d, v, k, w, h):
    p = '%s/th/%s_%s.jpg' % (d, v, k)
    try:
        if not os.path.exists(p):
            data = urllib.request.urlopen('https://i.ytimg.com/vi/%s/%s.jpg' % (v, k), timeout=20).read()
            open(p, 'wb').write(data)
        im = Image.open(p).convert('RGB')
    except Exception:
        return None
    W, H = im.size
    if W / H > .7:                                               # 横の画は、まん中のたて長だけ
        n = int(H * 9 / 16)
        im = im.crop(((W - n) // 2, 0, (W + n) // 2, H))
    return im.resize((w, h), Image.LANCZOS)


def sheet(d, out, rows, keys, w, h, cols):
    os.makedirs(d + '/th', exist_ok=True)
    with cf.ThreadPoolExecutor(24) as ex:
        got = dict(zip([(v, k) for v, _ in rows for k in keys], ex.map(lambda a: frame(d, *a, w, h), [(v, k) for v, _ in rows for k in keys])))
    cw, ch = len(keys) * w + 8, h + 18
    im = Image.new('RGB', (cols * cw, (len(rows) + cols - 1) // cols * ch), 'white')
    dr, f = ImageDraw.Draw(im), ImageFont.truetype(FONT, 12)
    for i, (v, t) in enumerate(rows):
        x, y = i % cols * cw, i // cols * ch
        dr.text((x + 1, y + 2), t[:len(keys) * w // 8], font=f, fill='black')
        for j, k in enumerate(keys):
            if got[(v, k)]:
                im.paste(got[(v, k)], (x + 1 + j * w, y + 17))
    im.save(out, quality=82)
    print(out, im.size)


def main():
    cmd, d = sys.argv[1:3]
    os.makedirs(d, exist_ok=True)
    if cmd == 'scan':
        return scan(d)
    if cmd == 'own':
        ids, tok = [], None
        while True:
            r = clips.get('playlistItems', part='contentDetails', playlistId='UU' + MINE[2:], maxResults=50, **({'pageToken': tok} if tok else {}))
            ids += [i['contentDetails']['videoId'] for i in r['items']]
            tok = r.get('nextPageToken')
            if not tok:
                break
        v = sorted(details(ids).items(), key=lambda x: x[1]['at'], reverse=True)
        for n in range(0, len(v), 56):
            sheet(d, '%s/own%d.jpg' % (d, n // 56 + 1), [(i, q['at'][5:] + ' ' + q['title']) for i, q in v[n:n + 56]], ['oar1', 'oar2', 'oar3'], 60, 107, 8)
        return
    if cmd == 'list':
        lo = float(sys.argv[3]) if len(sys.argv) > 3 else 3000
        v = [(q['ch'], -q['views'], i, q) for i, q in json.load(open(d + '/all.json', encoding='utf-8')).items() if q['views'] >= lo * 1e4 and 0 < q['sec'] <= 75]
        for _, _, i, q in sorted(v, key=lambda x: x[:3]):
            print('%s %.0f万 %ds %s %s | %s' % (i, q['views'] / 1e4, q['sec'], q['at'], q['ch'][:16], re.sub(r'\s+', ' ', q['title'])[:60]))
        return
    if cmd == 'sheet':
        ids = sys.argv[4].split(',')
        q = details(ids)
        return sheet(d, sys.argv[3], [(i, '%s %.0f万 %ds %s' % (i, q[i]['views'] / 1e4, q[i]['sec'], q[i]['title']) if i in q else i) for i in ids],
                     ['frame0', 'oar1', 'oar2', 'oar3'], 78, 139, 5)
    if cmd == 'com':
        for i in sys.argv[3].split(','):
            r = clips.get('commentThreads', part='snippet', videoId=i, order='relevance', maxResults=50, textFormat='plainText').get('items', [])
            c = [x['snippet']['topLevelComment']['snippet'] for x in r]
            print('\n■', i)
            for x in sorted(c, key=lambda x: -x['likeCount'])[:12]:
                print('  ', x['likeCount'], re.sub(r'\s+', ' ', x['textOriginal'])[:160])
        return
    raise SystemExit(__doc__)


main()
