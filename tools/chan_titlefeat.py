"""同じ型のチャンネルで、題の形と再生（チャンネルの中央値で割った値）を照らす：python3 -I titlefeat.py <desc.json>"""
import sys, json, re, statistics, collections, datetime
d = json.load(open(sys.argv[1]))
now = datetime.datetime(2026, 12, 8, tzinfo=datetime.timezone.utc)
by = collections.defaultdict(list)
for vid, x in d.items():
    if (now - datetime.datetime.fromisoformat(x['at'].replace('Z', '+00:00'))).days < 3:
        continue
    by[x['ch']].append(x)
NAMES = r'ドリーム|Dream|ドーナツ|Donut|テクノ|Techno|ベリティ|ヴェリティ|Verity|チビドキ|ウェンブ|Wemmbu|パロット|Parrot|フレイム|Flame|グロックス|Grox|スケッピー|Skeppy|パイ'
def clean(t):
    return re.sub(r'#\S+|【[^】]*】', '', t).strip()
F = {
    '？が入る': lambda t: bool(re.search(r'[？?]', t)),
    '…/...で終わる': lambda t: bool(re.search(r'(…|\.\.\.|、、)\s*$', t)),
    '理由': lambda t: '理由' in t,
    '世界一・史上最': lambda t: bool(re.search(r'世界一|史上最|世界で一番', t)),
    '結果・末路': lambda t: bool(re.search(r'結果|末路', t)),
    '瞬間': lambda t: '瞬間' in t,
    '人の名前': lambda t: bool(re.search(NAMES, t, re.I)),
    '数字': lambda t: bool(re.search(r'[0-9０-９]', t)),
    'w・笑': lambda t: bool(re.search(r'[wｗ]$|笑', t)),
    '！': lambda t: bool(re.search(r'[！!]', t)),
    '10字以下': lambda t: len(t) <= 10,
    '20字以上': lambda t: len(t) >= 20,
}
rows = []
for ch, L in by.items():
    if len(L) < 20:
        continue
    med = statistics.median(x['views'] for x in L) or 1
    for x in L:
        rows.append((ch, clean(x['title']), x['views'] / med))
print('チャンネル', len({r[0] for r in rows}), '本', len(rows))
print('%-14s %5s %7s %7s  %s' % ('題の形', '本', 'ある', 'ない', 'チャンネル別（ある方が上/比べられた数）'))
for k, f in F.items():
    yes = [r[2] for r in rows if f(r[1])]
    no = [r[2] for r in rows if not f(r[1])]
    up = n = 0
    for ch in {r[0] for r in rows}:
        a = [r[2] for r in rows if r[0] == ch and f(r[1])]
        b = [r[2] for r in rows if r[0] == ch and not f(r[1])]
        if len(a) >= 3 and len(b) >= 3:
            n += 1; up += statistics.median(a) > statistics.median(b)
    if yes and no:
        print('%-14s %5d %7.2f %7.2f  %d/%d' % (k, len(yes), statistics.median(yes), statistics.median(no), up, n))
