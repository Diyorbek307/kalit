// Фото-режим: дом снят в Blender по кругу, поверх кадра лежат квартиры. Камера та же, что в tools/blender/kalit_orbit.py,
// поэтому контур квартиры точно совпадает с картинкой.
const TAU = Math.PI * 2, NS = 'http://www.w3.org/2000/svg';

export async function setupPhoto({ base, apartments, colors, onPick, onHover, onTurn, matches, isMobile }) {
  const o = await fetch(base + 'orbit.json').then((r) => (r.ok ? r.json() : null)).catch(() => null);
  if (!o) return null;
  const list = apartments.filter((a) => a.tower.id === o.tower);
  const el = document.createElement('div'); el.className = 'photo hidden';
  el.innerHTML = '<canvas></canvas><svg></svg><div class="photo-load"></div>';
  const cv = el.firstChild, svg = el.children[1], bar = el.lastChild, g = cv.getContext('2d');
  const small = isMobile || innerWidth * devicePixelRatio < 1300, dir = base + (small ? 's/' : 'l/');
  const img = new Array(o.n); let ready = 0, pos = o.start, target = o.start, sel = null, hover = null, status = false, on = false, slice = Infinity, raf = 0, shown = -1;

  // ---------- камера кадра ----------
  const cam = (i) => {
    const an = TAU * i / o.n, p = [o.cx + o.r * Math.sin(an), o.cy - o.r * Math.cos(an), o.h];
    const norm = (v) => { const L = Math.hypot(...v); return v.map((x) => x / L); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const f = norm([o.cx - p[0], o.cy - p[1], o.th - p[2]]), r = norm(cross(f, [0, 0, 1])), u = cross(r, f), k = o.lens / 36 * o.w;
    return { p, at: (q) => { const d = [q[0] - p[0], q[1] - p[1], q[2] - p[2]], dot = (v) => v[0] * d[0] + v[1] * d[1] + v[2] * d[2], z = dot(f); return [o.w / 2 + dot(r) / z * k, o.hgt / 2 - dot(u) / z * k]; } };
  };
  // план квартиры: слоты сайта растянуты на габарит дома; сетка плана z смотрит на улицу
  const L = list[0].tower.layout, x0 = Math.min(...L.map((s) => s.x - s.w / 2)), x1 = Math.max(...L.map((s) => s.x + s.w / 2)), z0 = Math.min(...L.map((s) => s.z - s.d / 2)), z1 = Math.max(...L.map((s) => s.z + s.d / 2));
  const X = (x) => o.cx + ((x - x0) / (x1 - x0) - 0.5) * o.bw, Y = (z) => o.cy - ((z - z0) / (z1 - z0) - 0.5) * o.bd;
  // контур дома со скруглёнными углами: полоса квартиры идёт по нему, а не по прямому углу
  const edge = (xa, xb, ya, yb) => {
    const R = o.rad, bx = [o.cx - o.bw / 2, o.cx + o.bw / 2], by = [o.cy - o.bd / 2, o.cy + o.bd / 2], out = [];
    const arc = (cx, cy, a0) => Array.from({ length: 7 }, (_, i) => { const t = (a0 + 15 * i) * Math.PI / 180; return [cx + R * Math.cos(t), cy + R * Math.sin(t)]; });
    const L_ = Math.abs(xa - bx[0]) < 0.1, R_ = Math.abs(xb - bx[1]) < 0.1, F = Math.abs(ya - by[0]) < 0.1, B = Math.abs(yb - by[1]) < 0.1;
    // против часовой: перед, правый бок, зад, левый бок
    if (F) { const s = []; if (L_) s.push([bx[0], yb], ...arc(bx[0] + R, by[0] + R, 180)); else s.push([xa, ya]); if (R_) s.push(...arc(bx[1] - R, by[0] + R, 270), [bx[1], yb]); else s.push([xb, ya]); out.push(s); }
    if (B) { const s = []; if (R_) s.push([bx[1], ya], ...arc(bx[1] - R, by[1] - R, 0)); else s.push([xb, yb]); if (L_) s.push(...arc(bx[0] + R, by[1] - R, 90), [bx[0], ya]); else s.push([xa, yb]); out.push(s); }
    return out;
  };
  for (const a of list) { const s = a.slot; a.ring = edge(X(s.x - s.w / 2), X(s.x + s.w / 2), Y(s.z + s.d / 2), Y(s.z - s.d / 2)); }

  const shapes = new Map();
  for (const a of list) {
    const p = document.createElementNS(NS, 'path'); p.dataset.id = a.id; svg.append(p); shapes.set(a, p);
  }
  const box = (id) => { const e = document.getElementById(id); return e && !e.classList.contains('hidden') ? e.getBoundingClientRect() : { width: 0, left: innerWidth, right: 0 }; };
  function fit() { // кадр заполняет экран; дом стоит в месте, свободном от списка и карточки
    const W = innerWidth, H = innerHeight, p = box('panel'), q = box('card');
    const left = p.width < W * 0.6 ? p.right : 0, right = q.width && q.width < W * 0.6 ? q.left : W, c = (left + right) / 2;
    const cover = 2 * Math.max(c, W - c) / o.w, whole = (right - left) / (0.34 * o.w);  // весь экран по ширине; дом целиком
    const k = Math.max(cover, Math.min(H / o.hgt, whole)), over = H - o.hgt * k;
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
      if (end < innerHeight) { const m = g.createLinearGradient(0, end - 90, 0, end); m.addColorStop(0, 'rgba(244,241,234,0)'); m.addColorStop(1, '#f4f1ea'); g.fillStyle = m; g.fillRect(0, end - 90, innerWidth, 90); g.fillStyle = '#f4f1ea'; g.fillRect(0, end, innerWidth, innerHeight - end); } }
    if (onTurn) onTurn((j / o.n) * 360, f.c);
    const c = cam(j);
    svg.setAttribute('viewBox', `0 0 ${innerWidth} ${innerHeight}`);
    for (const [a, p] of shapes) {
      const za = o.base + (a.floor - 1) * o.fh, zb = za + o.fh; let d = '';
      for (const s of a.ring) for (let q = 0; q + 1 < s.length; q++) {
        const [A, B] = [s[q], s[q + 1]], n = [B[1] - A[1], A[0] - B[0]];
        if (n[0] * (c.p[0] - A[0]) + n[1] * (c.p[1] - A[1]) <= 0) continue; // грань смотрит от нас
        d += [[...A, za], [...B, za], [...B, zb], [...A, zb]].map((v, m) => { const [x, y] = c.at(v); return (m ? 'L' : 'M') + (x * f.k + f.x).toFixed(1) + ' ' + (y * f.k + f.y).toFixed(1); }).join('') + 'Z';
      }
      p.setAttribute('d', d);
      const ok = matches(a) && a.floor <= slice;
      p.style.setProperty('--c', colors[a.status]);
      p.setAttribute('class', (a === sel ? 'sel ' : '') + (a === hover ? 'hov ' : '') + (status && ok ? 'st ' : '') + (ok ? '' : 'no'));
    }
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
  let begun = false, firstDone; const first = new Promise((ok) => { firstDone = ok; });
  async function load() {
    if (begun) return; begun = true;
    const one = async (i) => { const im = new Image(); im.src = `${dir}${String(i).padStart(3, '0')}.jpg?v=${o.v}`; try { await im.decode(); img[i] = im; } catch { /* покажем соседний кадр */ } ready++; bar.style.width = ready / o.n * 100 + '%'; if (ready === o.n) bar.remove(); if (on) { shown = -1; draw(); } };
    await one(order.shift()); firstDone();
    await Promise.all(Array.from({ length: 4 }, async () => { while (order.length) await one(order.shift()); }));
  }
  document.getElementById('viewer').after(el);
  return {
    first,
    has: (a) => a.tower.id === o.tower,
    show(v) { on = v; el.classList.toggle('hidden', !v); if (v) { load(); shown = -1; view = null; draw(); } else spin(false); },
    select(a) { // поворачиваем дом нужной стороной
      sel = a && a.tower.id === o.tower ? a : null;
      if (sel) { const s = sel.slot, k = (s.x - (x0 + x1) / 2) / (x1 - x0), front = s.z > (z0 + z1) / 2, side = Math.sign(Math.round(k * 10)) || 0; let want = (front ? side * 4 : o.n / 2 - side * 4); while (want - target > o.n / 2) want -= o.n; while (want - target < -o.n / 2) want += o.n; target = want; }
      spin(false); go();
    },
    paint(mode, sl) { status = mode === 'status'; slice = sl; if (on) draw(); },
    turn(d) { spin(false); target = Math.round(target) + d; go(); },
    toggleSpin(v = !timer) { spin(v); return v; },
    get spinning() { return !!timer; },
    get on() { return on; },
  };
}
