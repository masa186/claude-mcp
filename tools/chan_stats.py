"""候補チャンネルの最近の投稿を取り、数字でくらべる：python3 -I stats.py <found.json> <out.json>"""
import sys, json, collections, statistics, datetime
sys.path.insert(0, '/home/user/claude-mcp/tools')
import clips
clips.load_env()
found, out = sys.argv[1], sys.argv[2]
vids = json.load(open(found))
agg = collections.defaultdict(list)
for v in vids.values():
    agg[v['cid']].append(v['views'])
# 検索で2本以上 or 最大300万以上、＋知っている競合
cids = [c for c, vs in agg.items() if len(vs) >= 2 or max(vs) >= 3_000_000]
KNOWN = {'ケーキ': 'UCifrOMHfQclfgvjLc2ZhaJQ', 'みんくらクリップ': 'UCNs6xlQ_QoCuZdy0kMoHMNg', 'SMPクリップ': 'UCAuDKdTeZumLSuox_qmQrCQ'}
for n in ['キョウガク', 'ドリームクリップ', '海外マイクラ切り抜き', 'ゲーマー翻訳', 'タカツメ マイクラ', 'True【マイクラ】', '海外面白ショート', 'メー マイクラ 切り抜き']:
    r = clips.find_channels(n, 3)
    print('探す', n, r[:3], file=sys.stderr)
    if r:
        cids.append(r[0][1])
cids += list(KNOWN.values())
cids = list(dict.fromkeys(cids))
now = datetime.datetime(2026, 12, 8, tzinfo=datetime.timezone.utc)
res = {}
for i in range(0, len(cids), 50):
    r = clips.get('channels', part='snippet,statistics,contentDetails', id=','.join(cids[i:i + 50]))
    for c in r.get('items', []):
        res[c['id']] = dict(name=c['snippet']['title'], subs=int(c['statistics'].get('subscriberCount', 0)),
                            views=int(c['statistics'].get('viewCount', 0)), total=int(c['statistics'].get('videoCount', 0)),
                            started=c['snippet']['publishedAt'][:10], country=c['snippet'].get('country', ''),
                            desc=c['snippet'].get('description', '')[:200],
                            uploads=c['contentDetails']['relatedPlaylists']['uploads'])
for cid, c in res.items():
    try:
        vs = clips.videos(c['uploads'], cap=100)
    except Exception as e:
        print('x', c['name'], e, file=sys.stderr); continue
    vs = [v for v in vs if v['sec'] and v['sec'] <= 180]
    vs.sort(key=lambda v: v['at'], reverse=True)
    c['recent'] = vs[:60]
    last = [v for v in vs if (now - datetime.datetime.fromisoformat(v['at'].replace('Z', '+00:00'))).days >= 3][:30]
    if last:
        c['n30'] = len(last)
        c['med30'] = statistics.median(v['views'] for v in last)
        c['hit30'] = sum(v['views'] >= 1_000_000 for v in last)
        span = (datetime.datetime.fromisoformat(last[0]['at'].replace('Z', '+00:00')) - datetime.datetime.fromisoformat(last[-1]['at'].replace('Z', '+00:00'))).days or 1
        c['perweek'] = round(len(last) / span * 7, 1)
        c['sec_med'] = statistics.median(v['sec'] for v in last)
    print('%s' % c['name'], c.get('med30'), file=sys.stderr)
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
