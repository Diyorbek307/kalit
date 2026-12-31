// Прогулка от первого лица по точкам, снятым в Cycles: каждая точка — панорама + глубина.
// Форма комнаты — настоящая облегчённая геометрия, цвет на неё проецируется из ближайших точек, которые это место видят.
import { plants } from './plants.js';
import * as T from 'three';
import { crowd } from './people.js';
import { sound, gust } from './sound.js';
const $ = s => document.querySelector(s), Q = new URLSearchParams(location.search);
let SC, D, S, M, NODES = [], LINKS = [], near = null;
const TOUCH = matchMedia('(pointer:coarse)').matches, EYE = 1.62;
const R = new T.WebGLRenderer({ canvas: $('#c'), antialias: true, powerPreference: 'high-performance' });
R.outputColorSpace = T.LinearSRGBColorSpace; let pr = Math.min(devicePixelRatio, TOUCH ? 1.75 : 1.5); R.setPixelRatio(pr); R.xr.enabled = true; R.xr.setReferenceSpaceType('local-floor'); R.autoClear = true;
const scene = new T.Scene(); scene.background = new T.Color(0x1b1815);
const cam = new T.PerspectiveCamera(68, 1, .03, 200), rig = new T.Group(); rig.add(cam); scene.add(rig); cam.rotation.order = 'YXZ';

// ---------- геометрия комнаты и проекция снимков
const N = TOUCH ? 5 : 8, NEAR = TOUCH ? 3 : 5, R4 = [...Array(N).keys()];
const FS = `precision highp float;precision highp int;in vec3 w;out vec4 o;uniform vec3 c[${N}];uniform float wt[${N}];${R4.map(i => `uniform sampler2D t${i};uniform highp sampler2D d${i};`).join('')}
const float PI=3.14159265359;
vec2 uvOf(vec3 r){return vec2(atan(r.x,-r.z)/(2.*PI)+.5,.5+asin(clamp(r.y,-1.,1.))/PI);}
float err(highp sampler2D s,ivec2 p,ivec2 z,float inv){p.x=(p.x+z.x)%z.x;p.y=clamp(p.y,0,z.y-1);vec4 t=texelFetch(s,p,0);return max((t.r*255.*256.+t.g*255.)/65535.,.25/60.)/inv-1.;}   // больше нуля — снимок видит что-то ближе, чем эта точка
float cov=0.;
#ifdef FAR
#define RAY(c) (normalize(w-cameraPosition)*79.)
#else
#define RAY(c) (w-c)
#endif
void one(sampler2D t,highp sampler2D s,vec3 c,float k,inout vec4 a,inout vec4 b){if(k<=0.||a.a>k*150.)return;vec3 r=RAY(c);float d=length(r);r/=d;vec2 uv=uvOf(r);ivec2 z=textureSize(s,0);vec2 q=vec2(uv.x,1.-uv.y)*vec2(z)-.5;ivec2 p=ivec2(floor(q));float inv=.25/min(d,60.);
vec2 f=fract(q);vec4 bw=vec4((1.-f.x)*(1.-f.y),f.x*(1.-f.y),(1.-f.x)*f.y,f.x*f.y)+1e-3;vec4 e0=vec4(err(s,p,z,inv),err(s,p+ivec2(1,0),z,inv),err(s,p+ivec2(0,1),z,inv),err(s,p+ivec2(1,1),z,inv)),e=abs(e0);float oc=smoothstep(.08,.25,max(max(e0.x,e0.y),max(e0.z,e0.w)));
float tol=.018+.02/min(d,60.),mn=min(min(e.x,e.y),min(e.z,e.w));vec4 g=bw*smoothstep(vec4(tol*2.6),vec4(tol),e);float W=dot(g,vec4(1.));vec4 h=W>1e-4?g/W:vec4(equal(e,vec4(mn)))/dot(vec4(equal(e,vec4(mn))),vec4(1.));
vec2 c2=vec2(p)+.5+vec2(h.y+h.w,h.z+h.w),u2=mix(c2/vec2(z),vec2(uv.x,1.-uv.y),smoothstep(.93,1.,W));vec3 col=textureLod(t,vec2(u2.x,1.-u2.y),0.).rgb;   // у края предмета берём только точки, лежащие на нём самом
float j=distance(cameraPosition,c)/max(distance(cameraPosition,w),.05),q2=min(mn,.5)+j+.7*oc;W=max(W,.8*smoothstep(.16,.04,j)*(1.-oc));a+=vec4(col,1.)*k*W*W*W;cov=max(cov,W);if(q2<b.a)b=vec4(col,q2);}   // никто не видит точно — берём снимок, сделанный ближе всего к глазу: сдвиг будет наименьшим
void main(){vec4 a=vec4(0.),b=vec4(.1,.09,.08,1e9);${R4.map(i => `one(t${i},d${i},c[${i}],wt[${i}],a,b);`).join('')}
o=vec4(mix(b.rgb,a.rgb/max(a.a,1e-9),smoothstep(0.,1e-4,a.a)),smoothstep(.02,.2,cov));}`;   // альфа — насколько точка видна хоть с одного снимка
const U = { c: { value: R4.map(() => new T.Vector3()) }, wt: { value: R4.map(() => 0) } }; R4.forEach(i => { U['t' + i] = { value: null }; U['d' + i] = { value: null }; });
const mat = new T.ShaderMaterial({ glslVersion: T.GLSL3, uniforms: U, side: T.DoubleSide, vertexShader: 'invariant gl_Position;out vec3 w;void main(){vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}', fragmentShader: FS });
// небо и вид за окном бесконечно далеко: важно только направление взгляда. У квартиры для этого есть отдельная чистая панорама far.jpg
const sky = new T.ShaderMaterial({ glslVersion: T.GLSL3, defines: { FAR: 1 }, uniforms: U, side: T.DoubleSide, vertexShader: 'invariant gl_Position;out vec3 w;void main(){vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}', fragmentShader: FS });
const view = new T.ShaderMaterial({ glslVersion: T.GLSL3, uniforms: { t: { value: null } }, side: T.DoubleSide, vertexShader: 'invariant gl_Position;out vec3 w;void main(){vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}', fragmentShader: 'precision highp float;in vec3 w;out vec4 o;uniform sampler2D t;void main(){vec3 r=normalize(w-cameraPosition);o=vec4(textureLod(t,vec2(atan(r.x,-r.z)/6.28318531+.5,.5+asin(clamp(r.y,-1.,1.))/3.14159265),0.).rgb,1.);}' });
// Листва: в форме улицы от неё только оболочка. Внутри оболочки идём по лучу зрения и сверяемся с глубиной снимков, снятой по настоящим листьям:
// нашли лист — берём его цвет и его место, не нашли — здесь просвет, видно то, что действительно за листвой.
const LEAF = new T.ShaderMaterial({ glslVersion: T.GLSL3, uniforms: { ...U, NS: { value: 16 }, nf: { value: new T.Vector2(.03, 200) } }, vertexShader: 'out vec3 w;void main(){vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}', fragmentShader: `precision highp float;precision highp int;in vec3 w;out vec4 o;uniform vec2 nf;uniform vec3 c[${N}];uniform float wt[${N}];${[0, 1, 2].map(i => `uniform sampler2D t${i};uniform highp sampler2D d${i};`).join('')}
const float PI=3.14159265359;uniform int NS;
vec2 uvOf(vec3 r){return vec2(atan(r.x,-r.z)/(2.*PI)+.5,.5-asin(clamp(r.y,-1.,1.))/PI);}
float inv(highp sampler2D d,ivec2 p){vec4 e=texelFetch(d,p,0);return (e.r*255.*256.+e.g*255.)/65535.;}
// лист (1), просвет (0) или этому снимку не видно (-1); s — путь от глаза до листа
float hit(sampler2D t,highp sampler2D d,vec3 c,vec3 v,float s0,float L,out vec3 col,out float s){ivec2 z=textureSize(d,0);float st=L/float(NS),pr=-1.,ps=s0;bool seen=false;s=s0;col=vec3(0.);
// g — насколько точка луча глубже того, что видел снимок; травинки тоньше точки глубины, поэтому берём ближнюю из соседних вместе с её цветом
#define AT(S) {vec3 q=cameraPosition+v*(S)-c;float l=length(q);vec2 uv=uvOf(q/l);ivec2 p=ivec2(uv*vec2(z));p.x=p.x%z.x;p.y=clamp(p.y,0,z.y-1);float iv=inv(d,p),n;float dx=0.;if(L<1.){n=inv(d,ivec2((p.x+1)%z.x,p.y));if(n>iv*1.05){iv=n;dx=1.;}n=inv(d,ivec2((p.x+z.x-1)%z.x,p.y));if(n>iv*1.05){iv=n;dx=-1.;}}g=l-.25/max(iv,.25/60.);u=dx==0.?uv:(vec2(p)+vec2(.5+dx,.5))/vec2(z);}
float g=0.;vec2 u=vec2(0.);for(int i=0;i<=NS;i++){s=s0+st*float(i);AT(s)
if(g>0.&&g<st*1.25+.03&&(pr>-.5||g<.03)){float A=ps,B=s;if(pr>-.5)for(int k=0;k<4;k++){float M=(A+B)*.5;AT(M)if(g>0.)B=M;else A=M;}AT(B)if(abs(g)<.05){s=B;col=textureLod(t,vec2(u.x,1.-u.y),0.).rgb;return 1.;}AT(s)}
if(g<=0.){seen=true;pr=0.;}else pr=-1.;ps=s;}return seen?0.:-1.;}
void main(){vec3 v=w-cameraPosition;float s0=length(v);v/=s0;float L=w.y>2.1?4.5:.7,n=0.,k=0.,S=0.;vec3 C=vec3(0.),q;float s;
${[0, 1, 2].map(i => `if(wt[${i}]>0.${i === 2 ? '&&n<=0.' : i === 1 ? '&&(NS>9||n<=0.)' : ''}){float h=hit(t${i},d${i},c[${i}],v,s0,L,q,s);if(h>=0.){n+=wt[${i}];if(h>0.){k+=wt[${i}];C+=q*wt[${i}];S+=s*wt[${i}];}}}`).join('')}
if(n<=0.||k<n*.5)discard;o=vec4(C/k,1.);vec4 e=viewMatrix*vec4(cameraPosition+v*(S/k),1.);float y=max(-e.z,nf.x);gl_FragDepth=clamp((nf.y+nf.x)/(nf.y-nf.x)*.5+.5-nf.y*nf.x/((nf.y-nf.x)*y),0.,1.);}` });
const LEAVES = 5;   // свой слой: в предварительный проход глубины листва не идёт
cam.layers.enable(LEAVES);
// Комната считается дорого, поэтому не каждый кадр: сначала глубина, потом цвет только видимых точек, результат хранится.
// Поверх каждый кадр ложатся люди и машины, листва на ветру и зерно камеры.
const pre = new T.ShaderMaterial({ glslVersion: T.GLSL3, side: T.DoubleSide, colorWrite: false, vertexShader: 'invariant gl_Position;void main(){vec4 p=modelMatrix*vec4(position,1.);gl_Position=projectionMatrix*viewMatrix*p;}', fragmentShader: 'void main(){}' });
const target = (samples) => { const t = new T.WebGLRenderTarget(4, 4, { samples, minFilter: T.LinearFilter, magFilter: T.LinearFilter, generateMipmaps: false }); t.texture.colorSpace = T.NoColorSpace; t.depthTexture = new T.DepthTexture(4, 4, T.UnsignedIntType); return t; };
const GPU = (() => { try { const g = R.getContext(), x = g.getExtension('WEBGL_debug_renderer_info'); return String(x ? g.getParameter(x.UNMASKED_RENDERER_WEBGL) : ''); } catch { return ''; } })();
const WEAK = /Intel|Mali|Adreno|PowerVR|SwiftShader|Basic Render/i.test(GPU);   // встроенная видеокарта: в движении сразу рисуем легче, стоя картинка полная
const RT = [target(4), target(WEAK ? 2 : 4)];   // [на месте — полная чёткость, на ходу — сколько тянет видеокарта]
const FU = { t: { value: null }, z: { value: null }, nf: { value: new T.Vector2() }, foc: { value: new T.Vector2() }, time: { value: 0 }, wind: { value: 0 } };
const film = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({ glslVersion: T.GLSL3, uniforms: FU, depthFunc: T.AlwaysDepth, vertexShader: 'out vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: `precision highp float;in vec2 u;out vec4 o;uniform sampler2D t;uniform highp sampler2D z;uniform vec2 nf,foc;uniform float time,wind;
float leaf(vec3 c){return smoothstep(.01,.06,c.g-max(c.b,c.r*.97));}
void main(){float q=texture(z,u).r,d=nf.x*nf.y/(nf.y-q*(nf.y-nf.x));vec4 c4=texture(t,u);vec3 c=c4.rgb;
if(c4.a<.98){vec2 px=1./vec2(textureSize(t,0));vec4 m=vec4(0.);for(int i=0;i<16;i++){float a=float(i)*2.4,l=1.+float(i)*.45;vec4 e=texture(t,u+vec2(cos(a),sin(a))*l*px);float k=e.a*e.a/l;m+=vec4(e.rgb,1.)*k;}if(m.a>.05)c=mix(m.rgb/m.a,c,c4.a);}   // не снятые крошки заполняем соседями
if(wind>0.){float g=leaf(c);if(g>0.){vec2 p=(u-.5)*d/foc;float s=wind/min(d,60.);vec2 v=vec2(sin(time*1.3+p.x*1.1+p.y*1.7)+.5*sin(time*2.9+d*2.3+p.y*3.9),.6*sin(time*1.7+d*1.6+p.x*2.1));vec3 e=texture(t,u+v*s*foc).rgb;c=mix(c,e,g*leaf(e));}}   // листва на ветру
vec2 n=floor(gl_FragCoord.xy)+fract(floor(time*18.)*vec2(.618,.414))*97.;float a=fract(52.9829189*fract(dot(n,vec2(.06711056,.00583715)))),b=fract(sin(dot(n,vec2(12.9898,78.233)))*43758.5453);
o=vec4(c+(a+b-1.)*.013*(1.-.6*dot(c,vec3(.333))),1.);gl_FragDepth=q;}` })); film.frustumCulled = false; film.renderOrder = -1; film.visible = false; scene.add(film);
const room = new T.Group(), far = new T.Mesh(new T.SphereGeometry(79, 48, 32), sky); far.frustumCulled = false; far.renderOrder = 1e6; scene.add(room, far); const PPL = crowd(scene, R, 'data/people/'), GRASS = plants(scene);   // живые прохожие
let drawn = '', scale = WEAK ? .6 : 1, still = 0, cost = 0; const buf = new T.Vector2();
function paint(t, xr) {
  if (xr) { film.visible = false; room.visible = far.visible = PPL.group.visible = GRASS.group.visible = true; R.render(scene, cam); return; }
  R.getDrawingBufferSize(buf); const e = cam.matrixWorld.elements, pose = [...e, cam.aspect, buf.x, buf.y].map(n => n.toFixed(4)).join(), pics = SC + room.children.length + R4.map(i => U['t' + i].value?.id + ':' + U.wt.value[i].toFixed(3)).join();
  if (pose !== paint.pose) { paint.pose = pose; still = t; } const calm = t - still > 140, A = RT[calm ? 0 : 1], key = calm + pose + pics;
  if (key !== drawn) { drawn = key; const k = calm ? 1 : WEAK ? Math.min(scale / .6, 1) * Math.min(.75, Math.sqrt(4e5 / (buf.x * buf.y))) : scale, w = Math.round(buf.x * k), h = Math.round(buf.y * k); if (A.width !== w || A.height !== h) A.setSize(w, h);
    film.visible = PPL.group.visible = GRASS.group.visible = false; room.visible = far.visible = true; LEAF.uniforms.NS.value = calm ? (TOUCH ? 16 : 28) : 8;   /* крона дерева толще четырёх метров: короткий луч не доставал до листьев, и сквозь неё светил фасад */ const far5 = U.wt.value.slice(NEAR); if (WEAK && !calm) U.wt.value.fill(0, NEAR); R.setRenderTarget(A); R.autoClear = true; if (calm || !WEAK) { scene.overrideMaterial = pre; cam.layers.disable(LEAVES); R.render(scene, cam); cam.layers.enable(LEAVES); scene.overrideMaterial = null; R.autoClear = false; } R.render(scene, cam); R.autoClear = true; R.setRenderTarget(null); far5.forEach((x, i) => U.wt.value[NEAR + i] = x); }
  film.visible = PPL.group.visible = GRASS.group.visible = true; room.visible = far.visible = false; FU.t.value = A.texture; FU.z.value = A.depthTexture; FU.nf.value.set(cam.near, cam.far); const f = .5 / Math.tan(cam.fov * Math.PI / 360); FU.foc.value.set(f / cam.aspect, f); R.render(scene, cam);
}
// форма режется на куски 1,25 м: рисуем только то, что в кадре и не за стеной, от ближнего к дальнему
let seenAt = '';
function split(V, I, st, x0, z0, pos = new T.BufferAttribute(V, 3), leaf = false) {
  const nt = I.length / 3, key = new Int32Array(nt), top = V.reduce((a, q) => q > a ? q : a, 1), CH = Math.max(1.25, top * st / 14), lim = CH * 1.3 / st, W = Math.floor(top * st / CH) + 1;
  const cnt = new Map(); for (let t = 0; t < nt; t++) { const a = I[t * 3] * 3, b = I[t * 3 + 1] * 3, c = I[t * 3 + 2] * 3, ax = V[a], bx = V[b], cx = V[c], az = V[a + 2], bz = V[b + 2], cz = V[c + 2];
    const wide = Math.max(ax, bx, cx) - Math.min(ax, bx, cx) > lim || Math.max(az, bz, cz) - Math.min(az, bz, cz) > lim, k = wide ? -1 : Math.floor((ax + bx + cx) / 3 * st / CH) + W * Math.floor((az + bz + cz) / 3 * st / CH); key[t] = k; cnt.set(k, (cnt.get(k) || 0) + 1); }
  const at = new Map(), out = new Map(); for (const [k, n] of cnt) { out.set(k, new Uint32Array(n * 3)); at.set(k, 0); }
  for (let t = 0; t < nt; t++) { const k = key[t], a = out.get(k); let o = at.get(k); a[o++] = I[t * 3]; a[o++] = I[t * 3 + 1]; a[o++] = I[t * 3 + 2]; at.set(k, o); }
  return [...out].map(([k, ix]) => { const lo = [1e9, 1e9, 1e9], hi = [0, 0, 0]; for (const i of ix) for (let c = 0; c < 3; c++) { const q = V[i * 3 + c]; if (q < lo[c]) lo[c] = q; if (q > hi[c]) hi[c] = q; }
    const g = new T.BufferGeometry(); g.setAttribute('position', pos); g.setIndex(new T.BufferAttribute(ix, 1)); g.boundingSphere = new T.Sphere(new T.Vector3((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2), Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 2);
    const m = new T.Mesh(g, leaf ? LEAF : mat); if (leaf) m.layers.set(LEAVES); m.userData = { leaf, big: k < 0, box: [x0 + lo[0] * st, x0 + hi[0] * st, z0 + lo[2] * st, z0 + hi[2] * st] }; return m; });
}
function cull() { // какие куски видны отсюда: лучи по плану стен, двери открыты
  const k = Math.round(eye.x * 5) + ',' + Math.round(eye.z * 5); if (k === seenAt) return; seenAt = k; const G = M.solid, C = .5, W = Math.ceil(M.nx * M.step / C) + 2, H = Math.ceil(M.nz * M.step / C) + 2, hit = new Uint8Array(W * H), A = x => Math.floor((x - M.x0) / C) + 1, B = z => Math.floor((z - M.z0) / C) + 1;
  if (G) for (const [ox, oz] of [[0, 0], [.13, .13], [-.13, .13], [.13, -.13], [-.13, -.13]]) for (let a = 0; a < 240; a++) { const dx = Math.cos(a * Math.PI / 120) * M.step, dz = Math.sin(a * Math.PI / 120) * M.step; let x = eye.x + ox, z = eye.z + oz, in_ = 0;
    for (let i = 0; i < 500; i++) { const c = A(x), d = B(z); if (c < 0 || d < 0 || c >= W || d >= H) break; hit[d * W + c] = 1; if (G[Math.floor((z - M.z0) / M.step)]?.[Math.floor((x - M.x0) / M.step)] !== '0') { if (i > 5 && ++in_ > 2) break; } x += dx; z += dz; } }
  for (const m of room.children) { const [a, b, c, d] = m.userData.box; let on_ = m.userData.big || !G; for (let i = Math.max(0, A(a)); i <= Math.min(W - 1, A(b)) && !on_; i++) for (let j = Math.max(0, B(c)); j <= Math.min(H - 1, B(d)); j++) if (hit[j * W + i]) { on_ = true; break; }
    m.visible = on_; m.renderOrder = (m.userData.leaf ? 2e6 : 0) + (m.userData.big ? 5e5 : Math.hypot(Math.max(a - eye.x, 0, eye.x - b), Math.max(c - eye.z, 0, eye.z - d))); }
}
// сжатая форма (tools/blender/walk_pack.py) → обычный mesh.bin
function unpack(a) {
  const h = new DataView(a); if (h.getUint32(0, false) !== 0x5041434b) return a; const nv = h.getUint32(4, true), ni = h.getUint32(8, true), nl = h.getUint32(12, true), s = new Uint8Array(a, 32); let o = 28 + nv * 6; o += (4 - o % 4) % 4;
  const b = new ArrayBuffer(o + ni * 4 + 8), w = new DataView(b), V = new Uint16Array(b, 28, nv * 3), I = new Uint32Array(b, o, ni); w.setUint32(4, nv, true); w.setUint32(8, ni, true); new Uint8Array(b, 12, 16).set(new Uint8Array(a, 16, 16)); w.setUint32(o + ni * 4, 0x4c454146, false); w.setUint32(o + ni * 4 + 4, nl, true);
  for (let c = 0; c < 3; c++) for (let i = 0, p = c * nv * 2, q = 0; i < nv; i++) { const z = s[p + i] | s[p + nv + i] << 8; q = q + ((z >>> 1) ^ -(z & 1)) & 65535; V[i * 3 + c] = q; }
  for (let i = 0, p = nv * 6, n = 0; i < ni; i++) { const k = n - (s[p + i] | s[p + ni + i] << 8 | s[p + ni * 2 + i] << 16 | s[p + ni * 3 + i] << 24); I[i] = k; if (k === n) n++; } return b;
}
// сколько уже скачано: показываем на стартовом экране
const count = r => { const all = +r.headers.get('content-length'); if (!all || !r.body) return r.body; let got = 0; return r.body.pipeThrough(new TransformStream({ transform(c, k) { got += c.byteLength; if (!on) $('#msg').textContent = got < all ? `Загружаем: ${Math.round(got / all * 100)}%` : 'Почти готово…'; k.enqueue(c); } })); };
async function shape(q) {
  const gz = globalThis.DecompressionStream && await fetch(q + 'mesh.bin.gz').then(r => r.ok ? r : null, () => null), b = unpack(await (gz ? new Response(count(gz).pipeThrough(new DecompressionStream('gzip'))) : await fetch(q + 'mesh.bin')).arrayBuffer()), h = new DataView(b), nv = h.getUint32(4, true), ni = h.getUint32(8, true), st = h.getFloat32(12, true); let o = 28; const V = new Uint16Array(b, o, nv * 3); o += nv * 6; o += (4 - o % 4) % 4;
  const X0 = h.getFloat32(16, true), Z0 = h.getFloat32(24, true), e = o + ni * 4, nl = b.byteLength >= e + 8 && h.getUint32(e, false) === 0x4c454146 ? h.getUint32(e + 4, true) : 0, pos = new T.BufferAttribute(V, 3);   // в хвосте — сколько индексов занимает листва
  const parts = split(V, new Uint32Array(b, o, ni - nl), st, X0, Z0, pos); if (nl) parts.push(...split(V, new Uint32Array(b, o + (ni - nl) * 4, nl), st, X0, Z0, pos, true)); return () => { for (const m of room.children) m.geometry.dispose(); room.clear(); room.add(...parts); seenAt = ''; room.scale.setScalar(st); room.position.set(h.getFloat32(16, true), h.getFloat32(20, true), h.getFloat32(24, true)); room.updateMatrixWorld(); };
}

// ---------- загрузка: у всех точек лёгкая версия, у ближайших — полная
const mk = (img, near) => { const t = new T.Texture(img); t.colorSpace = T.NoColorSpace; t.generateMipmaps = false; t.minFilter = t.magFilter = near ? T.NearestFilter : T.LinearFilter; t.wrapS = T.RepeatWrapping; t.flipY = false; t.premultiplyAlpha = false; t.needsUpdate = true; return t; };
async function bmp(u, flip) { const b = await (await fetch(D + u)).blob(); return createImageBitmap(b, { colorSpaceConversion: 'none', premultiplyAlpha: 'none', imageOrientation: flip ? 'flipY' : 'none' }); }
const id = n => String(n.i).padStart(2, '0'), MAXT = Math.min(R.capabilities.maxTextureSize, TOUCH ? 5120 : 8192);
async function load(n) { if (n.p) return n.p; const own = NODES; return n.p = Promise.all([bmp(id(n) + '_s.' + (S.ext || 'jpg'), true), bmp(id(n) + '_d.png', false)]).then(([a, d]) => { if (own !== NODES) return; n.lo = mk(a); n.dep = mk(d, true); R.initTexture(n.lo); R.initTexture(n.dep); n.ok = true; }); }
// большой снимок уходит в видеокарту полосками, по одной за кадр: без запинок на ходу
const frame = () => new Promise(r => { const t = setTimeout(r, 120); requestAnimationFrame(() => { clearTimeout(t); r(); }); });
async function strips(b, alive) {
  const w = b.width, h = b.height, t = new T.DataTexture(null, w, h), g = R.getContext(), H = 256; t.colorSpace = T.NoColorSpace; t.minFilter = t.magFilter = T.LinearFilter; t.wrapS = T.RepeatWrapping; t.needsUpdate = true; R.initTexture(t);
  for (let y = 0; y < h; y += H) {
    const k = Math.min(H, h - y), s = await createImageBitmap(b, 0, y, w, k, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); await frame(); if (!alive()) { t.dispose(); return null; }
    R.state.activeTexture(g.TEXTURE0); R.state.bindTexture(g.TEXTURE_2D, R.properties.get(t).__webglTexture); g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL, false); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); g.pixelStorei(g.UNPACK_ALIGNMENT, 4); g.texSubImage2D(g.TEXTURE_2D, 0, 0, y, w, k, g.RGBA, g.UNSIGNED_BYTE, s); s.close();
  }
  b.close(); return t;
}
let busy = 0; const KEEP = TOUCH ? 3 : 6;
async function full(n) { if (n.hi || n.hq || busy > 1) return; n.hq = true; busy++; try { let b = await bmp(id(n) + '.' + (S.ext || 'jpg'), true); if (b.width > MAXT) b = await createImageBitmap(b, { resizeWidth: MAXT, resizeHeight: MAXT / 2 }); const t = NODES.includes(n) && await strips(b, () => NODES.includes(n)); if (t) n.hi = t; } finally { busy--; n.hq = false; } }

// вход без размытия: ждём полный снимок ближайших точек, но не дольше восьми секунд
const sharp = () => Promise.race([Promise.all([...NODES].filter(n => n.ok).sort((a, b) => Math.hypot(a.x - P.x, a.z - P.z) - Math.hypot(b.x - P.x, b.z - P.z)).slice(0, 2).map(full)), new Promise(r => setTimeout(r, 8000))]).catch(() => {});

// ---------- проходимость и видимость
const cell = (x, z) => { const i = Math.floor((x - M.x0) / M.step), j = Math.floor((z - M.z0) / M.step); return i < 0 || j < 0 || i >= M.nx || j >= M.nz ? '1' : M.rows[j][i]; };
const free = (x, z) => cell(x, z) === '0';
const wall = (ax, az, bx, bz) => { const G = M.solid; if (G) { const n = Math.ceil(Math.hypot(bx - ax, bz - az) / .06); for (let i = 1; i < n; i++) if (G[Math.floor((az + (bz - az) * i / n - M.z0) / M.step)]?.[Math.floor((ax + (bx - ax) * i / n - M.x0) / M.step)] === '1') return true; return false; } if (!M.walls) return false; const n = Math.ceil(Math.hypot(bx - ax, bz - az) / .05); for (let i = 1; i < n; i++) { const x = ax + (bx - ax) * i / n, z = az + (bz - az) * i / n; if (M.walls.some(w => x > w[0] && x < w[1] && z > w[2] && z < w[3])) return true; } return false; };
const map = $('#map'), mc = map.getContext('2d'), v = new T.Vector2(); const P = new T.Vector3(); let yaw = 0, pitch = 0, speed = 0, bob = 0;
async function open(name, at) {
  const old = NODES, q = `data/${name}/`, d = await (await fetch(q + 'scene.json')).json(), [put, pic] = await Promise.all([shape(q), d.far ? fetch(q + 'far.jpg').then(r => r.blob()).then(b => createImageBitmap(b, { colorSpaceConversion: 'none', premultiplyAlpha: 'none', imageOrientation: 'flipY', ...(TOUCH || MAXT < 6144 ? { resizeWidth: 4096, resizeHeight: 2048 } : {}) })).catch(() => null) : null]); view.uniforms.t.value?.dispose(); view.uniforms.t.value = pic && mk(pic); far.material = pic ? view : sky; SC = name; D = q; S = d; M = d.map; NODES = d.nodes; put(); PPL.set(d); const grow = GRASS.set(q, d.plants); rest = 0; LINKS = []; Promise.all((d.links || []).map(l => fetch(`data/${l.to}/scene.json`, { method: 'HEAD' }).then(r => r.ok ? l : null, () => null))).then(a => { if (S === d) LINKS = a.filter(Boolean); }); near = null;
  const a = at || d.start || [NODES[0].x, NODES[0].z, 0]; P.set(a[0], 0, a[1]); yaw = (a[2] || 0) * Math.PI / 180; pitch = (a[3] || 0) * Math.PI / 180; v.set(0, 0);
  if (!free(P.x, P.z)) { let b = 1e9, x0 = P.x, z0 = P.z; for (let j = 0; j < M.nz; j++) for (let i = 0; i < M.nx; i++) if (M.rows[j][i] === '0') { const x = M.x0 + (i + .5) * M.step, z = M.z0 + (j + .5) * M.step, e = Math.hypot(x - x0, z - z0); if (e < b) { b = e; P.x = x; P.z = z; } } }
  map.width = M.nx * 2; map.height = M.nz * 2; for (const n of old) for (const k of ['hi', 'lo', 'dep']) n[k]?.dispose?.();
  const o = [...NODES].sort((a, b) => Math.hypot(a.x - P.x, a.z - P.z) - Math.hypot(b.x - P.x, b.z - P.z)); await Promise.all([grow, ...o.slice(0, 4).map(load)]); if (NODES.length > POOL) stream(d.nodes); else (async () => { for (const n of o) { if (NODES !== d.nodes) return; await load(n); } })();
}
// большая квартира: в памяти только ближайшие точки, остальные подгружаются по дороге
const POOL = TOUCH ? 12 : 26, dist = n => Math.hypot(n.x - P.x, n.z - P.z) * (wall(n.x, n.z, P.x, P.z) ? 1.8 : 1);
async function stream(own) {
  while (NODES === own) {
    const o = own.map(n => ({ n, d: dist(n) })).sort((a, b) => a.d - b.d), next = o.slice(0, POOL).find(q => !q.n.ok);
    for (const { n } of o.slice(POOL + 4)) if (n.ok) { for (const k of ['hi', 'lo', 'dep']) { n[k]?.dispose?.(); n[k] = null; } n.ok = false; n.p = null; }
    if (next) { try { await load(next.n); } catch { next.n.p = null; await new Promise(r => setTimeout(r, 1500)); } } else await new Promise(r => setTimeout(r, 300));
  }
}
let moving = false, rest = 0;
async function go(l) { if (moving) return; moving = true; $('#fade').classList.add('on'); await new Promise(r => setTimeout(r, 360)); try { await open(l.to, l.at); await sharp(); drop(); L.ok = false; asked = 0; ask(); } finally { $('#fade').classList.remove('on'); moving = false; } }
function move(dx, dz) { const n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / .03)); for (let i = 0; i < n; i++) { const x = P.x + dx / n, z = P.z + dz / n; if (free(x, z)) { P.x = x; P.z = z; } else if (Math.abs(dx) > Math.abs(dz) * .35 && free(x, P.z)) P.x = x; else if (Math.abs(dz) > Math.abs(dx) * .35 && free(P.x, z)) P.z = z; else { const l = Math.hypot(dx, dz) / n, h = Math.atan2(dz, dx); for (const t of [.4, -.4, .8, -.8, 1.2, -1.2]) { const u = P.x + Math.cos(h + t) * l * Math.cos(t), w = P.z + Math.sin(h + t) * l * Math.cos(t); if (free(u, w) && free(u + Math.cos(h + t) * .06, w + Math.sin(h + t) * .06)) { P.x = u; P.z = w; break; } } } } }

const eye = new T.Vector3(), ahead = new T.Vector3();
function pick() { // три ближайшие точки; вес падает до нуля раньше, чем точка выпадает из тройки — без скачков
  cam.getWorldPosition(eye); cull();
  const a = NODES.map(n => ({ n, d: Math.max(.02, Math.hypot(n.x - eye.x, n.z - eye.z, (n.h - eye.y) * .7) * (wall(n.x, n.z, eye.x, eye.z) ? 6 : 1)) })).sort((u, v) => u.d - v.d);
   a.slice(0, KEEP - 1).forEach(o => o.n.ok && full(o.n)); a.slice(KEEP + 1).forEach(o => { if (o.n.hi) { o.n.hi.dispose(); o.n.hi = null; } });
  const ok = a.filter(o => o.n.ok); if (!ok.length) return; const r = ok.slice(0, NEAR), lim = ok[NEAR] ? 1 / ok[NEAR].d : 0;   // вес падает до нуля раньше, чем точка выпадает из набора: без скачков
  cam.getWorldDirection(ahead); const ax = eye.x + ahead.x * 2.4, az = eye.z + ahead.z * 2.4; r.push(...ok.slice(NEAR).sort((u, v) => Math.hypot(u.n.x - ax, u.n.z - az) - Math.hypot(v.n.x - ax, v.n.z - az)).slice(0, N - NEAR));   // и точки впереди: видят то, что от нас закрыто
  const w = r.map((o, i) => i < NEAR ? Math.max(0, 1 / o.d - lim) ** 3 : 0), mx = Math.max(...w, 1e-9);
  R4.forEach(i => { const q = r[i] || r[0]; U['t' + i].value = q.n.hi || q.n.lo; U['d' + i].value = q.n.dep; U.c.value[i].set(q.n.x, q.n.h, q.n.z); U.wt.value[i] = r[i] ? w[i] / mx + (i < NEAR ? 3e-4 : 1e-4) : 0; });
}

// ---------- управление
const K = {}, joy = { x: 0, y: 0 }; let on = false;
addEventListener('keydown', e => { K[e.code] = 1; if (/^(Arrow|Space)/.test(e.code)) e.preventDefault(); }); addEventListener('keyup', e => K[e.code] = 0); addEventListener('blur', () => { for (const k in K) K[k] = 0; });
const look = (dx, dy, s) => { yaw -= dx * s; pitch = Math.max(-1.35, Math.min(1.35, pitch - dy * s)); };
const cv = $('#c'); let drag = null, jt = null;
document.addEventListener('mousemove', e => { if (document.pointerLockElement === cv) look(Math.max(-90, Math.min(90, e.movementX)), Math.max(-90, Math.min(90, e.movementY)), .0021); });
cv.addEventListener('pointerdown', e => { if (!on) return; if (e.pointerType === 'mouse') { cv.requestPointerLock?.()?.catch?.(() => { drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; }); if (!cv.requestPointerLock) drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; return; }
  if (e.clientX < innerWidth * .45 && !jt) { jt = { id: e.pointerId, x: e.clientX, y: e.clientY }; const j = $('#joy'); j.style.display = 'block'; j.style.left = e.clientX + 'px'; j.style.top = e.clientY + 'px'; } else drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; });
addEventListener('pointermove', e => { if (drag && e.pointerId === drag.id) { look(e.clientX - drag.x, e.clientY - drag.y, .0042); drag.x = e.clientX; drag.y = e.clientY; } if (jt && e.pointerId === jt.id) { let x = (e.clientX - jt.x) / 50, y = (e.clientY - jt.y) / 50; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } joy.x = x; joy.y = y; $('#joy i').style.transform = `translate(${x * 44}px,${y * 44}px)`; } });
const up = e => { if (drag && e.pointerId === drag.id) drag = null; if (jt && e.pointerId === jt.id) { jt = null; joy.x = joy.y = 0; $('#joy').style.display = 'none'; $('#joy i').style.transform = ''; } }; addEventListener('pointerup', up); addEventListener('pointercancel', up);

let plan = null, planOf = null;
function drawPlan() { planOf = M; plan = document.createElement('canvas'); plan.width = map.width; plan.height = map.height; const c = plan.getContext('2d'); for (const [g, col] of M.solid ? [[M.solid, 'rgba(244,239,230,.3)'], [M.rows, 'rgba(244,239,230,.6)']] : [[M.rows, 'rgba(244,239,230,.82)']]) { c.fillStyle = col; for (let j = 0; j < M.nz; j++) for (let i = 0; i < M.nx; i++) if (g[j][i] === '0') c.fillRect(i * 2, j * 2, 2, 2); } map.style.width = M.nx > 250 ? (innerWidth < 600 ? '132px' : '210px') : ''; }
function drawMap() { if (planOf !== M) drawPlan(); mc.clearRect(0, 0, map.width, map.height); mc.drawImage(plan, 0, 0); const rm = (S.rooms || []).find(q => q.rects.some(r => P.x > r[0] && P.x < r[1] && P.z > r[2] && P.z < r[3])), nm = $('#room'); if (rm ? nm.textContent !== rm.name : !S.rooms && nm.textContent) nm.textContent = rm ? rm.name : ''; const x = (P.x - M.x0) / M.step * 2, y = (P.z - M.z0) / M.step * 2; mc.fillStyle = '#a5461f'; mc.beginPath(); mc.arc(x, y, 6, 0, 7); mc.fill(); mc.beginPath(); mc.moveTo(x, y); mc.arc(x, y, 22, -yaw - Math.PI / 2 - .5, -yaw - Math.PI / 2 + .5); mc.globalAlpha = .4; mc.fill(); mc.globalAlpha = 1; }

const CALM = matchMedia('(prefers-reduced-motion:reduce)').matches; const SND = sound(); let home = null, last = performance.now(), snap = false, fr = 0, slow = 0, seen = 0, vrA = false; const fw = new T.Vector3();
function tick(t) {
  const dt = Math.min(.05, (t - last) / 1000); last = t; const xr = R.xr.isPresenting; let mx = joy.x, mz = joy.y;
  if (on) { mx += (K.KeyD || K.ArrowRight ? 1 : 0) - (K.KeyA || K.ArrowLeft ? 1 : 0); mz += (K.KeyS || K.ArrowDown ? 1 : 0) - (K.KeyW || K.ArrowUp ? 1 : 0); }
  if (xr) for (const s of R.xr.getSession().inputSources) { const g = s.gamepad; if (!g) continue; const ax = g.axes.length > 2 ? g.axes.slice(2, 4) : g.axes.slice(0, 2); if (s.handedness === 'right') { if (Math.abs(ax[0]) > .7) { if (!snap) { yaw -= Math.sign(ax[0]) * Math.PI / 6; snap = true; } } else if (Math.abs(ax[0]) < .3) snap = false; } else { if (Math.hypot(ax[0], ax[1]) > .15) { mx += ax[0]; mz += ax[1]; } } }
  const l = Math.hypot(mx, mz); if (l > 1) { mx /= l; mz /= l; }
  let h = yaw; if (xr) { cam.getWorldDirection(fw); h = Math.atan2(-fw.x, -fw.z); }
  const run = K.ShiftLeft || K.ShiftRight ? 2.6 : 1.35, tx = (mx * Math.cos(h) + mz * Math.sin(h)) * run, tz = (-mx * Math.sin(h) + mz * Math.cos(h)) * run, a = 1 - Math.exp(-dt * 9);
  v.x += (tx - v.x) * a; v.y += (tz - v.y) * a; const ox = P.x, oz = P.z; if (v.lengthSq() > 1e-5) move(v.x * dt, v.y * dt);
  rest = mx || mz || moving ? 0 : rest + dt;
  if (S.settle && !xr && rest > .3) { // остановился: плавно доводим до ближайшей точки съёмки, там картинка — чистый снимок
    if (!home || rest - dt <= .3) home = NODES.filter(n => n.ok && !wall(n.x, n.z, P.x, P.z)).map(n => ({ n, d: Math.hypot(n.x - P.x, n.z - P.z) })).sort((a, b) => a.d - b.d)[0]; if (home && home.d < S.settle) { const u = home.n.x - P.x, w = home.n.z - P.z, l = Math.hypot(u, w), q = Math.min(l, dt * Math.min(.9, (rest - .3) * 1.6, l * 3 + .02)); if (l > 1e-4) { P.x += u / l * q; P.z += w / l * q; } } } else home = null;
  const real = Math.hypot(P.x - ox, P.z - oz); bob += real * 4.4; speed += (Math.min(1, real / dt / 1.3) - speed) * a;
  // дверь рядом и в поле зрения — предложить войти
  const dirx = -Math.sin(h), dirz = -Math.cos(h); near = LINKS.find(l => { const dx = l.x - P.x, dz = l.z - P.z, e = Math.hypot(dx, dz); return e < (l.r || 1.25) && (dx * dirx + dz * dirz) / (e || 1) > .35; }) || null;
  const ab = $('#act'); if (on && near && !moving) { const tx_ = (TOUCH ? '' : 'E  ') + near.label; if (ab.textContent !== tx_) ab.textContent = tx_; ab.style.display = 'block'; if (K.KeyE) { K.KeyE = 0; go(near); } } else ab.style.display = 'none';
  if (xr) { let p = false; for (const s of R.xr.getSession().inputSources) if (s.gamepad?.buttons?.[0]?.pressed) p = true; if (p && !vrA && near) go(near); vrA = p; }
  if (on && !document.hidden && t - seen < 900) { slow = dt > (scale > .62 ? 1 / 44 : 1 / 32) ? slow + dt : Math.max(0, slow - dt * 2); if (slow > .3 && scale > .45) { scale *= .85; slow = 0; } } seen = t;   // слабая видеокарта: чуть ниже разрешение
  rig.position.set(P.x, 0, P.z);
  if (xr) { rig.rotation.y = yaw; } else { rig.rotation.y = 0; const still = matchMedia('(prefers-reduced-motion:reduce)').matches; cam.position.set(0, (S.settle ? NODES[0].h : EYE) + (still ? 0 : Math.sin(bob * 2) * .011 * speed), 0); cam.rotation.set(pitch, yaw, still ? 0 : Math.sin(bob) * .0016 * speed); }
  rig.updateMatrixWorld(); pick(); PPL.tick(dt, t, eye); FU.time.value = CALM ? 0 : t / 1000 % 3600; FU.wind.value = CALM ? 0 : (S.wind || 0) * (.25 + 1.1 * gust(t / 1000)); GRASS.tick(FU.time.value, FU.wind.value); SND.tick(t / 1000, eye, h, !!S.people, PPL.list, on); paint(t, xr); if (!xr) live(t); if (on && fr++ % 6 === 0 && !xr) drawMap();
}
// ---------- живой Blender: остановился — приходит настоящий кадр Cycles с этого же места
const shot = $('#shot'), tag = $('#tag'), who = Array.from(crypto.getRandomValues(new Uint8Array(12)), b => b.toString(16).padStart(2, '0')).join('');
const L = { ok: false, key: '', since: 0, job: 0, id: null, sent: '', log: [] }; const say = (s, on_) => { tag.textContent = s; tag.classList.toggle('on', !!on_); };
let asked = 0; const NOTE = { loading: 'Blender открывает комнату…', busy: 'Blender занят другой комнатой' };
async function ask() {
  if (document.hidden || Date.now() - asked < 900) return; asked = Date.now(); const r = SC, was = L.ok;
  let st = 'off'; try { st = (await (await fetch(`/api/live/status?room=${r}&client=${who}`)).json()).state || 'off'; } catch {}
  if (r !== SC) return; L.ok = st === 'ready'; L.st = st; if (L.ok && !was) L.key = ''; if (!L.ok && !L.sent) say(on ? NOTE[st] || '' : '', st === 'loading'); else if (L.ok && !was) say('');
}
setInterval(() => { if (L.ok ? Date.now() - asked > 9000 : Date.now() - asked > (L.st === 'off' ? 9000 : 2000)) ask(); }, 500); document.addEventListener('visibilitychange', ask);
function drop() { L.job++; L.sent = ''; shot.classList.remove('on'); if (L.id) { fetch('/api/live/cancel/' + L.id, { method: 'POST', keepalive: true }).catch(() => {}); L.id = null; } if (L.ok) say(''); }
function live(t) {
  const q = cam.quaternion, key = [SC, eye.x, eye.y, eye.z, q.x, q.y, q.z, q.w, cam.aspect].map(n => typeof n === 'number' ? n.toFixed(4) : n).join();
  if (key !== L.key) { L.key = key; L.since = t; if (L.sent) drop(); return; }
  if (on && !moving && L.ok && !S.people && !L.sent && t - L.since > 280) { L.sent = key; render(++L.job); }
}
async function render(job) {
  const t0 = performance.now(), k = Math.min(1, Math.sqrt(1600 * 900 / (innerWidth * innerHeight * devicePixelRatio ** 2))) * devicePixelRatio, even = n => Math.max(160, Math.round(n / 2) * 2);
  say('Blender снимает кадр…', true);
  try {
    const r = await fetch('/api/live/shot', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ client: who, room: SC, x: eye.x, y: eye.y, z: eye.z, yaw, pitch, fov: cam.fov, w: even(innerWidth * k), h: even(innerHeight * k) }) }), j = await r.json();
    if (job !== L.job) { if (j.id) fetch('/api/live/cancel/' + j.id, { method: 'POST' }).catch(() => {}); return; } if (!r.ok) throw new Error(j.error); L.id = j.id;
    for (let i = 0, end = false; !end; i++) {
      const p = await fetch(`/api/live/shot/${j.id}/${i}`); if (job !== L.job) return; if (!p.ok) throw new Error((await p.json()).error);
      end = p.headers.get('X-Last') === '1'; const u = URL.createObjectURL(await p.blob()), im = new Image(); im.src = u; await im.decode(); if (job !== L.job) return URL.revokeObjectURL(u);
      const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; c.getContext('2d').drawImage(im, 0, 0); URL.revokeObjectURL(u); shot.append(c); c.getBoundingClientRect(); c.classList.add('on'); shot.classList.add('on');
      setTimeout(() => { while (shot.firstChild !== c && c.parentNode === shot) shot.firstChild.remove(); }, 420);
      const s = ((performance.now() - t0) / 1000).toFixed(1); L.log.push([i, +s]); say(end ? `Кадр Blender, ${s.replace('.', ',')} с` : 'Blender уточняет кадр…', !end);
    }
  } catch (e) { if (job === L.job) { say(e.message || 'Blender не ответил'); L.ok = false; asked = 0; setTimeout(() => { if (job === L.job) L.sent = ''; }, 3000); } }
}
const size = () => { R.setSize(innerWidth, innerHeight, false); cam.aspect = innerWidth / innerHeight; cam.fov = innerWidth < innerHeight ? 82 : 66; cam.updateProjectionMatrix(); }; addEventListener('resize', size); size();

if ((Q.get('scene') || 'street') === 'street') { document.title = 'Прогулка по улице Kalit'; $('#start h1').textContent = 'Пройдитесь по улице'; }
await open(Q.get('scene') || 'street', Q.get('at')?.split(',').map(Number)); await sharp(); ask(); R.setAnimationLoop(tick);
const how = TOUCH ? 'Левый палец — идти, правый — смотреть по сторонам.' : 'Идти: W A S D или стрелки. Смотреть: мышь. Быстрее: Shift. Звук: M. Выйти: Esc.';
$('#msg').textContent = how; $('#go').disabled = false;
const mute = () => { const b = $('#snd'); b.textContent = SND.muted ? 'Звук выключен' : 'Звук включён'; b.setAttribute('aria-pressed', String(!SND.muted)); };
$('#snd').onclick = e => { e.currentTarget.blur(); SND.mute(!SND.muted); SND.start(); mute(); }; addEventListener('keydown', e => { if (on && e.code === 'KeyM' && !e.repeat) { SND.mute(!SND.muted); mute(); } }); mute();
const enter = () => { on = true; SND.start(); $('#snd').classList.remove('hide'); $('#start').classList.add('hide'); $('#map').style.display = 'block'; $('#dot').classList.toggle('hide', TOUCH); const h = $('#hud'); h.textContent = how; h.classList.remove('hide'); setTimeout(() => h.style.opacity = 0, 6000); };
$('#go').onclick = () => { enter(); if (!TOUCH) cv.requestPointerLock?.()?.catch?.(() => {}); };
if (navigator.xr) navigator.xr.isSessionSupported('immersive-vr').then(ok => { if (!ok) return; const b = $('#vr'); b.classList.remove('hide'); b.onclick = async () => { const s = await navigator.xr.requestSession('immersive-vr', { requiredFeatures: ['local-floor'] }); enter(); await R.xr.setSession(s); s.addEventListener('end', () => size()); }; }).catch(() => {});
$('#act').onclick = () => near && go(near);
window.__walk = { PPL, GRASS, SND, paint, U, get scale() { return scale; }, RT, L, R, room, scene, cull, pick, P, look, enter, K, open, go, get pr() { return pr; }, get SC() { return SC; }, get near() { return near; }, get yaw() { return yaw; }, set yaw(x) { yaw = x; }, get NODES() { return NODES; } };
