#!/usr/bin/env python3
"""真上から見た四角のマスを、1マスずつ 土・草・菌糸 に分けて数える（カメラが止まっている所だけ）。

使い方: <opencv の入った python> -I tools/kin_count.py <幅720の軽いコピー> <列> <行> <土だけの秒> <終わりの秒>
1. 土だけの画で、四角の角を測る  2. 早送りの間の色の境目が、全部マスの線に乗るように角を合わせる  3. マスのまん中の色で分ける
"""
import sys
import cv2
import numpy as np

v, NX, NY, t0, t1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
c = cv2.VideoCapture(v); fps = c.get(5); F = []; k = 0
while True:
    ok, f = c.read()
    if not ok or k > t1 * fps:
        break
    if k >= t0 * fps:
        F.append(f)
    k += 1
lab = lambda f: cv2.cvtColor(f, cv2.COLOR_BGR2LAB).astype(float)
h = cv2.cvtColor(F[0], cv2.COLOR_BGR2HSV); m = ((h[..., 0] < 16) & (h[..., 1] > 90) & (F[0][..., 2] > 95)).astype(np.uint8) * 255
m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9))), cv2.MORPH_OPEN, np.ones((21, 21)))
q = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[:, 0].astype(float)
C = np.array([q[np.argmin(q @ d)] for d in ((1, 1), (-1, 1), (-1, -1), (1, -1))]) + np.array([[0, 0], [1, 0], [1, 1], [0, 1]])
x0, y0 = q.min(0).astype(int) - 12; x1, y1 = q.max(0).astype(int) + 12; V, H = [], []
for f in F[int(fps)::6]:
    L = lab(cv2.GaussianBlur(f, (0, 0), 1.2))[y0:y1, x0:x1]; a = L[..., 1] + L[..., 2] * .6
    gx, gy = np.abs(a[1:-1, 2:] - a[1:-1, :-2]), np.abs(a[2:, 1:-1] - a[:-2, 1:-1])
    for g, o, ax, E in ((gx, gy, 1, V), (gy, gx, 0, H)):
        p = (g > 14) & (g >= np.roll(g, 1, ax)) & (g > np.roll(g, -1, ax)) & (o < g * .35); yy, xx = np.where(p); E.append(np.c_[xx + x0 + 1.5, yy + y0 + 1.5])
V, H = np.unique(np.vstack(V), axis=0), np.unique(np.vstack(H), axis=0)
def fit(D):
    M = cv2.getPerspectiveTransform(D.astype(np.float32), np.float32([[0, 0], [NX, 0], [NX, NY], [0, NY]])); z = lambda P: (lambda r: r[:, :2] / r[:, 2:])(np.c_[P, np.ones(len(P))] @ M.T)
    return (np.cos(2 * np.pi * z(V)[:, 0]).mean() + np.cos(2 * np.pi * z(H)[:, 1]).mean()) / 2
s, D, st = fit(C), C, 2.0
while st > .02:
    for i in range(8):
        for g in (-1, 1):
            E = D.copy(); E[i // 2, i % 2] += g * st; r = fit(E)
            if r > s:
                s, D, hit = r, E, True
    st /= 1.5
K = 16; M = cv2.getPerspectiveTransform(D.astype(np.float32), np.float32([[0, 0], [NX * K, 0], [NX * K, NY * K], [0, NY * K]]))
cell = lambda f: lab(cv2.warpPerspective(f, M, (NX * K, NY * K), flags=cv2.INTER_CUBIC)).reshape(NY, K, NX, K, 3)[:, 3:13, :, 3:13].mean((1, 3))
e = cell(F[-1]); R = np.array([np.median(cell(F[0]).reshape(-1, 3), 0), np.median(e[e[..., 1] < 125], 0), np.median(e[e[..., 1] >= 128], 0)])
cls = lambda f: ((cell(f)[..., None, :] - R) ** 2 * np.array([.25, 1, 1])).sum(-1).argmin(-1)
print('マス目のそろい具合 %.3f（1に近いほど正しい）' % s)
for i in range(0, len(F), int(fps)):
    n = np.bincount(cls(F[i]).ravel(), minlength=3); print('%5.1f秒 土 %d・草 %d・菌糸 %d' % (t0 + i / fps, *n))
n = np.bincount(cls(F[-1]).ravel(), minlength=3); print('終わり 土 %d・草 %d（%.1f%%）・菌糸 %d（%.1f%%）・差 %d' % (n[0], n[1], 100 * n[1] / n.sum(), n[2], 100 * n[2] / n.sum(), n[2] - n[1]))
P = lab(cv2.warpPerspective(F[-1], M, (NX * K, NY * K)))[..., 1]; print('別のやり方（面積だけ）：草 %.1f%%・菌糸 %.1f%%' % (100 * (P < 120).mean(), 100 * (P >= 120).mean()))
