#!/bin/bash
# 見本用の下ごしらえ：0〜9.0そのまま／9.0〜13.167を3倍速／古代都市は場面を選んで明るくする。音は古代都市の所だけ元の曲を切らずに流す
set -e
SRC=$1; OUT=$2; W=$3
G="eq=gamma=1.6:saturation=1.15,drawbox=x=0:y=0:w=720:h=258:color=black:t=fill,drawbox=x=0:y=1025:w=720:h=255:color=black:t=fill"
ffmpeg -loglevel error -y -i "$SRC" -filter_complex "
[0:v]trim=0:9.0,setpts=PTS-STARTPTS[v0];
[0:v]trim=9.0:13.1667,setpts=(PTS-STARTPTS)/3[v1];
[0:v]trim=13.1667:14.8667,setpts=PTS-STARTPTS,$G[s1a];
[0:v]trim=14.8667:16.4667,setpts=PTS-STARTPTS,$G[s1b];
[0:v]trim=16.4667:18.1333,setpts=PTS-STARTPTS,$G[s2];
[0:v]trim=19.7667:21.4333,setpts=PTS-STARTPTS,$G[s4];
[0:v]trim=23.1:24.7333,setpts=PTS-STARTPTS,$G[s6];
[0:v]trim=24.7333:25.5667,setpts=PTS-STARTPTS,$G[s7];
[v0][v1][s1a][s1b][s2][s4][s6][s7]concat=n=8:v=1:a=0,fps=30[v];
[0:a]atrim=0:9.0,asetpts=PTS-STARTPTS[a0];
[0:a]atrim=9.0:13.1667,asetpts=PTS-STARTPTS,atempo=2.0,atempo=1.5,volume=0.8[a1];
[0:a]atrim=13.1667:22.3,asetpts=PTS-STARTPTS[a2];
[a0][a1][a2]concat=n=3:v=0:a=1,afade=t=out:st=19.1:d=0.35[a]" -map "[v]" -map "[a]" -c:v libx264 -crf 17 -preset fast -c:a aac -b:a 160k -shortest "$OUT"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT"
