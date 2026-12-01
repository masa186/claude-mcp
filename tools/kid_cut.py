"""キッズを泣かせる（making_this_kid_cry_2・15.03秒）の切り方と、字幕・ナレーションの秒（SRT）を出す。

    python3 tools/kid_cut.py <出力SRT>
    CUT_MODULE=kid_cut python3 tools/noads_sample.py <並べ直した元の動画> <ナレーションの wav> <作業フォルダ> <出力.mp4>

元の動画は、上（0〜398px）にドクタードーナツの顔、下（398〜1280px）にゲーム画面。
ゲーム画面の上に英語の字幕「Making This Kid Cry 💀」（444〜507px）。
見本では、ゲーム画面の512px から下を、上部タイトルの帯（0〜322px）の下に置き、顔は左上の小窓にした：
    ffmpeg -i <元> -filter_complex "[0:v]crop=720:768:0:512[g];[0:v]crop=440:378:180:20,scale=260:223[f];color=black:720x1280:d=15.03[bg];[bg][g]overlay=0:322[a];[a][f]overlay=0:322" -map 0:a -c:a copy <並べ直した元>

中身（元の秒）：
- 0.0〜0.9  空から落ちながら、メイスでキッズ（SenpaiPlayz）をねらう
- 1.2〜1.8  メイスで叩いて倒す。持ち物が飛び散る
- 2.0〜2.9  キッズの「No!」
- 2.1〜3.6  黄緑のシュルカーボックス。2.7秒に中身（ネザライトのツルハシ・幸運III・効率強化V…）。壊して持っていく
- **3.5〜12.5 キッズがずっと泣き叫ぶ（高い声 650〜770Hz）**
- 4.0〜6.6  シュルカーとボートを持って川へ
- 7.0〜13.6 ボートで川を進む
- 13.4〜14.7 ドクタードーナツ「Bro, that's worth so much money!」
- 14.9      黄緑のシュルカーに戻る（頭につながる）
"""
import sys

FIT_FIRST = False
ZOOM_FIRST = False
DUCK = True
FADE = 0.0
SHIFT_Y = 0      # 並べ直した元の動画で、ゲーム画面は322pxから置いてある

SEG = [(0.0, 15.03, 1.0, '切らない')]
FREEZE = 0.0

TOP = ('全財産を奪われたキッズ', '最後まで泣き止まない')

LINES = [
    # 「No!」（2.0秒）とナレーションが重ならないよう、2秒以内で言い切る。答え（奪われる）はすぐ来るので「N秒後」は入れない
    ('ナレーション', None, (0.0, 1.95), 'このキッズ、全財産を失います。'),
    # 赤は「編集者の声」（SMP）。画面を見れば分かる事は書かない
    ('見出し', (2.6, 3.9), None, '*中身：ネザライト一式*'),       # シュルカーの中身が見える所
    ('見出し', (4.4, 6.6), None, '*※BGMではありません*'),        # 泣き声がずっと続くのを、淡々とツッコむ
    ('見出し', (7.6, 12.4), None, '*全財産を乗せて出航*'),         # ボートで逃げる
    ('ドーナツ', (13.4, 15.03), None, 'おい、それ大金だぞ！'),
]
NARR_CHUNKS = [('このキッズ、', 0.40, 'white'), ('全財産を失います', 0.60, 'white')]
END = ''


def to_new(t):
    acc = 0.0
    for a, b, sp, _ in SEG:
        if a <= t <= b:
            return acc + (t - a) / sp
        acc += (b - a) / sp
    return None


def fmt(t):
    s = t % 60
    return '%02d:%02d:%02d,%03d' % (int(t // 3600), int(t % 3600 // 60), int(s), round((s - int(s)) * 1000))


if __name__ == '__main__':
    total = sum((b - a) / sp for a, b, sp, _ in SEG)
    print('長さ %.2f秒' % total)
    out = []
    for kind, orig, new, text in LINES:
        s, e = new if new else (to_new(orig[0]), to_new(orig[1]))
        out.append((s, e, kind, text))
    out.sort()
    with open(sys.argv[1], 'w', encoding='utf-8') as f:
        for i, (s, e, kind, text) in enumerate(out, 1):
            f.write('%d\n%s --> %s\n[%s] %s\n\n' % (i, fmt(s), fmt(e), kind, text))
    for s, e, kind, text in out:
        print('  %5.2f〜%5.2f  %-8s %s' % (s, e, kind, text))
