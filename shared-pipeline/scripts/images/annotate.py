"""Draw OCR boxes (red) and ids (blue) on an image. usage: annotate.py in.png ocr.json out.png"""
import sys, json
from PIL import Image, ImageDraw, ImageFont
im = Image.open(sys.argv[1]).convert('RGB'); d = ImageDraw.Draw(im)
f = ImageFont.truetype('/home/user/work/fonts_full/NotoSansCJKSC.otf', max(14, im.width // 90))
for l in json.load(open(sys.argv[2]))['lines']:
    d.rectangle([l['x0'], l['y0'], l['x1'], l['y1']], outline=(255, 0, 0), width=2)
    d.text((l['x0'], max(0, l['y0'] - f.size - 1)), str(l['id']), fill=(0, 0, 255), font=f)
im.save(sys.argv[3])
