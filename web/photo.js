// Фото-режим: дом снят в Blender по кругу, поверх кадра лежат квартиры. Камера та же, что в tools/blender/kalit_complex.py,
// поэтому контур квартиры точно совпадает с картинкой.
import { firstFloor } from './shared/apartments.mjs';

const TAU = Math.PI * 2, NS = 'http://www.w3.org/2000/svg';

export async function setupPhoto({ base, apartments, colors, onPick, onHover, onTurn, matches, isMobile }) {
  const o = await fetch(base + 'orbit.json').then((r) => (r.ok ? r.json() : null)).catch(() => null);
  if (!o) return null;
  const tall = o.p && innerHeight > innerWidth * 1.15; if (tall) Object.assign(o, o.p); // телефон: свои вертикальные кадры
  // телефон повернули — нужен другой набор кадров; пока человек пишет в форме, не трогаем
  if (o.p) screen.orientation?.addEventListener('change', () => setTimeout(() => { if (innerHeight > innerWidth * 1.15 !== !!tall && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName)) location.reload(); }, 300));
  const list = apartments.filter((a) => o.towers[a.tower.id] && (a.kind !== 'ph' || o.towers[a.tower.id].ph));
  const el = document.createElement('div'); el.className = 'photo hidden';
  el.innerHTML = '<canvas></canvas><svg><defs></defs></svg><div class="photo-load"></div>';
  const cv = el.firstChild, svg = el.children[1], bar = el.lastChild, g = cv.getContext('2d');
  const small = isMobile || innerWidth * devicePixelRatio < 1300, size = tall ? 'p/' : small ? 's/' : 'l/';
  let night = false, img = new Array(o.n), other = null; const dirOf = () => base + (night ? 'n' : '') + size;
  let ready = 0, pos = o.start, target = o.start, sel = null, hover = null, status = false, on = false, slice = Infinity, raf = 0, shown = -1;

  // ---------- камера кадра ----------
  const cam = (i) => {
    const an = TAU * i / o.n, p = [o.cx + o.r * Math.sin(an), o.cy - o.r * Math.cos(an), o.h];
    const norm = (v) => { const L = Math.hypot(...v); return v.map((x) => x / L); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const f = norm([o.cx - p[0], o.cy - p[1], o.th - p[2]]), r = norm(cross(f, [0, 0, 1])), u = cross(r, f), k = o.lens / 36 * Math.max(o.w, o.hgt);
    return { p, at: (q) => { const d = [q[0] - p[0], q[1] - p[1], q[2] - p[2]], dot = (v) => v[0] * d[0] + v[1] * d[1] + v[2] * d[2], z = dot(f); return [o.w / 2 + dot(r) / z * k, o.hgt / 2 - dot(u) / z * k]; } };
  };
  // план: слоты сайта растянуты на габарит блока; z плана смотрит на улицу. Контур со скруглёнными углами, помещение идёт полосой по нему.
  const edge = (B, xa, xb, ya, yb) => {
    const R = B.rad, bx = [B.cx - B.bw / 2, B.cx + B.bw / 2], by = [B.cy - B.bd / 2, B.cy + B.bd / 2], out = [];
    const arc = (cx, cy, a0) => Array.from({ length: 7 }, (_, i) => { const t = (a0 + 15 * i) * Math.PI / 180; return [cx + R * Math.cos(t), cy + R * Math.sin(t)]; });
    const L_ = Math.abs(xa - bx[0]) < 0.1, R_ = Math.abs(xb - bx[1]) < 0.1, F = Math.abs(ya - by[0]) < 0.1, K = Math.abs(yb - by[1]) < 0.1;
    const yk = K ? by[1] - R : yb, yf = F ? by[0] + R : ya; // помещение во всю глубину блока: торцы не заходят на скругление
    // против часовой: перед, правый бок, зад, левый бок
    if (F) { const s = []; if (L_) s.push([bx[0], yk], ...arc(bx[0] + R, by[0] + R, 180)); else s.push([xa, ya]); if (R_) s.push(...arc(bx[1] - R, by[0] + R, 270), [bx[1], yk]); else s.push([xb, ya]); out.push(s); }
    if (K) { const s = []; if (R_) s.push([bx[1], yf], ...arc(bx[1] - R, by[1] - R, 0)); else s.push([xb, yb]); if (L_) s.push(...arc(bx[0] + R, by[1] - R, 90), [bx[0], yf]); else s.push([xa, yb]); out.push(s); }
    return out;
  };
  const LV = 3.9 * 2; // два уровня пентхауса
  for (const a of list) {
    const T = o.towers[a.tower.id], ph = a.kind === 'ph', B = ph ? T.ph : T, L = ph ? a.tower.penthouses : a.tower.layout, s = a.slot, first = firstFloor(a.tower), top = T.base + a.tower.floors * T.fh;
    const lim = (k, w) => [Math.min(...L.map((q) => q[k] - q[w] / 2)), Math.max(...L.map((q) => q[k] + q[w] / 2))], [x0, x1] = lim('x', 'w'), [z0, z1] = lim('z', 'd');
    const X = (x) => B.cx + ((x - x0) / (x1 - x0) - 0.5) * B.bw, Y = (z) => B.cy - ((z - z0) / (z1 - z0) - 0.5) * B.bd;
    a.ring = edge(B, X(s.x - s.w / 2), X(s.x + s.w / 2), Y(s.z + s.d / 2), Y(s.z - s.d / 2));
    a.span = a.kind === 'shop' ? [0, T.base - 0.2] : ph ? [top + 0.1, top + LV] : [T.base + (a.floor - first) * T.fh, T.base + (a.floor - first + 1) * T.fh];
  }

  // у каждого блока свой слой; то, что закрыто ближним блоком, вырезаем маской по его силуэту
  const shapes = new Map(), layers = new Map(), defs = svg.firstChild, mk = (n, p, k = {}) => { const e = document.createElementNS(NS, n); for (const q in k) e.setAttribute(q, k[q]); p.append(e); return e; };
  for (const id in o.towers) {
    const T = o.towers[id], tw = apartments.find((a) => a.tower.id === id)?.tower; if (!tw) continue;
    const m = mk('mask', defs, { id: 'pm' + id, maskUnits: 'userSpaceOnUse', x: 0, y: 0, width: 9999, height: 9999 }); mk('rect', m, { width: 9999, height: 9999, fill: '#fff' });
    const full = (B, z0, z1) => edge(B, B.cx - B.bw / 2, B.cx + B.bw / 2, B.cy - B.bd / 2, B.cy + B.bd / 2).flat().flatMap(([x, y]) => [[x, y, z0], [x, y, z1]]), top = T.base + tw.floors * T.fh;
    const solids = [full(T, 0, top + 1.2)]; if (T.ph) solids.push(full(T.ph, top, top + LV + 0.9));
    layers.set(id, { T, solids, hole: mk('path', m, { fill: '#000' }), g: mk('g', svg, { mask: `url(#pm${id})` }) });
  }
  const zm = mk('mask', defs, { id: 'pmzone', maskUnits: 'userSpaceOnUse', x: 0, y: 0, width: 9999, height: 9999 }); mk('rect', zm, { width: 9999, height: 9999, fill: '#fff' }); const zoneHole = mk('path', zm, { fill: '#000' });
  const hull = (P) => { P = P.sort((a, b) => a[0] - b[0] || a[1] - b[1]); const h = []; for (const Q of [P, [...P].reverse()]) { const k = h.length; for (const p of Q) { while (h.length > k + 1) { const [a, b] = h.slice(-2); if ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) > 0) break; h.pop(); } h.push(p); } h.pop(); } return h; };
  for (const a of list) { const p = mk('path', layers.get(a.tower.id).g); p.dataset.id = a.id; shapes.set(a, p); }
  const zp = mk('path', svg, { class: 'zone' }); let zone = null;                         // контур площадки во дворе
  const ringOf = (z) => (z.circle ? Array.from({ length: 48 }, (_, i) => [z.circle[0] + z.circle[2] * Math.cos(TAU * i / 48), z.circle[1] + z.circle[2] * Math.sin(TAU * i / 48)]) : z.poly);
  const box = (id) => { const e = document.getElementById(id); return e && !e.classList.contains('hidden') ? e.getBoundingClientRect() : { width: 0, left: innerWidth, right: 0 }; };
  function fit() { // кадр заполняет экран; дом стоит в месте, свободном от списка и карточки
    const W = innerWidth, H = innerHeight, p = box('panel'), q = box('card');
    const left = p.width < W * 0.6 ? p.right : 0, right = q.width && q.width < W * 0.6 ? q.left : W, c = (left + right) / 2;
    const cover = 2 * Math.max(c, W - c) / o.w, whole = (right - left) / ((o.wide || 0.34) * o.w);  // весь экран по ширине; дом целиком
    const k = Math.max(cover, Math.min(H / o.hgt, whole)), over = H - o.hgt * k;
    if (zone) { // площадка двора — ближе и по центру
      const P = ringOf(zone), z = Math.max(cover, k * 1.65), [sx, sy] = cam(((Math.round(target) % o.n) + o.n) % o.n).at([P.reduce((v, q) => v + q[0], 0) / P.length, P.reduce((v, q) => v + q[1], 0) / P.length, zone.z]);
      return { k: z, x: Math.min(0, Math.max(W - o.w * z, c - sx * z)), y: Math.min(0, Math.max(H - o.hgt * z, H * 0.5 - sy * z)), c };
    }
    if (sel) { // выбранное помещение — крупнее и посередине свободного места
      const z = Math.max(cover, k * 1.3), q = sel.ring[0][0], T = o.towers[sel.tower.id], [sx, sy] = cam(((Math.round(target) % o.n) + o.n) % o.n).at([(T.cx + q[0]) / 2, (T.cy + q[1]) / 2, (sel.span[0] + sel.span[1]) / 2]);
      return { k: z, x: Math.min(0, Math.max(W - o.w * z, c - sx * z)), y: Math.min(0, Math.max(H - o.hgt * z, H * 0.48 - sy * z)), c };
    }
    return { k, x: c - o.w * k / 2, y: over < 0 ? over * 0.25 : 0, c };
  }
  let view = null; // текущая подгонка: плавно едет к fit(), когда открывают карточку
  function draw() {
    const i = ((Math.round(pos) % o.n) + o.n) % o.n;
    let pic = img[i], j = i; // кадр ещё едет — показываем ближайший готовый
    for (let d = 1; !pic && d < o.n; d++) for (const q of [i + d, i - d]) if (!pic && img[(q + o.n) % o.n]) { j = (q + o.n) % o.n; pic = img[j]; }
    if (!pic) return;
    const f = view || (view = fit()), dpr = Math.min(devicePixelRatio, 2);
    if (cv.width !== Math.round(innerWidth * dpr) || cv.height !== Math.round(innerHeight * dpr)) { cv.width = innerWidth * dpr; cv.height = innerHeight * dpr; shown = -1; }
    if (shown !== j) { g.imageSmoothingQuality = 'high'; g.setTransform(dpr, 0, 0, dpr, 0, 0); g.drawImage(pic, f.x, f.y, o.w * f.k, o.hgt * f.k); shown = j;
      const end = f.y + o.hgt * f.k;
      // кадр короче экрана: под нижней панелью продолжаем его отражением
      if (end < innerHeight) { g.save(); g.beginPath(); g.rect(0, end - 1, innerWidth, innerHeight - end + 1); g.clip(); g.translate(0, 2 * end - 1); g.scale(1, -1); g.drawImage(pic, f.x, f.y, o.w * f.k, o.hgt * f.k); g.restore(); } }
    if (onTurn) onTurn((j / o.n) * 360, f.c);
    const c = cam(j);
    svg.setAttribute('viewBox', `0 0 ${innerWidth} ${innerHeight}`);
    const near = [...layers.values()].sort((a, b) => Math.hypot(b.T.cx - c.p[0], b.T.cy - c.p[1]) - Math.hypot(a.T.cx - c.p[0], a.T.cy - c.p[1])); // от дальнего к ближнему
    const sil = near.map((l) => l.solids.map((S) => 'M' + hull(S.map((v) => { const [x, y] = c.at(v); return [x * f.k + f.x, y * f.k + f.y]; })).map((q) => q[0].toFixed(1) + ' ' + q[1].toFixed(1)).join('L') + 'Z').join(''));
    near.forEach((l, q) => { l.hole.setAttribute('d', sil.slice(q + 1).join('')); if (svg.children[q + 1] !== l.g) svg.insertBefore(l.g, svg.children[q + 1]); });
    drawZone(c, f, near, sil);
    for (const [a, p] of shapes) {
      const [za, zb] = a.span; let d = '';
      for (const s of a.ring) { let run = [];
        const flush = () => { if (run.length > 1) d += 'M' + [...run.map((v) => [...v, za]), ...run.reverse().map((v) => [...v, zb])].map((v) => { const [x, y] = c.at(v); return (x * f.k + f.x).toFixed(1) + ' ' + (y * f.k + f.y).toFixed(1); }).join('L') + 'Z'; run = []; };
        for (let q = 0; q + 1 < s.length; q++) {
          const [A, B] = [s[q], s[q + 1]], n = [B[1] - A[1], A[0] - B[0]];
          if (n[0] * (c.p[0] - A[0]) + n[1] * (c.p[1] - A[1]) <= 0) { flush(); continue; } // грань смотрит от нас
          if (!run.length) run.push(A); run.push(B);
        }
        flush();
      }
      p.setAttribute('d', d);
      const ok = matches(a) && a.floor <= slice;
      p.style.setProperty('--c', colors[a.status]);
      p.setAttribute('class', (a === sel ? 'sel ' : '') + (a === hover ? 'hov ' : '') + (status && ok ? 'st ' : '') + (ok ? '' : 'no'));
    }
  }
  function drawZone(c, f, near, sil) {
    if (!zone) { zp.setAttribute('d', ''); return; }
    zp.setAttribute('d', 'M' + ringOf(zone).map(([x, y]) => { const [u, v] = c.at([x, y, zone.z]); return (u * f.k + f.x).toFixed(1) + ' ' + (v * f.k + f.y).toFixed(1); }).join('L') + 'Z');
    svg.append(zp); zp.setAttribute('mask', 'url(#pmzone)'); zoneHole.setAttribute('d', sil.join('')); // за домом контур не виден
  }
  const tick = () => {
    const d = target - pos, f = fit(), off = view ? Math.abs(f.x - view.x) + Math.abs(f.y - view.y) + Math.abs(f.k - view.k) * o.w : 0;
    if (off > 1) { for (const q of ['k', 'x', 'y', 'c']) view[q] += (f[q] - view[q]) * 0.2; shown = -1; } else if (off) { view = f; shown = -1; }
    pos = Math.abs(d) > 0.02 ? pos + d * 0.18 : target;
    draw();
    raf = off > 1 || pos !== target ? requestAnimationFrame(tick) : 0;
  };
  const go = () => { if (on && !raf) raf = requestAnimationFrame(tick); };

  // ---------- вращение и клик ----------
  let from = null, moved = 0;
  let timer = 0;
  const spin = (v) => { clearInterval(timer); timer = v ? setInterval(() => { target += 1; go(); }, 260) : 0; };
  el.addEventListener('pointerdown', (e) => { spin(false); from = [e.clientX, target, e.clientX, performance.now()]; moved = 0; el.setPointerCapture(e.pointerId); el.classList.add('drag'); });
  el.addEventListener('pointermove', (e) => {
    if (from) { const dx = e.clientX - from[0]; moved = Math.max(moved, Math.abs(dx)); target = from[1] - dx / innerWidth * o.n * (isMobile ? 0.55 : 0.4); go(); return; }
    if (e.pointerType !== 'mouse') return;
    const id = document.elementFromPoint(e.clientX, e.clientY)?.dataset?.id, a = id ? list.find((x) => x.id === id) : null;
    if (a !== hover) { hover = a; draw(); }
    onHover(a, e);
  });
  const up = (e) => {
    if (!from) return;
    from = null; el.classList.remove('drag'); target = Math.round(target); go();
    if (moved > 6 || e.type === 'pointercancel') return;
    const id = document.elementsFromPoint(e.clientX, e.clientY).find((x) => x.dataset?.id)?.dataset.id;
    if (id) onPick(list.find((x) => x.id === id));
  };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
  el.addEventListener('pointerleave', () => { if (hover) { hover = null; draw(); } onHover(null); });
  el.addEventListener('wheel', (e) => { e.preventDefault(); target += Math.sign(e.deltaY || e.deltaX); go(); }, { passive: false });
  addEventListener('resize', () => { shown = -1; view = null; if (on) draw(); });

  // ---------- загрузка: сначала стартовый кадр, потом каждый 8-й, 4-й и остальные ----------
  const order = [o.start]; for (const st of [8, 4, 2, 1]) for (let i = 0; i < o.n; i += st) { const q = (o.start + i) % o.n; if (!order.includes(q)) order.push(q); }
  let run = 0, firstDone; const first = new Promise((ok) => { firstDone = ok; });
  async function load() { // при смене дня и вечера прежняя очередь бросается, готовые кадры остаются
    const me = ++run, set = img, dir = dirOf(), at = ((Math.round(target) % o.n) + o.n) % o.n, q = order.map((i) => (i + at - o.start + o.n) % o.n).filter((i) => !set[i]);
    ready = o.n - q.length; bar.style.width = '0'; bar.style.display = '';
    const one = async (i) => { const im = new Image(); im.src = `${dir}${String(i).padStart(3, '0')}.jpg?v=${o.v}`; try { await im.decode(); set[i] = im; } catch { /* покажем соседний кадр */ } if (me !== run) return; ready++; bar.style.width = ready / o.n * 100 + '%'; if (ready >= o.n) bar.style.display = 'none'; if (on) { shown = -1; draw(); } };
    if (q.length) await one(q.shift()); else bar.style.display = 'none'; firstDone();
    await Promise.all(Array.from({ length: 4 }, async () => { while (q.length && me === run) await one(q.shift()); }));
  }
  document.getElementById('viewer').after(el);
  return {
    first,
    has: (a) => shapes.has(a),
    night: !!o.night,
    light(v) { if (v === night) return; night = v; const keep = img; img = other || new Array(o.n); other = keep; el.classList.toggle('night', v); shown = -1; draw(); load(); }, // пока вечерний кадр едет, на экране остаётся дневной
    show(v) { on = v; el.classList.toggle('hidden', !v); if (v) { if (!run) load(); shown = -1; view = null; draw(); } else spin(false); },
    select(a) { // поворачиваем дом нужной стороной
      sel = a && shapes.has(a) ? a : null;
      if (sel) { // поворачиваем комплекс так, чтобы помещение было видно лучше всего и его не закрывал соседний блок
        const mid = sel.ring.map((q) => q[q.length >> 1]), ctr = [mid.reduce((v, q) => v + q[0], 0) / mid.length, mid.reduce((v, q) => v + q[1], 0) / mid.length], T = o.towers[sel.tower.id], z = (sel.span[0] + sel.span[1]) / 2;
        const score = (i) => { const c = cam(i), scr = c.at([...ctr, z]); let v = 0;
          for (const s of sel.ring) for (let q = 0; q + 1 < s.length; q++) { const [A, B] = [s[q], s[q + 1]], n = [B[1] - A[1], A[0] - B[0]], w = [c.p[0] - A[0], c.p[1] - A[1]]; v += Math.max(0, n[0] * w[0] + n[1] * w[1]) / Math.hypot(...w) ** 2; }
          for (const l of layers.values()) if (l.T !== T && Math.hypot(l.T.cx - c.p[0], l.T.cy - c.p[1]) < Math.hypot(T.cx - c.p[0], T.cy - c.p[1])) for (const S of l.solids) { const h = hull(S.map((q) => c.at(q))); if (h.every((q, k) => { const w = h[(k + 1) % h.length]; return (w[0] - q[0]) * (scr[1] - q[1]) - (w[1] - q[1]) * (scr[0] - q[0]) > 0; })) v *= 0.1; }
          return v; };
        let best = 0, want = target; const now = Math.round(target);
        for (let d = 0; d <= o.n / 2; d++) for (const i of [now + d, now - d]) { const v = score(i) * (1 - 0.35 * d / o.n); if (v > best * 1.02) { best = v; want = i; } }
        target = want;
      }
      spin(false); go();
    },
    paint(mode, sl) { status = mode === 'status'; slice = sl; if (on) draw(); },
    zone(z) { // площадка: поворачиваем дом так, чтобы она была перед нами
      zone = z; if (z) { const P = ringOf(z), x = P.reduce((v, q) => v + q[0], 0) / P.length, y = P.reduce((v, q) => v + q[1], 0) / P.length; this.to(Math.atan2(x - o.cx, o.cy - y) / TAU * o.n + (z.turn || 0)); } spin(false); go();
    },
    to(i) { spin(false); const d = ((i - target) % o.n + o.n * 1.5) % o.n - o.n / 2; target = Math.round(target + d); go(); },
    turn(d) { spin(false); target = Math.round(target) + d; go(); },
    toggleSpin(v = !timer) { spin(v); return v; },
    get spinning() { return !!timer; },
    get on() { return on; },
  };
}
