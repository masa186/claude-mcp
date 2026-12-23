#!/bin/bash
# 核爆弾（Wanna_Gamer「How Bro Survived That」・48.7秒）の土台を作る。
#   形は2つ（3つ目の引数。書かなければ 20）：
#     20 ＝ 20.03秒。頭〜核爆弾を置くまでは 14 と同じ。サイレン・爆発・爆発の後の無音・外へ出る所・
#          大穴から岩盤の箱までのカメラの動きを、元の速さのまま残す
#     14 ＝ 14.10秒。フタ・水・サイレン・斧の所まで詰めた形（詰めすぎ。plan.md 9節）
#   数字は元の動画のコマ番号（1秒30コマ）。黒曜石の箱を作る所だけ3倍速。箱の中の暗い所は明るくする。
#   最後は、岩盤の箱の中のスケルトンに1.7倍で寄る（元のままだと、スマホでは小さすぎて見えない）。
#   ゲームの画は y280〜1043（上の46行を切って、たて横の比を 1080×1148 に合わせる）。上の英語の題は入らない。
#   nuke_game<形>.mp4    ＝ 1080×1148・編集アプリのゲームの枠にそのまま置く物（音は一番大きい所を −1dB でおさえる）
#   nuke_base720_<形>.mp4 ＝ 720×1280・見本づくり用（tools/clip_hook.py に渡す。音は元の大きさ）
# 使い方: nuke_base.sh <元.mp4> <出力フォルダ> [20|14]
set -e
SRC=$1; OUT=$2; FORM=${3:-20}
SOFT="eq=gamma=1.2:saturation=1.15"                              # 洞くつ・外の大穴：少しだけ
MID="curves=all='0/0 0.08/0.20 0.25/0.45 0.6/0.80 1/1'"          # 箱を作る・核爆弾を置く
STRONG="curves=all='0/0 0.08/0.28 0.25/0.55 0.6/0.85 1/1'"       # 箱の中（フタ・水・待つ・爆発）
ZOOM="crop=424:450:153:140,scale=720:764:flags=lanczos"         # 最後：スケルトンに寄る
ZOOMS="$SOFT,$ZOOM"                                              # 寄り＋少し明るく（20 の形。前の画と明るさをそろえる）
# 始めのコマ 終わりのコマ 速さ 明るさ    ＃ 元の秒 → 土台の秒：中身
if [ "$FORM" = 14 ]; then
SEGS=(
"182 245 1 SOFT"      #  6.07〜 8.17 →  0.00〜 2.10  ダイヤを掘る横にスケルトンが来て、矢を撃つ
"404 512 3 MID"       # 13.47〜17.07 →  2.10〜 3.30  黒曜石で自分を囲う（3倍速）
"653 700 1 MID"       # 21.77〜23.33 →  3.30〜 4.87  箱の上から核爆弾を出して、置く（置くのは 4.33）
"722 747 1 MID"       # 24.07〜24.90 →  4.87〜 5.70  火打石で火を付ける（5.2ごろ）。核爆弾が下へ落ちる
"770 785 1 STRONG"    # 25.67〜26.17 →  5.70〜 6.20  木の板でフタ
"843 864 1 STRONG"    # 28.10〜28.80 →  6.20〜 6.90  足元に水
"1068 1149 1 STRONG"  # 35.60〜38.30 →  6.90〜 9.60  サイレン → 無音で暗い（7.30〜7.80）→ 爆発（7.80〜）
"1272 1283 1 STRONG"  # 42.40〜42.77 →  9.60〜 9.97  斧でフタをこわす
"1283 1304 1 NONE"    # 42.77〜43.47 →  9.97〜10.67  空が見える
"1332 1359 1 SOFT"    # 44.40〜45.30 → 10.67〜11.57  外：地面が全部消えている
"1383 1401 1 NONE"    # 46.10〜46.70 → 11.57〜12.17  岩盤の箱が見える（引きの画）
"1401 1459 1 ZOOM"    # 46.70〜48.63 → 12.17〜14.10  箱の中のスケルトンに寄る
)
else
SEGS=(
"182 245 1 SOFT"      #  6.07〜 8.17 →  0.00〜 2.10  ダイヤを掘る横にスケルトンが来て、矢を撃つ
"404 512 3 MID"       # 13.47〜17.07 →  2.10〜 3.30  黒曜石で自分を囲う（3倍速）
"653 752 1 MID"       # 21.77〜25.07 →  3.30〜 6.60  核爆弾を出す → 置く（4.33）→ 火打石で火（5.9ごろ）→ 下へ落ちる
"768 788 1 STRONG"    # 25.60〜26.27 →  6.60〜 7.27  木の板でフタ
"838 872 1 STRONG"    # 27.93〜29.07 →  7.27〜 8.40  足元に水
"1020 1179 1 STRONG"  # 34.00〜39.30 →  8.40〜13.70  サイレン2秒 → 無音で暗い（10.40〜10.90）→ 爆発（10.90〜13.70・元の長さのまま）
"1179 1194 1 STRONG"  # 39.30〜39.80 → 13.70〜14.20  爆発の後の無音
"1257 1283 1 STRONG"  # 41.90〜42.77 → 14.20〜15.07  斧でフタをこわす
"1283 1305 1 NONE"    # 42.77〜43.50 → 15.07〜15.80  空が見える
"1332 1401 1 SOFT"    # 44.40〜46.70 → 15.80〜18.10  大穴を見回す → 自分の黒曜石の箱 → カメラが動いて岩盤の箱（切らずに1本）
"1401 1459 1 ZOOMS"   # 46.70〜48.63 → 18.10〜20.03  箱の中のスケルトンに寄る
)
fi
N=${#SEGS[@]}
FC="[0:v]crop=720:764:0:280,split=$N"; for i in $(seq 0 $((N-1))); do FC+="[c$i]"; done
FC+=";[0:a]asplit=$N"; for i in $(seq 0 $((N-1))); do FC+="[x$i]"; done; FC+=";"
CAT=""
for i in $(seq 0 $((N-1))); do
  read a b sp look <<< "${SEGS[$i]}"
  case $look in SOFT) L=$SOFT;; MID) L=$MID;; STRONG) L=$STRONG;; ZOOM) L=$ZOOM;; ZOOMS) L=$ZOOMS;; *) L=null;; esac
  ta=$(awk "BEGIN{printf \"%.5f\", $a/30}"); tb=$(awk "BEGIN{printf \"%.5f\", $b/30}"); d=$(awk "BEGIN{printf \"%.5f\", ($b-$a)/30/$sp-0.008}")
  AT=""; [ "$sp" = 3 ] && AT=",atempo=2.0,atempo=1.5"
  FC+="[c$i]trim=start_frame=$a:end_frame=$b,setpts=(PTS-STARTPTS)/$sp,fps=30,$L,setsar=1,format=yuv420p[v$i];"
  FC+="[x$i]atrim=start=$ta:end=$tb,asetpts=PTS-STARTPTS$AT,afade=t=in:st=0:d=0.008,afade=t=out:st=$d:d=0.008[a$i];"
  CAT+="[v$i][a$i]"
done
FC+="${CAT}concat=n=$N:v=1:a=1[vc][ac];[vc]split=2[g1][g2];"
FC+="[g1]scale=1080:1148:flags=lanczos,format=yuv420p[game];[g2]pad=720:1280:0:277:black,format=yuv420p[b720];"
FC+="[ac]asplit=2[ao1r][ao2];[ao1r]alimiter=limit=0.89:attack=5:release=80:level=false[ao1]"
ffmpeg -v error -y -i "$SRC" -filter_complex "$FC" \
  -map "[game]" -map "[ao1]" -c:v libx264 -crf 16 -preset medium -c:a aac -b:a 192k "$OUT/nuke_game$FORM.mp4" \
  -map "[b720]" -map "[ao2]" -c:v libx264 -crf 17 -preset medium -c:a aac -b:a 192k "$OUT/nuke_base720_$FORM.mp4"
for f in nuke_game$FORM nuke_base720_$FORM; do
  echo "$f: $(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate:format=duration -of csv=p=0 "$OUT/$f.mp4" | tr '\n' ' ')"
done
