#!/usr/bin/env python3
"""テクノブレードの早建て：編集の土台（1440×2560・60コマ・字は無し・24.20秒）を作る。

本編＝Voidlay「Pov SpeedBuilding Technoblade」。頭の1.2秒（顔の色が変わるだけの所）だけ切る。中は切らない・速さも大きさも変えない。
顔＝DrDonut Clips「minecrafts fastest speedrunner」の 17.35〜31.30秒（1度も切れていない所）。
      本人がだまって見ている 22.30〜27.28秒を、とばずに「行って・戻って・行く」でのばす。
声＝ドーナツ本人の英語を2つ。頭の「What the heck…」は、めたんの声の下で小さく残す（口パクにしない）。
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
F0, S1, B0, B1, L0 = 17.35, 4.95, 22.30, 27.28, 20.25
A0 = 1035                                            # 読み込む始めのコマ（17.25秒）
SR = 48000


def src(t):
    """この動画の t 秒に、ドーナツの動画の何秒を出すか"""
    if t < S1:
        return F0 + t
    if t >= L0:
        return B1 + t - L0
    u, d = (t - S1) / (L0 - S1) * 3, B1 - B0
    return B0 + u * d if u < 1 else B1 - (u - 1) * d if u < 2 else B0 + (u - 2) * d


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
    a, b = 10 ** (-15 / 20) / rms(21.35, 22.25), 10 ** (-15 / 20) / rms(27.35, 29.70)
    don = np.zeros(n)
    for s0, s1, t0, g in ((F0, 20.38, 0, .09 * a), (21.22, 22.32, 21.22 - F0, a), (B1, 29.77, L0, b)):
        x, k, i = m[int(s0 * SR):int(s1 * SR)].copy(), int(.03 * SR), int(t0 * SR)
        x[:k] *= np.linspace(0, 1, k)
        x[-k:] *= np.linspace(1, 0, k)
        don[i:i + len(x)] += x[:n - i] * g
    out = game + np.tanh(don / .8)[:, None] * .8
    out[-int(.08 * SR):] *= np.linspace(1, 0, int(.08 * SR))[:, None]
    out.astype(np.float32).tofile(path)


def main():
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', DON, '-vf', 'trim=start_frame=%d:end_frame=1890,crop=%d:%d:%d:%d' % (A0, FW, FH, FX, FY),
                        '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], capture_output=True, check=True).stdout
    size = FW * FH * 3 // 2
    ids = [int(round(src(k / FPS) * FPS)) - A0 for k in range(NF)]
    print('ワイプ：1コマの飛び 最大%d（1なら続き）・使った秒 %.2f〜%.2f' % (np.abs(np.diff(ids)).max(), (min(ids) + A0) / FPS, (max(ids) + A0) / FPS))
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
    for i in ids:
        p.stdin.write(r[i * size:(i + 1) * size])
    p.stdin.close()
    p.wait()


main()
