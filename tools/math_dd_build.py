"""数学（エメラルドのピラミッド・22.57秒）に重ねる、ドーナツの顔の小窓＋声＋見本。
使う動画：DrDonut Reacts「oh that's actually smart」（ZniYARih-EY・720×1280・21.21秒）
  本人の秒 + 2.15 = この動画の秒
  声：本人 15.80〜18.30（Oh, that's smart. I never thought about this.）→ この動画 17.95〜20.45
  小窓：本人 15.35〜18.75 → この動画 17.50〜20.90（顔カメラ 上の 0〜400px のうち 左 600px）
usage: math_dd_build.py <dd.mp4> <声.wav> <完成版.mov> <出力フォルダ>
"""
import subprocess, sys, os, tempfile
import numpy as np, soundfile as sf, librosa
from PIL import Image, ImageDraw, ImageFont

DD, VOC, FIN, OUT = sys.argv[1:5]
SHIFT = 2.15                      # この動画の秒 − 本人の秒
WIN = (15.35, 18.75)              # 小窓（本人の秒）
VOICE = (15.80, 18.30)            # 声（本人の秒）
CROP = (0, 0, 600, 400)           # x, y, w, h（本人の動画のピクセル）
TARGET = -18.5                    # 声の大きさ（LUFS）
DUCK = 0.35                       # 声の所の曲（ナレーションの所と同じ 0.35）
POS = (0, 396, 400, 267)          # 見本での小窓の位置と大きさ（ゲームの絵の左上）
CYAN = 'おお、賢い…これは思いつかなかった'
CYAN_T = (17.95, 20.90)
FONT = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
SR = 48000
os.makedirs(OUT, exist_ok=True)


def lufs(x):
    with tempfile.NamedTemporaryFile(suffix='.wav') as f:
        sf.write(f.name, np.stack([x, x], 1), SR)
        r = subprocess.run(['ffmpeg', '-v', 'info', '-i', f.name, '-af', 'ebur128', '-f', 'null', '-'],
                           capture_output=True, text=True)
    return float([l for l in r.stderr.splitlines() if l.strip().startswith('I:')][-1].split()[1])


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-3000:]); sys.exit(1)


# 1. 声：本人の声だけ（分けた声）を切り出し、大きさをそろえる
y, sr = sf.read(VOC)
y = y.mean(1) if y.ndim > 1 else y
y = librosa.resample(y, orig_sr=sr, target_sr=SR)
part = y[int(VOICE[0] * SR):int(VOICE[1] * SR)].copy()
fi, fo = int(0.02 * SR), int(0.08 * SR)
part[:fi] *= np.linspace(0, 1, fi); part[-fo:] *= np.linspace(1, 0, fo)
before = lufs(part)
part *= 10 ** ((TARGET - before) / 20)
peak = 20 * np.log10(np.abs(part).max())
print('声 本人 %.2f〜%.2f → この動画 %.2f〜%.2f（%.1f → %.1f LUFS・一番大きい所 %.1f dBFS）'
      % (VOICE[0], VOICE[1], VOICE[0] + SHIFT, VOICE[1] + SHIFT, before, TARGET, peak))

# 小窓の長さぶんの声（小窓の頭 = この動画の 17.50）
wl = WIN[1] - WIN[0]
wtrack = np.zeros(int(round(wl * SR)))
i = int(round((VOICE[0] - WIN[0]) * SR)); wtrack[i:i + len(part)] = part[:len(wtrack) - i]
sf.write(OUT + '/dd_math_voice_3.40s.wav', np.stack([wtrack, wtrack], 1), SR)

# この動画の長さぶんの声（見本用）
fin_len = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', FIN],
                               capture_output=True, text=True).stdout)
ftrack = np.zeros(int(round(fin_len * SR)))
i = int(round((VOICE[0] + SHIFT) * SR)); ftrack[i:i + len(part)] = part
sf.write(OUT + '/_voice_full.wav', np.stack([ftrack, ftrack], 1), SR)

# 2. 小窓の mp4（600×400・30fps・3.40秒・声つき）
x, yy, w, h = CROP
run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.3f' % WIN[0], '-i', DD, '-i', OUT + '/dd_math_voice_3.40s.wav',
     '-filter_complex', '[0:v]fps=30,crop=%d:%d:%d:%d,setsar=1,format=yuv420p,trim=end_frame=%d,setpts=PTS-STARTPTS[v]'
     % (w, h, x, yy, int(round(wl * 30))),
     '-map', '[v]', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-r', '30',
     '-c:a', 'aac', '-b:a', '192k', '-t', '%.3f' % wl, '-movflags', '+faststart', OUT + '/dd_math_wipe_3.40s.mp4'])
print('小窓：dd_math_wipe_3.40s.mp4（%.2f秒・%d×%d。この動画の %.2f秒に置く）' % (wl, w, h, WIN[0] + SHIFT))

# 3. 水色の字幕（見本用の画像）
im = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
f = ImageFont.truetype(FONT, 58)
d.text((540, 1318), CYAN, font=f, fill=(0, 0, 0, 255), anchor='mm', stroke_width=12, stroke_fill=(0, 0, 0, 255))
d.text((540, 1318), CYAN, font=f, fill=(60, 230, 255, 255), anchor='mm', stroke_width=2, stroke_fill=(60, 230, 255, 255))
im.save(OUT + '/_cyan.png')
bb = im.getbbox(); print('水色の字幕の範囲：x %d〜%d・y %d〜%d' % (bb[0], bb[2], bb[1], bb[3]))

# 4. 見本：完成版 + 小窓 + 水色の字幕 + 声（声の所だけ曲を 0.35 倍）
a0, a1 = VOICE[0] + SHIFT - 0.15, VOICE[1] + SHIFT + 0.15
duck = "1-%.2f*min(1,max(0,(t-%.2f)/0.15))*min(1,max(0,(%.2f-t)/0.15))" % (1 - DUCK, a0, a1)
px, py, pw, ph = POS
fc = ('[1:v]scale=%d:%d:flags=lanczos,setpts=PTS-STARTPTS+%.3f/TB[w];'
      '[0:v][w]overlay=%d:%d:eof_action=pass[v1];'
      "[v1][2:v]overlay=0:0:enable='between(t,%.2f,%.2f)'[v];"
      "[0:a]aresample=%d,volume='%s':eval=frame[a0];"
      '[a0][3:a]amix=inputs=2:normalize=0:duration=first[a]'
      % (pw, ph, WIN[0] + SHIFT, px, py, CYAN_T[0], CYAN_T[1], SR, duck))
run(['ffmpeg', '-v', 'error', '-y', '-i', FIN, '-i', OUT + '/dd_math_wipe_3.40s.mp4', '-loop', '1', '-i', OUT + '/_cyan.png',
     '-i', OUT + '/_voice_full.wav', '-filter_complex', fc, '-map', '[v]', '-map', '[a]',
     '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-r', '30', '-pix_fmt', 'yuv420p',
     '-c:a', 'aac', '-b:a', '192k', '-frames:v', str(int(round(fin_len * 30))), '-t', '%.3f' % fin_len,
     '-movflags', '+faststart', OUT + '/math_dd_preview.mp4'])
print('見本：math_dd_preview.mp4（%.2f秒）' % fin_len)
