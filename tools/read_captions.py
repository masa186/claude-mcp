# 題が「#」だけの動画を見つけるために、画の中の字（上の英語の題など）を機械に読ませる（docs/material_1230.md）
# 使い方：python3 -I tools/read_captions.py <動画の番号の一覧.json> <置き場> [何番目/いくつ] [秒]
#   一覧は ["11文字の番号", …]。真ん中のコマ（oar2・無ければ hq2）を YouTube から取り、<置き場>/cap_<何番目>.json に書く。
#   時間が来たら止まり、もう一度動かすと続きから読む。4つに分けて同時に動かすと、1分で約400本。
# いる物：numpy・Pillow・rapidocr_onnxruntime。YouTube の検索の回数は使わない。403・407・429 が出たら止まる。
import os,sys,json,time,io,urllib.request,urllib.error
os.environ['OMP_NUM_THREADS']='1'
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR
L=json.load(open(sys.argv[1])); D=sys.argv[2]; a,b=map(int,(sys.argv[3] if len(sys.argv)>3 else '0/1').split('/')); lim=float(sys.argv[4]) if len(sys.argv)>4 else 50
P='%s/cap_%d.json'%(D,a); R=json.load(open(P)) if os.path.exists(P) else {}; T=time.time(); n=0; E=RapidOCR(intra_op_num_threads=1,inter_op_num_threads=1,use_angle_cls=False)
def get(v):
    for k in ('oar2','hq2'):
        try: return Image.open(io.BytesIO(urllib.request.urlopen('https://i.ytimg.com/vi/%s/%s.jpg'%(v,k),timeout=12).read())).convert('RGB')
        except urllib.error.HTTPError as e:
            if e.code in (403,407,429): sys.exit('止められた（%d）。続けない'%e.code)
        except Exception: pass
for v in L[a::b]:
    if v in R: continue
    if time.time()-T>lim: break
    im=get(v)
    if im is None: R[v]=''; continue
    w,h=im.size
    if w/h>.7: m=int(h*9/16); im=im.crop(((w-m)//2,0,(w-m)//2+m,h)); w=m
    if h>720: im=im.resize((int(w*720/h),720))
    try: r,_=E(np.asarray(im)[...,::-1])
    except Exception: r=None
    R[v]=' / '.join(x[1] for x in (r or [])); n+=1
json.dump(R,open(P,'w'),ensure_ascii=False); print(a,'読んだ',n,'合計',len(R),'/',len(L[a::b]))
