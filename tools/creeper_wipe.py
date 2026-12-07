"""クリーパー（Creeper Got Scared・元の2.50〜11.15秒を切らずに8.65秒）に重ねる、ドクタードーナツの顔の小窓＋声を作る。
docs/creeper/final.md 3-4・6節の手順6

使う動画：DrDonut Reacts「how did he turn upside down??」（https://www.youtube.com/shorts/Ny9l4wtey5o ・14秒）

    # 1. 声を分ける（うしろの木を切る音を消す。恐怖と同じ Kim_Vocal_2）
    audio-separator <ny9.mp4> --model_filename Kim_Vocal_2.onnx --model_file_dir <sep_models> --output_dir <作業> --output_format WAV
    # 2. 測る：書き起こし（単語ごとの秒）・声の大きさ・顔カメラと字幕の帯の位置
    python3 tools/creeper_wipe.py measure <ny9.mp4> <声.wav> <作業フォルダ>
    # 3. 作る：小窓＋声の mp4（720×402・30fps・8.65秒）と、声だけの wav
    python3 tools/creeper_wipe.py build <ny9.mp4> <声.wav> <出力.mp4> --offset 3.00 --crop 0,0,720,400 --voice 6.56-7.85,8.72-11.05

12/6 夜に届いた動画（720×1280・30fps・13.90秒）で測った値
- 声（声の wav の大きさと書き起こし）：Just cutting some trees.（0.70〜1.70）・小さい Um...（3.50〜4.00）・
  Oh wait,（6.64〜6.94）um...（7.18〜7.60）・How did he just turn around upside down like that?（8.80〜10.80。書き起こしは 8.88〜10.98）。
  Gemini の読み（5.7〜・8.0〜）より約0.8秒遅かった
- 本人の動画の 3.00〜11.65秒を、この動画の 0〜8.65秒に置く（--offset 3.00）。「How did…」は5.80秒（逆さまのクリーパーが映った直後）に始まる。
  小窓は1回も切らないので、口と声はもとから合う
- 顔カメラは本人の動画の上の 0〜400px。401px からは黒い帯に白い字幕（Just cutting some trees）なので入れない
- 声は「Oh wait, um...」と「How did he just turn around upside down like that?」の2つだけ入れる（--voice は本人の動画の秒）。
  ほか（Just cutting some trees・小さい Um...）は無音。言っていないことは足さない。声ごとに大きさを −19 LUFS にそろえる
- 出力の小窓は 720×402（恐怖と同じ大きさ）。見本では 325×182 に縮めて、上部タイトルの帯のすぐ下（x0・y258）に置く
"""
import argparse
import json
import subprocess
import sys

import numpy as np
import soundfile as sf

TOTAL = 8.65      # この動画の長さ（元の 2.50〜11.15秒）。--total で変えられる（メテオTNT は 12.23。docs/meteor/plan.md 8節）
FPS = 30
OW, OH = 720, 402  # 小窓の出力（325×182 と同じ形）
SR = 48000


def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=width,height,r_frame_rate:format=duration', '-of', 'json', path],
                       capture_output=True, text=True)
    j = json.loads(r.stdout)
    s = j['streams'][0]
    num, den = s['r_frame_rate'].split('/')
    return s['width'], s['height'], float(num) / float(den), float(j['format']['duration'])


def frame(path, t, w, h):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % t, '-i', path, '-frames:v', '1',
                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(h, w, 3)


def load_mono(path):
    y, sr = sf.read(path)
    y = y.mean(1) if y.ndim > 1 else y
    if sr != SR:
        import librosa
        y = librosa.resample(y, orig_sr=sr, target_sr=SR)
    return y


def measure(mp4, voc, work, offset):
    import os
    from PIL import Image, ImageDraw
    os.makedirs(work, exist_ok=True)
    w, h, fps, dur = probe(mp4)
    print('動画：%d×%d・%.2ffps・%.2f秒' % (w, h, fps, dur))

    # 白い帯の字幕を探す：行ごとの明るさの中央値（5つのコマ）。帯は「明るくて、横にほぼ同じ色」
    rows = []
    for t in (0.5, 3.0, 6.0, 9.0, 12.0):
        if t < dur:
            a = frame(mp4, t, w, h).astype(float).mean(2)
            rows.append(np.stack([a.mean(1), a.std(1)], 1))
    rows = np.median(np.stack(rows), 0)
    white = np.where((rows[:, 0] > 200) & (rows[:, 1] < 45))[0]
    if len(white):
        # 一番上のまとまり
        runs = np.split(white, np.where(np.diff(white) > 3)[0] + 1)
        for r in runs[:4]:
            print('白い帯の候補：y %d〜%d（%.1f〜%.1f%%）' % (r[0], r[-1], 100 * r[0] / h, 100 * r[-1] / h))
    else:
        print('白い帯は見つからなかった（コマを見て決める）')

    # 確かめる用のコマ（10% ごとに線）
    for t in (1.0, 6.5, 9.5):
        im = Image.fromarray(frame(mp4, t, w, h))
        d = ImageDraw.Draw(im)
        for k in range(1, 10):
            y = int(h * k / 10)
            d.line([(0, y), (w, y)], fill=(255, 0, 0), width=2)
            d.text((5, y + 2), '%d%%' % (k * 10), fill=(255, 0, 0))
        for k in range(1, 4):
            x = int(w * k / 4)
            d.line([(x, 0), (x, int(h * 0.35))], fill=(0, 255, 255), width=2)
        p = os.path.join(work, 'ny9_grid_%.1f.png' % t)
        im.save(p)
        print('コマ：%s' % p)

    # 声の大きさ（50ミリ秒ごと）
    y = load_mono(voc)
    n = int(0.05 * SR)
    fr = y[:len(y) // n * n].reshape(-1, n)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
    on = db > -38
    print('声のある所（声の wav が -38dB より大きい所。本人の秒 → この動画の秒）')
    i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            if j - i >= 2:
                s, e = i * 0.05, j * 0.05
                print('  %5.2f〜%5.2f → %5.2f〜%5.2f  （最大 %.1f dB）' % (s, e, s - offset, e - offset, db[i:j].max()))
            i = j
        else:
            i += 1

    # 書き起こし（単語ごとの秒）
    from faster_whisper import WhisperModel
    model = WhisperModel('medium', device='cpu', compute_type='int8')   # ここに入っている型（small・medium・large-v3-turbo）
    import librosa
    a16, _ = librosa.load(voc, sr=16000, mono=True)   # ファイル名で渡すと、ここの av の版で止まる
    segs, _ = model.transcribe(a16.astype(np.float32), language='en', word_timestamps=True, vad_filter=False)
    print('書き起こし（本人の秒 → この動画の秒）')
    words = []
    for sg in segs:
        for wd in sg.words:
            words.append((wd.start, wd.end, wd.word.strip()))
            print('  %5.2f〜%5.2f → %5.2f〜%5.2f  %s' % (wd.start, wd.end, wd.start - offset, wd.end - offset, wd.word.strip()))
    with open(os.path.join(work, 'ny9_words.json'), 'w') as f:
        json.dump(words, f, ensure_ascii=False, indent=1)


def lufs(x):
    """ffmpeg の ebur128 で、声の大きさ（LUFS）を測る"""
    import tempfile
    with tempfile.NamedTemporaryFile(suffix='.wav') as f:
        sf.write(f.name, np.stack([x, x], 1), SR)
        r = subprocess.run(['ffmpeg', '-v', 'info', '-i', f.name, '-af', 'ebur128', '-f', 'null', '-'],
                           capture_output=True, text=True)
    v = [ln for ln in r.stderr.splitlines() if ln.strip().startswith('I:')]
    return float(v[-1].split()[1])


def build(mp4, voc, out, offset, crop, voice, target):
    w, h, fps, dur = probe(mp4)
    if offset + TOTAL > dur + 0.01:
        sys.exit('本人の動画が足りない：%.2f + %.2f > %.2f' % (offset, TOTAL, dur))
    cx, cy, cw, ch = crop
    wav = out.rsplit('.', 1)[0] + '_voice.wav'

    # 声：本人の秒 a〜b を、この動画の a−offset 秒に置く。ほかは無音。
    # 声ごとに大きさを target（LUFS）にそろえる（叫んだ「Oh wait」だけ大きくならないように）
    y = load_mono(voc)
    track = np.zeros(int(round(TOTAL * SR)))
    for a, b in voice:
        part = y[int(a * SR):int(b * SR)].copy()
        fi, fo = int(0.02 * SR), int(0.08 * SR)
        part[:fi] *= np.linspace(0, 1, fi)
        part[-fo:] *= np.linspace(1, 0, fo)
        before = lufs(part)
        part *= 10 ** ((target - before) / 20)
        i = int(round((a - offset) * SR))
        if i < 0:
            part, i = part[-i:], 0
        part = part[:len(track) - i]
        track[i:i + len(part)] += part
        print('声 %.2f〜%.2f → この動画 %.2f〜%.2f（%.1f → %.1f LUFS）' % (a, b, a - offset, b - offset, before, target))
    peak = np.abs(track).max()
    if peak > 10 ** (-1 / 20):                                   # 割れないように
        track *= 10 ** (-1 / 20) / peak
        print('一番大きい所が -1dB をこえたので、全体を下げた')
    sf.write(wav, np.stack([track, track], 1), SR)

    vf = ('trim=start=%.4f,setpts=PTS-STARTPTS,fps=%d,trim=end_frame=%d,crop=%d:%d:%d:%d,'
          'scale=%d:%d:flags=lanczos,setsar=1,format=yuv420p'
          % (offset, FPS, int(round(TOTAL * FPS)), cw, ch, cx, cy, OW, OH))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', mp4, '-i', wav, '-filter_complex', '[0:v]%s[v]' % vf,
           '-map', '[v]', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-r', str(FPS),
           '-c:a', 'aac', '-b:a', '192k', '-t', '%.4f' % TOTAL, '-movflags', '+faststart', out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-3000:])
        sys.exit(1)
    print('出来た：%s（%.2f秒・%d×%d・%dfps。本人の %.2f〜%.2f秒・切り出し x%d y%d %d×%d）／声だけ：%s'
          % (out, TOTAL, OW, OH, FPS, offset, offset + TOTAL, cx, cy, cw, ch, wav))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['measure', 'build'])
    ap.add_argument('mp4')
    ap.add_argument('voc')
    ap.add_argument('out', help='measure：作業フォルダ／build：出力の mp4')
    ap.add_argument('--offset', type=float, default=3.00, help='本人の秒 − この動画の秒')
    ap.add_argument('--crop', default=None, help='顔カメラの切り出し X,Y,W,H（本人の動画のピクセル）')
    ap.add_argument('--voice', default='6.56-7.85,8.72-11.05', help='入れる声（本人の動画の秒）a-b,a-b')
    ap.add_argument('--target', type=float, default=-19.0, help='声ごとの大きさ（LUFS）。ナレーションの所は −18.9')
    ap.add_argument('--total', type=float, default=TOTAL, help='小窓の長さ（この動画の長さ）。クリーパーは 8.65・メテオは 12.23')
    o = ap.parse_args()
    globals()['TOTAL'] = o.total
    if o.mode == 'measure':
        measure(o.mp4, o.voc, o.out, o.offset)
        return
    w, h, _, _ = probe(o.mp4)
    if o.crop:
        crop = [int(v) for v in o.crop.split(',')]
    else:
        ch = int(h * 400 / 1280) // 2 * 2                # 上の 400/1280（届いた動画で測った顔カメラ）
        cw = min(w, int(ch * OW / OH)) // 2 * 2          # 325×182 と同じ形にする
        crop = [(w - cw) // 2, 0, cw, ch]
    voice = [tuple(float(x) for x in seg.split('-')) for seg in o.voice.split(',')]
    build(o.mp4, o.voc, o.out, o.offset, crop, voice, o.target)


if __name__ == '__main__':
    main()
