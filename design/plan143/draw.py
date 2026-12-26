# -*- coding: utf-8 -*-
import os, sys
def go():
    P = sys.modules['__main__']; K = 100; X = lambda v: round(v * K, 1); o = []; A = o.append; ru = lambda v: ('%.1f' % v).replace('.', ',')
    INK, WALL, MUT, LINE, ACC = '#2b2520', '#2f2823', '#75695d', '#9c8f80', '#96602f'
    TINT = dict(liv='#f3e9da', kit='#ead9c0', mas='#e6e4d8', gar='#dddacb', ens='#d9e3e4', bd2='#e6e4d8', bd3='#e6e4d8', bth='#d9e3e4', wc='#d9e3e4', hal='#f7f2ea')
    rect = lambda x0, x1, y0, y1, fill, st='none', sw=0, r=0, ex='': A(f'<rect x="{X(x0)}" y="{X(y0)}" width="{X(x1 - x0)}" height="{X(y1 - y0)}" rx="{r}" fill="{fill}" stroke="{st}" stroke-width="{sw}" {ex}/>')
    line = lambda x0, y0, x1, y1, c=LINE, w=1.6: A(f'<line x1="{X(x0)}" y1="{X(y0)}" x2="{X(x1)}" y2="{X(y1)}" stroke="{c}" stroke-width="{w}"/>')
    text = lambda x, y, s, sz, c=INK, wt=400, an='middle', ex='': A(f'<text x="{X(x)}" y="{X(y)}" font-size="{sz}" fill="{c}" font-weight="{wt}" text-anchor="{an}" {ex}>{s}</text>')
    A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-190 -230 2030 1420" width="2030" height="1420" font-family="Segoe UI,Arial,sans-serif"><rect x="-190" y="-230" width="2030" height="1420" fill="#fbf8f3"/>')
    text(0, -1.45, 'Планировка Kalit', 50, INK, 600, 'start'); text(0, -.92, f'3 спальни, {ru(P.total)} м², угловая. Мебель показана для масштаба.', 27, MUT, 400, 'start')
    rect(0, P.W, 0, P.D, WALL)
    for k, n, q, _ in P.R:
        for r in q: rect(*r, TINT[k])
    for d in P.DOORS: rect(*d[1:5], '#f7f2ea')
    for s, a, b in P.WIN:
        r = (a, b, P.D - .35, P.D) if s == 'S' else (0, .35, a, b); rect(*r, '#ffffff', WALL, 2)
        for t in (.12, .20): line(a, P.D - .35 + t, b, P.D - .35 + t, '#6f9099', 2.5) if s == 'S' else line(t, a, t, b, '#6f9099', 2.5)
    for t, x0, x1, y0, y1, s in P.F:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if t == 'rug': rect(x0, x1, y0, y1, '#e6d6bf', '#cdb998', 1.5, 2); continue
        fl = dict(ward='#cbb79c', cab='#fffdf9', fire='#8c7f73', shower='#eef5f5').get(t, '#fffdf9'); rd = dict(arm=16, sofa=12, chair=8, stool=17, tub=30, wc=16, side=3, low=5).get(t, 3); rect(x0, x1, y0, y1, fl, LINE, 1.8, rd)
        if t == 'bed':
            h = s in 'EW'; L = .16
            if h: hx = x1 - L if s == 'E' else x0; rect(hx, hx + L, y0, y1, '#cbb79c', LINE, 1.5); px = x1 - .72 if s == 'E' else x0 + .24; [rect(px, px + .48, y, y + (y1 - y0) / 2 - .16, '#f3e9da', LINE, 1.4, 9) for y in (y0 + .08, cy + .08)]; line(x1 - 1.0 if s == 'E' else x0 + 1.0, y0, x1 - 1.0 if s == 'E' else x0 + 1.0, y1)
            else: rect(x0, x1, y0, y0 + L, '#cbb79c', LINE, 1.5); [rect(x, x + (x1 - x0) / 2 - .14, y0 + .24, y0 + .70, '#f3e9da', LINE, 1.4, 9) for x in (x0 + .07, cx + .07)]; line(x0, y0 + 1.0, x1, y0 + 1.0)
        if t == 'sofa': rect(x0, x0 + .26, y0, y1, '#eadfce', LINE, 1.4, 8) if s == 'W' else rect(x0, x1, y1 - .26, y1, '#eadfce', LINE, 1.4, 8)
        if t == 'ward': line(x0, y0, x1, y1, '#a8926f', 1.3)
        if t == 'tub': rect(x0 + .09, x1 - .09, y0 + .09, y1 - .09, '#eef5f5', LINE, 1.4, 28)
        if t == 'shower': line(x0, y0, x1, y1); line(x0, y1, x1, y0)
        if t == 'hob': [A(f'<circle cx="{X(a)}" cy="{X(b)}" r="8" fill="none" stroke="{MUT}" stroke-width="1.6"/>') for a in (x0 + .16, x1 - .16) for b in (y0 + .13, y1 - .13)]
        if t == 'van': A(f'<ellipse cx="{X(cx)}" cy="{X(cy)}" rx="{16 if x1 - x0 < y1 - y0 else 24}" ry="{24 if x1 - x0 < y1 - y0 else 14}" fill="#eef5f5" stroke="{LINE}" stroke-width="1.5"/>')
        if t == 'wash': A(f'<circle cx="{X(cx)}" cy="{X(cy)}" r="20" fill="none" stroke="{LINE}" stroke-width="1.6"/>')
    for n, x0, x1, y0, y1, hp, dr in P.DOORS:
        if not hp:
            continue
        w = max(x1 - x0, y1 - y0); hx, hy = hp
        if x1 - x0 > y1 - y0: s = 1 if hx <= x0 + .01 else -1; e = (hx, hy + dr[1] * w); c = (hx + s * w, hy); sw = int((s > 0) == (dr[1] < 0))
        else: s = 1 if hy <= y0 + .01 else -1; e = (hx + dr[0] * w, hy); c = (hx, hy + s * w); sw = int((s > 0) == (dr[0] > 0))
        A(f'<path d="M{X(hx)} {X(hy)}L{X(e[0])} {X(e[1])}" stroke="{INK}" stroke-width="4"/><path d="M{X(e[0])} {X(e[1])}A{X(w)} {X(w)} 0 0 {sw} {X(c[0])} {X(c[1])}" fill="none" stroke="{MUT}" stroke-width="1.6"/>')
    A(f'<path d="M840 -62V-14M826 -30L840 -10L854 -30" fill="none" stroke="{ACC}" stroke-width="5"/>'); text(8.4, -.72, 'Вход', 25, ACC, 600)
    for k, n, q, (x, y) in P.R:
        sz = 25 if k in ('liv', 'mas') else 20; text(x, y, n, sz, INK, 600, ex='paint-order="stroke" stroke="#fff" stroke-opacity=".75" stroke-width="6" stroke-linejoin="round"'); text(x, y + .29, ru(P.area[k]) + ' м²', sz, INK, 400, ex='paint-order="stroke" stroke="#fff" stroke-opacity=".75" stroke-width="6" stroke-linejoin="round"')
    y = P.D + .42; line(0, y, P.W, y, MUT, 1.6); xs = [0, 6.6, 9.9, 16.5]
    for a in xs: line(a, y - .1, a, y + .1, MUT, 2)
    for a, b in zip(xs, xs[1:]): text((a + b) / 2, y + .34, ru(b - a) + ' м', 23, MUT)
    x = -.42; line(x, 0, x, P.D, MUT, 1.6); ys = [0, 3.3, 9.9]
    for a in ys: line(x - .1, a, x + .1, a, MUT, 2)
    for a, b in zip(ys, ys[1:]): A(f'<text transform="translate({X(x) - 16} {X((a + b) / 2)}) rotate(-90)" font-size="23" fill="{MUT}" text-anchor="middle">{ru(b - a)} м</text>')
    text(P.W / 2, P.D + 1.32, 'Главный фасад: 5 окон', 25, ACC, 600); A(f'<text transform="translate(-105 495) rotate(-90)" font-size="25" font-weight="600" fill="{ACC}" text-anchor="middle">Боковой фасад: 3 окна</text>')
    A('</svg>'); open(P.HERE + '/plan.svg', 'w', encoding='utf-8').write('\n'.join(o))
