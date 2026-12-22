#!/bin/bash
# 最強の木の土台を作る。
#   元の 0.40〜21.15秒を使う（0〜0.4秒は再生ボタンの印が木に重なる。21.2秒からは一時停止の印が出る）。
#   全員が同時にしゃべる所（元の 10.40〜12.70秒）は2倍速。できあがり 19.60秒。
#   英語の字は、すぐ下（「IT'S HIM」の所だけ上）の画を写して消す。
#   wood_game.mp4 の音は +6.5dB（元が −23 LUFS と小さいため。とがった所は −1dB でおさえる）。wood_base720.mp4 は元の大きさ（見本づくり用）。
# 使い方: build_base.sh <元.mp4> <出力フォルダ>
set -e
SRC=$1; OUT=$2; A=0.40; B=21.15; P=10.00; Q=12.30; END=20.75     # P・Q は切った後の秒（＝元の 10.40・12.70）
FEA="format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*min(1,min(Y/10,min(X/10,(W-1-X)/10)))'"
FEB="format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*min(1,min(min(Y/10,(H-1-Y)/10),min(X/10,(W-1-X)/10)))'"
SPEED="split=3[k1][k2][k3];[k1]trim=0:$P,setpts=PTS-STARTPTS[v1];[k2]trim=$P:$Q,setpts=(PTS-STARTPTS)/2[v2];[k3]trim=$Q:$END,setpts=PTS-STARTPTS[v3];[v1][v2][v3]concat=n=3:v=1:a=0"
FC="[0:v]trim=start=$A:end=$B,setpts=PTS-STARTPTS,split=5[m][s1][s2][s3][s4];\
[s1]crop=458:56:131:1114,$FEA[p1];\
[s2]crop=166:56:277:1114,$FEA[p2];\
[s3]crop=338:56:190:1114,$FEA[p3];\
[s4]crop=170:56:275:1000,$FEB[p4];\
[m][p1]overlay=131:1058:enable='lt(t,9.85)'[m1];\
[m1][p2]overlay=277:1058:enable='between(t,12.45,13.47)'[m2];\
[m2][p3]overlay=190:1058:enable='between(t,13.47,17.60)'[m3];\
[m3][p4]overlay=275:1058:enable='between(t,17.60,18.15)'[clean];\
[clean]crop=720:765:0:493,$SPEED,split=2[c1][c2];\
[c1]fps=60,scale=1080:1148:flags=lanczos,format=yuv420p[game];\
[c2]pad=720:1280:0:277:black,fps=30,format=yuv420p[b720];\
[0:a]atrim=start=$A:end=$B,asetpts=PTS-STARTPTS,asplit=3[x1][x2][x3];\
[x1]atrim=0:$P,asetpts=PTS-STARTPTS,afade=t=out:st=9.99:d=0.01[a1];\
[x2]atrim=$P:$Q,asetpts=PTS-STARTPTS,atempo=2.0,afade=t=in:st=0:d=0.01,afade=t=out:st=1.14:d=0.01[a2];\
[x3]atrim=$Q:$END,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.01[a3];\
[a1][a2][a3]concat=n=3:v=0:a=1,asplit=2[ao1r][ao2];\
[ao1r]volume=6.5dB,alimiter=limit=0.89:attack=5:release=80:level=false[ao1]"
ffmpeg -v error -y -i "$SRC" -filter_complex "$FC" \
  -map "[game]" -map "[ao1]" -c:v libx264 -crf 16 -preset medium -c:a aac -b:a 192k "$OUT/wood_game.mp4" \
  -map "[b720]" -map "[ao2]" -c:v libx264 -crf 17 -preset medium -c:a aac -b:a 192k "$OUT/wood_base720.mp4"
# 顔の小窓（声は土台に入っているので、こちらは無音）。同じ所を2倍速にして、土台と秒を合わせる
ffmpeg -v error -y -i "$SRC" -f lavfi -i anullsrc=r=48000:cl=stereo -filter_complex \
  "[0:v]trim=start=$A:end=$B,setpts=PTS-STARTPTS,crop=568:320:136:41,$SPEED,fps=60,scale=720:406:flags=lanczos,format=yuv420p[v]" -map "[v]" -map 1:a -shortest \
  -c:v libx264 -crf 17 -preset medium -c:a aac -b:a 96k "$OUT/wood_wipe.mp4"
for f in wood_game wood_base720 wood_wipe; do
  echo "$f: $(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate:format=duration -of csv=p=0 "$OUT/$f.mp4" | tr '\n' ' ')"
done
