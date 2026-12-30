#!/usr/bin/env python3
"""ゴーレムの土台の作り方（ffmpeg の -filter_complex に渡す文を出す）。

使い方: python3 tools/golem_graph.py 2 > graph.txt（2＝4K・1＝1080）。入力は 0＝ゴーレムの元動画、1＝ワイプの元動画。
元の4Kからパソコンの ffmpeg で直接作るので、画質の落ちが1回で済む。
"""
OFF=12.30; LEN=16.10
def graph(S,wy=372,fps=60,hold=0.70):
    w,h=402*S,268*S; q=[]
    q.append('[1:v]setpts=PTS-STARTPTS,crop=490:326:185:110,fps=60,split=4[w1][w2][w3][w4]')
    q.append('[w1]trim=0:2.24,setpts=(PTS-STARTPTS)/0.7,fps=60[A];[w2]trim=2.24:4.87,setpts=PTS-STARTPTS[B0];[B0]split[B1][B2];[B2]trim=1.86:2.63,setpts=PTS-STARTPTS,reverse,setpts=PTS-STARTPTS[C]')
    q.append('[A][B1][C]concat=n=3:v=1:a=0,fps=60,settb=1/60,format=yuv420p[P];[w3]trim=18.68:27.78,setpts=PTS-STARTPTS,fps=60,settb=1/60,format=yuv420p[D];[P][D]xfade=transition=fade:duration=0.22:offset=6.38[Q]')
    q.append('[w4]trim=27.40:27.78,setpts=PTS-STARTPTS,reverse,setpts=(PTS-STARTPTS)*1.70,fps=60,settb=1/60,format=yuv420p[E];[Q][E]concat=n=2:v=1:a=0,scale=%d:%d:flags=lanczos,setsar=1[W]'%(w,h))
    q.append('[0:v]setpts=PTS-STARTPTS,fps=%d,drawbox=x=0:y=0:w=iw:h=%d:color=black:t=fill,tpad=stop_mode=clone:stop_duration=%.2f,setsar=1[G];[G][W]overlay=0:%d:eof_action=repeat:shortest=0,trim=0:%.2f,fps=%d,format=yuv420p[v]'%(fps,wy*S,hold+.1,wy*S,LEN,fps))
    # 音：元の曲と音（声の所だけ下げる）＋ドーナツの声
    P=[(0,.27),(.62,.27),(.70,.58),(1.05,.58),(1.35,.26),(2.95,.26),(3.15,.40),(4.55,.40),(4.95,.84),(11.20,.84),(11.45,.46),(16.1,.46)]   # 曲の大きさ（秒・倍）
    g='%.3f'%P[-1][1]
    for (a,x),(b,y) in reversed(list(zip(P,P[1:]))): g='if(lt(t,%.2f),%.3f%+.4f*(t-%.2f),%s)'%(b,x,(y-x)/(b-a),a,g)
    q.append("[0:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,volume='%s':eval=frame,afade=t=out:st=15.33:d=0.05,apad,atrim=0:%.2f[m]"%(g.strip(),LEN))
    L=[('a',2.18,3.66,3.14,1.30),('b',19.12,19.78,19.12-OFF,1.1),('c',21.38,21.92,21.38-OFF,2.4),('d',23.46,27.72,23.46-OFF,0.55)]
    q.append('[1:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,asplit=%d%s'%(len(L),''.join('[s%s]'%x[0] for x in L)))
    for n,a,b,at,v in L: q.append('[s%s]atrim=%.2f:%.2f,asetpts=PTS-STARTPTS,afade=t=in:d=0.03,afade=t=out:st=%.2f:d=0.05,volume=%.2f,adelay=%d:all=1[d%s]'%(n,a,b,b-a-.05,v,round(at*1000),n))
    q.append('[m]%samix=inputs=%d:duration=first:normalize=0,alimiter=limit=0.89:level=false,atrim=0:%.2f[a]'%(''.join('[d%s]'%x[0] for x in L),len(L)+1,LEN)); return ';'.join(q)
if __name__=='__main__':
    import sys; print(graph(int(sys.argv[1])))
