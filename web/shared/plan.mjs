// Схема квартиры (SVG): общая для сайта и коммерческого предложения. t(key) → подпись.
export function planSvg({ rooms, w, d, kind }, t) {
  if (kind === 'shop') return shopSvg(w, d, t);
  if (kind === 'ph') return phSvg(rooms, t);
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
// Магазин: зал с витриной на улицу, склад и санузел сзади.
function shopSvg(w, d, t) {
  const W = 340, H = Math.min(300, Math.max(190, Math.round(W * (d / w)))), ink = '#0E1320', back = H * 0.27;
  const text = (x, y, s) => `<text x="${x}" y="${y + 4}" text-anchor="middle" font-size="12" font-family="Inter,system-ui,sans-serif" fill="#4a5265">${s}</text>`;
  const cols = [0.33, 0.67].map((k) => `<rect x="${W * k - 5}" y="${H * 0.6}" width="10" height="10" fill="${ink}"/>`).join('');
  return `<svg viewBox="-4 -4 ${W + 8} ${H + 8}" role="img"><rect width="${W}" height="${H}" fill="#fff"/><rect width="${W}" height="${back}" fill="#f4f1ea"/><rect x="${W * 0.72}" width="${W * 0.28}" height="${back}" fill="#e9eff3"/>`
    + `<path d="M0 ${back}H${W}M${W * 0.72} 0V${back}" stroke="${ink}" stroke-width="3"/><path d="M${W * 0.3} ${back}h26M${W * 0.8} ${back}h24" stroke="#fff" stroke-width="6"/>${cols}`
    + `<rect width="${W}" height="${H}" fill="none" stroke="${ink}" stroke-width="6"/><path d="M14 ${H}H${W * 0.42}M${W * 0.58} ${H}H${W - 14}" stroke="#9fc3d6" stroke-width="6"/><path d="M${W * 0.43} ${H}H${W * 0.57}" stroke="#F0B429" stroke-width="6"/>`
    + text(W * 0.36, back / 2, t('store')) + text(W * 0.86, back / 2, t('bath')) + text(W / 2, (back + H) / 2 - 6, t('salesHall')) + text(W / 2, H - 14, t('streetDoor')) + '</svg>';
}
// Пентхаус: два уровня с лестницей и террасой.
function phSvg(rooms, t) {
  const W = 340, H = 150, T = 30, ink = '#0E1320', out = [];
  const level = (y, n, cells) => {
    out.push(`<text x="0" y="${y - 7}" font-size="11" font-family="Inter,system-ui,sans-serif" fill="#4a5265">${n} ${t('level')}</text><rect y="${y}" width="${W}" height="${H}" fill="#fff"/>`);
    for (const [x, yy, w, h, name, fill] of cells) out.push(`<rect x="${x}" y="${y + yy}" width="${w}" height="${h}" fill="${fill || '#fff'}" stroke="${ink}" stroke-width="2.5"/>`,
      name === '#' ? Array.from({ length: 7 }, (_, i) => `<path d="M${x + (i + 1) * w / 8} ${y + yy}v${h}" stroke="#8a91a0"/>`).join('') : `<text x="${x + w / 2}" y="${y + yy + h / 2 + 4}" text-anchor="middle" font-size="11.5" font-family="Inter,system-ui,sans-serif" fill="#4a5265">${name}</text>`);
    out.push(`<rect y="${y}" width="${W}" height="${H}" fill="none" stroke="${ink}" stroke-width="5"/>`);
  };
  const beds = Math.max(1, rooms - 2), bw = W / beds, y2 = 18 + H + T + 34;
  level(18, 1, [[0, 0, 58, 50, t('bath'), '#e9eff3'], [58, 0, 92, 50, t('hall'), '#f4f1ea'], [150, 0, 80, 50, '#'], [230, 0, 110, 50, t('cabinet')], [0, 50, W, H - 50, t('living')]]);
  out.push(`<rect y="${18 + H}" width="${W}" height="${T}" fill="#e8eee6" stroke="${ink}" stroke-width="1.5"/><text x="${W / 2}" y="${18 + H + T / 2 + 4}" text-anchor="middle" font-size="11.5" font-family="Inter,system-ui,sans-serif" fill="#4a5265">${t('terrace')}</text><path d="M80 18h28" stroke="#F0B429" stroke-width="6"/>`);
  level(y2, 2, [[0, 0, 75, 50, t('bath'), '#e9eff3'], [75, 0, 75, 50, t('bath'), '#e9eff3'], [150, 0, 80, 50, '#'], [230, 0, 110, 50, t('hall'), '#f4f1ea'], ...Array.from({ length: beds }, (_, i) => [i * bw, 50, bw, H - 50, `${t('master')}${beds > 1 ? ' ' + (i + 1) : ''}`])]);
  return `<svg viewBox="-4 -4 ${W + 8} ${y2 + H + 8}" role="img">${out.join('')}</svg>`;
}
