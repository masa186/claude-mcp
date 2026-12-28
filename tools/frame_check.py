#!/usr/bin/env python3
"""土台のコマが、元の動画のコマと1枚ずつ同じ順番か（1つ前の画が出ていないか）を測る。ずれが全部 0 なら合格。

使い方: <venv>/bin/python -I tools/frame_check.py <土台> <元> <土台の何コマ目から> <頭で切ったコマ数> <土台の切り取り 幅:高さ:左:上> <元の切り取り>
例: ... techno_dodai.mp4 tf.mkv 330 72 944:1200:496:900 944:1200:496:858
"""
import subprocess,numpy as np,sys
def rd(p,a,n,crop):
    r=subprocess.run(['ffmpeg','-v','error','-i',p,'-vf','trim=start_frame=%d:end_frame=%d,crop=%s,scale=240:300:flags=area,setpts=N'%(a,a+n,crop),'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
    return np.frombuffer(r,np.uint8).reshape(-1,300,240).astype(np.float32)
A,HEAD=int(sys.argv[3]),int(sys.argv[4]); N=60; b=rd(sys.argv[1],A,N,sys.argv[5]); s=rd(sys.argv[2],A+HEAD-3,N+6,sys.argv[6]); off=[]
for i in range(len(b)): d=[np.abs(b[i]-s[i+k]).mean() for k in range(7)]; off.append(int(np.argmin(d))-3)
print('コマ',A,'から',len(b),'枚：ずれ',dict(zip(*np.unique(off,return_counts=True))),'差のまん中 %.2f'%np.median([np.abs(b[i]-s[i+3]).mean() for i in range(len(b))]))
