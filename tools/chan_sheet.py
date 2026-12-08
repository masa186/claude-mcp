"""チャンネルごとに上位3本のサムネを横に並べる：python3 -I sheet.py <thumbs> <pick.txt> <out.jpg> name1,name2,..."""
import sys
from PIL import Image, ImageDraw, ImageFont
d, pick, out, names = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(',')
rows = [l.rstrip('\n').split('\t') for l in open(pick, encoding='utf-8')]
F = ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', 17)
W, H, LW = 180, 320, 150
img = Image.new('RGB', ((W * 3) * 2 + LW * 2, (H + 44) * ((len(names) + 1) // 2)), 'white')
dr = ImageDraw.Draw(img)
for i, n in enumerate(names):
    ox, oy = (i % 2) * (W * 3 + LW), (i // 2) * (H + 44)
    y = oy + 6
    for k in range(0, len(n), 8):
        dr.text((ox + 4, y), n[k:k + 8], fill='black', font=F); y += 22
    vs = [r for r in rows if r[0] == n][:3]
    for j, (_, vid, views, title) in enumerate(vs):
        try:
            im = Image.open('%s/%s_oar2.jpg' % (d, vid)).convert('RGB').resize((W, H))
            img.paste(im, (ox + LW + j * W, oy))
        except Exception as e:
            dr.text((ox + LW + j * W + 4, oy + 4), str(e)[:20], fill='red', font=F)
        dr.text((ox + LW + j * W + 2, oy + H + 2), '%.0f万' % (int(views) / 1e4), fill='red', font=F)
        dr.text((ox + LW + j * W + 2, oy + H + 21), title[:10], fill='black', font=F)
img.save(out, quality=82)
print(img.size)
