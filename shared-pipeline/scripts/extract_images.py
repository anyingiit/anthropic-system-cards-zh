"""Extract embedded raster images of a card: images/orig/pPPP_i.png + images/meta.json.
usage: extract_images.py <key>   (works in /home/user/cards/<key>/images, mirrored later)"""
import sys, json, os
import pymupdf

K = sys.argv[1]
SRC = f'/mnt/project-files/{K}-zh/src/original.pdf'
OUT = f'/home/user/cards/{K}/images'
os.makedirs(f'{OUT}/orig', exist_ok=True)
doc = pymupdf.open(SRC)
meta = []
for pno, page in enumerate(doc, 1):
    for i, info in enumerate(page.get_images(full=True)):
        xref, smask = info[0], info[1]
        rects = [list(r) for r in page.get_image_rects(xref)]
        if not rects:
            continue
        pix = pymupdf.Pixmap(doc, xref)
        if smask:
            try:
                pix = pymupdf.Pixmap(pix, pymupdf.Pixmap(doc, smask))
            except Exception:
                pass
        if pix.n - pix.alpha >= 4:
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
        name = f'p{pno:03d}_{i}.png'
        pix.save(f'{OUT}/orig/{name}')
        meta.append(dict(page=pno, xref=xref, name=name, w=pix.width, h=pix.height, rects=rects, smask=smask))
json.dump(meta, open(f'{OUT}/meta.json', 'w'), indent=1)
print(K, len(meta), 'images')
