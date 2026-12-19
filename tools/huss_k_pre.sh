#!/bin/bash
# ハスハス：ケーキの型の見本用の下ごしらえ。頭1.95秒 → 爆発の先出し（元の17.35〜19.10秒）→ 白い光で戻る → 元の1.95秒から。登録ボタンの所（20.07〜23.23）は抜く
set -e
SRC=$1; OUT=$2
ffmpeg -loglevel error -y -i "$SRC" -filter_complex "
[0:v]trim=0:1.95,setpts=PTS-STARTPTS[v0];
[0:v]trim=17.35:19.10,setpts=PTS-STARTPTS[v1];
[0:v]trim=1.95:20.07,setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.17:color=white,drawbox=x=0:y=0:w=720:h=276:color=black:t=fill,drawbox=x=0:y=1008:w=720:h=272:color=black:t=fill[v2];
[0:v]trim=23.23:28.66,setpts=PTS-STARTPTS[v3];
[v0][v1][v2][v3]concat=n=4:v=1:a=0,fps=30[v];
[0:a]atrim=0:1.95,asetpts=PTS-STARTPTS,afade=t=out:st=1.90:d=0.05[a0];
[0:a]atrim=17.35:19.10,asetpts=PTS-STARTPTS,volume=0.8,afade=t=in:st=0:d=0.03,afade=t=out:st=1.65:d=0.10[a1];
[0:a]atrim=1.95:20.07,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.05[a2];
[0:a]atrim=23.23:28.66,asetpts=PTS-STARTPTS[a3];
[a0][a1][a2][a3]concat=n=4:v=0:a=1[a]" -map "[v]" -map "[a]" -c:v libx264 -crf 17 -preset fast -c:a aac -b:a 160k "$OUT"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT"
