// Общий генератор квартир: используют и сервер (первичное заполнение базы), и браузер.
export function rng(seed) {
  let s = seed % 2147483647;
  return () => (s = (s * 16807) % 2147483647) / 2147483647;
}

// Квартира: id = <блок>-<этаж>-<номер>; номер = позиция в layout блока (с 1).
export function generateApartments(config) {
  const out = [];
  for (const tw of config.towers) {
    const r = rng(tw.seed ?? 1);
    for (let f = 1; f <= tw.floors; f++) {
      tw.layout.forEach((slot, si) => {
        const type = config.types[slot.type];
        const id = `${tw.id}-${f}-${si + 1}`;
        const roll = r();
        if (config.exclude?.includes(id)) return; // такой квартиры в доме нет
        const own = config.apartments?.[id]; // данные из таблицы застройщика (tools/novyj-zhk.mjs)
        if (own) return void out.push({ id, tower: tw.id, floor: f, num: si + 1, plan: slot.type, ...own });
        const status = config.statusOverrides?.[id] ?? (roll < 0.42 ? 'sold' : roll < 0.52 ? 'reserved' : 'free');
        const k = (1 + (f - 1) * 0.006) * (slot.view ? 1.05 : 1);
        const price = Math.round((type.area * config.pricePerM2 * k) / 100) * 100;
        out.push({ id, tower: tw.id, floor: f, num: si + 1, rooms: type.rooms, area: type.area, plan: slot.type, price, status });
      });
    }
  }
  return out;
}
