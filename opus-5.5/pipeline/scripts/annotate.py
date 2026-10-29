"""Draw OCR line boxes with their ids. usage: annotate.py orig.png ocr.json out.png"""
import sys, json
from PIL import Image, ImageDraw, ImageFont
img = Image.open(sys.argv[1]).convert('RGB'); o = json.load(open(sys.argv[2]))
d = ImageDraw.Draw(img); f = ImageFont.truetype('/home/user/work/fonts/NotoSansCJKSC.otf', 18)
for l in o['lines']:
    d.rectangle([l['x0'], l['y0'], l['x1'], l['y1']], outline=(255, 0, 0), width=2)
    d.text((l['x0'], max(0, l['y0'] - 18)), str(l['id']), fill=(0, 0, 255), font=f)
img.save(sys.argv[3])
