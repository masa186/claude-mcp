#!/usr/bin/env python3
"""音楽の上に乗った声から、声だけを取り出す（MDX-Net の Kim_Vocal_2）。numpy と onnxruntime だけで動く。23秒の音で約22秒。

使い方: <venv>/bin/python -I tools/voice_only.py <モデル.onnx> <入力の音か動画> <出力.wav>
モデルは Hugging Face の Acapellas/Kim_Vocal_2.onnx（67MB・sha256 の頭 ce74ef3b6a6024ce）。大きいのでここには置かない。
出てくる声は、入力と同じ時間（遅れなし）。
"""
import sys,subprocess,time,wave,numpy as np,onnxruntime as ort
t0=time.time(); model,src,out=sys.argv[1:4]; NF,HOP,DF,DT=7680,1024,3072,256
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',src,'-f','f32le','-ac','2','-ar','44100','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).T.copy()
o=ort.SessionOptions(); o.intra_op_num_threads=8; S=ort.InferenceSession(model,o,providers=['CPUExecutionProvider']); I=S.get_inputs()[0]; print(I.name,I.shape)
W=np.hanning(NF+1)[:-1].astype(np.float32); CH=HOP*(DT-1); TR=NF//2; GEN=CH-2*TR
def stft(a):   # a: 2 x CH
    p=np.pad(a,((0,0),(TR,TR)),mode='reflect'); f=np.stack([p[:,i*HOP:i*HOP+NF]*W for i in range(DT)],1); return np.fft.rfft(f,axis=2).transpose(0,2,1)   # 2,bins,T
def istft(Z):
    f=np.fft.irfft(Z.transpose(0,2,1),n=NF,axis=2)*W; y=np.zeros((2,CH+NF)); n=np.zeros(CH+NF)
    for i in range(DT): y[:,i*HOP:i*HOP+NF]+=f[:,i]; n[i*HOP:i*HOP+NF]+=W**2
    return (y/np.maximum(n,1e-8))[:,TR:-TR]
def run(a):
    Z=stft(a)[:,:DF]; X=np.stack([Z[0].real,Z[0].imag,Z[1].real,Z[1].imag])[None].astype(np.float32); X[:,:,:3]=0
    Y=(S.run(None,{I.name:X})[0]-S.run(None,{I.name:-X})[0])/2; Y=Y[0]; O=np.zeros((2,NF//2+1,DT),complex); O[0,:DF]=Y[0]+1j*Y[1]; O[1,:DF]=Y[2]+1j*Y[3]; return istft(O)
n=x.shape[1]; pad=GEN-n%GEN; p=np.concatenate([np.zeros((2,TR),np.float32),x,np.zeros((2,pad+TR),np.float32)],1); R=[]
for k in range((n+pad)//GEN): R.append(run(p[:,k*GEN:k*GEN+CH])[:,TR:-TR]); print('%d/%d %.0f秒'%(k+1,(n+pad)//GEN,time.time()-t0),flush=True)
y=(np.concatenate(R,1)[:,:n]*1.009).T; w=wave.open(out,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100); w.writeframes((np.clip(y,-1,1)*32767).astype('<i2').tobytes()); w.close()
