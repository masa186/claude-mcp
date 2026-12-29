#!/usr/bin/env python3
"""テクノブレードの早建て：編集の土台（1440×2560・60コマ・字は無し・24.20秒）を作る。

本編＝Voidlay「Pov SpeedBuilding Technoblade」。頭の1.2秒（顔の色が変わるだけの所）だけ切る。中は切らない・速さも大きさも変えない。
顔＝DrDonut Clips「minecrafts fastest speedrunner」の 20.42〜31.23秒（1度も切れていない所）。
      0〜3.95秒は、だまって見ている 20.45〜21.30秒を行ったり来たり（半分くらいの速さ）。4.0秒から「bro, that's not even real」。
      そのあとは、だまって見ている所を、とばずに行ったり来たり。20.25秒から「Man, this whole thing's not even real」→ 笑顔で終わる。
声＝ドーナツ本人の英語を2つ。声がある時は口が動き、口が動く時は声がある（tools/lip_sheet.py で全部の秒を見る）。
      12/29 の失敗：1回目は、ワイプが止まった1枚の画になっていて、持ち主に「腹話術なってる最後」と言われた。
      trim のあとに時間を付け直さなかったので、ffmpeg が始めの1コマを1,000枚あまり水増ししていた。
音＝本編のブロックとキーボードの音だけ（曲は元から無い）。声の間だけ下げて、なめらかに戻す。

使い方: <venv>/bin/python -I tools/techno_full.py <本編（1440×2560・60コマ）> <ドーナツの動画（720×1280・60コマ）> <出力.mp4>
"""
import subprocess
import sys

import numpy as np

SRC, DON, OUT = sys.argv[1:4]
FPS, HEAD, LAST = 60, 72, 1524                       # 72コマ＝1.2秒
NF = LAST - HEAD
LEN = NF / FPS
CY, CH, PY = 504, 1568, 546                          # ゲームの画（元の504〜2071行）を、546行から置く
WW, WH = 496, 330                                    # ワイプの大きさ（右のタイマーにかからない幅）
FX, FY, FW, FH = 176, 108, 420, 280
# (この動画の秒, ドーナツの動画の秒)。3.95秒から後は、ずっと元と同じ速さ。字の秒は1回目の土台と同じ
PATH = [(0, 20.85), (.85, 21.20), (2.35, 20.45), (3.6, 20.98), (3.95, 21.30), (9.70, 27.05), (13.275, 23.475), (16.275, 26.475), (17.86, 24.89),
        (20.25, 27.28), (24.2, 31.23)]
A0 = 1200                                            # 読み込む始めのコマ（20.00秒）
SR = 48000


def path():
    """1コマごとに、ドーナツの動画の何コマ目（小数）を出すか。向きが変わる所だけ、なめらかにする"""
    t = np.arange(NF) / FPS
    y = np.interp(t, *np.array(PATH).T)
    w = np.hanning(23)
    w /= w.sum()
    z = np.convolve(np.pad(y, 11, mode='edge'), w, 'valid')
    ok = ((t > .3) & (t < 3.7)) | ((t > 9) & (t < 19.5))
    return np.where(ok, z, y) * FPS - A0


def pcm(path, a, n, ch=2):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(r, np.float32).reshape(-1, ch)[int(round(a * SR)):][:n]
    return np.vstack([x, np.zeros((n - len(x), ch), np.float32)]).astype(np.float64)


def sound(path):
    n = int(round(LEN * SR))
    t = np.arange(n) / SR
    game = pcm(SRC, HEAD / FPS, n) * 10 ** (8 / 20)
    game *= np.interp(t, [0, 3.0, 3.4, 3.75, 3.95, 5.0, 5.4, 20.05, 20.25, 22.6, 23.0], [.5, .5, .8, .8, .45, .45, 1, 1, .45, .45, 1])[:, None]
    m = pcm(DON, 0, int(35.4 * SR), 1)[:, 0]
    f = np.fft.rfftfreq(len(m), 1 / SR)
    m = np.fft.irfft(np.fft.rfft(m) / (1 + (130 / np.maximum(f, 1)) ** 8), len(m))      # 後ろの低い曲だけ切る

    def rms(a, b):
        return np.sqrt((m[int(a * SR):int(b * SR)] ** 2).mean())
    don = np.zeros(n)
    for s0, s1, t0, r0, r1 in ((21.25, 22.36, 3.90, 21.35, 22.25), (27.28, 29.77, 20.25, 27.35, 29.70)):
        x, k, i = m[int(s0 * SR):int(s1 * SR)].copy(), int(.03 * SR), int(t0 * SR)
        x[:k] *= np.linspace(0, 1, k)
        x[-k:] *= np.linspace(1, 0, k)
        don[i:i + len(x)] = x * 10 ** (-15 / 20) / rms(r0, r1)
    out = game + np.tanh(don / .8)[:, None] * .8
    out[-int(.08 * SR):] *= np.linspace(1, 0, int(.08 * SR))[:, None]
    out.astype(np.float32).tofile(path)


def main():
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', DON, '-vf', 'trim=start_frame=%d:end_frame=1890,setpts=N,crop=%d:%d:%d:%d' % (A0, FW, FH, FX, FY),
                        '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], capture_output=True, check=True).stdout
    size = FW * FH * 3 // 2
    pos = path()
    fr = np.frombuffer(r, np.uint8).reshape(-1, size)
    assert len(fr) == 1890 - A0, '読んだコマの数がちがう %d' % len(fr)
    mv = np.abs(fr[1:, :FW * FH:7].astype(np.int16) - fr[:-1, :FW * FH:7]).mean(1)
    assert (mv > .05).mean() > .3, 'ワイプが止まっている'
    print('ワイプ：1コマの進み 最大%.2f（1くらいなら続き）・使った秒 %.2f〜%.2f' % (np.abs(np.diff(pos)).max(), (pos.min() + A0) / FPS, (pos.max() + A0) / FPS))
    sound(OUT + '.f32')
    # 時間はコマの番号で付け直す（mkv の丸めた時間のまま重ねると、3コマに1コマ、1つ前の画が出る）
    g = ('[0:v]trim=start_frame=%d:end_frame=%d,settb=1/60,setpts=N,crop=1440:%d:0:%d[g];[1:v]settb=1/60,setpts=N,scale=%d:%d:flags=lanczos[w];'
         'color=black:s=1440x2560:r=60,settb=1/60,setpts=N,format=yuv420p[c];[c][g]overlay=0:%d:shortest=1:format=yuv420[x];[x][w]overlay=0:%d:format=yuv420[v]'
         % (HEAD, LAST, CH, CY, WW, WH, PY, PY))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', '%dx%d' % (FW, FH), '-r', '60', '-i', '-',
                          '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', OUT + '.f32', '-filter_complex', g, '-map', '[v]', '-map', '2:a',
                          '-af', 'alimiter=limit=0.84:level=false', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p',
                          '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                          '-c:a', 'aac', '-b:a', '256k', '-frames:v', str(NF), '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    new = np.r_[0, np.nonzero(mv > .05)[0] + 1]      # 顔の画が変わるコマ（元は1秒に約30枚）
    for k, q in enumerate(pos):
        if k < 3.95 * FPS:                           # 遅い所は、前後の画を混ぜてカクつかせない
            j = np.searchsorted(new, q, 'right') - 1
            w = (q - new[j]) / (new[j + 1] - new[j])
            p.stdin.write((fr[new[j]] * (1 - w) + fr[new[j + 1]] * w + .5).astype(np.uint8).tobytes())
        else:
            p.stdin.write(fr[int(round(q))].tobytes())
    p.stdin.close()
    p.wait()


main()
