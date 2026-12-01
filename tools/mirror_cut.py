"""無限の鏡（Minecraft_infinite_Mirror・45.13秒）の切り方と、字幕・ナレーションの秒（SRT）を出す。

    python3 tools/mirror_cut.py <出力SRT>
    CUT_MODULE=mirror_cut python3 tools/noads_sample.py <並べ直した元の動画> <ナレーションの wav> <作業フォルダ> <出力.mp4>

元の動画は、上（0〜413px）にドクタードーナツの顔、英語の字幕「Minecraft Infinite Mirror」（415〜462px）、
下（466〜1280px）にゲーム画面。BGM は最初から最後まで流れている。
見本では、ゲーム画面の470px から下を、上部タイトルの帯（0〜322px）の下に置き、顔は左上の小窓にした：
    ffmpeg -i <元> -filter_complex "[0:v]crop=720:810:0:470[g];[0:v]crop=440:378:140:30,scale=260:223[f];color=black:720x1280:d=45.13:r=30[bg];[bg][g]overlay=0:322:shortest=1[a];[a][f]overlay=0:322" -map 0:a -c:a copy <並べ直した元>

中身（元の秒）：
- 0.0〜3.0   草の上のガラスの箱。ドーナツ「What is that? Is that a mirror?」
- 3.5〜9.0   箱の中にエメラルド・ダイヤ・ラピスのブロックを置くと、まわりに映る。「Oh, that is a mirror. Wait, that's cool.」
- 9.0〜19.5  青いブロックが何個も映る。「How does he do this?」「Whoa. Wait a second.」
- 19.5〜24.2 上から見たガラスの箱（中に青いブロック）。22.7〜24.2「Okay, just go inside, bro.」
- **24.4      箱の中に入る：青いブロックがどこまでも続く**
- 26.9〜31.5 「Oh my. Yo, just look around. I want to see it.」「Oh, wait. No, that was better.」
- 33.0〜35.0 ブロックを外して真っ暗。33.7〜35.3「No, put it back. What are you doing?」
- **35.2〜44.6 光るダイヤ・ラピス・エメラルドで、水色・紫に光りながらどこまでも続く**。「Oh, yeah.」「Oh, yeah, baby.」（38.6〜39.6）「Nice.」（44.2）
  - 39.0〜42.2 紫・青（ブロックを持ちかえる所。40.8秒は紫の面だけ）
  - **42.3〜44.3 エメラルドで緑と白に光る（一番色が多い）**
  - 44.35〜45.1 黒い四角が広がって真っ暗になる。BGM も44.95秒から小さくなる
BGM は 112拍/分（1拍0.53秒）。40.089秒と42.214秒が拍の頭で、ちょうど4拍（1小節）。和音もよく似ている
"""
import sys

FIT_FIRST = False
ZOOM_FIRST = False
DUCK = True
FADE = 0.005     # つなぎ目のプツッという音を防ぐだけ（5ms。拍の頭の直前なので聞こえない）
SHIFT_Y = 0      # 並べ直した元の動画で、ゲーム画面は322pxから置いてある
HEAD_Y = 640     # 赤文字は、顔の小窓（322〜545px）の下に置く。水色の字幕（900px）と同時に出ても重ならない

# 頭の20.2秒を切る。緑に光る所は見せる（ユーザーの指摘）。
# 紫の持ちかえ（40.065〜42.199）だけを、BGM の拍の頭の直前で1小節（4拍）切る。真っ暗になる前（44.6秒）で終わる
# 切る秒は映像のコマ（1/30秒）の境目に合わせる。合わないと、映像と音の長さの差（約20ms）が無音になって音が途切れる
SEG = [(20.2, 40.065, 1.0, '箱を上から → 中に入る（4.2秒）→ 真っ暗 → 水色に光る（15.0秒）→ 紫・「Oh, yeah, baby.」'),
       (42.199, 44.599, 1.0, '緑に光る（19.87秒）→「Nice.」で終わる（黒い四角が広がる前）')]
FREEZE = 0.0

TOP = ('マイクラで作った無限の鏡', '最後の5秒で脳汁')

LINES = [
    # 「2秒後」→ 4.2秒に箱の中へ（頭から+2.2秒。宝箱・ベリティ・OG・スペック格差と同じ合わせ方）
    ('ナレーション', None, (0.0, 2.4), '2秒後、この箱の中が無限になります。'),
    ('ドーナツ', (22.7, 24.2), None, 'よし、中に入れ'),
    # 赤は「編集者の声」（SMP）。画面を見れば分かる事は書かない
    # 中に入った直後（新しい4.2〜5.0秒）は文字なしで見せる（SMP：見せ場で字幕を消す）。4.7秒は上のガラスが見えるので、5.0秒から
    # 「出口：不明」は、出口の話が動画のどこにも出てこないので伝わりにくい → ナレーションの「この箱」を使う（12/1）
    ('見出し', (25.2, 26.9), None, '*※さっきの箱の中です*'),
    ('ドーナツ', (26.9, 29.6), None, 'うわ…ちょっと見回してみて'),
    ('ドーナツ', (30.5, 31.6), None, 'あ、さっきの方がよかった'),
    ('見出し', (33.1, 35.1), None, '*※故障ではありません*'),     # 真っ暗になる所
    ('ドーナツ', (33.7, 35.3), None, '戻せって！何してんの？'),
    # 光り始め（新しい15.0〜18.4秒）と、緑に変わる所（19.9〜20.8秒）は文字なし
    ('ドーナツ', (38.6, 40.065), None, '最高すぎる'),
    # 最後に1枚目をもう一度出して落とす（SMP：同じ見出しを繰り返す／Dream：最後の一言）。ループで頭の箱に戻り、また中へ入る
    ('見出し', (43.1, 44.599), None, '*※まだ箱の中です*'),
    ('ドーナツ', (44.1, 44.599), None, 'ナイス'),
]
NARR_CHUNKS = [('2秒後、', 0.25, 'white'), ('この箱の中が', 0.35, 'white'), ('無限になります', 0.40, 'white')]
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
