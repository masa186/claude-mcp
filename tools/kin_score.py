#!/usr/bin/env python3
"""草と菌糸のスコア板（ASS 字幕）を作る。型（score_head.txt・score_kata.txt）に、0.1秒ごとの数（kazu.txt）を入れるだけ。

使い方: python3 tools/kin_score.py docs/kin score.ass
数の列は「0.1秒の番号:草,菌糸」。草の数字は左から、菌糸の数字は右から並べ、下の帯は 4,290マスの中の割合。
"""
import sys

d, out = sys.argv[1:3]
rd = lambda f: open('%s/%s' % (d, f), encoding='utf-8').read()
K, T = rd('score_kata.txt').split('\n'), [tuple(map(int, x.replace(':', ',').split(','))) for x in rd('kazu.txt').split()]
ts = lambda n: '0:00:%02d.%d0' % (n // 10, n % 10)
E = []
for i, t in enumerate(T):
    a, b = ts(t[0]), ts(T[i + 1][0]) if i + 1 < len(T) else '0:00:25.35'
    put = lambda k, x, **w: E.append(K[k].replace('AT', a).replace('BT', b).replace('PX', str(x)).replace('CC', w.get('c', '')).replace('WD', str(w.get('w', ''))))
    for j in (1, 2):
        q, w = str(t[j]), t[j] * 1268 // 4290
        for n, ch in enumerate(q):
            put(int(ch), 986 + n * 112 if j == 1 else 1896 - (len(q) - n) * 112, c='00E6FF' if j == 2 and t[0] >= 221 else 'FFFFFF')
        if w:
            put(9 + j, 2116 - w, w=w)
open(out, 'w', newline='\n').write(rd('score_head.txt') + '\n'.join(E) + '\n')
