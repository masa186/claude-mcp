#!/bin/bash
# Lag aura（Ilikeapples・30.5秒）の土台を作る。中は1回も切らない。頭だけを決めて、最後まで1本で使う。
#   始める所（3つ目の引数）：元の秒。書かなければ 9.50（2曲目が始まる所）
#   ゲームの画は元の y277〜1002・左右を18ずつ切って 1080×1148 の枠に合わせる。作者の透かし（@IlikeappI3s）は残る
#   lag_game<印>.mp4 ＝ 1080×1148・編集アプリのゲームの枠にそのまま置く物／lag_base720<印>.mp4 ＝ 見本づくり用
# 使い方: lag_base.sh <元.mp4> <出力フォルダ> [始める秒] [印]
set -e
SRC=$1; OUT=$2; A=${3:-9.50}; T=${4:-}
ffmpeg -v error -y -ss "$A" -i "$SRC" -filter_complex \
 "[0:v]crop=684:726:18:277,split=2[a][b];[a]scale=1080:1148:flags=lanczos,setsar=1,fps=30,format=yuv420p[g];[b]scale=720:764:flags=lanczos,setsar=1,pad=720:1280:0:277:black,fps=30,format=yuv420p[p];[0:a]afade=t=in:st=0:d=0.02,asplit=2[x][y]" \
 -map "[g]" -map "[x]" -c:v libx264 -crf 16 -preset medium -c:a aac -b:a 192k "$OUT/lag_game$T.mp4" \
 -map "[p]" -map "[y]" -c:v libx264 -crf 17 -preset medium -c:a aac -b:a 192k "$OUT/lag_base720$T.mp4"
for f in lag_game$T lag_base720$T; do echo "$f: $(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate:format=duration -of csv=p=0 "$OUT/$f.mp4" | tr '\n' ' ')"; done
