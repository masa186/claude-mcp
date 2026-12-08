"""手元の見本（mp4）の最初の3秒を、first1s_watch.py と同じ質問で Gemini に読ませる（12/8）。
SMP・ドリームの動画と同じ物差しで、案ごとに「0秒の画が変か」「1秒までに画が変か」を比べるため。

    python3 -I tools/first1s_local.py <書き出し先.json> <名前>=<見本.mp4> [<名前>=<見本.mp4> ...]
"""
import os, sys, json, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from first1s_watch import PROMPT, MODELS          # noqa: E402

HOST = 'https://generativelanguage.googleapis.com'
KEY = os.environ['GEMINI_API_KEY']


def upload(path):
    size = os.path.getsize(path)
    r = urllib.request.Request(HOST + '/upload/v1beta/files', method='POST', data=json.dumps(
        {'file': {'display_name': os.path.basename(path)}}).encode(), headers={
        'x-goog-api-key': KEY, 'X-Goog-Upload-Protocol': 'resumable', 'X-Goog-Upload-Command': 'start',
        'X-Goog-Upload-Header-Content-Length': str(size), 'X-Goog-Upload-Header-Content-Type': 'video/mp4',
        'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=120) as resp:
        url = resp.headers['X-Goog-Upload-URL']
    r = urllib.request.Request(url, method='POST', data=open(path, 'rb').read(), headers={
        'Content-Length': str(size), 'X-Goog-Upload-Offset': '0', 'X-Goog-Upload-Command': 'upload, finalize'})
    with urllib.request.urlopen(r, timeout=300) as resp:
        f = json.loads(resp.read())['file']
    while f.get('state') == 'PROCESSING':
        time.sleep(3)
        r = urllib.request.Request(HOST + '/v1beta/' + f['name'], headers={'x-goog-api-key': KEY})
        with urllib.request.urlopen(r, timeout=60) as resp:
            f = json.loads(resp.read())
    return f['uri']


def ask(uri):
    part = {'file_data': {'file_uri': uri, 'mime_type': 'video/mp4'},
            'video_metadata': {'start_offset': '0s', 'end_offset': '3s', 'fps': 10}}
    body = json.dumps({'contents': [{'parts': [part, {'text': PROMPT}]}],
                       'generationConfig': {'temperature': 0.1, 'maxOutputTokens': 4000,
                                            'responseMimeType': 'application/json'}}).encode()
    for k in range(24):
        m = MODELS[k % len(MODELS)]
        try:
            r = urllib.request.Request(HOST + '/v1beta/models/%s:generateContent' % m, data=body, method='POST',
                                       headers={'x-goog-api-key': KEY, 'Content-Type': 'application/json'})
            with urllib.request.urlopen(r, timeout=300) as resp:
                j = json.loads(resp.read())
            t = ''.join(p.get('text', '') for p in j['candidates'][0]['content']['parts'] if not p.get('thought'))
            o = json.loads(t[t.find('{'):t.rfind('}') + 1])     # ```json で囲んで返すモデルがある
            o['_model'] = m
            return o
        except urllib.error.HTTPError as e:
            print('  %s %s' % (m, e.code), flush=True); time.sleep(10 if e.code != 503 else 20)
        except Exception as e:
            print(('  %s %r' % (m, e))[:160], flush=True); time.sleep(5)
    return None


if __name__ == '__main__':
    dst = sys.argv[1]
    out = json.load(open(dst)) if os.path.exists(dst) else {}
    for a in sys.argv[2:]:
        name, path = a.split('=', 1)
        o = ask(upload(path))
        out[name] = o
        json.dump(out, open(dst, 'w'), ensure_ascii=False, indent=1)
        print(name, json.dumps({k: o.get(k) for k in ('odd_visual_t0', 'odd_visual_t0_what', 'odd_visual_t',
                                                       'odd_visual_what', 'odd_word_t', 'subject_t0',
                                                       'subject_size_t0', 'preview')} if o else None,
                               ensure_ascii=False), flush=True)
