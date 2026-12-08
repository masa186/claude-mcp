"""first1s_watch.py の読み（最初の3秒）を、12/6 の再生と照らす（12/8）。

    python3 tools/first1s_agg.py <first1s.json>

- 100万回を超えた割合・中央値・相対（SMP は前後15本、ドリームは前後7本の中央値との倍率。hook_3ch_1206.py と同じ）
- ドリーム58本は、本物のコマで私が決めた tools/first1s_dream_gt.json と、Gemini の読みの合い方も出す
"""
import sys, json, statistics as st, collections

reads = json.load(open(sys.argv[1]))
fresh = json.load(open('tools/million_3ch_1206.json'))
gt = json.load(open('tools/first1s_dream_gt.json')); gt.pop('_how', None)


def add_rel(rows, half):
    rows.sort(key=lambda r: r['at'])
    vs = [r['views'] for r in rows]
    for i, r in enumerate(rows):
        nb = vs[max(0, i - half):i] + vs[i + 1:i + 1 + half]
        r['rel'] = r['views'] / st.median(nb)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def tf(x):
    return x is True or (isinstance(x, str) and x.lower() == 'true')


chans = {}
for ch, key, half in [('SMP', 'SMPクリップ', 15), ('ドリーム', 'ドリームクリップ', 7)]:
    rows = [dict(id=v['id'], at=v['at'], views=v['views'], title=v['title']) for v in fresh[key]['vs']
            if v['sec'] <= 180 and v['at'] <= '2026-11-22']
    add_rel(rows, half)
    for r in rows:
        o = reads.get(r['id'])
        if not o:
            continue
        vt, wt = num(o.get('odd_visual_t')), num(o.get('odd_word_t'))
        r.update(o=o, A=tf(o.get('odd_visual_t0')), B=vt is not None and vt <= 1.0,
                 C=wt is not None and wt <= 1.0, vt=vt, wt=wt)
    chans[ch] = [r for r in rows if 'o' in r]
    print('%s：読めた %d/%d本' % (ch, len(chans[ch]), len(rows)))


def line(label, g):
    if not g:
        return
    h = sum(r['views'] >= 1e6 for r in g)
    print('| %s | %d | %d（%d%%） | %d万 | %.2f |' % (label, len(g), h, round(100 * h / len(g)),
                                                  st.median(r['views'] for r in g) // 10000, st.median(r['rel'] for r in g)))


def table(title, rows):
    print('\n## %s（%d本）' % (title, len(rows)))
    print('| 最初の1秒 | 本数 | 100万回超え | 中央値 | 相対 |')
    print('|---|---|---|---|---|')
    line('全部', rows)
    line('0秒の画が変', [r for r in rows if r['A']])
    line('0秒は普通、1秒までに画が変', [r for r in rows if not r['A'] and r['B']])
    line('画は1秒まで普通、言葉で変', [r for r in rows if not r['B'] and not r['A'] and r['C']])
    line('1秒まで画も言葉も普通', [r for r in rows if not r['B'] and not r['A'] and not r['C']])
    print('|  |  |  |  |  |')
    line('0秒に主役が映る', [r for r in rows if tf(r['o'].get('subject_t0'))])
    line('0秒に主役がいない', [r for r in rows if not tf(r['o'].get('subject_t0'))])
    for s in ['大', '中', '小']:
        line('0秒の主役：' + s, [r for r in rows if str(r['o'].get('subject_size_t0', '')).startswith(s)])
    line('0秒の主役：小・いない', [r for r in rows if str(r['o'].get('subject_size_t0', '')).startswith('小')
                             or not tf(r['o'].get('subject_t0'))])
    line('0〜1秒に先出し', [r for r in rows if tf(r['o'].get('preview'))])
    line('0〜1秒に人の顔', [r for r in rows if tf(r['o'].get('face'))])
    line('0〜1秒に顔なし', [r for r in rows if not tf(r['o'].get('face'))])
    for m in ['止まっている', 'ゆっくり', '速い']:
        line('動き：' + m, [r for r in rows if r['o'].get('motion') == m])
    print('|  |  |  |  |  |')
    kinds = collections.Counter(r['o'].get('odd_kind') for r in rows if r['A'] or r['B'])
    for k, n in kinds.most_common():
        line('画の変な所：%s' % k, [r for r in rows if (r['A'] or r['B']) and r['o'].get('odd_kind') == k])


for ch, rows in chans.items():
    if rows:
        table(ch, rows)
# 強いモデル（lite でない）だけ
strong = [r for r in chans.get('SMP', []) if 'lite' not in str(r['o'].get('_model'))]
if strong:
    table('SMP・強いモデルだけ', strong)

# ドリーム：本物のコマ（私）と Gemini の合い方
dr = {r['id']: r for r in chans.get('ドリーム', [])}
both = [k for k in gt if k in dr]
if both:
    print('\n## ドリーム：本物のコマ（私）と Gemini の合い方（%d本）' % len(both))
    a = collections.Counter((gt[k][0] == 'Y', dr[k]['A']) for k in both)
    b = collections.Counter((gt[k][1] == 'Y', dr[k]['A'] or dr[k]['B']) for k in both)
    print('0秒の画が変：私Y・G○ %d／私Y・G× %d／私W・N・G○ %d／私W・N・G× %d　一致 %d%%' % (
        a[(True, True)], a[(True, False)], a[(False, True)], a[(False, False)],
        round(100 * (a[(True, True)] + a[(False, False)]) / len(both))))
    print('1秒までに画が変：私Y・G○ %d／私Y・G× %d／私N・G○ %d／私N・G× %d　一致 %d%%' % (
        b[(True, True)], b[(True, False)], b[(False, True)], b[(False, False)],
        round(100 * (b[(True, True)] + b[(False, False)]) / len(both))))
    for k in both:
        if (gt[k][0] == 'Y') != dr[k]['A']:
            print('  ずれ %s 私=%s G=%s %d万 | 私:%s | G:%s' % (k, gt[k][0], dr[k]['A'], dr[k]['views'] // 10000,
                                                         gt[k][2][:26], str(dr[k]['o'].get('odd_visual_t0_what'))[:40]))

# SMP：100万回超えと超えなかった動画の、0秒の画の例
smp = chans.get('SMP', [])
if smp:
    print('\n## SMP：再生の上位15本の最初の1秒')
    for r in sorted(smp, key=lambda r: -r['views'])[:15]:
        o = r['o']
        print('- %d万 %s｜0秒の画が変=%s（%s）｜画 %s秒・言葉 %s秒｜0秒：%s' % (
            r['views'] // 10000, r['title'][:18], r['A'], str(o.get('odd_visual_t0_what'))[:24], r['vt'], r['wt'],
            str(o.get('f00'))[:44]))
