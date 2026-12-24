// Схема квартиры (SVG): общая для сайта и коммерческого предложения. t(key) → подпись.
export function planSvg({ rooms, w, d }, t) {
  const W = 340, H = Math.max(230, Math.round(W * (d / w))), ink = '#0E1320', bal = 30, svc = 96, n = Math.max(1, rooms);
  const out = [], bottom = H - bal, y1 = H * 0.34, y2 = H * 0.56, rw = (W - svc) / n;
  const area = (x, y, ww, h, fill) => out.push(`<rect x="${x}" y="${y}" width="${ww}" height="${h}" fill="${fill}"/>`);
  const label = (x, y, s, size = 12) => out.push(`<text x="${x}" y="${y + 4}" text-anchor="middle" font-size="${size}" font-family="Inter,system-ui,sans-serif" fill="#4a5265">${s}</text>`);
  const wall = (a, b, c, e, k = 4) => out.push(`<path d="M${a} ${b}L${c} ${e}" stroke="${ink}" stroke-width="${k}" stroke-linecap="square"/>`);
  // проём в стене и дуга двери
  const door = (x, y, vertical, s = 22) => out.push(vertical
    ? `<path d="M${x} ${y}V${y + s}" stroke="#fff" stroke-width="6"/><path d="M${x} ${y}H${x + s}A${s} ${s} 0 0 1 ${x} ${y + s}" fill="none" stroke="#8a91a0" stroke-width="1.2"/>`
    : `<path d="M${x} ${y}H${x + s}" stroke="#fff" stroke-width="6"/><path d="M${x} ${y}V${y + s}A${s} ${s} 0 0 0 ${x + s} ${y}" fill="none" stroke="#8a91a0" stroke-width="1.2"/>`);
  area(0, 0, W, H, '#fff'); area(0, 0, svc, y1, '#e9eff3'); area(0, y1, svc, y2 - y1, '#f4f1ea'); area(0, bottom, W, bal, '#e8eee6');
  wall(0, y1, svc, y1, 3); wall(0, y2, svc, y2, 3); wall(svc, 0, svc, bottom, 3);
  for (let i = 1; i < n; i++) wall(svc + i * rw, 0, svc + i * rw, bottom, 3);
  wall(0, bottom, W, bottom, 5);
  for (let i = 0; i < n; i++) out.push(`<path d="M${svc + i * rw + rw * 0.2} ${bottom}h${rw * 0.6}" stroke="#fff" stroke-width="3"/>`);
  out.push(`<path d="M20 ${bottom}h${svc - 40}" stroke="#fff" stroke-width="3"/>`);
  door(svc * 0.6, y1, false); door(svc, y1 + 6, true); if (n > 1) for (let i = 1; i < n; i++) door(svc + i * rw, 12, true, Math.min(20, rw * 0.5));
  out.push(`<rect x="0" y="0" width="${W}" height="${H}" fill="none" stroke="${ink}" stroke-width="6"/>`, `<path d="M0 ${y1 + 8}v24" stroke="#F0B429" stroke-width="6"/>`);
  label(svc / 2, y1 / 2, t('bath')); label(svc / 2, (y1 + y2) / 2, t('hall')); label(svc / 2, (y2 + bottom) / 2, t('kitchen'));
  for (let i = 0; i < n; i++) label(svc + (i + 0.5) * rw, bottom / 2, n > 2 ? i + 1 : `${t('room')} ${i + 1}`, n > 2 ? 15 : 12);
  label(W / 2, H - bal / 2, t('balcony'), 11);
  return `<svg viewBox="-4 -4 ${W + 8} ${H + 8}" role="img">${out.join('')}</svg>`;
}
