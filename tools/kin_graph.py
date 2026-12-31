#!/usr/bin/env python3
"""草と菌糸の土台の作り方（ffmpeg の -filter_complex に渡す文を出す）。

使い方: python3 tools/kin_graph.py <1|2> <スコア板の字幕ファイル または -> > graph.txt（2＝4K・1＝1080）
入力は 0＝草と菌糸の元動画、1＝ワイプの元動画。ワイプは元の3.8秒から後の1本だけ（つなぎ目なし。だまっている所だけゆっくり・折り返し）。
"""
FR = 1521            # 25.35秒（60コマ/秒）
# (元の始めコマ, 終わりコマ, 出すコマ数, 逆再生)  ワイプの元は60コマ/秒
W = [(228, 252, 36, 0), (230, 252, 33, 1), (230, 262, 46, 0), (262, 293, 50, 0), (293, 417, 124, 0), (417, 462, 67, 0), (462, 516, 54, 0), (516, 580, 73, 0), (580, 647, 98, 0),
     (580, 647, 98, 1), (580, 647, 99, 0), (647, 1212, 565, 0), (1212, 1281, 81, 0), (1281, 1378, 97, 0)]
assert sum(w[2] for w in W) == FR
# ドーナツの声（元の始め, 終わり, 何倍）。置く秒は、その場面のワイプの位置から出す
SAY = [(4.89, 6.94, 2.9), (7.70, 8.60, 3.2), (11.08, 11.50, 2.2), (12.12, 13.48, 1.5), (19.54, 20.18, .95), (21.38, 22.96, 2.8)]
LATE = 32            # 声のふるい（dialoguenhance）の遅れ・ミリ秒


def at(t):
    """元のワイプの秒 → 動画の秒（同じ速さの場面だけ）"""
    n = 0
    for a, b, k, r in W:
        if a <= t * 60 < b and k == b - a and not r:
            return (n + t * 60 - a) / 60
        n += k
    raise ValueError(t)


def graph(S, score, wy=372, top=444):
    q = ['[1:v]setpts=PTS-STARTPTS,crop=570:380:0:24,fps=60,split=%d%s' % (len(W), ''.join('[i%d]' % i for i in range(len(W))))]
    for i, (a, b, k, r) in enumerate(W):
        s = '[i%d]trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS' % (i, a, b)
        if r:
            s += ',reverse,setpts=PTS-STARTPTS'
        if k != b - a:   # ゆっくりにする所だけ、コマ数をぴったりにそろえる
            s += ',setpts=PTS*%d/%d,fps=60,tpad=stop_mode=clone:stop=6,trim=end_frame=%d' % (k, b - a, k)
        q.append(s + '[o%d]' % i)
    q.append('%sconcat=n=%d:v=1:a=0,scale=%d:%d:flags=lanczos,setsar=1[W]' % (''.join('[o%d]' % i for i in range(len(W))), len(W), 402 * S, 268 * S))
    q.append('[0:v]setpts=PTS-STARTPTS,fps=60,drawbox=x=0:y=0:w=iw:h=%d:color=black:t=fill,setsar=1[G];[G][W]overlay=0:%d:eof_action=repeat,trim=end_frame=%d%s,format=yuv420p[v]' % (top * S, wy * S, FR, '' if score == '-' else ',ass=' + score))
    # 曲の大きさ（秒・倍）：ナレーションとドーナツの声の所だけ下げる
    P = [(0, .33), (2.40, .33), (2.65, .45), (4.85, .45), (5.10, .95), (5.65, .95), (5.90, .40), (6.85, .40), (7.15, 1.12), (13.05, 1.12), (13.25, .52), (15.70, .52),
         (16.0, 1.12), (21.50, 1.12), (21.72, .55), (22.35, .55), (22.65, 1.05), (23.50, 1.05), (23.75, .55), (25.35, .55)]
    g = '%.3f' % P[-1][1]
    for (a, x), (b, y) in reversed(list(zip(P, P[1:]))):
        g = ('if(lt(t,%.2f),%.3f,%s)' % (b, x, g)) if x == y else 'if(lt(t,%.2f),%.3f%+.4f*(t-%.2f),%s)' % (b, x, (y - x) / (b - a), a, g)
    q.append("[0:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,asplit=2[m0][s0];[m0]volume='%s':eval=frame,afade=t=out:st=25.29:d=0.05,apad,atrim=0:25.35[m]" % g)
    # ブロックをこわす音・置く音だけ少し足す
    q.append("[s0]highpass=f=2000:p=2,volume='if(between(t,0.44,1.10)+between(t,3.84,4.60),1.6,0)':eval=frame,apad,atrim=0:25.35[s]")
    q.append('[1:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,dialoguenhance=original=0:enhance=1:voice=2,pan=stereo|c0=FC|c1=FC,highpass=f=200:p=2,asplit=%d%s' % (len(SAY), ''.join('[d%d]' % i for i in range(len(SAY)))))
    for i, (a, b, v) in enumerate(SAY):
        q.append('[d%d]atrim=%.2f:%.2f,asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st=%.2f:d=0.05,volume=%.2f,adelay=%d:all=1[e%d]' % (i, a, b, b - a - .05, v, round(at(a) * 1000) - LATE, i))
    q.append('[m][s]%samix=inputs=%d:duration=first:normalize=0,alimiter=limit=0.89:level=false,atrim=0:25.35[a]' % (''.join('[e%d]' % i for i in range(len(SAY))), len(SAY) + 2))
    return ';'.join(q)


if __name__ == '__main__':
    import sys
    if sys.argv[1] == 'say':
        for a, b, _ in SAY:
            print('元 %.2f〜%.2f → %.2f〜%.2f秒' % (a, b, at(a), at(a) + b - a))
    else:
        print(graph(int(sys.argv[1]), sys.argv[2]), end='')
