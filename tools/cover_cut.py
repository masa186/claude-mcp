"""マイクラの公式アートをモブで再現（sherubhai・20.06秒・720×1280・60fps）の切り方と、字幕・ナレーションの秒（SRT）を出す。

    python3 tools/cover_cut.py <出力SRT>
    CUT_MODULE=cover_cut python3 tools/noads_sample.py <元の動画> <ナレーションの wav> <作業フォルダ> <出力.mp4>

元の動画は全画面のゲーム画面。上（60〜110px）に英語の字幕「Do You Remember ??」。
見本では、上部タイトルの帯（0〜322px）をそのまま上に重ねて、英語の字幕を隠す（上は空なので、隠れても困らない）。
BGM はアラビア語の歌（−12.1 LUFS）。話し声なし。

中身（元の秒）：
- 0.0〜1.0  草の丘と洞窟の入口だけ（何も起きない）
- 1.0〜4.5  洞窟の前にモブの模型を置いていく：スケルトン（1.1）→ ゾンビ（2.0〜2.8）→ クリーパー（3.0〜3.6）→ クモ（4.0〜4.5）
- 5.0〜10.0 丘の上に動物：ヒツジ・ブタ・オオカミ
- 9.5〜11.0 スティーブとアレックス
- 10.5〜11.5 曲が一度止まる（無音・11.0秒）
- **11.4〜13.9 カメラが引いて、全員そろった並びが見える（再現の完成）**
- 14.2〜14.7 ぼかしと白い光で切り替わる
- **14.85〜20.0 本物の公式アート**（上に MINECRAFT のロゴ）
"""
import sys

FIT_FIRST = False
ZOOM_FIRST = False
DUCK = True
FADE = 0.0
SHIFT_Y = 150    # 本物の絵の MINECRAFT のロゴ（元の170〜340px）が帯に隠れないよう、150px 下げる（ロゴは320〜490px に来る）
HEAD_Y = 600     # 赤文字は、左上のドーナツの小窓（322〜546px）の下に置く

# 頭の2.4秒（何もない丘・スケルトンを置く所）と、本物の絵の後ろ3.6秒を切る。途中では切らない
# 最後はドーナツの声「I miss those days」が口の動きの最後まで入るよう、0.2秒のばして元の16.6秒まで（12/4）
SEG = [(2.4, 16.6, 1.0, 'ゾンビとスケルトンから始める → モブと動物を置く → 9.0秒にカメラが引いて再現が完成 → 12.45秒から本物の絵（約1.7秒）')]
FREEZE = 0.0

TOP = ('マイクラ勢なら絶対知ってる絵', '最後の1秒で全員泣く')

LINES = [
    # 「7秒後」→ 9.0秒に再現が完成（頭から+2.0秒。宝箱・ベリティ・OG・スペック格差と同じ合わせ方）
    ('ナレーション', None, (0.0, 2.6), '7秒後、このモブたちがあの絵になります。'),
    # 赤は「編集者の声」（SMP）。何も話さない所は1枚を長く出す
    ('見出し', (5.4, 10.0), None, '*撮影準備中*'),               # 動物を置いていく所。何かの絵を作っていると伝える
    # 「*この並び、まさか…*」（9.3〜11.6秒）は、ドーナツの本物の声「Wait, why do I know all of these?」（8.6〜10.1秒）と
    # 同じ事を言うので外した（12/3）。ドーナツを入れない時は戻す
    # ('見出し', (11.7, 14.0), None, '*この並び、まさか…*'),
    # 最後の一言（問いかけ）。本物の絵がはっきりする14.85秒から。ロゴ（〜490px）と人物（550px〜）の間に1行で置き、絵を隠さない
    ('見出し', (14.9, 16.6), None, 'この絵、覚えてた？', 522),
]
NARR_CHUNKS = [('7秒後、', 0.25, 'white'), ('このモブたちが', 0.40, 'white'), ('あの絵になります', 0.35, 'white')]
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
    for row in LINES:
        kind, orig, new, text = row[:4]
        s, e = new if new else (to_new(orig[0]), to_new(orig[1]))
        out.append((s, e, kind, text))
    out.sort()
    with open(sys.argv[1], 'w', encoding='utf-8') as f:
        for i, (s, e, kind, text) in enumerate(out, 1):
            f.write('%d\n%s --> %s\n[%s] %s\n\n' % (i, fmt(s), fmt(e), kind, text))
    for s, e, kind, text in out:
        print('  %5.2f〜%5.2f  %-8s %s' % (s, e, kind, text.replace('\n', '／')))
