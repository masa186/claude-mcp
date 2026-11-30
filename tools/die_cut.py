"""dieofdeath（POV : You And Eggchan Have Diffrent PC・19.05秒）の切り方と、字幕・ナレーションの秒（SRT）を出す。

    python3 tools/die_cut.py <出力SRT>
    CUT_MODULE=die_cut python3 tools/noads_sample.py <元の動画> <ナレーションの wav> <作業フォルダ> <出力.mp4>

中身（元の秒）：
- 0.0〜3.07  普通の画質。足場の塔に向かって歩く（Eggchan が左に）
- 3.07       元の動画の画面の切り替わり。塔の上の Eggchan → 湖にかかった竹の橋を見下ろす
- 3.7〜8.3   普通の画質の湖と竹の橋
- **8.3〜8.6  影MOD（シェーダー）がつき、本物のような湖・雲・山に変わる**
- 8.6〜13.65 きれいな画。10.1秒から竹のいかだの上の Eggchan
- **13.70    友達（Eggchan）側の画面に切り替わる。描画距離が極端に短く、水も平ら**
- 13.7〜19.05 曲が高く、割れた音になる（−0.8 LUFS。前半は −15.7 LUFS）。18.48 に「Bye-bye」
話し声なし。英語の字幕は上から194〜270px、ゲーム画面は280〜999px。
"""
import sys

FIT_FIRST = False
ZOOM_FIRST = False
DUCK = True
FADE = 0.0
SHIFT_Y = 42    # ゲーム画面は280pxから。上部タイトルの帯（0〜322px）の下に出し、英語の字幕は帯で隠す

# 頭の3.07秒（塔に向かって歩くだけ）を切る。3.07秒は元の動画の画面の切り替わりなので、切れ目が目立たない
SEG = [(3.07, 19.05, 1.0, '頭3.07秒を切る：竹の橋 → 影MODで本物のような湖（5.2〜5.5秒）→ 友達の画面（10.63秒）')]
FREEZE = 0.0

TOP = ('スペックが違う友達と', '最後の5秒で格差')

LINES = [
    # 「3秒後」→ 5.2〜5.5秒に影MODがつく（頭から+2.2秒。宝箱・ベリティ・OG と同じ合わせ方）
    # 比べる片方（高スペPC）をはっきり言う（SMP の比べる動画の型）。上部の「スペックが違う友達と」で、もう片方（友達）が分かる
    ('ナレーション', None, (0.0, 2.5), '3秒後、高スペPCだと本物になります。'),
    # 赤は「編集者の声」（SMP）。画面を見れば分かる事は書かない
    ('見出し', (5.77, 8.07), None, '*グラボ、本気出す*'),          # 影MODがつく直前
    # 5.5〜7.2（新しい秒）はきれいな画を文字なしで見せる
    ('見出し', (10.27, 13.47), None, '*※マイクラです*'),
    ('見出し', (13.75, 15.9), None, '*一方そのころ友達は*'),       # 友達の画面に切り替わった直後
    ('見出し', (16.07, 19.05), None, '*音までロースペ*'),          # 曲が割れた音になるのを笑いにする
]
NARR_CHUNKS = [('3秒後、', 0.25, 'white'), ('高スペPCだと', 0.35, 'white'), ('本物になります', 0.40, 'white')]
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
