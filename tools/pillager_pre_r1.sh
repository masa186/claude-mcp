#!/bin/bash
# ピリジャー作り直し版（12/20）：作戦会議1.30秒（元16.50〜17.80）→ 雨の村（元23.30〜37.33）→ 斬られる所2倍スロー（元37.33〜37.67）→ そのまま（元37.67〜38.20・「バイバイ！」）→ 落ちる所4倍スロー（元38.20〜38.47）。使い方：pillager_pre_r1.sh <まとめSERJEmrsG50.mp4> <出力.mp4>
set -e
SRC=$1; OUT=$2
ffmpeg -loglevel error -y -i "$SRC" -filter_complex "
[0:v]trim=16.50:17.80,setpts=PTS-STARTPTS[v1];
[0:v]trim=23.30:37.3333,setpts=PTS-STARTPTS[v2];
[0:v]trim=37.3333:37.6667,setpts=2*(PTS-STARTPTS)[v3];
[0:v]trim=37.6667:38.2,setpts=PTS-STARTPTS[v4];
[0:v]trim=38.2:38.4667,setpts=4*(PTS-STARTPTS)[v5];
[v1][v2][v3][v4][v5]concat=n=5:v=1:a=0,fps=30,format=yuv420p[v];
[0:a]atrim=16.50:17.80,asetpts=PTS-STARTPTS,afade=t=out:st=1.28:d=0.02[a1];
[0:a]atrim=23.30:37.3333,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.02[a2];
[0:a]atrim=37.3333:37.6667,asetpts=PTS-STARTPTS,atempo=0.5[a3];
[0:a]atrim=37.6667:38.2,asetpts=PTS-STARTPTS[a4];
[0:a]atrim=38.2:38.4667,asetpts=PTS-STARTPTS,atempo=0.5,atempo=0.5,afade=t=out:st=0.85:d=0.2[a5];
[a1][a2][a3][a4][a5]concat=n=5:v=0:a=1,apad=pad_dur=0.5[a]" -map "[v]" -map "[a]" -c:v libx264 -crf 17 -preset fast -c:a aac -b:a 192k -t 17.7667 "$OUT"
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT"
