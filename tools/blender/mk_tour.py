import sys,base64,io
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
tpl,a,b,out,q=sys.argv[1:6]
h=open(tpl,encoding='utf-8').read()
for k,p in (('@@A@@',a),('@@B@@',b)):
    s=io.BytesIO(); Image.open(p).convert('RGB').save(s,'JPEG',quality=int(q),optimize=True,progressive=False); h=h.replace(k,'data:image/jpeg;base64,'+base64.b64encode(s.getvalue()).decode())
open(out,'w',encoding='utf-8').write(h); print(len(h)//1024,'KB')
