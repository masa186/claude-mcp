"""ドーナツの顔の小窓＋本人の声だけの mp4 を作る（顔は何区間かをつなぐ）。
    python3 -I build_wipe.py <本人の動画.mp4> <声だけ.wav> <出力.mp4> '<区間 [[a,b],...]（本人の秒）>' '<入れる声 [[a,b],...]（本人の秒）>' [目標LUFS]
- 画：本人の動画の上の顔カメラ（0,0,720,410）を、区間の順につなぐ。
- 音：声だけの wav から、「入れる声」の区間だけを残す（ほかは無音）。区間ごとに大きさをそろえる。言っていない事は足さない。
"""
import sys, json, subprocess, tempfile, os, re
import numpy as np, soundfile as sf
mp4, voc, out, parts, voice = sys.argv[1], sys.argv[2], sys.argv[3], json.loads(sys.argv[4]), json.loads(sys.argv[5])
target = float(sys.argv[6]) if len(sys.argv) > 6 else -19.0
y, sr = sf.read(voc); y = y.mean(1) if y.ndim > 1 else y
def lufs(x):
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f: name = f.name
    pad = np.concatenate([np.zeros(int(sr * 0.2)), x, np.zeros(int(sr * 0.2))])
    # ebur128 needs >=0.4 s; loop short clips
    while len(pad) < sr * 3.2: pad = np.concatenate([pad, x, np.zeros(int(sr * 0.2))])
    sf.write(name, pad, sr)
    r = subprocess.run(['ffmpeg', '-v', 'info', '-i', name, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
    os.unlink(name)
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
    return float(m[-1]) if m else None
# 声の区間ごとにゲートと大きさ
gated = np.zeros_like(y)
edge = int(sr * 0.03)
for a, b in voice:
    i0, i1 = int(a * sr), min(len(y), int(b * sr))
    seg = y[i0:i1].copy()
    L = lufs(seg)
    g = 10 ** ((target - L) / 20) if L is not None and L > -60 else 1.0
    seg *= g
    w = np.ones(len(seg)); w[:edge] = np.linspace(0, 1, edge); w[-edge:] = np.linspace(1, 0, edge)
    gated[i0:i1] = seg * w
    print('声 %.2f〜%.2f：元 %.1f LUFS → 倍率 %.2f（一番大きい所 %.2f）' % (a, b, L if L is not None else -99, g, float(np.abs(seg).max())))
gated = np.clip(gated, -0.98, 0.98)
# 区間の順につなぐ
total = sum(b - a for a, b in parts)
aud = np.concatenate([np.concatenate([gated, np.zeros(sr)])[int(a * sr):int(a * sr) + int(round((b - a) * sr))] for a, b in parts])
wav = out[:-4] + '_voice.wav'; sf.write(wav, aud, sr)
fc = ''; labs = ''
for k, (a, b) in enumerate(parts):
    fc += '[0:v]trim=%.4f:%.4f,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=0.5,trim=0:%.4f,setpts=PTS-STARTPTS,crop=720:410:0:0[v%d];' % (a, b, b - a, k)
    labs += '[v%d]' % k
fc += '%sconcat=n=%d:v=1:a=0,fps=30[v]' % (labs, len(parts))
cmd = ['ffmpeg', '-v', 'error', '-y', '-i', mp4, '-i', wav, '-filter_complex', fc, '-map', '[v]', '-map', '1:a', '-t', '%.4f' % total,
       '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', out]
subprocess.run(cmd, check=True)
print('出力', out, '長さ %.2f秒' % total)
pos = 0.0
for a, b in parts:
    for va, vb in voice:
        if va >= a - 1e-6 and vb <= b + 0.1:
            print('  声 本人の %.2f〜%.2f → 小窓の %.2f〜%.2f' % (va, vb, pos + va - a, pos + vb - a))
    pos += b - a
