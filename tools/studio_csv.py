"""YouTube Studio の「詳細モード」の書き出し（表データ.csv・グラフデータ.csv・合計.csv）を集計する。

    python3 -I tools/studio_csv.py <CSV 3つを入れたフォルダ> [truth.md を書く先]

- 収益の列は読まない・出さない（このリポジトリは公開なので）。
- CSV は信用しないデータとして、文字として読むだけ。フォルダの中では動かさない。
- 出す数字：全体、期間ごと、視聴を継続の帯ごと、長さの帯ごと、平均視聴割合と長さ、題の形、登録、日ごと。
"""
import csv, io, os, re, sys, math, datetime, collections, statistics as st
from math import comb

MON = {m: i + 1 for i, m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split())}
M = 1_000_000
W = '月火水木金土日'


def _rows(p):
    return list(csv.reader(io.StringIO(open(p, 'rb').read().decode('utf-8-sig'))))


def num(s):
    s = (s or '').strip().replace(',', '')
    try:
        return float(s) if s else None
    except ValueError:
        return None


def pdate(s):
    m = re.match(r'([A-Z][a-z]{2}) (\d+), (\d{4})', s or '')
    return datetime.date(int(m.group(3)), MON[m.group(1)], int(m.group(2))) if m else None


def hms(s):
    p = [int(x) for x in (s or '0:0:0').split(':')]
    while len(p) < 3:
        p = [0] + p
    return p[0] * 3600 + p[1] * 60 + p[2]


def table(d):
    """(動画のリスト, 合計の行)。収益の列は捨てる。"""
    r = _rows(os.path.join(d, '表データ.csv'))
    h = r[0]
    out, total = [], None
    for row in r[1:]:
        x = dict(zip(h, row))
        v = dict(id=x['コンテンツ'].strip(), title=x['動画のタイトル'], pub=pdate(x['動画公開時刻']), dur=num(x['長さ']),
                 eng=num(x['エンゲージ ビュー']), avd=hms(x['平均視聴時間']), avp=num(x['平均視聴割合 (%)']),
                 stay=num(x['視聴を継続 (%)']), reach=num(x['ユニークリーチ']), views=num(x['視聴回数']),
                 hours=num(x['総再生時間（単位: 時間）']), subs=num(x['チャンネル登録者']))
        if v['id'] == '合計':
            total = v
        else:
            out.append(v)
    return out, total


def daily(d):
    return [dict(date=datetime.date.fromisoformat(x[0]), id=x[1].strip(), eng=num(x[5]))
            for x in _rows(os.path.join(d, 'グラフデータ.csv'))[1:]]


def totals(d):
    return [(datetime.date.fromisoformat(x[0]), num(x[1])) for x in _rows(os.path.join(d, '合計.csv'))[1:]]


def med(a):
    a = [x for x in a if x is not None]
    return st.median(a) if a else float('nan')


def rank(a):
    o = sorted(range(len(a)), key=lambda i: a[i])
    r = [0] * len(a)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and a[o[j + 1]] == a[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pear(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else float('nan')


def spear(a, b):
    return pear(rank(a), rank(b))


def fisher(a, b, c, d):
    """2×2 の表 [[a,b],[c,d]] の、両側のフィッシャーの正確確率。"""
    n, r1, c1 = a + b + c + d, a + b, a + c
    p = lambda x: comb(c1, x) * comb(n - c1, r1 - x) / comb(n, r1)
    p0 = p(a)
    return sum(p(x) for x in range(max(0, r1 - (n - c1)), min(r1, c1) + 1) if p(x) <= p0 + 1e-12)


def hit(g):
    return sum(1 for x in g if x['views'] >= M)


def line(name, g):
    if not g:
        return f'  {name}: 0本'
    return (f'  {name}: n={len(g)} 100万回超え {hit(g)}（{hit(g) / len(g) * 100:.0f}%） '
            f'中央値 {med([x["views"] for x in g]) / 1e4:.1f}万 視聴を継続の中央値 {med([x["stay"] for x in g]):.1f}')


def main(d, truth=None):
    v, t = table(d)
    v = [x for x in v if x['pub']]
    v.sort(key=lambda x: x['pub'])
    D = datetime.date
    y = v[0]['pub'].year
    print(f'# 動画 {len(v)}本（{v[0]["pub"]}〜{v[-1]["pub"]}）')
    tv = sum(x['views'] for x in v)
    print(f'視聴回数 {int(t["views"])}・エンゲージ {int(t["eng"])}（{t["eng"] / t["views"] * 100:.1f}%）・リーチ {int(t["reach"])}人・'
          f'登録 {int(t["subs"])}・総再生時間 {t["hours"]:.0f}時間・視聴を継続 {t["stay"]}%・平均視聴割合 {t["avp"]}%')
    print(f'再生の中央値 {med([x["views"] for x in v]) / 1e4:.1f}万・平均 {tv / len(v) / 1e4:.1f}万・100万回超え {hit(v)}本')
    srt = sorted(v, key=lambda x: -x['views'])
    print('上位が全体に占める割合: ' + ' '.join(f'{k}本 {sum(x["views"] for x in srt[:k]) / tv * 100:.1f}%' for k in (1, 5, 10, 16, 30)))

    print('\n## 再生（順位）との関係（スピアマン）')
    for k, name in (('stay', '視聴を継続'), ('avp', '平均視聴割合'), ('dur', '長さ'), ('avd', '平均視聴秒')):
        print(f'  {name}: {spear([x[k] for x in v], [x["views"] for x in v]):+.2f}')

    print('\n## 公開の時期ごと')
    for a, b, name in ((D(y, 9, 1), D(y, 10, 13), '9/4〜10/13'), (D(y, 10, 14), D(y, 11, 26), '10/14〜11/26'),
                       (D(y, 11, 27), D(y, 12, 5), '11/27〜12/5'), (D(y, 12, 6), D(y, 12, 31), '12/6〜')):
        print(line(name, [x for x in v if a <= x['pub'] <= b]))
    for mo in (9, 10, 11, 12):
        g = [x for x in v if x['pub'].month == mo]
        if len(g) >= 5:
            print(f'  {mo}月の中だけで 視聴を継続×再生 {spear([x["stay"] for x in g], [x["views"] for x in g]):+.2f}（n={len(g)}）')

    print('\n## 視聴を継続の帯ごと')
    for lo, hi in ((0, 65), (65, 70), (70, 72.5), (72.5, 75), (75, 77.5), (77.5, 80), (80, 101)):
        print(line(f'{lo}〜{hi}%', [x for x in v if lo <= x['stay'] < hi]))
    for th in (72.5, 75, 77.5, 80):
        a = [x for x in v if x['stay'] >= th]
        b = [x for x in v if x['stay'] < th]
        print(f'  {th}%以上 {hit(a)}/{len(a)} ・未満 {hit(b)}/{len(b)} ・p={fisher(hit(a), len(a) - hit(a), hit(b), len(b) - hit(b)):.3f}')

    print('\n## 長さの帯ごと')
    P2 = D(y, 10, 14)
    for name, g in (('全期間', v), ('10/14 以降', [x for x in v if x['pub'] >= P2])):
        print(' ' + name)
        for lo, hi in ((0, 12), (13, 15), (16, 20), (21, 25), (26, 40), (41, 60)):
            print('  ' + line(f'{lo}〜{hi}秒', [x for x in g if lo <= x['dur'] <= hi]))
        a = [x for x in g if 26 <= x['dur'] <= 40]
        b = [x for x in g if x['dur'] <= 25]
        c = [x for x in g if x['dur'] >= 26]
        print(f'   26〜40秒 {hit(a)}/{len(a)} 対 25秒以内 {hit(b)}/{len(b)}: p={fisher(hit(a), len(a) - hit(a), hit(b), len(b) - hit(b)):.2f}'
              f' ・26秒以上 {hit(c)}/{len(c)} 対 25秒以内: p={fisher(hit(c), len(c) - hit(c), hit(b), len(b) - hit(b)):.2f}')

    print('\n## 平均視聴割合と長さ')
    xs = [math.log(x['dur']) for x in v]
    ys = [x['avp'] for x in v]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    b = sum((p - mx) * (q - my) for p, q in zip(xs, ys)) / sum((p - mx) ** 2 for p in xs)
    a0 = my - b * mx
    print(f'  割合 ≒ {a0:.1f} {b:+.1f}×ln(秒)（相関 {pear(xs, ys):.2f}）: ' + ' '.join(f'{s}秒→{a0 + b * math.log(s):.0f}%' for s in (10, 15, 20, 25, 30, 45)))
    for x in v:
        x['res'] = x['avp'] - (a0 + b * math.log(x['dur']))
    print(f'  長さの分を引いた残り×再生 {spear([x["res"] for x in v], [x["views"] for x in v]):+.2f}')

    print('\n## 同じ人が何回見たか（視聴回数÷リーチ）')
    g = [x for x in v if x['reach']]
    print(f'  動画ごとの中央値 {med([x["views"] / x["reach"] for x in g]):.2f}回')
    for x in sorted(g, key=lambda x: -x['reach'])[:8]:
        print(f'  {x["reach"] / 1e4:.1f}万人 再生{x["views"] / 1e4:.1f}万 1人{x["views"] / x["reach"]:.2f}回 {int(x["dur"])}秒 {x["title"][:24]}')

    print('\n## 登録（1万回あたり）')
    print(f'  全体 {t["subs"] / t["views"] * 1e4:.2f}人')
    g = [x for x in v if x['views'] >= 2e5]
    for x in sorted(g, key=lambda x: -x['subs'] / x['views'])[:8] + sorted(g, key=lambda x: x['subs'] / x['views'])[:5]:
        print(f'  {x["subs"] / x["views"] * 1e4:.2f}人 登録{int(x["subs"])} 再生{x["views"] / 1e4:.1f}万 {x["title"][:24]}')

    print('\n## 題の形（10/14 以降）')
    g2 = [x for x in v if x['pub'] >= P2]
    feats = {
        '「マイクラ」を入れる': lambda s: 'マイクラ' in s,
        '人の名前を入れる': lambda s: bool(re.search(r'ドーナツ|ドリーム|Dream|dream|Verity|verity|ベリティ|George|Grox|Marlow|jettism|Clementdav|DrDonut', s)),
        '記号（ｗ・💀・！・？・🤯）': lambda s: bool(re.search('ｗ|w$|💀|！|[?]|？|🤣|😭|🤯', s)),
        '「すぎる」': lambda s: 'すぎ' in s,
        '泣く・涙': lambda s: bool(re.search('泣|涙', s)),
    }
    for k, f in feats.items():
        for name, g in (('全期間', v), ('10/14 以降', g2)):
            a = [x for x in g if f(x['title'])]
            b = [x for x in g if not f(x['title'])]
            print(f'  {k}（{name}）: あり {hit(a)}/{len(a)} ・なし {hit(b)}/{len(b)} ・p={fisher(hit(a), len(a) - hit(a), hit(b), len(b) - hit(b)):.3f}')

    print('\n## 日ごと（チャンネル全体のエンゲージ）')
    tt = totals(d)
    wk = collections.OrderedDict()
    for a, b in tt:
        k = a - datetime.timedelta(days=a.weekday())
        wk[k] = wk.get(k, 0) + b
    for k, b in wk.items():
        print(f'  {k}の週 {b / 1e4:.1f}万')
    print('  多い日: ' + ' '.join(f'{a.month}/{a.day} {b / 1e4:.0f}万' for a, b in sorted(tt, key=lambda x: -x[1])[:6]))
    print('  最後の7日: ' + ' '.join(f'{a.month}/{a.day} {b / 1e4:.0f}万' for a, b in tt[-7:]))

    print('\n## 日ごとの上位の動画（グラフデータ）')
    dd = daily(d)
    byid = {x['id']: x for x in v}
    for i in sorted(set(x['id'] for x in dd)):
        if i not in byid:
            continue
        pub = byid[i]['pub']
        s = sorted((x['date'], x['eng']) for x in dd if x['id'] == i and x['date'] >= pub)
        total = sum(b for a, b in s)
        cum, d50, d90 = 0, None, None
        for a, b in s:
            cum += b
            if d50 is None and cum >= 0.5 * total:
                d50 = (a - pub).days
            if d90 is None and cum >= 0.9 * total:
                d90 = (a - pub).days
        peak = max(s, key=lambda x: x[1])
        print(f'  {byid[i]["title"][:18]}: 山は公開{(peak[0] - pub).days}日後・半分まで{d50}日・9割まで{d90}日')

    if truth:
        L = ['| 公開 | 秒 | 視聴回数 | 視聴を継続% | 平均視聴割合% | 登録 | id | 題 |', '|---|---|---|---|---|---|---|---|']
        for x in v:
            L.append(f'| {x["pub"]} | {int(x["dur"])} | {int(x["views"])} | {x["stay"]} | {x["avp"]} | {int(x["subs"] or 0)} | {x["id"]} | {x["title"]} |')
        open(truth, 'w', encoding='utf-8').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
