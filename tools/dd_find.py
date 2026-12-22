"""ドクタードーナツの動画から、ある映像への反応を探す道具。

    python3 -I tools/dd_find.py search <out.json> <言葉> [<言葉> ...]
        3チャンネルの中を YouTube の検索で調べる（1回ごとに21秒あける。1回100ユニット）。
        題に言葉が無い動画も出てくるので、題だけで探すより広い。
    python3 -I tools/dd_find.py new <前の表.json> <out.json>
        4チャンネルの新しい動画（前の表に無い物）を取る。
    python3 -I tools/dd_find.py sheets <画の置き場> <出力の頭> <json> [<json> ...]
        1本につき途中の3コマ（hq1〜3）を取って、48本ずつの一覧の画にする。自分の目で見る用。

json の形は {動画ID: [出た言葉, チャンネル, 日付, 題]}。動画そのものは落とさない（サムネイルだけ）。
"""
import sys, os, json, time, urllib.request

CHS = [('Clips', 'UCldCI5K_HmwS_iQX7xqIlPg'), ('Reacts', 'UCXWUNMX7ng2ZIsy3sgHpGdQ'), ('C&R', 'UCrrNBe0RPtfrbZAEEgKUhqQ')]
MAIN_VIDEO = 'VtGKRPGtT6U'   # 本人のチャンネルの動画。ここからチャンネルIDを引く


def api():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import clips
    clips.load_env()
    main = clips.get('videos', part='snippet', id=MAIN_VIDEO)['items'][0]['snippet']['channelId']
    return clips, [('main', main)] + CHS


def search(out, words):
    clips, chs = api()
    seen = {}; k = 0
    for q in words:
        for name, cid in chs[:3]:
            if k: time.sleep(21)
            k += 1
            try:
                r = clips.get('search', part='snippet', channelId=cid, q=q, type='video', maxResults=50)
            except Exception as e:
                print('ERR', q, name, str(e)[:120], flush=True); continue
            for it in r.get('items', []):
                seen.setdefault(it['id']['videoId'], [q, name, it['snippet']['publishedAt'][:10], it['snippet']['title']])
            print('==', q, name, len(r.get('items', [])), len(seen), flush=True)
            json.dump(seen, open(out, 'w'), ensure_ascii=False)
    print('done', len(seen))


def new(old_path, out):
    clips, chs = api()
    old = json.load(open(old_path)); res = {}
    for name, cid in chs:
        rows = []; tok = None; n = 0
        while n < 6:
            p = clips.get('playlistItems', part='snippet', playlistId='UU' + cid[2:], maxResults=50, **({'pageToken': tok} if tok else {}))
            rows += [(x['snippet']['publishedAt'], x['snippet']['title'], x['snippet']['resourceId']['videoId']) for x in p['items']]
            tok = p.get('nextPageToken'); n += 1
            if not tok or all(r[2] in old for r in rows[-10:]): break
        for r in rows:
            if r[2] not in old: res[r[2]] = ['new', name, r[0][:10], r[1]]
    json.dump(res, open(out, 'w'), ensure_ascii=False)
    print('新しい物', len(res))


def sheets(th, out, paths):
    from concurrent.futures import ThreadPoolExecutor
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    meta = {}
    for p in paths:
        for k, v in json.load(open(p)).items(): meta.setdefault(k, v)
    ids = sorted(meta, key=lambda k: (meta[k][2], k), reverse=True)
    os.makedirs(th, exist_ok=True)

    def get(job):
        v, n = job
        p = '%s/%s_%s.jpg' % (th, v, n)
        if os.path.exists(p) and os.path.getsize(p) > 500: return True
        try:
            with urllib.request.urlopen('https://i.ytimg.com/vi/%s/%s.jpg' % (v, n), timeout=20) as r: open(p, 'wb').write(r.read())
            return True
        except Exception: return False
    jobs = [(v, n) for v in ids for n in ('hq1', 'hq2', 'hq3')]
    with ThreadPoolExecutor(16) as ex: ok = list(ex.map(get, jobs))
    print('取れたコマ', sum(ok), '/', len(jobs))

    def crop(im):
        im = im.convert('RGB')
        if im.size == (480, 360):
            gx = np.abs(np.diff(np.asarray(im.convert('L'), np.float32), axis=1))
            side = (gx[:, 10:120].mean() + gx[:, 360:470].mean()) / 2; mid = gx[:, 150:330].mean()
            im = im.crop((138, 0, 342, 360)) if side < 0.55 * mid else im.crop((0, 45, 480, 315))   # たて長／横長
        w, h = im.size
        return im.resize((max(40, round(w * 176 / h)), 176))
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
    except Exception: font = ImageFont.load_default()
    CW, CH, COLS, ROWS = 306, 196, 6, 8
    per = COLS * ROWS
    for s in range(0, len(ids), per):
        part = ids[s:s + per]
        sheet = Image.new('RGB', (CW * COLS, CH * ROWS), (20, 20, 20)); d = ImageDraw.Draw(sheet)
        for i, v in enumerate(part):
            x0, y0 = (i % COLS) * CW, (i // COLS) * CH; x = x0 + 2
            for n in ('hq1', 'hq2', 'hq3'):
                try: im = crop(Image.open('%s/%s_%s.jpg' % (th, v, n)))
                except Exception: continue
                if x + im.size[0] > x0 + CW - 2: im = im.crop((0, 0, max(1, x0 + CW - 2 - x), im.size[1]))
                sheet.paste(im, (x, y0 + 18)); x += im.size[0] + 2
            m = meta[v]
            d.text((x0 + 3, y0 + 2), '%s %s %s %s' % (v, m[2][2:], m[1][:6], m[0][:7]), fill=(255, 255, 80), font=font)
        fn = '%s_%02d.jpg' % (out, s // per + 1); sheet.save(fn, quality=80)
        print(fn, len(part), part[0], '〜', part[-1])


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == 'search': search(a[1], a[2:])
    elif len(a) == 3 and a[0] == 'new': new(a[1], a[2])
    elif len(a) >= 4 and a[0] == 'sheets': sheets(a[1], a[2], a[3:])
    else: print(__doc__)
