# -*- coding: utf-8 -*-
"""Доводка рендера до вида фотографии на своём компьютере: Realistic Vision 5.1 + ControlNet Tile (CreativeML OpenRAIL-M / OpenRAIL, коммерция можно).
Кадр режется на перекрывающиеся плитки, каждая проявляется с опорой на рендер, швы сходятся плавно. Крупные формы и цвет берутся из рендера, от модели только мелкая фактура.
python photo_finish.py куда файл… [s=.35 сила] [c=1.0 держать рендер] [steps=24] [keep=.0 доля исходника] [up=1.0] [hold=x0,y0,x1,y1/… вывески из рендера] [p="что на снимке"]"""
import sys, os, numpy as np, cv2, torch, time
ROOT = os.environ.get('PHOTO_AI', 'C:/Users/USER/Documents/Kalit Blender/photo_ai'); M = ROOT + '/models/'
A = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x and not os.path.exists(x)); F = [x for x in sys.argv[1:] if '=' not in x or os.path.exists(x)]; out, F = F[0], F[1:]; os.makedirs(out, exist_ok=True); g = lambda k, d: float(A.get(k, d))
from diffusers import StableDiffusionControlNetImg2ImgPipeline as Pipe, ControlNetModel, AutoencoderKL, UniPCMultistepScheduler
from PIL import Image
dt = torch.float16; cn = ControlNetModel.from_single_file(M + 'tile.safetensors', torch_dtype=dt); vae = AutoencoderKL.from_single_file(M + 'vae.safetensors', torch_dtype=dt)
pipe = Pipe.from_single_file(M + 'rv51.safetensors', controlnet=cn, vae=vae, torch_dtype=dt, safety_checker=None); pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True); pipe.to('cuda'); pipe.set_progress_bar_config(disable=True)
POS = A.get('p', 'residential courtyard') + ', real photograph, architectural photography, shot on full frame dslr, natural daylight, realistic foliage, detailed textures, subtle film grain, sharp focus'
NEG = 'cgi, 3d render, videogame, plastic, painting, cartoon, oversaturated, blurry, deformed, extra limbs, text, watermark, extra windows'
T, OV = int(A.get('tile', 768)), int(A.get('ov', 192))
def rd(p): return cv2.cvtColor(cv2.imdecode(np.fromfile(p, np.uint8), 1), cv2.COLOR_BGR2RGB)
def starts(n): k = max(1, int(np.ceil((n - OV) / (T - OV)))); return [0] if n <= T else [round(i * (n - T) / (k - 1)) // 8 * 8 if i < k - 1 else n - T for i in range(k)]
w1 = np.clip(np.minimum(np.arange(T) + 1, np.arange(T)[::-1] + 1) / (OV * .9), 0, 1); W = (w1[:, None] * w1[None]) ** 1.5; W = W[..., None].astype(np.float32) + 1e-4
for p in F:
    t0 = time.time(); src = rd(p); H0, W0 = src.shape[:2]; k = g('up', 1.0); im = cv2.resize(src, (round(W0 * k / 8) * 8, round(H0 * k / 8) * 8), interpolation=cv2.INTER_LANCZOS4) if k != 1 or H0 % 8 or W0 % 8 else src; h, w = im.shape[:2]; acc = np.zeros((h, w, 3), np.float32); ws = np.zeros((h, w, 1), np.float32)
    for y in starts(h):
        for x in starts(w):
            q = Image.fromarray(im[y:y + T, x:x + T]); r = pipe(POS, negative_prompt=NEG, image=q, control_image=q, strength=g('s', .35), controlnet_conditioning_scale=g('c', 1.0), num_inference_steps=int(g('steps', 24)), guidance_scale=g('cfg', 5.5), generator=torch.Generator('cpu').manual_seed(int(g('seed', 7)))).images[0]
            acc[y:y + T, x:x + T] += np.asarray(r, np.float32) * W; ws[y:y + T, x:x + T] += W
    o = acc / ws; b = im.astype(np.float32); lo = lambda z: cv2.GaussianBlur(z, (0, 0), 28); o = o + (lo(b) - lo(o)) * g('col', .8)     # крупный свет и цвет — из рендера
    o = o * (1 - g('keep', 0)) + b * g('keep', 0)
    for q in [q for q in A.get('hold', '').split('/') if q]:              # hold=x0,y0,x1,y1/… в долях кадра: вывески и лица остаются из рендера, буквы нейросеть искажает
        x0, y0, x1, y1 = [float(v) for v in q.split(',')]; mk = np.zeros((h, w), np.float32); mk[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 1; mk = cv2.GaussianBlur(mk, (0, 0), 3)[..., None]; o = o * (1 - mk) + b * mk
    nm = f"{out}/{os.path.splitext(os.path.basename(p))[0]}{A.get('sfx', '')}.png"; cv2.imencode('.png', cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))[1].tofile(nm); print('СНИМОК', nm, round(time.time() - t0), 'с', round(torch.cuda.max_memory_allocated() / 1e9, 1), 'ГБ', flush=True)
