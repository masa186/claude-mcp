"""million_watch.py の読みを集めて、100万回を超えた動画と超えなかった動画を、項目ごとに比べる。

    python3 tools/million_agg.py <読みの json> [<読みの json> ...]

チャンネルごとに、各項目の「その特徴がある動画のうち100万回を超えた割合」を出す。
本数が少ない組は、たまたまの差が大きい。8本未満の組は（）で出す。
"""
import sys, json, re, statistics as st, collections

reads = {}
for p in sys.argv[1:]:
    reads.update(json.load(open(p)))


def num(x):
    try:
        return float(re.findall(r'[-\d.]+', str(x))[0])
    except Exception:
        return None


def tf(x):
    s = str(x).lower()
    return 'true' if s.startswith('true') else 'false' if s.startswith('false') else '?'


def people(o):
    p = str(o.get('people', ''))
    out = []
    for k, pat in [('Dream', r'dream|ドリーム'), ('DrDonut', r'donut|ドーナツ'), ('Grox', r'grox|グロックス'),
                   ('Verity', r'verity|ベリティ'), ('Technoblade', r'techno|テクノ')]:
        if re.search(pat, p, re.I):
            out.append(k)
    if not out:
        out.append('無し' if re.match(r'^\s*(無し|なし|不明)?\s*$', p) else 'ほかの人物')
    return out


def feats(o):
    m = o['_meta']
    sec = m.get('sec') or 1
    f = {}
    f['種類'] = [str(o.get('kind', '?')).split('／')[0].strip()]
    f['感情'] = [str(o.get('emotion', '?')).split('／')[0].strip()]
    f['人物'] = people(o)
    f['人物を知らないと分からない'] = [tf(o.get('needs_context'))]
    f['遊ばない人も分かる'] = [tf(o.get('non_player_ok'))]
    t = num(o.get('first_event_t'))
    f['最初の出来事'] = ['?' if t is None else '1秒まで' if t <= 1 else '1〜3秒' if t <= 3 else '3〜6秒' if t <= 6 else '6秒より後']
    t = num(o.get('main_payoff_t'))
    f['見せ場の秒'] = ['?' if t is None else '8秒まで' if t <= 8 else '8〜20秒' if t <= 20 else '20秒より後']
    f['見せ場の位置'] = ['?' if t is None else '前半' if t / sec < 0.5 else '後半（50〜85%）' if t / sec < 0.85 else '最後（85%〜）']
    n = num(o.get('payoffs'))
    f['見せ場の数'] = ['?' if n is None else '1' if n <= 1 else '2' if n <= 2 else '3〜4' if n <= 4 else '5以上']
    dt = o.get('dead_time') or []
    try:
        dead = sum(max(0, float(b) - float(a)) for a, b in dt)
    except Exception:
        dead = None
    f['止まっている所'] = ['?' if dead is None else '無し' if dead == 0 else 'あり']
    f['終わり方'] = [str(o.get('ending', '?')).split('／')[0].strip()]
    f['ループ'] = [tf(o.get('loop'))]
    f['人の反応'] = [tf(o.get('reaction'))]
    c = num(o.get('narration_chars'))
    f['ナレーションの字数'] = ['?' if c is None else '0' if c == 0 else '1〜40' if c <= 40 else '41〜120' if c <= 120 else '121以上']
    f['字幕の量'] = [str(o.get('text_amount', '?'))]
    f['もう一度見たい'] = [tf(o.get('rewatch'))]
    f['送りたい'] = [tf(o.get('share'))]
    f['長さ'] = ['15秒まで' if sec <= 15 else '16〜25秒' if sec <= 25 else '26〜40秒' if sec <= 40 else '41〜60秒' if sec <= 60 else '61秒以上']
    return f


def is_donut(o):
    return bool(re.search(r'DrDonut|Donut|ドーナツ|ドナッツ', str(o.get('people', '')) + o['_meta']['title'], re.I))


def server_war(o):
    """ドーナツSMP の出来事（洪水派・排水派の戦争、氷、荒らし、空爆など）。ネザーで水（検証）は除く"""
    t = o['_meta']['title'] + ' ' + str(o.get('summary', ''))
    return bool(re.search(r'洪水|排水|氷軍団|空爆|荒ら|戦争|破壊活動|津波|ちんか|水没|ワールドイーター', t)) \
        and 'ネザーで水' not in o['_meta']['title']


def material(o):
    """docs/million.md 3-1節の素材の分け方。Gemini の種類に、人物とサーバーの出来事を足して分ける"""
    k = str(o.get('kind', '')).split('／')[0]
    t = o['_meta']['title'] + ' ' + str(o.get('summary', ''))
    if server_war(o):
        return 'ドーナツSMPの出来事（洪水・氷・荒らし・空爆）'
    if k.startswith('技'):
        return '腕前の一瞬（神プレイ・ギリギリで助かる）'
    if k.startswith('対決') and re.search(r'マンハント|ハンター|逃げ', t):
        return 'マンハント・逃走'
    if k.startswith('対決'):
        return '対決・PvP（ほか）'
    if k.startswith('建築'):
        return '建築・作品'
    if k.startswith('検証'):
        return '検証・裏技・豆知識'
    if is_donut(o) and (k.startswith('ネタ') or k.startswith('その他')):
        return 'DrDonut が出る寸劇・ネタ'
    if k.startswith('ネタ') or k.startswith('こわい') or k.startswith('感動'):
        return '寸劇・ミーム・ホラー（DrDonut なし）'
    if k.startswith('事件') and is_donut(o):
        return 'DrDonut の配信の事件'
    if k.startswith('事件'):
        return '事件・ハプニング（DrDonut なし）'
    return 'その他（いたずら・マイクラ以外）'


import datetime as dt
REF = dt.datetime(2026, 12, 5, 23, 0)            # 再生を取り直した時刻（UTC。日本時間 12/6 8時）
MIN_DAYS = {'みんくらクリップ': 5}                  # まだ伸びる動画は数えない。ほかのチャンネルは7日

by_ch = collections.defaultdict(list)
for vid, o in reads.items():
    if '_meta' not in o:
        continue
    m = o['_meta']
    if (REF - dt.datetime.fromisoformat(m['at'][:19])).days < MIN_DAYS.get(m['ch'], 7):
        continue
    by_ch[m['ch']].append(o)

for ch, rows in by_ch.items():
    base = sum(o['_meta']['views'] >= 1e6 for o in rows) / len(rows)
    print('\n#### %s  %d本・100万回超え %d%%' % (ch, len(rows), round(100 * base)))
    table = collections.defaultdict(lambda: collections.defaultdict(list))
    for o in rows:
        for k, vals in feats(o).items():
            for v in vals:
                table[k][v].append(o['_meta']['views'])
    for k, g in table.items():
        cells = []
        for v, xs in sorted(g.items(), key=lambda kv: -len(kv[1])):
            r = 100 * sum(x >= 1e6 for x in xs) / len(xs)
            s = '%s %d%%（%d本・中央値%d万）' % (v, round(r), len(xs), st.median(xs) // 10000)
            cells.append(s if len(xs) >= 8 else '(' + s + ')')
        print('- %s：%s' % (k, ' ／ '.join(cells)))

    # 素材の分け方（3-1節）と、DrDonut を除いた終わり方
    print('\n素材')
    mat = collections.defaultdict(list)
    for o in rows:
        mat[material(o)].append(o)
    for k, os_ in sorted(mat.items(), key=lambda kv: -sum(o['_meta']['views'] >= 1e6 for o in kv[1]) / len(kv[1])):
        xs = [o['_meta']['views'] for o in os_]
        top = sorted(os_, key=lambda o: -o['_meta']['views'])[:4]
        print('| %s | %d | %d | %d%% | %d万 | %s |' % (
            k, len(xs), sum(x >= 1e6 for x in xs), round(100 * sum(x >= 1e6 for x in xs) / len(xs)),
            st.median(xs) // 10000, '・'.join('%s %d万（%d秒）' % (o['_meta']['title'][:16], o['_meta']['views'] // 10000,
                                                                o['_meta'].get('sec', 0)) for o in top)))
    for d in (False, True):
        g = collections.defaultdict(list)
        for o in rows:
            if is_donut(o) == d:
                g[str(o.get('ending', '?')).split('／')[0].strip()].append(o['_meta']['views'] >= 1e6)
        print('終わり方（DrDonut %s）：' % ('あり' if d else 'なし') +
              ' ／ '.join('%s %d/%d' % (k, sum(v), len(v)) for k, v in sorted(g.items(), key=lambda kv: -len(kv[1]))))
