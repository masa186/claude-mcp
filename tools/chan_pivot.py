"""型を変えた時期と、その前後の再生：python3 -I pivot.py <out.json> cid:キーワード ..."""
import sys, json, statistics, collections
sys.path.insert(0, '/home/user/claude-mcp/tools')
import clips
clips.load_env()
out = {}
for arg in sys.argv[2:]:
    cid, kw = arg.split(':', 1)
    c = clips.channel(cid)
    vs = clips.videos(c['uploads'], cap=500)
    vs.sort(key=lambda v: v['at'])
    out[cid] = dict(c=c, vs=vs)
    print('\n==', c['name'], '登録%.1f万' % (c['subs'] / 1e4), '全%d本' % len(vs), 'キーワード', kw)
    m = collections.OrderedDict()
    for v in vs:
        m.setdefault(v['at'][:7], []).append(v)
    for mon, L in m.items():
        hit = [v for v in L if any(k in v['title'] for k in kw.split('|'))]
        rest = [v for v in L if v not in hit]
        f = lambda X: '%6.1f万(%2d本)' % (statistics.median(v['views'] for v in X) / 1e4, len(X)) if X else '      -     '
        print('  %s  型あり %s  型なし %s' % (mon, f(hit), f(rest)))
    first = next((v for v in vs if any(k in v['title'] for k in kw.split('|'))), None)
    if first:
        print('  最初の型:', first['at'][:10], '%.1f万' % (first['views'] / 1e4), first['title'][:50])
json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False)
