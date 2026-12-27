// Общий генератор квартир: используют и сервер (первичное заполнение базы), и браузер.
export function rng(seed) {
  let s = seed % 2147483647;
  return () => (s = (s * 16807) % 2147483647) / 2147483647;
}

// Квартира: id = <блок>-<этаж>-<номер>; номер = позиция в layout блока (с 1).
// У блока могут быть tw.shops — магазины (тогда они 1 этаж, а жильё со 2-го) и tw.penthouses — пентхаусы над последним жилым этажом.
export const firstFloor = (tw) => (tw.shops?.length ? 2 : 1);                       // с какого этажа начинается жильё
export const lastFloor = (tw) => tw.floors + firstFloor(tw) - 1;                     // последний жилой
export const topFloor = (tw) => lastFloor(tw) + (tw.penthouses?.length ? 1 : 0);
export const kindOf = (a) => (a.plan === 'shop' ? 'shop' : a.plan === 'ph' ? 'ph' : 'apt');
export function slotOf(tw, a) {
  const k = kindOf(a);
  return (k === 'shop' ? tw.shops : k === 'ph' ? tw.penthouses : tw.layout)?.[a.num - 1];
}
export const unitName = (a) => ({ shop: 'Магазин', ph: 'Пентхаус', apt: 'Квартира' })[kindOf(a)];
export const roomsText = (a) => (a.plan === 'shop' || a.rooms === 0 ? 'магазин' : `${a.rooms} к.`);

export function generateApartments(config) {
  const out = [];
  for (const tw of config.towers) {
    const r = rng(tw.seed ?? 1);
    const own1 = firstFloor(tw);
    for (let f = own1; f <= lastFloor(tw); f++) {
      tw.layout.forEach((slot, si) => {
        const type = config.types[slot.type];
        const id = `${tw.id}-${f}-${si + 1}`;
        const roll = r();
        if (config.exclude?.includes(id)) return; // такой квартиры в доме нет
        const own = config.apartments?.[id]; // данные из таблицы застройщика (tools/novyj-zhk.mjs)
        if (own) return void out.push({ id, tower: tw.id, floor: f, num: si + 1, plan: slot.type, ...own });
        const status = config.statusOverrides?.[id] ?? (roll < 0.42 ? 'sold' : roll < 0.52 ? 'reserved' : 'free');
        const k = (1 + (f - own1) * 0.006) * (slot.view ? 1.05 : 1);
        const price = Math.round((type.area * config.pricePerM2 * k) / 100) * 100;
        out.push({ id, tower: tw.id, floor: f, num: si + 1, rooms: type.rooms, area: type.area, plan: slot.type, price, status });
      });
    }
    const special = (list, floor, plan) => list?.forEach((s, i) => {
      const id = `${tw.id}-${floor}-${i + 1}`, roll = r(), own = config.apartments?.[id];
      if (config.exclude?.includes(id)) return;
      const status = config.statusOverrides?.[id] ?? (roll < 0.25 ? 'sold' : roll < 0.4 ? 'reserved' : 'free');
      out.push({ id, tower: tw.id, floor, num: i + 1, rooms: s.rooms ?? 0, area: s.area, plan, price: s.price ?? Math.round((s.area * (s.perM2 ?? config.pricePerM2)) / 100) * 100, status, ...own });
    });
    special(tw.shops, 1, 'shop');
    special(tw.penthouses, topFloor(tw), 'ph');
  }
  return out;
}
