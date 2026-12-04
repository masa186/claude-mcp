"""恐怖の動画（Even the Creator felt Fear・頭7.0秒を切った27.82秒）に重ねる、ドクタードーナツの顔の小窓＋声を作る。

    python3 tools/fear_wipe.py <A.mp4> <B.mp4> <A_voc.wav> <B_voc.wav> <出力.mp4>

- A：this one actually scared him（DrDonut Reacts・720×1280・60fps）。顔カメラは 0〜402px（その下は元の怖い動画）
- B：we have to to help him escape（DrDonut Reacts・720×1280・30fps）。顔カメラは 0〜444px。すぐ下（445px〜）に
  青い字幕の箱があるので、36〜438px を切り出す
- A_voc / B_voc：声の分離（Kim_Vocal_2）の声のトラック。本人が話している所だけを入れ、ほかは無音
- 出力は 720×402・30fps・27.83秒。この動画の0秒に合わせて左上に重ねるだけで、口と声が合う
  （見本では 325×182 に縮めて、上部タイトルの帯のすぐ下（x0・y322）に置いた）

声は、その場面の本人の顔といっしょに使う（声だけ別の所から持ってこない）ので、口と声はもとから合っている。
"""
import subprocess
import sys

import numpy as np
import soundfile as sf

FPS = 30
TOTAL = 835 / FPS          # 27.833秒（この動画は27.82秒。最後の1コマは余り）
W, H = 720, 402

# （この動画の秒 始め, 終わり, 動画, 元の秒 始め, 切り出す y, 中身）。秒は 1/30 秒のコマにそろえてある
SEG = [
    (0.00, 4.70, 'A', 28.35, 0, 'こわばった顔で見つめる → 4.25秒から少し笑う（声は出していない）'),
    (4.70, 6.10, 'B', 37.5 + 1 / 30, 36, '「We need somebody to help him out.」（4.81〜5.93秒）'),
    (6.10, 26.80, 'A', 7.65, 0, '見つめる → 19.01〜24.35秒「I don\'t want to watch this.…Why am I genuinely getting scared?」→ こわばった顔'),
    (26.80, TOTAL, 'A', 4.95, 0, '正体（26.87秒）のあと、26.95秒に目を見開き、27.25秒に口を「O」に開けて息をのむ'),
]

# 入れる声（動画, 元の秒 始め, 終わり）。この動画の秒は、SEG のずれで決まる
VOICE = [
    ('B', 37.58, 38.86),   # We need somebody to help him out.（37.64〜38.76）。前の「…escape.」（〜37.52）は入れない
    ('A', 20.48, 25.95),   # I don't want to watch this.（20.56〜22.04）／I don't want to watch this anymore.（22.32〜23.68）／
                           # Why am I genuinely getting scared?（24.08〜25.90）
]
SR = 48000


def shift_of(src, t):
    """元の秒 t が、どの区間で、この動画の何秒になるか"""
    for s, e, v, o, _, _ in SEG:
        if v == src and o <= t <= o + (e - s):
            return t - o + s
    raise ValueError('%s %.2f は小窓に入っていない' % (src, t))


def build_audio(voc, path):
    out = np.zeros((int(round(TOTAL * SR)), 2))
    levels = []
    for src, a, b in VOICE:
        y, sr = sf.read(voc[src])
        y = y.mean(1) if y.ndim > 1 else y
        if sr != SR:
            import librosa
            y = librosa.resample(y, orig_sr=sr, target_sr=SR)
        part = y[int(a * SR):int(b * SR)].copy()
        # 話している所（20ミリ秒ごとに -35dB より大きい所）の大きさを、2本でそろえる
        fr = part[:len(part) // 960 * 960].reshape(-1, 960)
        rms = np.sqrt((fr ** 2).mean(1))
        voiced = rms[20 * np.log10(rms + 1e-9) > -35]
        levels.append(20 * np.log10(np.sqrt((voiced ** 2).mean())))
        fi, fo = int(0.02 * SR), int(0.06 * SR)
        part[:fi] *= np.linspace(0, 1, fi)
        part[-fo:] *= np.linspace(1, 0, fo)
        at = shift_of(src, a)
        i = int(round(at * SR))
        out[i:i + len(part)] += part[:, None]
        print('声 %s %.2f〜%.2f → この動画 %.2f〜%.2f（話している所の大きさ %.1f dB）' % (
            src, a, b, at, at + b - a, levels[-1]))
    # B の声を A に合わせ、全体は一番大きい所が -1dB になるようにする
    b_gain = 10 ** ((levels[1] - levels[0]) / 20)
    ib = int(round(shift_of('B', VOICE[0][1]) * SR))
    out[ib:ib + int((VOICE[0][2] - VOICE[0][1]) * SR)] *= b_gain
    out *= 10 ** (-1 / 20) / np.abs(out).max()
    sf.write(path, out, SR)
    print('B の声を %+.1f dB、全体を一番大きい所 -1dB に合わせた' % (20 * np.log10(b_gain)))


def main():
    a_mp4, b_mp4, a_voc, b_voc, out = sys.argv[1:6]
    wav = out.rsplit('.', 1)[0] + '_voice.wav'
    build_audio({'A': a_voc, 'B': b_voc}, wav)
    fc, labels = [], []
    na = sum(1 for x in SEG if x[2] == 'A')
    nb = sum(1 for x in SEG if x[2] == 'B')
    fc.append('[0:v]split=%d%s' % (na, ''.join('[a%d]' % i for i in range(na))))
    if nb > 1:
        fc.append('[1:v]split=%d%s' % (nb, ''.join('[b%d]' % i for i in range(nb))))
    ia = ib = 0
    for k, (s, e, v, o, y, _) in enumerate(SEG):
        if v == 'A':
            lab = '[a%d]' % ia; ia += 1
        else:
            lab = '[b%d]' % ib if nb > 1 else '[1:v]'; ib += 1
        n = int(round((e - s) * FPS))
        fc.append('%strim=start=%.4f,setpts=PTS-STARTPTS,fps=%d,trim=end_frame=%d,crop=%d:%d:0:%d,setsar=1,format=yuv420p[s%d]'
                  % (lab, o, FPS, n, W, H, y, k))
        labels.append('[s%d]' % k)
    fc.append('%sconcat=n=%d:v=1:a=0[v]' % (''.join(labels), len(SEG)))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', a_mp4, '-i', b_mp4, '-i', wav, '-filter_complex', ';'.join(fc),
           '-map', '[v]', '-map', '2:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-r', str(FPS),
           '-c:a', 'aac', '-b:a', '192k', '-t', '%.4f' % TOTAL, '-movflags', '+faststart', out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-3000:]); sys.exit(1)
    for s, e, v, o, y, what in SEG:
        print('  %5.2f〜%5.2f  %s %.2f〜%.2f  %s' % (s, e, v, o, o + e - s, what))
    print('出来た：%s（%.2f秒・%d×%d・%dfps）／声だけ：%s' % (out, TOTAL, W, H, FPS, wav))


if __name__ == '__main__':
    main()
