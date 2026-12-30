# 完成版を、渡した土台と比べて確かめる：画とワイプのずれ・字の出る秒・白黒の所・大きさ・音割れ
# 使い方：python3 -I tools/final_check.py <完成版（小さいコピーでよい）> <土台> [完成版の音（別のファイルの時）]
import subprocess,sys,json,numpy as np
fin,base=sys.argv[1:3]; snd=sys.argv[3] if len(sys.argv)>3 else fin
def run(*a): return subprocess.run(a,capture_output=True)
def fps(p): return eval(json.loads(run('ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=r_frame_rate','-of','json',p).stdout)['streams'][0]['r_frame_rate'])
def frames(p,vf,h,w,ch): return np.frombuffer(run('ffmpeg','-v','error','-i',p,'-vf',vf,'-f','rawvideo','-pix_fmt','rgb24' if ch==3 else 'gray','-fps_mode','passthrough','-').stdout,np.uint8).reshape((-1,h,w)+((3,) if ch==3 else ()))
ff,fb=fps(fin),fps(base); r=fb/ff
F=frames(fin,'scale=270:480:flags=area',480,270,1); B=frames(base,'scale=270:480:flags=area',480,270,1)
print('コマ 完成版 %d（%.2f秒） 土台 %d（%.2f秒）'%(len(F),len(F)/ff,len(B),len(B)/fb))
def cor(a,b): a=a.astype(np.float32); b=b.astype(np.float32); a=a-a.mean(); b=b-b.mean(); return float((a*b).sum()/np.sqrt((a*a).sum()*(b*b).sum()+1e-6))
KS=[int(len(F)*q) for q in (.05,.2,.35,.5,.65,.8)]; SH=max((np.mean([cor(F[k,170:288,8:262],B[min(len(B)-1,int(round(k*r))),170-y:288-y,8-x:262-x]) for k in KS]),y,x) for y in range(-14,15) for x in range(-4,5)); DY,DX=SH[1:]
print('画の置き場所のちがい：縦 %+d・横 %+d（480分の・270分の）'%(DY,DX))
for nm,ys,xs in (('ワイプ',slice(114,160),slice(6,88)),('ゲーム',slice(170,288),slice(8,262))):      # ワイプが左上、字が y=1200 から下の時の場所
    o=[]
    for k in range(0,len(F),6):
        a=F[k,ys,xs].astype(np.float32); a-=a.mean(); c=[]
        for d in range(-10,11):
            j=int(round(k*r))+d
            if 0<=j<len(B): b=B[j,ys.start-DY:ys.stop-DY,xs.start-DX:xs.stop-DX].astype(np.float32); b-=b.mean(); c.append((float((a*b).sum()/np.sqrt((a*a).sum()*(b*b).sum()+1e-6)),-abs(d),d,k/ff))
        if c: o.append(max(c))
    d=np.array([x[2] for x in o]); s=np.array([x[0] for x in o]); print('%s：ずれのまん中 %+.0f コマ（土台のコマ）・似かた まん中 %.3f'%(nm,np.median(d),np.median(s)),'／似ていない秒',[round(x[3],1) for x in o if x[0]<.9])
C=frames(fin,'scale=540:960,crop=540:90:0:575',90,540,3).astype(np.int16); R,G,b=C[...,0],C[...,1],C[...,2]; bk=((R<25)&(G<25)&(b<25)).sum((1,2))
for nm,m in (('白',(((R>238)&(G>238)&(b>238)).sum((1,2))>600)&(bk>1200)),('赤',((R>175)&(G<60)&(b<70)).sum((1,2))>350),('水色',((R<90)&(G>200)&(b>200)).sum((1,2))>500)):
    e=np.flatnonzero(np.diff(np.r_[0,m.astype(int),0])); print('字 %s：'%nm,' '.join('%.2f〜%.2f'%(s/ff,t/ff) for s,t in zip(e[::2],e[1::2]) if t-s>=ff*.2))
q=frames(fin,'crop=iw:ih*0.61:0:ih*0.215,scale=90:98',98,90,3).astype(np.int16); g=(q.max(3)-q.min(3)).mean((1,2))<6; e=np.flatnonzero(np.diff(np.r_[0,g.astype(int),0])); print('白黒の所：',' '.join('%.2f〜%.2f'%(s/ff,t/ff) for s,t in zip(e[::2],e[1::2])) or 'なし')
def lufs(*a): return [l for l in run('ffmpeg','-hide_banner','-nostats',*a,'-i',snd,'-vn','-af','ebur128','-f','null','-').stderr.decode().splitlines() if ' I:' in l][-1].split()[1]
x=np.frombuffer(run('ffmpeg','-v','error','-i',snd,'-vn','-f','f32le','-ac','2','-ar','48000','-').stdout,np.float32)
print('大きさ（LUFS）：全体 %s・0〜3秒 %s・3秒から後 %s／1.0を超えた音 %d 個'%(lufs(),lufs('-t','3'),lufs('-ss','3'),int((np.abs(x)>1).sum())))
