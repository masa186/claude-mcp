"""追加のチャンネルの数字：python3 -I more.py <stats.json> cid...（stats.json に足す）"""
import sys, json, statistics, datetime
sys.path.insert(0, '/home/user/claude-mcp/tools')
import clips
clips.load_env()
path, cids = sys.argv[1], sys.argv[2:]
res = json.load(open(path))
now = datetime.datetime(2026, 12, 8, tzinfo=datetime.timezone.utc)
r = clips.get('channels', part='snippet,statistics,contentDetails', id=','.join(cids))
for c in r.get('items', []):
    d = dict(name=c['snippet']['title'], subs=int(c['statistics'].get('subscriberCount', 0)),
             views=int(c['statistics'].get('viewCount', 0)), total=int(c['statistics'].get('videoCount', 0)),
             started=c['snippet']['publishedAt'][:10], country=c['snippet'].get('country', ''),
             desc=c['snippet'].get('description', '')[:200], uploads=c['contentDetails']['relatedPlaylists']['uploads'])
    vs = [v for v in clips.videos(d['uploads'], cap=100) if v['sec'] and v['sec'] <= 180]
    vs.sort(key=lambda v: v['at'], reverse=True)
    d['recent'] = vs[:60]
    last = [v for v in vs if (now - datetime.datetime.fromisoformat(v['at'].replace('Z', '+00:00'))).days >= 3][:30]
    if last:
        d['n30'] = len(last); d['med30'] = statistics.median(v['views'] for v in last)
        d['hit30'] = sum(v['views'] >= 1_000_000 for v in last)
        span = (datetime.datetime.fromisoformat(last[0]['at'].replace('Z', '+00:00')) - datetime.datetime.fromisoformat(last[-1]['at'].replace('Z', '+00:00'))).days or 1
        d['perweek'] = round(len(last) / span * 7, 1); d['sec_med'] = statistics.median(v['sec'] for v in last)
    res[c['id']] = d
    print('\n== %s 登録%.1f万 本%d 開始%s 中央%.1f万 100万+%s/%s 週%s %s | %s' % (d['name'], d['subs']/1e4, d['total'], d['started'], d.get('med30', 0)/1e4, d.get('hit30'), d.get('n30'), d.get('perweek'), d['country'], d['desc'][:70].replace('\n', ' ')))
    for v in d['recent'][:4]:
        print('  %s %6.1f万 %3ds %s' % (v['at'][5:10], v['views']/1e4, v['sec'], v['title'][:55]))
    for v in sorted(d['recent'][:30], key=lambda v: -v['views'])[:3]:
        print('  上 %s %6.1f万 %3ds %s' % (v['at'][5:10], v['views']/1e4, v['sec'], v['title'][:55]))
json.dump(res, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
