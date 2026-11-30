"""OG 壁紙の動画（Minecraft_OG_wallpaper_moment_this_time_with_shaders・14.2秒）の切り方と、字幕・ナレーションの秒（SRT）を出す。

    python3 tools/og_cut.py <出力SRT>
    CUT_MODULE=og_cut python3 tools/noads_sample.py <元の動画> <ナレーションの wav> <作業フォルダ> <出力.mp4>

中身（元の秒）：
- 0.0       夕焼けの金色の麦畑（シェーダー）。遠くに木が1本
- 0.8〜1.0  麦を刈った土の上にダイヤ鉱石を置く
- 1.25〜4.5 額縁を付けて、ダイヤのツルハシを飾る（鉱石に刺さったように見える）
- 4.75〜6.0 黄色い座布団を置く → 6.5 座る
- 6.75〜7.25 外から見る（座ったスティーブ）
- 7.5〜9.7  カメラが麦の中を低く進む
- 9.9〜12.3 **再現した画**：麦畑に座るスティーブ・鉱石・ツルハシ・夕日（10.08 に BGM の区切り）
- 12.5      暗転 → 12.7〜14.24 **元の公式の絵**（スティーブの顔が大きい。英語の字幕は消える）
話し声なし。BGM はほぼ全部が音楽（−14.1 LUFS）。英語の字幕は上から146〜228px。

先出し（画だけ・11/30 に使わないと決めた）：0〜0.6秒の画を元の13.0〜13.6秒（本物の絵）に差し替える。音は元のまま。
見本は、差し替えた元の動画を先に作ってから noads_sample.py に通した：
    ffmpeg -i <元の動画> -filter_complex "[0:v]trim=start=13.0:end=13.6,setpts=PTS-STARTPTS[a];[0:v]trim=start=0.6,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[v]" -map "[v]" -map 0:a -c:a copy <先出し版の元の動画>
"""
import sys

FIT_FIRST = False
ZOOM_FIRST = False
DUCK = True
FADE = 0.0
SHIFT_Y = 66    # ゲーム画面は256pxから。上部タイトルの帯（0〜322px）に隠れないよう下へずらす（英語の字幕は帯で隠れる）

SEG = [(0.0, 14.24, 1.0, '切らない：麦畑 → ダイヤ鉱石・ツルハシ・座布団 → 座る → 低い位置から再現の画 → 元の公式の絵')]
FREEZE = 0.0

# 「17年」はナレーションでなく上部に（ナレーションに入れると約0.8秒のびる）
# 2行目は、同じ懐かしさの古参（200万）「最後の場所で全員泣く」と、ベリティ・犬の「最後の1秒で〜」の型
TOP = ('17年前の伝説の壁紙', '最後の1秒で全員泣く')

LINES = [
    # 「8秒後」→ 9.9秒に再現の画（頭から+1.9秒・ナレーション後から約−0.6秒。宝箱・ベリティと同じ合わせ方）
    ('ナレーション', None, (0.0, 2.5), '8秒後、この麦畑があの壁紙になります。'),
    # 赤は「編集者の声」（SMP）。画面を見れば分かる事は書かない
    # 最初の2.5秒（フック）はナレーションだけにする。赤はナレーションが終わってから
    ('見出し', (2.7, 4.6), None, '*ツルハシは刺すもの*'),
    ('見出し', (5.2, 6.4), None, '*座布団、必須*'),
    ('見出し', (7.6, 9.6), None, '*カメラマン、麦に突入*'),
    # 9.9〜12.5 再現の画は文字なし（見せ場を文字で隠さない）
    # 元の公式の絵。何の絵かは上部の「17年前の伝説の壁紙」で分かるので、説明ではなく気持ちの一言（上部の「全員泣く」を受ける）
    ('見出し', (12.9, 14.24), None, '*おかえり*'),
]
NARR_CHUNKS = [('8秒後、', 0.22, 'white'), ('この麦畑が', 0.32, 'white'), ('あの壁紙になります', 0.46, 'white')]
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
