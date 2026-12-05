"""YouTube ショートの最初の数秒を Gemini に見せて、上の見出し・下の字幕・ナレーション・最初の「答え」の秒を書き出させる。
ピッコロショートのような「上下タイトル」のチャンネルと、自分のチャンネルを同じ物差しで比べるためのもの。

    python3 tools/hook_open.py <ids.json> <書き出し先.json> [秒数=10]

ids.json は [{"id":..., ...}, ...]。済んだものは飛ばすので、止まってもやり直せる。
動画はダウンロードしない（YouTube の URL をそのまま Gemini に渡す）。
"""
import os, sys, json, time, urllib.request, urllib.error

HOST = 'https://generativelanguage.googleapis.com'
MODELS = os.environ.get('GEMINI_MODELS', 'gemini-3-flash-preview,gemini-3.5-flash,gemini-3.6-flash,'
                        'gemini-3.8-flash,gemini-flash-lite-latest,gemini-3.5-flash-lite').split(',')
PROMPT = """これは日本語の YouTube ショートの最初の %d 秒です。映像の文字と音声を実際に確認して、次の JSON だけを返してください。
読めない・聞こえないものは "不明"、無いものは "無し" とし、推測で埋めないこと。

{
 "top_title": "画面の上の帯などにずっと出ている見出しの文字（そのまま。改行は／）",
 "top_title_color": "見出しの色（行ごと。例：1行目 白／2行目 黄）",
 "top_title_layout": "見出しの置き方（黒い帯・映像に重ねる・無し など）",
 "bottom_captions": [{"t": 出た秒(小数1桁), "end": 消えた秒, "text": "画面の下や中ほどに出る字幕（1枚ずつ、そのまま）", "color": "色", "kind": "ナレーションの字幕／役の名前つきの説明／セリフの和訳／効果の文字 のどれか"}],
 "narration": "合成音声や人の声の地の文があるか。あれば、その文をそのまま",
 "narration_start": ナレーションが始まった秒（無ければ null）,
 "original_audio": "元の動画の音（声・効果音・音楽）があるか、どのくらいの大きさか",
 "first_frame": "0秒の画面に映っているもの",
 "first_event_t": 見ている人が「お、何か起きた」と思う最初の出来事の秒（小数1桁）,
 "first_event": "その出来事",
 "promise": "最初の2秒で、見ている人は何が起きるのを待つことになるか（一文）"
}"""


def call(model, vid, sec):
    part = {'file_data': {'file_uri': 'https://www.youtube.com/watch?v=' + vid},
            'videoMetadata': {'startOffset': '0s', 'endOffset': '%ds' % sec, 'fps': 4}}
    body = json.dumps({'contents': [{'parts': [part, {'text': PROMPT % sec}]}],
                       'generationConfig': {'temperature': 0.1, 'maxOutputTokens': 4000,
                                            'responseMimeType': 'application/json'}}).encode()
    r = urllib.request.Request(HOST + '/v1beta/models/%s:generateContent' % model, data=body, method='POST',
                               headers={'x-goog-api-key': os.environ['GEMINI_API_KEY'],
                                        'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=300) as resp:
        j = json.loads(resp.read())
    out = json.loads(''.join(p.get('text', '') for p in j['candidates'][0]['content']['parts']))
    if isinstance(out, list):
        out = out[0] if out and isinstance(out[0], dict) else {'_raw': out}
    return out


def watch(vid, sec, rounds=6):
    dead = set()
    for rnd in range(rounds):
        for m in MODELS:
            if m in dead:
                continue
            try:
                o = call(m, vid, sec); o['_model'] = m
                return o
            except urllib.error.HTTPError as e:
                if e.code in (403, 404, 429):
                    dead.add(m)
                print('  %s %s' % (m, e.code), flush=True)
            except Exception as e:
                print(('  %s %r' % (m, e))[:200], flush=True)
        if len(dead) == len(MODELS):
            return None
        time.sleep(min(30 * (rnd + 1), 180))
    return None


if __name__ == '__main__':
    ids, dst = json.load(open(sys.argv[1])), sys.argv[2]
    sec = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    done = json.load(open(dst)) if os.path.exists(dst) else {}
    for i, v in enumerate(ids):
        if v['id'] in done:
            continue
        print('%d/%d %s %s' % (i + 1, len(ids), v['id'], v.get('title', '')), flush=True)
        o = watch(v['id'], sec)
        if o is None:
            print('  諦めた', flush=True); continue
        o['_meta'] = {k: v[k] for k in v if k != 'id'}
        done[v['id']] = o
        json.dump(done, open(dst, 'w'), ensure_ascii=False, indent=1)
    print('済 %d/%d' % (len(done), len(ids)), flush=True)
