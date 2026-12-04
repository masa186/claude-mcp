"""競合のショートを Gemini に見せて、頭4秒の文字・声と「〇秒後」の予告、中身の1文を書き出す（2026-12-04）。

    python3 tools/countdown_watch.py <動画の一覧.json> <出力.json>

動画の一覧は [{"pub": "2026-12-03T08:37:09Z", "title": "...", "id": "oMHnug2JIQc", "ch": "キョウ"}, ...]。
YouTube の URL をそのまま Gemini に渡すので、動画を落とさなくてよい（yt-dlp は 403 で落とせなかった）。
- GEMINI_API_KEY が要る。無料の枠は型ごとに1日20回まで。MODELS（カンマ区切り）で型を選び、THREADS で同時に聞く数を決める
- 軽い型（*-flash-lite）は見間違える。「予告あり」になった物は、別の型でもう一度見る（12/4 にキョウガク 11/11 の「3秒後」を見間違えた）
- 結果は tools/countdown_copy_1204.json（12/4 の75本）
"""
import os, sys, json, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
HOST = 'https://generativelanguage.googleapis.com'
MODELS = os.environ.get('MODELS', 'gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.7-flash,gemini-flash-latest').split(',')
VIDS = json.load(open(sys.argv[1], encoding='utf-8'))
PROMPT = ('この日本語のマイクラのショート動画を見て、次をJSONだけで答えて。\n'
 '{"first4s_text": ["0〜4秒に画面に出る文字（上部の帯のタイトルも含め、出る順に）"],'
 ' "first4s_speech": "0〜4秒に話される言葉（日本語のナレーションなど。なければ空）",'
 ' "voice": "ナレーションの声の種類（合成音声・人の声・英語の元の声だけ・声なし）",'
 ' "countdown": [{"text": "「3秒後」「三秒後」「5秒後に」など、何秒後と予告する文字や言葉", "time": 出た秒, "kind": "字幕 or 声"}],'
 ' "payoff_time": 予告した出来事が起きる秒（予告がなければ null）,'
 ' "content": "中身を1文で"}\n'
 '「〇秒後」の予告が無ければ countdown は空のリストにする。推測でなく、見て聞いた事だけを書く。')
def call(model, vid):
    body = json.dumps({'contents': [{'parts': [{'file_data': {'file_uri': 'https://www.youtube.com/watch?v=' + vid}}, {'text': PROMPT}]}],
                       'generationConfig': {'temperature': 0.1, 'maxOutputTokens': 2000, 'responseMimeType': 'application/json'}}).encode()
    r = urllib.request.Request(HOST + '/v1beta/models/%s:generateContent' % model, data=body, method='POST',
                               headers={'x-goog-api-key': os.environ['GEMINI_API_KEY'], 'Content-Type': 'application/json'})
    j = json.loads(urllib.request.urlopen(r, timeout=600).read())
    return json.loads(''.join(p.get('text', '') for p in j['candidates'][0]['content']['parts']))
def run(row):
    for attempt in range(3):
        for m in MODELS:
            try:
                o = call(m, row['id']); o['_model'] = m; return row, o
            except Exception as e:
                print(row['id'], m, repr(e)[:90], flush=True)
        time.sleep(15)
    return row, None
out = []
with ThreadPoolExecutor(int(os.environ.get('THREADS', '2'))) as ex:
    for row, o in ex.map(run, VIDS):
        out.append({**row, 'gemini': o})
        cd = (o or {}).get('countdown') or []
        print('%s %-4s %-28s 予告:%s 声:%s 頭:%s' % (row['pub'][:10], row['ch'], row['title'][:28], ' '.join('%s@%s' % (c.get('text'), c.get('time')) for c in cd) or 'なし', (o or {}).get('voice'), ' / '.join((o or {}).get('first4s_text') or [])[:60]), flush=True)
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
