#!/bin/bash
# Lag aura のドーナツの小窓を作る（DrDonut Clips「biggest build in minecraft」・11.33秒・本人は話していない）。
#   顔カメラ＝元の y0〜404（720×405）。中は切らない・速さも変えない。音は入れない（元は曲だけ）。
#   頭の1.80秒は最初のコマで止める（元の0〜2秒はほとんど動いていない）。
#     → 両手が頭へ行く所（元の3.0〜3.4秒）が、土台の衝撃（4.90秒）のすぐ後の 4.8〜5.2秒に来る。両手で口をおさえるのは 10.0秒〜。場面が変わる 13.10秒で終わる
#   下に「※別の動画への反応」の字を焼き込む（付け忘れを防ぐ）
#   lag_wipe.mp4      ＝ 720×480（顔 720×405 ＋ 字の帯 75）。編集アプリで横340にして、いつもの場所（x0・y441）に置く
#   lag_game_wipe.mp4 ＝ 土台 lag_game.mp4 に小窓を重ねた物（1080×1148）
# 使い方: lag_wipe.sh <ドーナツ.mp4> <土台 lag_game.mp4> <出力フォルダ>
set -e
DD=$1; GAME=$2; OUT=$3; HOLD=1.8
python3 -I - "$OUT/label.png" <<'E'
import sys
from PIL import Image, ImageDraw, ImageFont
im=Image.new('RGB',(720,75),(0,0,0)); d=ImageDraw.Draw(im)
f=ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf',58)
d.text((360,38),'※別の動画への反応',font=f,fill=(255,255,255),anchor='mm',stroke_width=1,stroke_fill=(255,255,255)); im.save(sys.argv[1])
E
ffmpeg -v error -y -i "$DD" -loop 1 -i "$OUT/label.png" -f lavfi -i anullsrc=r=48000:cl=stereo -filter_complex \
 "[0:v]crop=720:405:0:0,tpad=start_duration=$HOLD:start_mode=clone,fps=30,pad=720:480:0:0:black,setsar=1[f];[f][1:v]overlay=0:405:shortest=1,format=yuv420p[v]" \
 -map "[v]" -map 2:a -t 13.1 -c:v libx264 -crf 16 -preset medium -c:a aac -b:a 64k "$OUT/lag_wipe.mp4"
ffmpeg -v error -y -i "$GAME" -i "$OUT/lag_wipe.mp4" -filter_complex \
 "[1:v]scale=340:226:flags=lanczos[w];[0:v][w]overlay=0:25:eof_action=pass,format=yuv420p[v]" -map "[v]" -map 0:a -c:v libx264 -crf 16 -preset medium -c:a copy "$OUT/lag_game_wipe.mp4"
rm -f "$OUT/label.png"
for f in lag_wipe lag_game_wipe; do echo "$f: $(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate:format=duration -of csv=p=0 "$OUT/$f.mp4" | tr '\n' ' ')"; done
