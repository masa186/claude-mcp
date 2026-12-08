"""同じ型（海外マイクラ＋日本語）に絞った追加の検索：python3 -I find2.py <found.json> <found2.json>"""
import sys, json, collections
sys.path.insert(0, '/home/user/claude-mcp/tools')
import clips
clips.load_env()
old = json.load(open(sys.argv[1]))
QS = ['ドクタードーナツ', 'ベリティ マイクラ', 'テクノブレード', '海外SMP', 'マイクラ 和訳', 'マイクラ 日本語字幕', 'ドリーム 切り抜き', 'マイクラ 海外の反応']
ids = collections.OrderedDict()
for q in QS:
    r = clips.get('search', part='snippet', q=q, type='video', maxResults=50, order='viewCount', videoDuration='short',
                  publishedAfter='2026-09-08T00:00:00Z', regionCode='JP', relevanceLanguage='ja')
    for it in r.get('items', []):
        ids.setdefault(it['id']['videoId'], q)
    print(q, len(ids), file=sys.stderr)
new = [i for i in ids if i not in old]
vids = dict(old)
for i in range(0, len(new), 50):
    r = clips.get('videos', part='snippet,statistics,contentDetails', id=','.join(new[i:i + 50]))
    for v in r.get('items', []):
        vids[v['id']] = dict(ch=v['snippet']['channelTitle'], cid=v['snippet']['channelId'], title=v['snippet']['title'],
                            at=v['snippet']['publishedAt'], sec=clips.iso_sec(v['contentDetails'].get('duration')),
                            views=int(v['statistics'].get('viewCount', 0)), q=ids[v['id']])
json.dump(vids, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
agg = collections.defaultdict(list)
for k in new:
    v = vids.get(k)
    if v: agg[(v['ch'], v['cid'])].append(v['views'])
print('新しい動画', len(new))
for (ch, cid), vs in sorted(agg.items(), key=lambda kv: -sum(kv[1]))[:45]:
    print('%-24s %s 本%3d 最大%7.1f万 合計%8.1f万' % (ch[:24], cid, len(vs), max(vs) / 1e4, sum(vs) / 1e4))
