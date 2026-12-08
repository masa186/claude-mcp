"""最近3か月の日本のマイクラ短尺を再生順に集め、チャンネルごとにまとめる：python3 -I find.py <out.json>"""
import sys, json, collections
sys.path.insert(0, '/home/user/claude-mcp/tools')
import clips
clips.load_env()
out = sys.argv[1]
QS = ['マイクラ', 'マインクラフト', 'マイクラ 切り抜き', 'マイクラ 海外', 'ドリーム マイクラ', 'マイクラ 衝撃', 'マイクラ 泣ける',
      'マイクラ 面白い', 'マイクラ 建築', 'マイクラ ドクタードーナツ', 'マイクラ 翻訳', 'minecraft 日本語', 'マイクラ 神プレイ', 'マイクラ 雑学']
ids = collections.OrderedDict()
for q in QS:
    for order in ['viewCount']:
        r = clips.get('search', part='snippet', q=q, type='video', maxResults=50, order=order, videoDuration='short',
                      publishedAfter='2026-09-08T00:00:00Z', regionCode='JP', relevanceLanguage='ja')
        for it in r.get('items', []):
            ids.setdefault(it['id']['videoId'], q)
    print(q, len(ids), file=sys.stderr)
vids = {}
L = list(ids)
for i in range(0, len(L), 50):
    r = clips.get('videos', part='snippet,statistics,contentDetails', id=','.join(L[i:i + 50]))
    for v in r.get('items', []):
        vids[v['id']] = dict(ch=v['snippet']['channelTitle'], cid=v['snippet']['channelId'], title=v['snippet']['title'],
                            at=v['snippet']['publishedAt'], sec=clips.iso_sec(v['contentDetails'].get('duration')),
                            views=int(v['statistics'].get('viewCount', 0)), lang=v['snippet'].get('defaultAudioLanguage', ''))
json.dump(vids, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
agg = collections.defaultdict(list)
for k, v in vids.items():
    agg[(v['ch'], v['cid'])].append(v['views'])
rows = sorted(agg.items(), key=lambda kv: -sum(kv[1]))
print('動画', len(vids), 'チャンネル', len(rows))
for (ch, cid), vs in rows[:60]:
    print('%-24s %s 本%3d 最大%7.1f万 合計%8.1f万' % (ch[:24], cid, len(vs), max(vs) / 1e4, sum(vs) / 1e4))
