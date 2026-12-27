// Звук улицы: настоящие записи (CC0, bigsoundbank.com). Дорога, птицы и ветер — петли, машины слышно оттуда, где они едут, шаги — по пройденному пути.
const B = new URL('./sound/', import.meta.url).href;
export const gust = t => { const k = .5 + .26 * Math.sin(t * .21) + .16 * Math.sin(t * .53 + 1.7) + .1 * Math.sin(t * 1.27 + .4); return Math.max(.12, Math.min(1, k)); };   // порыв ветра: один и тот же для листвы и для звука
export function sound() {
  let A = null, out, J, buf = {}, bed = {}, cars = new Map(), last = null, foot = 0, muted = localStorage.getItem('walk_mute') === '1', ready = false;
  const loop = (n, L) => { const s = A.createBufferSource(), g = A.createGain(); s.buffer = buf[n]; s.loop = true; s.loopStart = .22; s.loopEnd = .22 + L; g.gain.value = 0; s.connect(g).connect(out); s.start(0, .22 + Math.random() * L * .8); bed[n] = g; };
  async function start() {
    if (A) return A.resume(); const C = window.AudioContext || window.webkitAudioContext; if (!C) return; A = new C(); out = A.createGain(); out.gain.value = muted ? 0 : 1; out.connect(A.destination); A.resume();
    try { J = await (await fetch(B + 'sound.json')).json(); await Promise.all(['traffic', 'birds', 'wind', 'room', 'car', 'steps'].map(async n => buf[n] = await A.decodeAudioData(await (await fetch(B + n + '.mp3')).arrayBuffer()))); for (const n of ['traffic', 'birds', 'wind', 'room']) loop(n, J[n]); ready = true; } catch (e) { console.warn('Звук не загрузился', e); }
  }
  const to = (p, v, k) => p.setTargetAtTime(v, A.currentTime, k);
  function step(vol) { const s = A.createBufferSource(), g = A.createGain(); s.buffer = buf.steps; s.playbackRate.value = .94 + Math.random() * .12; g.gain.value = vol; s.connect(g).connect(out); s.start(0, J.steps[Math.floor(Math.random() * J.steps.length)], .5); }
  document.addEventListener('visibilitychange', () => A && (document.hidden ? A.suspend() : A.resume()));
  return {
    start, get muted() { return muted; }, get state() { return { ready, ctx: A?.state, cars: cars.size, bed: Object.fromEntries(Object.entries(bed).map(([k, g]) => [k, +g.gain.value.toFixed(3)])) }; },
    mute(m) { muted = m; localStorage.setItem('walk_mute', m ? '1' : '0'); if (A) to(out.gain, m ? 0 : 1, .05); },
    tick(t, eye, yaw, street, list, on) {
      if (!ready || !on) return; const w = gust(t); to(bed.traffic.gain, street ? .55 : .035, .4); to(bed.birds.gain, street ? .5 : .02, .4); to(bed.wind.gain, street ? .25 + .75 * w : .02, .5); to(bed.room.gain, street ? 0 : .5, .4);
      if (last) { const d = Math.hypot(eye.x - last[0], eye.z - last[1]); if (d < .5) foot += d; if (foot > .74) { foot = 0; step(street ? .5 : .3); } } last = [eye.x, eye.z];
      for (const p of list) { // машина начинает звучать за несколько секунд до того, как поравняется со слушателем
        if (p.who[0] !== 'C' || !p.pos) continue; const dir = p.dir || 1, eta = (eye.x - p.pos[0]) * dir / p.v, c = cars.get(p);
        if (street && !c && eta < 6.5 && eta > 5.5) { const s = A.createBufferSource(), g = A.createGain(), n = A.createStereoPanner(); s.buffer = buf.car; s.connect(g).connect(n).connect(out); g.gain.value = 0; s.start(0, Math.max(0, J.car_peak - eta)); const e = { g, n }; cars.set(p, e); s.onended = () => cars.delete(p); }
        else if (c) { const dx = p.pos[0] - eye.x, dz = p.pos[1] - eye.z, d = Math.hypot(dx, dz) || 1; to(c.g.gain, street ? .9 * Math.min(1, 7 / Math.abs(dz)) * Math.min(1, 26 / d) : 0, .08); to(c.n.pan, Math.max(-.85, Math.min(.85, (dx * Math.cos(yaw) - dz * Math.sin(yaw)) / d)), .06); }
      }
    },
  };
}
