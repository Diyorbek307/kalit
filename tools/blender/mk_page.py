# -*- coding: utf-8 -*-
"""Собирает веб-страницу квартиры: круговой обзор (3 точки) + кадры. Один HTML, без внешних файлов.
python mk_page.py <папка с кадрами> <куда.html>"""
import sys, base64, io, os
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
src, out = sys.argv[1:3]
here = os.path.dirname(os.path.abspath(__file__))
h = open(os.path.join(here, 'apartment_tpl.html'), encoding='utf-8').read()


def b64(p, q, w=None):
    i = Image.open(p).convert('RGB')
    if w and i.width > w:
        i = i.resize((w, round(i.height * w / i.width)), Image.LANCZOS)
    s = io.BytesIO(); i.save(s, 'JPEG', quality=q, optimize=True, progressive=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(s.getvalue()).decode()


for k, n in (('A', 'pano_living'), ('B', 'pano_kitchen'), ('C', 'pano_dining')):
    p = os.path.join(src, n + '.png')
    h = h.replace('@@%s@@' % k, b64(p, 84)).replace('@@%sLOW@@' % k, b64(p, 60, 1024))
for i, n in enumerate(('01_living', '02_kitchen', '03_overview', '04_sofa', '05_dining', '06_throw')):
    h = h.replace('@@F%d@@' % i, b64(os.path.join(src, n + '.jpg'), 86, 2000))
assert '@@' not in h, h[h.index('@@'):][:40]
open(out, 'w', encoding='utf-8').write(h)
print(out, len(h) // 1024, 'КБ')
