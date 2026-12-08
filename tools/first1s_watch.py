"""ショートの「最初の1秒」だけを Gemini に細かく見せて、1秒で異常が分かるかを書き出す（12/8）。

    python3 tools/first1s_watch.py <ids.json> <書き出し先.json> [並列数]

ids.json は [{"id":..., "ch":..., "title":..., "views":..., "sec":..., "at":...}, ...]。
YouTube の URL を渡し、0〜3秒だけを 1秒10コマで見せる（動画は落とさない。yt-dlp は 403 で落とせない）。
済んだものは飛ばすので、止まってもやり直せる。
million_watch.py（最後まで見せる）とちがい、0.0・0.5・1.0・2.0秒の画を別々に書かせ、
「画だけで変だと分かる秒」と「文字・声で変だと分かる秒」を分けて聞く。
"""
import os, sys, json, time, threading, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

HOST = 'https://generativelanguage.googleapis.com'
MODELS = os.environ.get('GEMINI_MODELS', 'gemini-3-flash-preview,gemini-3.5-flash,gemini-3.6-flash,'
                        'gemini-flash-lite-latest,gemini-3.5-flash-lite').split(',')
PROMPT = """これは YouTube ショート（マイクラの切り抜き）の最初の3秒です。映像を1コマずつ確かめて、次の JSON だけを返してください。
見えないものは "不明"、無いものは "無し" とし、推測で埋めないこと。秒は動画の頭からの秒数（小数1桁）。

「普通でない」とは、普段のマイクラの遊びでは見ない・ありえないこと（ありえない大きさや数、ありえない物や見た目、
宙に浮く・逆さなどありえない状態、危険やピンチの最中、壊れる・消える・爆発、変な行動をする人や生き物、人の強い反応など）。
ただ歩く・走る・掘る・建物が映っているだけ、は普通。

{
 "f00": "0.0秒の画（文字は除く。主役・場所・何をしている所か）",
 "f05": "0.5秒の画",
 "f10": "1.0秒の画",
 "f20": "2.0秒の画",
 "top_text": "画面の上にずっと出ている見出し（そのまま。改行は／。無ければ \\"無し\\"）",
 "text_0_1": "0〜1秒に出る字幕（見出し以外。そのまま。無ければ \\"無し\\"）",
 "voice_0_1": "0〜1秒の声（ナレーション・人の声の言葉をそのまま。無ければ \\"無し\\"）",
 "subject_t0": 0.0秒の画に、この動画の主役（話の中心の人・生き物・物）が映っているか（true/false）,
 "subject_size_t0": "0.0秒の主役の大きさ（画面の幅に対して）。次から1つ：大（4割以上）／中（2〜4割）／小（2割未満）／映っていない",
 "odd_visual_t0": 文字と声を見ないで、0.0秒の画だけで普通でないと分かるか（true/false）,
 "odd_visual_t0_what": "その普通でない所（無ければ \\"無し\\"）",
 "odd_visual_t": 文字と声を見ないで、画だけで普通でないことが最初に分かる秒（0〜3秒。3秒までに無ければ null）,
 "odd_visual_what": "その普通でないこと（無ければ \\"無し\\"）",
 "odd_kind": "画の普通でない所の種類。次から1つ：大きさ・数／物・見た目／場所・状態／危険・ピンチ／壊れる・消える・爆発／変な行動／人の反応／無し",
 "odd_word_t": 文字か声で、普通でないこと（事件・危険・ありえないこと）が最初に分かる秒（3秒までに無ければ null）,
 "odd_word_what": "そう分かる言葉（そのまま。無ければ \\"無し\\"）",
 "cut_t": [0〜3秒で、画が別の場面に切り替わる秒],
 "preview": 0〜1秒の画が、あとで起きる見せ場を先に見せたもの（先出し）か（true/false）,
 "face": 0〜1秒に実在の人の顔（ワイプ・カメラ）が映っているか（true/false）,
 "motion": "0〜1秒の画の動き。次から1つ：止まっている／ゆっくり／速い"
}"""


def call(model, vid):
    part = {'file_data': {'file_uri': 'https://www.youtube.com/watch?v=' + vid},
            'video_metadata': {'start_offset': '0s', 'end_offset': '3s', 'fps': 10}}
    body = json.dumps({'contents': [{'parts': [part, {'text': PROMPT}]}],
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


DEAD = set()          # 鍵で使えないモデル（403・404）。全部の動画で飛ばす


def watch(vid, tries=30):
    """429（回数制限）と 503（混雑）は、待ってから次のモデルで取り直す。"""
    for k in range(tries):
        live = [m for m in MODELS if m not in DEAD]
        if not live:
            return None
        m = live[k % len(live)]
        try:
            o = call(m, vid); o['_model'] = m
            return o
        except urllib.error.HTTPError as e:
            print('  %s %s %s' % (vid, m, e.code), flush=True)
            if e.code in (403, 404):
                DEAD.add(m)
            elif e.code == 429:
                time.sleep(min(15 * (1 + k // len(live)), 90))
            elif e.code == 503:
                time.sleep(min(20 * (1 + k // len(live)), 120))
            else:
                time.sleep(8)
        except Exception as e:
            print(('  %s %s %r' % (vid, m, e))[:200], flush=True)
            time.sleep(5)
    return None


if __name__ == '__main__':
    ids, dst = json.load(open(sys.argv[1])), sys.argv[2]
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    done = json.load(open(dst)) if os.path.exists(dst) else {}
    lock = threading.Lock()
    todo = [v for v in ids if v['id'] not in done]
    print('のこり %d/%d' % (len(todo), len(ids)), flush=True)

    def one(v):
        o = watch(v['id'])
        with lock:
            if o is None:
                print('  諦めた %s' % v['id'], flush=True); return
            o['_meta'] = {k: v[k] for k in v if k != 'id'}
            done[v['id']] = o
            json.dump(done, open(dst, 'w'), ensure_ascii=False, indent=1)
            print('%d/%d %s %s' % (len(done), len(ids), v['id'], v.get('title', '')[:24]), flush=True)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))
    print('済 %d/%d' % (len(done), len(ids)), flush=True)
