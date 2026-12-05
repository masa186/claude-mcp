"""ショートを Gemini に最後まで見せて、100万回を超える動画と超えない動画を同じ物差しで比べるための項目を書き出す。
SMPクリップ・ドリームクリップ・みんくらクリップの3チャンネルで、同じ質問を使う。

    python3 tools/million_watch.py <ids.json> <書き出し先.json>

ids.json は [{"id":..., "ch":..., "title":..., "views":..., "sec":..., "at":...}, ...]。
済んだものは飛ばすので、止まってもやり直せる。動画はダウンロードしない（YouTube の URL を Gemini に渡す）。
mkwatch.py（11/24、みんくら84本）より項目が多い：最初の出来事の秒・見せ場の数・止まっている所・感情・送りたくなるか。
"""
import os, sys, json, time, urllib.request, urllib.error

HOST = 'https://generativelanguage.googleapis.com'
MODELS = os.environ.get('GEMINI_MODELS', 'gemini-3-flash-preview,gemini-3.5-flash,gemini-3.6-flash,'
                        'gemini-3.8-flash,gemini-flash-lite-latest,gemini-3.5-flash-lite').split(',')
PROMPT = """これは日本語の YouTube ショート（マイクラの切り抜き）です。最初から最後まで、映像と音を実際に確かめて、次の JSON だけを返してください。
見えない・聞こえないものは "不明"、無いものは "無し" とし、推測で埋めないこと。
秒は動画の頭からの秒数（小数1桁）。1分をこえたら秒に直すこと（1分36秒 → 96.0。1.36 とは書かない）。

{
 "summary": "何が起きる動画か。事実だけを2文まで",
 "kind": "次から1つ：建築・作品／技・神プレイ／検証・豆知識・裏技／事件・ハプニング／感動・懐かしい／ネタ・寸劇／いたずら・トラップ／対決・PVP／こわい／その他",
 "emotion": "見終わった人が一番強く感じること。次から1つ：すごい／笑える／意外・驚き／泣ける・懐かしい／こわい／かわいい／気持ちいい／スカッと／なるほど",
 "people": "映る・話題になる実在の人物（例：Dream、DrDonut、Technoblade、配信者の名前）。いなければ \\"無し\\"",
 "needs_context": "その人物やマイクラの歴史・流行を知らないと面白さが分からないか（true/false）",
 "needs_context_what": "知らないと分からないことは何か（無ければ \\"無し\\"）",
 "non_player_ok": "マイクラを遊ばない人が見ても、何が起きたか分かるか（true/false）",
 "top_title": "画面の上にずっと出ている見出し（そのまま。改行は／。無ければ \\"無し\\"）",
 "first_frame": "0.0秒の画面に映っているもの",
 "first2s_voice": "0〜2秒の声（合成音声のナレーションや人の声の文をそのまま。無ければ \\"無し\\"）",
 "promise": "最初の2秒で、見ている人は何が起きるのを待つことになるか（1文）",
 "first_event_t": 見ている人が「お、何か起きた」と思う最初の出来事の秒（数字）,
 "first_event": "その出来事",
 "main_payoff_t": 一番の見せ場（答え・オチ・山場）の秒（数字）,
 "main_payoff": "その見せ場を1文で",
 "payoffs": 見せ場・笑い所・驚き所の数（数字）,
 "payoff_list": [{"t": 秒, "what": "何が起きたか"}],
 "dead_time": [[始めの秒, 終わりの秒]] の形で、新しいことが何も起きない2秒以上の区間（無ければ []）,
 "ending": "終わり方。次から1つ：オチの瞬間で切る／人の反応で終わる／余韻・説明で終わる／ループで頭につながる／途中で切れる",
 "loop": 最後から最初へ自然につながるか（true/false）,
 "reaction": 実在の人の顔か、リアクションの声が入っているか（true/false）,
 "reaction_t": "入っているならその秒（無ければ \\"無し\\"）",
 "narration_chars": 合成音声ナレーションの全部の字数（おおよその数字。無ければ 0）,
 "text_amount": "画面の字幕の量。次から1つ：無し／少ない／普通／多い",
 "music": "曲・効果音の特徴（1文）",
 "rewatch": もう一度見たくなる理由があるか（true/false）,
 "rewatch_why": "その理由（無ければ \\"無し\\"）",
 "share": 誰かに送りたくなるか（true/false）,
 "share_why": "その理由（無ければ \\"無し\\"）",
 "why": "マイクラを知らない人にも刺さる／刺さらない理由（1文）"
}"""


def call(model, vid):
    part = {'file_data': {'file_uri': 'https://www.youtube.com/watch?v=' + vid}}
    body = json.dumps({'contents': [{'parts': [part, {'text': PROMPT}]}],
                       'generationConfig': {'temperature': 0.1, 'maxOutputTokens': 6000,
                                            'responseMimeType': 'application/json'}}).encode()
    r = urllib.request.Request(HOST + '/v1beta/models/%s:generateContent' % model, data=body, method='POST',
                               headers={'x-goog-api-key': os.environ['GEMINI_API_KEY'],
                                        'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=400) as resp:
        j = json.loads(resp.read())
    out = json.loads(''.join(p.get('text', '') for p in j['candidates'][0]['content']['parts']))
    if isinstance(out, list):
        out = out[0] if out and isinstance(out[0], dict) else {'_raw': out}
    return out


DEAD = set()          # 鍵で使えないモデル（403・404）。全部の動画で飛ばす


def watch(vid, tries=40):
    """429（回数制限）と 503（混雑）は、待ってから次のモデルで取り直す。止めはしない。"""
    for k in range(tries):
        live = [m for m in MODELS if m not in DEAD]
        if not live:
            return None
        m = live[k % len(live)]
        try:
            o = call(m, vid); o['_model'] = m
            return o
        except urllib.error.HTTPError as e:
            print('  %s %s' % (m, e.code), flush=True)
            if e.code in (403, 404):
                DEAD.add(m)
            elif e.code == 429:
                time.sleep(min(20 * (1 + k // len(live)), 120))
            elif e.code == 503:
                time.sleep(min(30 * (1 + k // len(live)), 180))
            else:
                time.sleep(10)
        except Exception as e:
            print(('  %s %r' % (m, e))[:200], flush=True)
            time.sleep(5)
    return None


if __name__ == '__main__':
    ids, dst = json.load(open(sys.argv[1])), sys.argv[2]
    done = json.load(open(dst)) if os.path.exists(dst) else {}
    for i, v in enumerate(ids):
        if v['id'] in done:
            continue
        print('%d/%d %s %s' % (i + 1, len(ids), v['id'], v.get('title', '')[:30]), flush=True)
        o = watch(v['id'])
        if o is None:
            print('  諦めた', flush=True); continue
        o['_meta'] = {k: v[k] for k in v if k != 'id'}
        done[v['id']] = o
        json.dump(done, open(dst, 'w'), ensure_ascii=False, indent=1)
    print('済 %d/%d' % (len(done), len(ids)), flush=True)
