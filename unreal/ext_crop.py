# Вырезка 16:9 из кадра 1920×1620 (960×810): сдвиг объектива — вертикали прямые, горизонт на 3/4 высоты.
# python -I ext_crop.py <папка кадров> <kalit_ext_cams.json>
import json, os, sys
from PIL import Image
d, cfg = sys.argv[1], json.load(open(sys.argv[2], encoding='utf-8'))
W, H = cfg['res']
for f in sorted(os.listdir(d)):
    name, ext = os.path.splitext(f)
    if ext.lower() != '.png' or name.endswith('_16x9') or name not in cfg['crops']:
        continue
    im = Image.open(os.path.join(d, f))
    k = im.width / W
    y0, y1 = cfg['crops'][name]
    im.crop((0, round(y0 * k), im.width, round(y1 * k))).save(os.path.join(d, name + '_16x9.png'))
    print('вырезка', name, im.size, '->', (im.width, round((y1 - y0) * k)))
