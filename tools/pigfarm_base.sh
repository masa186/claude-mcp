#!/bin/bash
# 豚小屋 k5 の土台（字・声・丸なし）を作る。docs/pigfarm/plan.md 12節の形。
#   bash make_base.sh <元の k.mp4> <出力.mp4>
# 映像（元のコマ番号で選ぶ。元は 1/30 秒ちょうどのきざみ・コマ n ＝ n/30 秒）
#   コマ 59〜314   ：元 1.9667〜10.4667秒 をふつうの速さ（256コマ・土台 0〜8.5333秒）
#   コマ 315〜767  ：1つおき（315,317,…,767）＝2倍速（227コマ・土台 8.5333〜16.1秒）
#   コマ 769〜867  ：ふつうの速さ（99コマ・土台 16.1〜19.4秒）
#   合計 582コマ ＝ 19.400秒
# 曲（元の音。44.1kHz のまま。サンプル番号で切る：1コマ＝1470サンプル）
#   a1 ＝ 元 1.96667〜9.54秒（サンプル 86730〜420714）  … 9.50秒より 0.04秒のばす
#   a2 ＝ 元 17.01〜28.91667秒（サンプル 750141〜1275225）… 17.05秒より 0.04秒早く始める
#   a1 の最後 0.08秒と a2 の最初 0.08秒を重ねる（acrossfade・qsin＝音の大きさが下がらない形）
#   → 全体 855540サンプル ＝ 19.400秒。元17.05秒 は 土台 7.5333秒 に来る（つなぎ目より後の秒はずれない）
#   頭に 0.01秒・終わりに 0.02秒の小さなフェード（切り口のプチッをふせぐ。長さは変わらない）
set -e
SRC="$1"; OUT="$2"
ffmpeg -v error -y -i "$SRC" -filter_complex "\
[0:v]select='between(n,59,314)+between(n,315,767)*not(mod(n-315,2))+between(n,769,867)',setpts=N/(30*TB),\
scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p[v];\
[0:a]atrim=start_sample=86730:end_sample=420714,asetpts=N/SR/TB[a1];\
[0:a]atrim=start_sample=750141:end_sample=1275225,asetpts=N/SR/TB[a2];\
[a1][a2]acrossfade=d=0.08:c1=qsin:c2=qsin,afade=t=in:st=0:d=0.01,afade=t=out:st=19.38:d=0.02[a]" \
  -map "[v]" -map "[a]" -fps_mode cfr -r 30 \
  -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -threads 2 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -c:a aac -b:a 192k -ar 44100 -ac 2 -movflags +faststart "$OUT"
ffprobe -v error -show_entries format=duration:stream=index,codec_name,width,height,r_frame_rate,nb_frames,duration,sample_rate,channels,pix_fmt,bit_rate -of compact "$OUT"
