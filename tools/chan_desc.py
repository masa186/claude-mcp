"""日本の同じ型のチャンネルの説明欄から元動画のリンクを抜き出す：python3 -I desc.py <stats.json> <out.json>"""
import sys, json, re
sys.path.insert(0, '/home/user/claude-mcp/tools')
import clips
clips.load_env()
d = json.load(open(sys.argv[1]))
NAMES = ['ケーキ', 'みんくらクリップ', 'SMPクリップ', 'ドリームクリップ', '世界のマイクラ【日本語】', 'キョウガククリップ', 'マイクラランド',
         'ばぶお【マイクラ】', 'マイクラクリップス', 'テクノブレードクリップ', '海外マイクラ切り抜き', 'ワールドミント 【チビドキ日本語】',
         'MCトラップクリップ', 'マイクラPVPクリップ', 'ガッピー【マイクラ】', '30秒マイクラ翻訳', '海外マイクラ翻訳局【切り抜き】', 'Res日本語', 'みかげドリーム!!']
PAT = [(r'(?:youtube\.com/(?:watch\?v=|shorts/|live/)|youtu\.be/)([A-Za-z0-9_-]{11})', 'yt'),
       (r'tiktok\.com/@[^/\s]+/video/(\d+)', 'tt'), (r'instagram\.com/(?:reel|reels|p)/([A-Za-z0-9_-]+)', 'ig'),
       (r'(?:twitter|x)\.com/[^/\s]+/status/(\d+)', 'x'), (r'twitch\.tv/[^\s]*?clip/([A-Za-z0-9_-]+)|clips\.twitch\.tv/([A-Za-z0-9_-]+)', 'tw')]
out = {}
for cid, c in d.items():
    if c['name'] not in NAMES:
        continue
    ids = [v['id'] for v in c['recent']]
    for i in range(0, len(ids), 50):
        r = clips.get('videos', part='snippet,statistics', id=','.join(ids[i:i + 50]))
        for v in r.get('items', []):
            desc = v['snippet'].get('description', '')
            src = []
            for p, k in PAT:
                for m in re.finditer(p, desc):
                    g = [x for x in m.groups() if x]
                    if g and not (k == 'yt' and g[0] == v['id']):
                        src.append('%s:%s' % (k, g[0]))
            out[v['id']] = dict(ch=c['name'], at=v['snippet']['publishedAt'], title=v['snippet']['title'],
                                views=int(v['statistics'].get('viewCount', 0)), src=sorted(set(src)), desc=desc[:300])
    n = [x for x in out.values() if x['ch'] == c['name']]
    print('%-26s 本%3d 元リンクあり%3d' % (c['name'], len(n), sum(1 for x in n if x['src'])))
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
