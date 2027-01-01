"""完成版の音だけを直した時の作り方（草と菌糸・2027/1/1）。次に同じ事をする時の見本。

考え方：完成版の音 − 渡した土台の音 ＝ 持ち主が足した声と効果音。これに、作り直した土台の音を足す。画はさわらない。
  1) 足した音の無い所で、土台の音が完成版でどう変わったか（遅れ・高い音の削れ）を求めてから引く（のこり −63dB）
  2) 本編の曲は、声の所だけ下げる  3) ドーナツの声は tools/voice_only.py で取り出した物  4) 位置は今の完成版に合わせる
できた音は、AAC の頭の空き（1024サンプル・44.1k＝0.0232秒）を切ってから、画に付ける。
"""
import wave,subprocess,numpy as np
SR=48000; n=int(25.3667*SR)
def rd(f):
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-vn','-f','f32le','-ac','2','-ar','48000','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).astype(float); return np.pad(x,((0,max(0,n-len(x))),(0,0)))[:n]
f,pc,g,v=rd('fa.mka'),rd('../ba.mka'),rd('../ga.mka'),rd('../wv44.wav')
# 1) 土台の音が完成版でどう変わったか（遅れ・高い音の削れ）を、足した音の無い所から求めて引く
T=384; PRE=64; seg=[(5,13),(16.5,18.5),(21.2,23.4)]; r=np.zeros_like(f)
for c in (0,1):
    A=np.zeros(T); B=np.zeros(T)
    for a,b in seg:
        i,j=int(a*SR),int(b*SR); x=np.roll(pc[:,c],-PRE)[i:j]; y=f[i:j,c]; L=2**int(np.ceil(np.log2(len(x)+T))); X=np.fft.rfft(x,L); A+=np.fft.irfft(X*np.conj(X),L)[:T]; B+=np.fft.irfft(np.fft.rfft(y,L)*np.conj(X),L)[:T]
    h=np.linalg.solve(A[np.abs(np.subtract.outer(np.arange(T),np.arange(T)))]+np.eye(T)*A[0]*1e-4,B); L=2**int(np.ceil(np.log2(n+T))); r[:,c]=f[:,c]-np.fft.irfft(np.fft.rfft(np.roll(pc[:,c],-PRE),L)*np.fft.rfft(h,L),L)[:n]
db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9); print('足した音の無い所の残り %.1f dB（完成版は %.1f dB）'%(db(r[6*SR:13*SR]),db(f[6*SR:13*SR])))
# 足した音の所だけ通す（ほかの所の小さい残りは消す）
on=np.zeros(n); 
for a,b in ((.0,1.95),(1.85,3.40),(18.70,21.10)): on[int(a*SR):int(b*SR)]=1
k=int(.06*SR); on=np.convolve(on,np.ones(k)/k,'same'); r*=on[:,None]
# 2) 本編の曲：声の所だけ下げる。声と声の間で上げ下げしない
P=[(0,.33),(1.60,.33),(1.85,.80),(2.50,.80),(2.72,.55),(4.90,.55),(5.15,1.0),(5.70,1.0),(5.92,.52),(6.85,.52),(7.30,1.12),(13.00,1.12),(13.25,.62),(15.70,.62),(16.05,1.12),(21.45,1.12),(21.70,.62),(22.40,.62),(22.70,1.05),(23.50,1.05),(23.75,.62),(25.37,.62)]
t=np.arange(n)/SR; d=int(round(.0019*SR)); m=g*np.interp(t,*np.array(P).T)[:,None]
def hp(x,fc):
    X=np.fft.rfft(x,axis=0); q=np.fft.rfftfreq(len(x),1/SR); H=1/np.sqrt(1+(fc/np.maximum(q,1e-3))**4); return np.fft.irfft(X*H[:,None],len(x),axis=0)
s=hp(g,2000); w=((t>.44)&(t<1.10))|((t>3.84)&(t<4.60)); w=np.convolve(w.astype(float),np.ones(480)/480,'same'); m+=s*1.6*w[:,None]
# 3) ドーナツの声（元の秒・動画の秒のずれ・倍）
v=hp(v,70); S=[(4.86,7.12,-2.1333,2.6),(7.66,8.66,-1.7667,2.7),(11.02,11.60,2.1833,1.35),(12.08,13.62,2.1833,1.35),(19.54,20.34,2.1833,.9),(21.40,22.96,2.3833,2.45)]; V=np.zeros((n,2))
for a,b,o,k in S:
    x=v[int(a*SR):int(b*SR)].copy()*k; e=int(.02*SR); x[:e]*=np.linspace(0,1,e)[:,None]; e=int(.06*SR); x[-e:]*=np.linspace(1,0,e)[:,None]; i=int(round((a+o)*SR)); j=min(n,i+len(x)); V[i:j]+=x[:j-i]
def lag(x,y,w):   # y に対する x の遅れ（サンプル）
    o=[]
    for a,b in w:
        i,j=int(a*SR),int(b*SR); N=2*(j-i); c=np.fft.irfft(np.fft.rfft(y[i:j].mean(1),N)*np.conj(np.fft.rfft(x[i:j].mean(1),N))); k=int(np.argmax(c)); o.append(k-N if k>N//2 else k)
    return o
lm=lag(m,f,((7.5,10),(10,13),(16.5,18.5),(22.7,23.5))); lv=lag(V,f,((2.8,4.7),(6.0,6.8),(14.3,15.6),(21.75,22.3),(24.0,25.2))); print('今の完成版に合わせるずらし：曲',[round(x/48,1) for x in lm],'声',[round(x/48,1) for x in lv],'ミリ秒')
dm,dv=int(np.median(lm)),int(np.median(lv)); m=np.roll(m,dm,0); m[:max(dm,0)]=0; V=np.roll(V,dv,0); V[:max(dv,0)]=0; d=0; B=m+V; y=r+B
# 4) 大きすぎる山だけをおさえる
pk=np.abs(y).max(1); q=int(.004*SR); env=np.array([pk[max(0,i-q):i+q].max() for i in range(0,n,q)]); gn=np.minimum(1,.89/np.maximum(env,1e-6)); gn=np.minimum.reduce([np.roll(gn,k) for k in range(-3,4)]); y*=np.interp(np.arange(n),np.arange(0,n,q)[:len(gn)],gn)[:,None]; e=int(.04*SR); y[-e:]*=np.linspace(1,0,e)[:,None]
print('一番大きい山 %.2f・おさえた所 %.2f秒ぶん'%(np.abs(y).max(),(gn<.999).sum()*q/SR))
for nm,x in (('new.wav',y),('new_v.wav',np.roll(V,d,0)),('new_m.wav',np.roll(m,d,0)),('added.wav',r)):
    z=wave.open(nm,'wb'); z.setnchannels(2); z.setsampwidth(2); z.setframerate(SR); z.writeframes((np.clip(x,-.999,.999)*32767).round().astype('<i2').tobytes()); z.close()
mo=lambda x:x.mean(1); h=2400; E=lambda x:np.array([db(mo(x)[j:j+h]) for j in range(0,n-h,h)]); ev,em=E(V),E(m)
for nm,a,c in (('菌糸が勝つと思う…',2.76,4.79),('なんか勝つ気がする',5.93,6.80),('おお',13.26,13.66),('今のとこ…',14.30,15.62),('勝った！',21.75,22.33),('GG',23.95,25.28)):
    p=ev[int(a*20)+1:int(c*20)]; o=em[int(a*20)+1:int(c*20)]; print('%-10s 声の山 %.0f・言葉のすき間 %.0f／本編の曲 %.0f'%(nm,np.percentile(p,90),p.min(),np.median(o)))
