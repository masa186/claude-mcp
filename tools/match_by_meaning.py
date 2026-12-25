#!/usr/bin/env python3
"""同じ映像を「画の意味」で探す（docs/material_1226.md）

色の格子で比べる tools/jp_image_check.py は、コマの時刻がずれると見のがす。
（例：GarrettTheCarrot の金床の動画は、SMPクリップとキョウガククリップが出していたのに、上位に出なかった）
こちらは CLIP という画の特徴で比べるので、時刻がずれても、同じ絵柄・同じ場面なら近くに出る。

使い方（numpy・Pillow・onnxruntime がいる）
  1) model <置き場>                               画の特徴を出すモデルを取る（約90MB。1回だけ）
  2) embed <置き場> <画の一覧.txt> <出力.npz> <切り方>   1秒に約45枚（4コア）。一覧は1行に1つ、画の場所
        切り方： src   ＝元の動画（真ん中の帯）
                 react ＝ドーナツの反応動画（顔の下、元の映像が写る所）
                 jp    ＝日本の切り抜き（上の題と顔の小窓をさけた所）
        画の名前は「11文字の動画の番号_なにか.jpg」にする
  3) match <さがす物.npz> <さがす先.npz> [番号,番号…]   さがす物の動画ごとに、近い動画を6本ずつ出す

- 目安：0.70 以上は、ほとんど同じ動画か、同じ作者の絵柄。0.60 台は半分くらいが別の動画。必ず目で見て決める。
- ゲーム画面だけの動画は、どれも似て見えるので当てにくい。アニメや、変わった画に強い。
"""
import os
import sys
import time
import urllib.request
from multiprocessing import Pool

os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
from PIL import Image

URL = 'https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main/onnx/vision_model_quantized.onnx'
CROP = {'src': (.22, .80), 'react': (.40, .98), 'jp': (.36, .80)}
MEAN = np.array([.48145466, .4578275, .40821073], np.float32)
STD = np.array([.26862954, .26130258, .27577711], np.float32)
BATCH = 16


def prep(path, crop):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    if w / h > .7:                                  # 横の画なら、真ん中のたて長だけにする
        n = int(round(h * 9 / 16))
        im = im.crop(((w - n) // 2, 0, (w - n) // 2 + n, h))
        w = im.width
    a, b = CROP[crop]
    im = im.crop((0, int(h * a), w, int(h * b))).resize((224, 224), Image.BICUBIC)
    return ((np.asarray(im, np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1)


def work(job):
    import onnxruntime as ort
    model, paths, crop = job
    so = ort.SessionOptions()
    so.intra_op_num_threads = 1
    s = ort.InferenceSession(model, so, providers=['CPUExecutionProvider'])
    name = s.get_inputs()[0].name
    x, n, batch = [], [], []

    def flush():
        if batch:
            x.append(s.run(None, {name: np.stack(batch)})[0].astype(np.float16))
            batch.clear()
    for p in paths:
        try:
            batch.append(prep(p, crop))
        except Exception:                           # こわれた画は飛ばす
            continue
        n.append(os.path.basename(p)[:-4])
        if len(batch) == BATCH:
            flush()
    flush()
    return (np.concatenate(x) if x else np.zeros((0, 512), np.float16)), n


def embed(folder, listing, out, crop):
    paths = [p.strip() for p in open(listing) if p.strip()]
    k = os.cpu_count() or 1
    t = time.time()
    with Pool(k) as pool:
        r = pool.map(work, [(folder + '/vis.onnx', paths[i::k], crop) for i in range(k)])
    np.savez(out, X=np.concatenate([a for a, _ in r]), N=np.array([n for _, b in r for n in b]))
    print(sum(len(b) for _, b in r), '/', len(paths), '枚 %.0f秒' % (time.time() - t))


def load(path):
    z = np.load(path)
    x = z['X'].astype(np.float32)
    return x / np.linalg.norm(x, axis=1, keepdims=True), np.array([str(n)[:11] for n in z['N']])


def match(query, base, ids=None, top=6):
    a, an = load(base)
    q, qn = load(query)
    mu = a.mean(0)                                  # どの画にも共通の成分を引くと、差が見えやすい
    a, q = a - mu, q - mu
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    for v in ids or sorted(set(qn)):
        if v not in qn:
            print(v, '画が無い')
            continue
        m = (q[qn == v] @ a.T).max(0)
        near = {}
        for j in np.argsort(-m):
            if an[j] != v:
                near.setdefault(an[j], float(m[j]))
            if len(near) >= top:
                break
        print(v, ' '.join('%s=%.2f' % x for x in near.items()))


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == 'model':
        os.makedirs(a[1], exist_ok=True)
        urllib.request.urlretrieve(URL, a[1] + '/vis.onnx')
        print(os.path.getsize(a[1] + '/vis.onnx'))
    elif len(a) == 5 and a[0] == 'embed' and a[4] in CROP:
        embed(*a[1:])
    elif len(a) in (3, 4) and a[0] == 'match':
        match(a[1], a[2], a[3].split(',') if len(a) == 4 else None)
    else:
        print(__doc__)
