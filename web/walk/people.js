// Живые люди в прогулке. Каждый снят в Cycles с 24 сторон в свете нашей улицы (kalit_people.py, kalit_people_shoot.py):
// показываем кадр движения с той стороны, откуда смотрит посетитель. Кадры «пешком» привязаны к пройденному пути, поэтому ноги не скользят.
import * as T from 'three';
const VS = `uniform float gy;out vec2 u;void main(){u=uv;vec4 w=modelMatrix*vec4(position,1.);gl_Position=projectionMatrix*viewMatrix*w;
// всё, что в кадре ниже земли, — это земля перед предметом: кладём её глубину на землю, а не под неё
float e=cameraPosition.y-gy-.03,y=cameraPosition.y-w.y;if(y>e&&e>.1){vec4 q=projectionMatrix*viewMatrix*vec4(mix(cameraPosition,w.xyz,e/y*.985),1.);gl_Position.z=q.z/q.w*gl_Position.w;}}`;
const FS = `precision highp float;in vec2 u;out vec4 o;uniform sampler2D t;uniform vec2 g;uniform float f,n,a,sh,bl;uniform vec3 li;uniform sampler2D t2,fl;uniform float mx,fk;uniform vec2 px;
vec2 mv=vec2(0.);
vec4 cell(float k){k=mod(k,n);vec2 c=vec2(mod(k,g.x),floor(k/g.x));vec2 q=(c+vec2(clamp(u.x+mv.x,.004,.996),clamp(1.-u.y+mv.y,.002,.998)))/g;return mx<.01?texture(t2,q):mx>.99?texture(t,q):mix(texture(t2,q),texture(t,q),mx);}   // t — на солнце, t2 — в тени
void main(){if(sh>1.5){vec2 p=(u-.5)*2.;float r=dot(p,p),w=a*(.62*exp(-r*9.)+.30*exp(-r*2.6))*smoothstep(1.,.55,r);o=vec4(vec3(.035,.032,.04)*w,w);return;}   // под ногами темнее: туда не попадает небо
float k=floor(f);vec4 c;
if(fk>.5&&sh<.5){float e=f-k,j=mod(k,n);vec2 F=(texture(fl,(vec2(mod(j,g.x),floor(j/g.x))+vec2(clamp(u.x,.02,.98),clamp(1.-u.y,.01,.99)))/g).rg*255.-128.)/3.5/px;mv=-e*F;c=cell(k);mv=(1.-e)*F;c=mix(c,cell(k+1.),e);}   // карта движения: сдвигаем оба кадра навстречу
else c=mix(cell(k),cell(k+1.),bl*(f-k));
if(sh>.5){float w=0.;vec2 r=vec2(.02+.05*u.y,.012+.02*u.y)/g;vec2 b=(vec2(mod(k,g.x),floor(k/g.x))+vec2(clamp(u.x,.03,.97),clamp(1.-u.y,.02,.995)))/g;for(int i=0;i<9;i++){vec2 d=vec2(float(i%3)-1.,float(i/3)-1.)*r;w+=texture(t,b+d).a;}w/=9.;o=vec4(.05,.045,.06,1.)*w*a*mix(1.,.45,u.y);o.rgb*=o.a;return;}
o=vec4(c.rgb*li,c.a)*a;}`;
const mk = extra => new T.ShaderMaterial({ glslVersion: T.GLSL3, vertexShader: VS, fragmentShader: FS, transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, uniforms: { t: { value: null }, g: { value: new T.Vector2(1, 1) }, f: { value: 0 }, n: { value: 1 }, a: { value: 1 }, sh: { value: 0 }, bl: { value: 0 }, gy: { value: 0 }, t2: { value: null }, mx: { value: 1 }, fl: { value: null }, fk: { value: 0 }, px: { value: new T.Vector2(480, 960) }, li: { value: new T.Vector3(1, 1, 1) } }, ...extra });
const TAU = Math.PI * 2, quad = new T.PlaneGeometry(1, 1, 1, 24).translate(0, .5, 0), KEEP = 2;   // запас ракурсов в памяти видеокарты: лист 2160×2880 — это 25 МБ

export function crowd(scene, R, base) {
  const packs = new Map(), group = new T.Group(); scene.add(group); let list = [], sun = null, gen = 0;
  const pack = who => { if (!packs.has(who)) packs.set(who, { m: null, v: new Map(), p: fetch(`${base}${who}/m.json`).then(r => r.json()) }); const q = packs.get(who); q.p.then(m => q.m = m).catch(() => {}); return q; };
  // ракурсы подгружаются по одному; лишние выбрасываются из памяти видеокарты
  function view(q, who, v, t, kind = 'v') {
    const n = v; v = kind + v; let e = q.v.get(v); if (e) { e.used = t; return e.tex; }
    e = { tex: null, used: t }; q.v.set(v, e);
    fetch(`${base}${who}/${kind}${String(n).padStart(2, '0')}.webp`).then(r => r.ok ? r.blob() : Promise.reject()).then(b => createImageBitmap(b, { premultiplyAlpha: 'premultiply', colorSpaceConversion: 'none' })).then(b => { const x = new T.Texture(b); x.colorSpace = T.NoColorSpace; x.flipY = false; x.premultiplyAlpha = false; x.generateMipmaps = false; x.minFilter = x.magFilter = T.LinearFilter; x.needsUpdate = true; R.initTexture(x); if (q.v.get(v) !== e) return x.dispose(); e.tex = x; }).catch(() => setTimeout(() => q.v.get(v) === e && q.v.delete(v), 4000));
    return null;
  }
  function trim(q, need) { if (q.v.size <= need + KEEP) return; const o = [...q.v].filter(([, e]) => e.tex).sort((a, b) => a[1].used - b[1].used); while (q.v.size > need + KEEP && o.length) { const [k, e] = o.shift(); e.tex.dispose(); q.v.delete(k); } }
  // солнце или тень в этой точке тротуара (sun_map.py): 1 — на солнце, 0 — в тени дома или кроны
  function lit(x, z) { const g = sun?.map; if (!g) return 1; let k = 0, b = 1e9; g.lanes.forEach((l, i) => { if (Math.abs(l - z) < b) { b = Math.abs(l - z); k = i; } }); const r = g.v[k], q = Math.max(0, Math.min(r.length - 1.001, (x - g.x0) / g.s)), i = Math.floor(q), u = q - i; return r[i] * (1 - u) + r[i + 1] * u; }
  return {
    get list() { return list; }, lit, group,
    set(S) {
      gen++; for (const p of list) { p.body.material.dispose(); p.shade.material.dispose(); p.foot.material.dispose(); } group.clear(); for (const q of packs.values()) for (const e of q.v.values()) e.tex?.dispose(); packs.clear(); sun = S.sun || null;
      list = (S.people || []).map(p => { const body = new T.Mesh(quad, mk()), shade = new T.Mesh(quad, mk({ polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 })); shade.material.uniforms.sh.value = 1; shade.material.uniforms.gy.value = 1e3; const foot = new T.Mesh(quad, mk({ polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 })); foot.material.uniforms.sh.value = 2; foot.material.uniforms.gy.value = 1e3; body.renderOrder = 2; shade.renderOrder = foot.renderOrder = 1; for (const o of [body, shade, foot]) { o.visible = false; o.frustumCulled = false; } foot.matrixAutoUpdate = false; group.add(shade, foot, body); return { ...p, q: pack(p.who), body, shade, foot, s: p.at || 0, cur: null }; });
    },
    tick(dt, now, eye) {
      const need = new Map();
      for (const p of list) {
        const m = p.q.m; if (!m) continue;
        if (m.car) { // машина: один лист со всеми ракурсами со стороны тротуара
          const L = p.len; p.s = (p.s + dt * p.v) % L; const x = p.x + (p.dir || 1) * p.s, dz = p.z - eye.z, phi = Math.atan2(eye.x - x, dz) * 180 / Math.PI, t = view(p.q, p.who, 0, now), U = p.body.material.uniforms;
          p.pos = [x, p.z]; p.shade.visible = p.foot.visible = false; p.body.visible = !!t && dz > 1; if (!p.body.visible) continue;
          U.t.value = t; U.g.value.set(m.cols, m.rows); U.n.value = m.n; U.bl.value = m.n > 30 ? 1 : 0; U.f.value = Math.max(0, Math.min(m.n - 1.001, (phi + m.span / 2) / m.span * (m.n - 1))); U.a.value = Math.max(0, Math.min(1, p.s / 8, (L - p.s) / 8)); U.li.value.setScalar(p.lum || .92); U.gy.value = -.14;
          p.body.position.set(x, m.base, p.z); p.body.scale.set(m.w, m.h, 1); p.body.rotation.y = Math.atan2(eye.x - x, eye.z - p.z); continue;
        } const h = m.head * Math.PI / 180; let x = p.x, z = p.z, f, a = 1;
        if (m.step) { // идёт по прямой туда-обратно по кругу: появляется и исчезает вдали
          const L = p.len; p.s = (p.s + dt * (p.v || 1.05)) % L; x += Math.cos(h) * p.s; z -= Math.sin(h) * p.s; f = p.s / m.step * m.n; a = Math.min(1, p.s / 1.5, (L - p.s) / 1.5);
        } else f = now / 1000 / (p.dur || 12) * m.n + (p.at || 0);
        const dx = eye.x - x, dz = eye.z - z, d = Math.hypot(dx, dz); a *= Math.max(0, Math.min(1, (d - .55) / .4));
        const ang = (Math.atan2(-dz, dx) - h) / TAU * m.views, near = ((Math.round(ang) % m.views) + m.views) % m.views;
        if (p.v0 === undefined || Math.abs((((ang - p.v0) % m.views) + m.views * 1.5) % m.views - m.views / 2) > .62) p.v0 = near;   // без дрожания на границе ракурсов
        const L0 = lit(x, z); p.li = p.li === undefined ? L0 : p.li + (L0 - p.li) * Math.min(1, dt * 5); const li = m.pair ? p.li : 1;
        let A = li > .01 ? view(p.q, p.who, p.v0, now) : null, B = li < .99 ? view(p.q, p.who, p.v0, now, 's') : null; if (li > .01 && !A || li < .99 && !B) { const live = [...p.q.v.values()].map(e => e.tex), o = p.last || []; A = live.includes(o[0]) && o[0] || null; B = live.includes(o[1]) && o[1] || null; for (const e of p.q.v.values()) if (e.tex && o.includes(e.tex)) e.used = now; } else { p.last = [A, B]; p.last.at = p.v0; }
        const t = A || B; need.set(p.q, (need.get(p.q) || 0) + 4); p.body.visible = !!t && a > .01; p.pos = [x, z];
        if (t) { const U = p.body.material.uniforms; U.t.value = A || B; U.t2.value = B || A; U.mx.value = !B ? 1 : !A ? 0 : li; U.g.value.set(m.cols, m.rows); U.f.value = f; U.n.value = m.n; U.bl.value = m.n > 30 || !m.step ? 1 : 0; const fl = m.flow ? view(p.q, p.who, p.v0, now, 'f') : null; U.fl.value = fl; U.fk.value = fl && p.last?.at === p.v0 ? 1 : 0; if (m.flow) { const i = (A || B).image; U.px.value.set(i.width / m.cols, i.height / m.rows); } U.a.value = a; m.pair ? U.li.value.set(.84 + .12 * p.li, .84 + .11 * p.li, .85 + .09 * p.li) : U.li.value.set(.7 + .22 * p.li, .71 + .2 * p.li, .74 + .16 * p.li); if (p.tone) U.li.value.multiply(p.tv ||= new T.Vector3(...p.tone)); p.body.position.set(x, -.06 + (p.y || 0), z); p.body.scale.set(m.w, m.h, 1); p.body.rotation.y = Math.atan2(dx, dz); }
        p.foot.visible = p.body.visible; p.foot.material.uniforms.a.value = a * (.95 - .35 * p.li); p.foot.matrix.set(1.0, 0, 0, x, 0, 0, 1, .014 + (p.y || 0), 0, .8, 0, z - .4, 0, 0, 0, 1); p.foot.matrixWorldNeedsUpdate = true;
        p.shade.visible = false;
        if (sun && p.shadow !== 0) { // тень: силуэт со стороны солнца, положенный на землю
          const sv = (((Math.round((sun.az - h) / TAU * m.views)) % m.views) + m.views) % m.views, st = view(p.q, p.who, sv, now); if (st) { const U = p.shade.material.uniforms, l = m.h / Math.tan(sun.el); p.shade.visible = a > .01; U.t.value = st; U.g.value.set(m.cols, m.rows); U.f.value = f; U.n.value = m.n; U.a.value = a * (p.shadow ?? sun.k ?? .5) * (p.li ?? 1);
            const ux = -Math.cos(sun.az), uz = Math.sin(sun.az); p.shade.matrixAutoUpdate = false; p.shade.matrix.set(-uz * m.w, ux * l, 0, x - ux * .12, 0, 0, 1, .012 + (p.y || 0), ux * m.w, uz * l, 0, z - uz * .12, 0, 0, 0, 1); p.shade.matrixWorldNeedsUpdate = true; } }
      }
      for (const [q, n] of need) trim(q, n);
    },
  };
}
