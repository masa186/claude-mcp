"""3チャンネルの「頭の作り」（冒頭ナレーション・上部タイトル・投稿タイトル）を、12/6 の再生で100万回と照らす。

    python3 tools/hook_3ch_1206.py

材料
- SMP：tools/tn_smp299.json（ユーザー提供 CSV のナレーション全文・上部タイトル。2025/10〜2026/10 の299本）
- ドリーム：tools/tn_dream58.json（ナレーションの声・上部タイトル・赤の種類・投稿タイトルの型）
- みんくら：tools/million_reads_1206.json（Gemini が最後まで見た読み。上部タイトル・0〜2秒の声）
- 再生：tools/million_3ch_1206.json（12/6 8時に取り直した）

11/25 の title_narration_3ch.md は「相対再生」（前後の動画との倍率）で見ていた。ここは、100万回を超えたか（と中央値）で見る。
チャンネルが育った時期の差を消すため、SMP は前後15本・ほかは前後7本の中央値と比べた倍率（相対）も出す。
"""
import json, re, statistics as st, datetime as dt, collections

REF = dt.datetime(2026, 12, 5, 23, 0)
fresh = json.load(open('tools/million_3ch_1206.json'))


def settled(at, days):
    return (REF - dt.datetime.fromisoformat(at[:19])).days >= days


def add_rel(rows, half):
    rows.sort(key=lambda r: r['at'])
    vs = [r['views'] for r in rows]
    for i, r in enumerate(rows):
        nb = vs[max(0, i - half):i] + vs[i + 1:i + 1 + half]
        r['rel'] = r['views'] / st.median(nb)


def table(name, rows, feats):
    base = sum(r['views'] >= 1e6 for r in rows)
    print('\n### %s（%d本・100万回超え %d本 %d%%・中央値 %d万）' % (
        name, len(rows), base, round(100 * base / len(rows)), st.median(r['views'] for r in rows) // 10000))
    print('| 書き方 | 本数 | 100万回超え | 割合 | 中央値 | 相対 | 例（再生の多い順） |')
    print('|---|---|---|---|---|---|---|')
    for label, f in feats:
        g = [r for r in rows if f(r)]
        if not g:
            continue
        h = sum(r['views'] >= 1e6 for r in g)
        ex = '・'.join('%s %d万' % (r['ex'][:22], r['views'] // 10000) for r in sorted(g, key=lambda r: -r['views'])[:3])
        print('| %s | %d | %d | %d%% | %d万 | %.2f | %s |' % (
            label, len(g), h, round(100 * h / len(g)), st.median(r['views'] for r in g) // 10000,
            st.median(r['rel'] for r in g), ex))


# ---------- SMP ----------
fv = {v['id']: v for v in fresh['SMPクリップ']['vs']}
smp = []
for x in json.load(open('tools/tn_smp299.json')):
    v = fv[x['id']]
    smp.append(dict(at=v['at'], views=v['views'], n=x.get('narration') or '', top=x.get('top') or '',
                    title=v['title'], end=x.get('end', ''), ex=''))
add_rel(smp, 15)
smp = [r for r in smp if settled(r['at'], 7)]
NAME = r'ドクタードーナツ|ドーナツ|DrDonut'
for r in smp:
    r['ex'] = r['n']
table('SMP 冒頭ナレーション', smp, [
    ('「〜ですが」「〜なんですが」で文を切る', lambda r: r['end'] == 'ですが止め'),
    ('ひねりの予告（ですが・しかし・数秒後・見せかけ）', lambda r: re.search(r'ですが|しかし|数秒後|見せかけ|かと思いきや', r['n'])),
    ('「N秒後」「数秒後」', lambda r: re.search(r'\d+秒後|数秒後', r['n'])),
    ('「この〜」で始まる', lambda r: r['n'].startswith('この')),
    ('「〜がこちら」', lambda r: r['end'] == 'こちら'),
    ('断定「〜です」', lambda r: r['end'] == 'です(断定)'),
    ('「〜します」（予告・今）', lambda r: r['end'] == 'ます(予告・現在)'),
    ('結果「〜でした」', lambda r: r['end'] == '過去・結果'),
    ('紹介「〜する（人物）」', lambda r: r['end'] == '体言(人物)'),
    ('「〜を見るドクタードーナツ」', lambda r: re.search(r'見る(' + NAME + ')', r['n'])),
    ('ドクタードーナツの名前あり', lambda r: re.search(NAME, r['n'])),
    ('名前なし', lambda r: not re.search(NAME, r['n'])),
    ('20字まで', lambda r: len(r['n']) <= 20),
    ('21〜35字', lambda r: 20 < len(r['n']) <= 35),
    ('36字以上', lambda r: len(r['n']) > 35),
])
for r in smp:
    r['ex'] = r['top']
table('SMP 上部タイトル', smp, [
    ('「？」', lambda r: re.search(r'？|\?', r['top'])),
    ('「かと思ったら..」「..」「…」で止める', lambda r: re.search(r'かと思ったら|\.\.|…', r['top'])),
    ('「〜たら」「〜すると」で止める', lambda r: re.search(r'たら[？\?…\.]*$|すると[？\?…\.]*$', r['top'])),
    ('数字', lambda r: re.search(r'\d', r['top'])),
    ('名前（ドーナツ・ドリーム）', lambda r: re.search(NAME + r'|ドリーム|Dream', r['top'])),
    ('名前なし', lambda r: not re.search(NAME + r'|ドリーム|Dream', r['top'])),
    ('「最後」', lambda r: '最後' in r['top']),
])
for r in smp:
    r['ex'] = r['title']
table('SMP 投稿タイトル', smp, [
    ('1〜8字', lambda r: len(r['title']) <= 8),
    ('9〜15字', lambda r: 8 < len(r['title']) <= 15),
    ('16字以上', lambda r: len(r['title']) > 15),
    ('「？」', lambda r: re.search(r'？|\?', r['title'])),
    ('名前（ドーナツ）', lambda r: re.search(NAME, r['title'])),
    ('「…」「..」で終わる', lambda r: re.search(r'(…|\.\.)$', r['title'])),
])

# ---------- ドリーム ----------
fd = {re.split(r'\s*#', v['title'])[0].strip(): v for v in fresh['ドリームクリップ']['vs']}
dream = []
for x in json.load(open('tools/tn_dream58.json')):
    v = fd.get(x['title'].strip())
    if not v:
        print('見つからない', x['title']); continue
    dream.append(dict(at=v['at'], views=v['views'], n=x['voice'], top='／'.join(x['top_lines']), red=x.get('redtype', ''),
                      ptype=x.get('ptype', ''), title=x['title'], ex=''))
add_rel(dream, 7)
dream = [r for r in dream if settled(r['at'], 7)]
for r in dream:
    r['ex'] = r['n']
table('ドリーム 冒頭ナレーション', dream, [
    ('禁止「〜してはいけません」', lambda r: re.search(r'てはいけ|ちゃいけ', r['n'])),
    ('結果「〜しました」', lambda r: re.search(r'ました[。…\.]*$', r['n'])),
    ('「〜すると、こうなります」', lambda r: 'こうなり' in r['n']),
    ('予告「〜ことになります／数秒後」', lambda r: re.search(r'ことに|数秒後|\d+秒後', r['n'])),
    ('「〜ですが」でつなぐ', lambda r: 'ですが' in r['n']),
    ('主語「この〜は／彼は」', lambda r: re.match(r'(この|彼)', r['n'])),
    ('18字まで', lambda r: len(re.sub(r'［.*?］|[、。…\s]', '', r['n'])) <= 18),
    ('19字以上', lambda r: len(re.sub(r'［.*?］|[、。…\s]', '', r['n'])) > 18),
])
for r in dream:
    r['ex'] = r['top']
table('ドリーム 上部タイトル', dream, [
    ('2行', lambda r: '／' in r['top']),
    ('1行', lambda r: '／' not in r['top']),
    ('赤：数字・対決', lambda r: r['red'] == '数字・対決'),
    ('赤：ネタ・名台詞', lambda r: r['red'] == 'ネタ・名台詞'),
    ('赤：末路・報い', lambda r: r['red'] == '末路・報い'),
    ('赤：状態・評価', lambda r: r['red'] == '状態・評価'),
    ('名前（Grox・Dream など）', lambda r: re.search(r'Grox|グロックス|Dream|ドリーム|ジョージ|悟空', r['top'])),
])
for r in dream:
    r['ex'] = r['title']
table('ドリーム 投稿タイトル', dream, [
    ('感想・コメントの文', lambda r: r['ptype'].startswith('感想')),
    ('内容の説明', lambda r: r['ptype'] == '内容の説明'),
    ('一言ツッコミ', lambda r: r['ptype'] == '一言ツッコミ'),
    ('問いかけ', lambda r: r['ptype'].startswith('視聴者')),
    ('「。」で終わる', lambda r: r['title'].rstrip().endswith('。')),
])

# ---------- みんくら ----------
reads = json.load(open('tools/million_reads_1206.json'))
mk = []
for vid, o in reads.items():
    m = o.get('_meta', {})
    if m.get('ch') != 'みんくらクリップ':
        continue
    mk.append(dict(at=m['at'], views=m['views'], n=str(o.get('first2s_voice', '')), top=str(o.get('top_title', '')),
                   title=m['title'], sec=m.get('sec', 0), ex=''))
add_rel(mk, 7)
mk = [r for r in mk if settled(r['at'], 5)]
for r in mk:
    r['ex'] = r['n']
table('みんくら 冒頭ナレーション（0〜2秒の声。Gemini の読み）', mk, [
    ('「N秒後」「数秒後」', lambda r: re.search(r'\d+秒後|数秒後', r['n'])),
    ('「この〜」で始まる', lambda r: r['n'].startswith('この')),
    ('起きることを言い切る（〜ます。過去形でない）', lambda r: re.search(r'ます[。…\.]*$', r['n']) and not re.search(r'ました', r['n'])),
    ('「？」で問う', lambda r: re.search(r'？|\?', r['n'])),
    ('結果「〜でした／〜した結果」', lambda r: re.search(r'でした|した結果', r['n'])),
    ('名前（ドーナツ・ドリーム・ベリティ）', lambda r: re.search(NAME + r'|ドリーム|ベリティ|verity|Verity|ドクター', r['n'])),
    ('名前なし', lambda r: not re.search(NAME + r'|ドリーム|ベリティ|verity|Verity|ドクター', r['n'])),
])
for r in mk:
    r['ex'] = r['top']
    r['l2'] = r['top'].split('／')[1] if '／' in r['top'] else ''
table('みんくら 上部タイトル（Gemini の読み）', mk, [
    ('2行', lambda r: '／' in r['top']),
    ('1行', lambda r: '／' not in r['top']),
    ('2行目が「最後の〜」', lambda r: r['l2'].startswith('最後')),
    ('2行目が「〜瞬間」「〜たら」「〜すると」（答えの手前で止める）', lambda r: re.search(r'瞬間|たら|すると', r['l2'])),
    ('「？」', lambda r: re.search(r'？|\?', r['top'])),
    ('「…」「...」', lambda r: re.search(r'…|\.\.\.', r['top'])),
    ('「結果」「末路」', lambda r: re.search(r'結果|末路', r['top'])),
    ('名前', lambda r: re.search(NAME + r'|ドリーム|Dream|ベリティ|Verity|verity|Grox|Marlow', r['top'])),
])
for r in mk:
    r['ex'] = r['title']
table('みんくら 投稿タイトル', mk, [
    ('9字まで', lambda r: len(r['title']) <= 9),
    ('10〜14字', lambda r: 9 < len(r['title']) <= 14),
    ('15〜19字', lambda r: 14 < len(r['title']) <= 19),
    ('20字以上', lambda r: len(r['title']) > 19),
    ('「マイクラ」入り', lambda r: 'マイクラ' in r['title']),
    ('「マイクラ」で始まる', lambda r: r['title'].startswith('マイクラ')),
    ('「…」で終わる', lambda r: re.search(r'(…|\.\.\.)$', r['title'])),
    ('「すぎる」「すぎ」', lambda r: 'すぎ' in r['title']),
    ('「？」', lambda r: re.search(r'？|\?', r['title'])),
    ('「結果」「末路」', lambda r: re.search(r'結果|末路', r['title'])),
    ('「ｗ」「w」', lambda r: re.search(r'[ｗw]$|[ｗw]】|ｗ', r['title'])),
    ('名前', lambda r: re.search(NAME + r'|ドリーム|Dream|ベリティ|Verity|verity|Grox|Marlow|drdonut', r['title'])),
    ('「〜たら…」「〜たら？」', lambda r: re.search(r'たら[…？\?\.]', r['title'])),
])
# 時期で分ける（分析を元に作った 11/8 以降と、その前）
late = [r for r in mk if r['at'] >= '2026-11-08']
early = [r for r in mk if r['at'] < '2026-11-08']
for nm, g in (('11/8より前', early), ('11/8から', late)):
    print('\n%s：%d本・100万回超え %d本' % (nm, len(g), sum(r['views'] >= 1e6 for r in g)))
