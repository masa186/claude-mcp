"""4本目（汚れた丸）→ 丸の所だけ2本目のコマに戻し、細い丸の PNG を重ねて書き出す。1コマずつ処理する。
    python3 -I compose.py <4本目.mov> <2本目.mov> <丸.png> <出力.mp4> <戻す最初のコマ> <戻す最後のコマ> <丸の最初のコマ> <丸の最後のコマ>"""
import sys, subprocess, numpy as np
base, clean, ring, out = sys.argv[1:5]
r0, r1, k0, k1 = [int(x) for x in sys.argv[5:9]]
W, H = 1080, 1920
YS, CS = W * H, (W // 2) * (H // 2)
FS = YS + 2 * CS
def dec(v):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-i', v, '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], stdout=subprocess.PIPE)
# 丸を YUVA（bt709・tv）にしておく
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', ring, '-vf', 'scale=%d:%d:out_color_matrix=bt709:out_range=tv,format=yuva420p' % (W, H),
                      '-frames:v', '1', '-f', 'rawvideo', '-'], capture_output=True).stdout
assert len(raw) == FS + YS, len(raw)
ry = np.frombuffer(raw[:YS], np.uint8).astype(np.float32)
ru = np.frombuffer(raw[YS:YS + CS], np.uint8).astype(np.float32)
rv = np.frombuffer(raw[YS + CS:FS], np.uint8).astype(np.float32)
ay = np.frombuffer(raw[FS:], np.uint8).astype(np.float32) / 255.0
ac = ay.reshape(H, W).reshape(H // 2, 2, W // 2, 2).mean((1, 3)).reshape(-1)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', '%dx%d' % (W, H), '-r', '30', '-i', '-',
                        '-i', base, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', '13', '-preset', 'slow', '-profile:v', 'high',
                        '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                        '-c:a', 'copy', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
a, b = dec(base), dec(clean)
n = 0
while True:
    fa = a.stdout.read(FS); fb = b.stdout.read(FS)
    if len(fa) < FS: break
    f = np.frombuffer(fb if (r0 <= n <= r1 and len(fb) == FS) else fa, np.uint8)
    if k0 <= n <= k1:
        f = f.astype(np.float32)
        f[:YS] = f[:YS] * (1 - ay) + ry * ay
        f[YS:YS + CS] = f[YS:YS + CS] * (1 - ac) + ru * ac
        f[YS + CS:] = f[YS + CS:] * (1 - ac) + rv * ac
        f = np.clip(f + 0.5, 0, 255).astype(np.uint8)
    enc.stdin.write(f.tobytes()); n += 1
enc.stdin.close(); enc.wait(); a.wait(); b.wait()
print('frames', n)
