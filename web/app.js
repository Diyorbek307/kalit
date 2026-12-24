import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Sky } from 'three/addons/objects/Sky.js';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rng } from './shared/apartments.mjs';
import { openDollhouse } from './dollhouse.js';
import { createUnrealMode } from './unreal.js';

// ---------- тексты ----------
const I18N = {
  ru: {
    facade: 'Фасад', statuses: 'Статусы', rooms: 'Комнат', priceUpTo: 'Цена до', onlyFree: 'Только свободные',
    found: 'Найдено', free: 'Свободна', reserved: 'Бронь', sold: 'Продана', floor: 'Этаж', all: 'Все',
    area: 'Площадь', price: 'Цена', perM2: 'За м²', mortgage: 'Ипотека / рассрочка', down: 'Взнос, %',
    years: 'Лет', rate: 'Ставка, %', monthly: 'В месяц', yourName: 'Ваше имя', request: 'Оставить заявку',
    sent: 'Заявка отправлена. Менеджер скоро свяжется с вами.', roomsShort: 'к.', floorShort: 'эт.',
    apt: 'Квартира', freeCount: 'свободно', reservedCount: 'бронь', soldCount: 'продано', m2: 'м²',
    notAvailable: 'Квартира недоступна', kitchen: 'Кухня', bath: 'С/у', hall: 'Холл', room: 'Комната', balcony: 'Балкон',
    tour: 'Облёт', view3d: 'Смотреть в 3D', back: '← Назад к ЖК', powered: 'Работает на', photoreal: 'Фотореализм', exitPhotoreal: '← 3D-режим',
    walk: '🚶 Прогулка', overview: '⌂ Вид сверху', walkHint: 'Тяните — осмотреться · нажмите на пол — перейти · WASD',
  },
  uz: {
    facade: 'Fasad', statuses: 'Holati', rooms: 'Xonalar', priceUpTo: 'Narxi gacha', onlyFree: 'Faqat bo‘shlar',
    found: 'Topildi', free: 'Bo‘sh', reserved: 'Bron', sold: 'Sotilgan', floor: 'Qavat', all: 'Hammasi',
    area: 'Maydon', price: 'Narx', perM2: 'm² uchun', mortgage: 'Ipoteka / muddatli to‘lov', down: 'Boshl. to‘lov, %',
    years: 'Yil', rate: 'Foiz, %', monthly: 'Oyiga', yourName: 'Ismingiz', request: 'Ariza qoldirish',
    sent: 'Ariza yuborildi. Menejer tez orada bog‘lanadi.', roomsShort: 'xona', floorShort: 'qavat',
    apt: 'Xonadon', freeCount: 'bo‘sh', reservedCount: 'bron', soldCount: 'sotilgan', m2: 'm²',
    notAvailable: 'Xonadon mavjud emas', kitchen: 'Oshxona', bath: 'Hammom', hall: 'Dahliz', room: 'Xona', balcony: 'Balkon',
    tour: 'Aylanish', view3d: '3D ko‘rish', back: '← Majmuaga qaytish', powered: 'Ishlaydi:', photoreal: 'Fotorealizm', exitPhotoreal: '← 3D rejim',
    walk: '🚶 Sayr', overview: '⌂ Yuqoridan', walkHint: 'Torting — atrofga qarash · polga bosing — o‘tish · WASD',
  },
};
// на сенсорных экранах клавиатуры нет — подсказка без WASD
if (matchMedia('(pointer: coarse)').matches) {
  I18N.ru.walkHint = 'Ведите пальцем — осмотреться · нажмите на пол — перейти';
  I18N.uz.walkHint = 'Barmoq bilan suring — atrofga qarash · polga bosing — o‘tish';
}
let lang = localStorage.getItem('lang') || 'ru';
const t = (k) => I18N[lang][k] ?? k;
const $ = (id) => document.getElementById(id);

// ---------- данные (с сервера: статусы и цены меняются в админке) ----------
const SLUG = new URLSearchParams(location.search).get('p') || 'demo';
const EMBED = new URLSearchParams(location.search).has('embed'); // витрина для лендинга: только 3D и облёт
if (EMBED) document.body.classList.add('embed');
const API = `/api/projects/${encodeURIComponent(SLUG)}`;
const resp = await fetch(API);
if (!resp.ok) {
  $('loading').textContent = 'Проект не найден';
  throw new Error('project not found: ' + SLUG);
}
const data = await resp.json();
const project = data.config;
const FH = project.floorHeight;
const money = (v) => project.currency + Math.round(v).toLocaleString('ru-RU');

const apartments = [];
const byId = new Map();
for (const raw of data.apartments) {
  const tower = project.towers.find((tw) => tw.id === raw.tower);
  const slot = tower?.layout[raw.num - 1];
  if (!slot) continue;
  const a = { ...raw, tower, slot, mesh: null, group: null };
  apartments.push(a);
  byId.set(a.id, a);
}
const maxFloor = Math.max(...project.towers.map((tw) => tw.floors));
const maxPrice = Math.max(...apartments.map((a) => a.price));
const minPrice = Math.min(...apartments.map((a) => a.price));

// ---------- состояние ----------
const state = {
  mode: 'status', season: 'summer', hour: 15,
  rooms: new Set(), priceMax: maxPrice, onlyFree: true,
  slice: maxFloor, hover: null, selected: null,
};
const isMobile = innerWidth < 760;
const lowPower = isMobile || (navigator.hardwareConcurrency || 8) <= 4;

// ---------- рендер ----------
const viewer = $('viewer');
const renderer = new THREE.WebGLRenderer({ antialias: !lowPower, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, lowPower ? 1.5 : 2));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.localClippingEnabled = true; // срез по этажам у готовых моделей
viewer.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0xcfe0ee, 300, 1100);

const camera = new THREE.PerspectiveCamera(40, innerWidth / innerHeight, 0.5, 3000);
const HOME_POS = new THREE.Vector3(isMobile ? 125 : 100, isMobile ? 78 : 62, isMobile ? 160 : 118);
const HOME_TARGET = new THREE.Vector3(isMobile || EMBED ? 0 : -14, isMobile ? 26 : 18, 0); // на ПК сдвиг, чтобы ЖК не прятался за панелью
camera.position.set(260, 190, 330); // старт для облёта

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.copy(HOME_TARGET);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.47;
controls.minDistance = 20;
controls.maxDistance = 380;
controls.autoRotateSpeed = 0.6;

// небо + окружение для отражений
const sky = new Sky();
sky.scale.setScalar(2400);
scene.add(sky);
const skyU = sky.material.uniforms;
skyU.turbidity.value = 2.5;
skyU.rayleigh.value = 1.1;
skyU.mieCoefficient.value = 0.004;
skyU.mieDirectionalG.value = 0.82;
const envScene = new THREE.Scene();
envScene.add(new THREE.Mesh(sky.geometry, sky.material));
const pmrem = new THREE.PMREMGenerator(renderer);
let envRT = null;
let hdri = null, hdriEnv = null;
new RGBELoader().load('textures/kloofendal_48d_partly_cloudy_puresky_2k.hdr', (t) => {
  t.mapping = THREE.EquirectangularReflectionMapping;
  hdri = t;
  hdriEnv = pmrem.fromEquirectangular(t).texture;
  applyTime();
});
function updateEnv() {
  envRT?.dispose();
  if (useHdri()) { scene.environment = hdriEnv; return; }
  envRT = pmrem.fromScene(envScene, 0, 1, 3000);
  scene.environment = envRT.texture;
}

// звёзды для ночи
const stars = (() => {
  const n = 1500, pos = new Float32Array(n * 3), r = rng(77);
  for (let i = 0; i < n; i++) {
    const th = r() * Math.PI * 2, ph = Math.acos(r() * 0.9 + 0.1), R = 1100;
    pos.set([R * Math.sin(ph) * Math.cos(th), R * Math.cos(ph), R * Math.sin(ph) * Math.sin(th)], i * 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const p = new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 2, sizeAttenuation: false, transparent: true, opacity: 0, fog: false }));
  scene.add(p);
  return p;
})();

const hemi = new THREE.HemisphereLight(0xdfefff, 0x6b7b5a, 0.8);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff2dd, 3);
sun.castShadow = true;
sun.shadow.mapSize.set(lowPower ? 1024 : 4096, lowPower ? 1024 : 4096);
Object.assign(sun.shadow.camera, { left: -130, right: 130, top: 130, bottom: -130, near: 10, far: 600 });
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.04;
scene.add(sun, sun.target);

// пост-обработка: мягкие тени в углах (AO) + свечение окон и фонарей
const composerRT = new THREE.WebGLRenderTarget(innerWidth, innerHeight, { samples: lowPower ? 0 : 4, type: THREE.HalfFloatType });
const composer = new EffectComposer(renderer, composerRT); // MSAA ×4: ровные края зданий и линий
composer.addPass(new RenderPass(scene, camera));
let gtao = null;
if (!lowPower) {
  gtao = new GTAOPass(scene, camera, innerWidth, innerHeight);
  gtao.output = GTAOPass.OUTPUT.Default;
  gtao.blendIntensity = 0.9;
  gtao.updateGtaoMaterial({ radius: 2.2, distanceExponent: 1, thickness: 2, scale: 1 });
  composer.addPass(gtao);
}
const bloom = new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), 0.2, 0.5, 0.88);
composer.addPass(bloom);
composer.addPass(new OutputPass());
// «киношная» цветокоррекция: чуть больше насыщенности и контраста, мягкая виньетка по краям
const grade = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, vignette: { value: 0.32 }, sat: { value: 1.1 }, contrast: { value: 1.06 } },
  vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float vignette, sat, contrast; varying vec2 vUv;
    void main() {
      vec4 c = texture2D(tDiffuse, vUv);
      vec3 col = c.rgb;
      float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
      col = mix(vec3(l), col, sat);
      col = (col - 0.5) * contrast + 0.5;
      float d = distance(vUv, vec2(0.5));
      col *= 1.0 - vignette * smoothstep(0.35, 0.9, d);
      gl_FragColor = vec4(clamp(col, 0.0, 1.0), c.a);
    }`,
});
composer.addPass(grade);

// ---------- текстуры (рисуем в canvas, без внешних файлов) ----------
function canvasTex(w, h, draw, color = true) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const tex = new THREE.CanvasTexture(c);
  if (color) tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}
// фасад одной квартиры: 3 окна в пол, рамы, простенки
const WIN = { cols: 3, x0: 0.09, gap: 0.09, top: 0.16, bottom: 0.84 };
function facadePaint(g, w, h, kind, variant = 0) {
  const r = rng(11 + variant * 31);
  const colW = (1 - WIN.x0 * 2 - WIN.gap * (WIN.cols - 1)) / WIN.cols;
  if (kind === 'color') {
    const grd = g.createLinearGradient(0, 0, 0, h);
    grd.addColorStop(0, '#f4eadb'); grd.addColorStop(1, '#eadcc6');
    g.fillStyle = grd; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 400; i++) { g.fillStyle = `rgba(0,0,0,${r() * 0.03})`; g.fillRect(r() * w, r() * h, 2, 2); }
    g.fillStyle = '#b9a58a'; g.fillRect(0, h * 0.93, w, h * 0.07);
  } else {
    g.fillStyle = kind === 'rough' ? '#e6e6e6' : '#000';
    g.fillRect(0, 0, w, h);
  }
  for (let i = 0; i < WIN.cols; i++) {
    const x = (WIN.x0 + i * (colW + WIN.gap)) * w, y = WIN.top * h, ww = colW * w, hh = (WIN.bottom - WIN.top) * h;
    if (kind === 'color') {
      g.fillStyle = '#5b5148'; g.fillRect(x - 4, y - 4, ww + 8, hh + 8);
      const gl = g.createLinearGradient(x, y, x + ww, y + hh);
      gl.addColorStop(0, '#9cc0d8'); gl.addColorStop(0.55, '#466a86'); gl.addColorStop(1, '#6f93ad');
      g.fillStyle = gl; g.fillRect(x, y, ww, hh);
      g.fillStyle = '#5b5148'; g.fillRect(x + ww / 2 - 2, y, 4, hh); g.fillRect(x, y + hh * 0.62, ww, 4);
    } else if (kind === 'rough') {
      g.fillStyle = '#0d0d0d'; g.fillRect(x, y, ww, hh);
    } else { // emissive: ночью горит часть окон тёплым светом
      const on = r() > 0.5;
      if (on) {
        const warm = 30 + r() * 14, l = 55 + r() * 20;
        const gl = g.createLinearGradient(0, y, 0, y + hh);
        gl.addColorStop(0, `hsl(${warm},85%,${l - 15}%)`); gl.addColorStop(1, `hsl(${warm},90%,${l}%)`);
        g.fillStyle = gl; g.fillRect(x, y, ww, hh);
        if (r() > 0.6) { g.fillStyle = 'rgba(0,0,0,.35)'; g.fillRect(x + ww * 0.15, y + hh * 0.35, ww * 0.3, hh * 0.65); } // силуэт мебели
      }
    }
  }
}
const facadeMap = canvasTex(512, 192, (g, w, h) => facadePaint(g, w, h, 'color'));
const facadeRough = canvasTex(512, 192, (g, w, h) => facadePaint(g, w, h, 'rough'), false);
const nightMaps = [0, 1, 2].map((v) => canvasTex(512, 192, (g, w, h) => facadePaint(g, w, h, 'emit', v)));
const grassTex = canvasTex(256, 256, (g, w, h) => {
  g.fillStyle = '#fff'; g.fillRect(0, 0, w, h);
  const r = rng(4);
  for (let i = 0; i < 3000; i++) { const v = 200 + r() * 55; g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(r() * w, r() * h, 2, 3); }
}, true);
grassTex.wrapS = grassTex.wrapT = THREE.RepeatWrapping;
grassTex.repeat.set(160, 160);
const tileTex = canvasTex(256, 256, (g, w, h) => {
  g.fillStyle = '#cfc9bd'; g.fillRect(0, 0, w, h);
  g.strokeStyle = 'rgba(0,0,0,.12)'; g.lineWidth = 2;
  for (let i = 0; i <= 8; i++) { g.beginPath(); g.moveTo(i * 32, 0); g.lineTo(i * 32, h); g.stroke(); g.beginPath(); g.moveTo(0, i * 32); g.lineTo(w, i * 32); g.stroke(); }
});
tileTex.wrapS = tileTex.wrapT = THREE.RepeatWrapping;
const asphaltTex = canvasTex(256, 64, (g, w, h) => {
  g.fillStyle = '#3c4047'; g.fillRect(0, 0, w, h);
  const r = rng(9);
  for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(255,255,255,${r() * 0.05})`; g.fillRect(r() * w, r() * h, 1, 1); }
  g.fillStyle = '#e8e6df';
  for (let x = 8; x < w; x += 48) g.fillRect(x, h / 2 - 1, 24, 2);
});
asphaltTex.wrapS = THREE.RepeatWrapping;

// ---------- фото-текстуры (Poly Haven, CC0): трава, асфальт, плитка ----------
const texLoader = new THREE.TextureLoader();
function pbr(name, repeat) {
  const load = (suffix, color) => {
    const t = texLoader.load(`textures/${name}_${suffix}_1k.jpg`);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(repeat, repeat);
    t.anisotropy = 8;
    if (color) t.colorSpace = THREE.SRGBColorSpace;
    return t;
  };
  return { map: load('diff', true), normalMap: load('nor_gl'), roughnessMap: load('rough') };
}
const grassPBR = pbr('leafy_grass', 1);
const pavingPBR = pbr('patterned_paving_02', 1);
const asphaltPBR = pbr('asphalt_02', 1);

// ---------- окружение: земля, дороги, двор ----------
const mats = {
  grass: new THREE.MeshStandardMaterial({ ...grassPBR, normalScale: new THREE.Vector2(0.8, 0.8) }),
  tile: new THREE.MeshStandardMaterial({ ...pavingPBR }),
  asphalt: new THREE.MeshStandardMaterial({ ...asphaltPBR }),
  marking: new THREE.MeshStandardMaterial({ color: 0xeeeae0, roughness: 0.7 }),
  curb: new THREE.MeshStandardMaterial({ color: 0xbab5ab, roughness: 0.9 }),
  slab: new THREE.MeshStandardMaterial({ color: 0xf1ede6, roughness: 0.7 }),
  dark: new THREE.MeshStandardMaterial({ color: 0x2f343b, roughness: 0.6, metalness: 0.3 }),
  glass: new THREE.MeshStandardMaterial({ color: 0x9cc2d8, roughness: 0.05, metalness: 0.2, transparent: true, opacity: 0.35, envMapIntensity: 1.5 }),
  rubber: new THREE.MeshStandardMaterial({ color: 0x4f8a62, roughness: 1 }),
  lampHead: new THREE.MeshStandardMaterial({ color: 0xfff1d0, emissive: 0xffd9a0, emissiveIntensity: 0 }),
  city: new THREE.MeshStandardMaterial({ color: 0xc9cdd3, roughness: 0.85 }),
};
const add = (geo, mat, x, y, z, { shadow = true, rot } = {}) => {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(x, y, z);
  if (rot) m.rotation.set(...rot);
  m.castShadow = shadow; m.receiveShadow = true;
  scene.add(m);
  return m;
};
const flat = (w, d, mat, x, z, y = 0.02, repeat) => {
  const geo = new THREE.PlaneGeometry(w, d);
  if (repeat) { const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * repeat[0], uv.getY(i) * repeat[1]); }
  return add(geo, mat, x, y, z, { shadow: false, rot: [-Math.PI / 2, 0, 0] });
};

flat(4000, 4000, mats.grass, 0, 0, 0, [600, 600]);
flat(150, 62, mats.tile, -2, 2, 0.03, [50, 20]);                   // двор
flat(340, 14, mats.asphalt, 0, 44, 0.04, [68, 2.8]);              // улица
flat(14, 340, mats.asphalt, -82, 0, 0.04, [2.8, 68]);             // боковая улица
// разметка: прерывистая осевая линия
const dash = new THREE.InstancedMesh(new THREE.PlaneGeometry(3, 0.18).rotateX(-Math.PI / 2), mats.marking, 64);
for (let i = 0; i < 64; i++) {
  const m = new THREE.Matrix4();
  if (i < 34) m.makeTranslation(-165 + i * 10, 0.05, 44); else m.makeRotationY(Math.PI / 2).setPosition(-82, 0.05, -150 + (i - 34) * 10);
  dash.setMatrixAt(i, m);
}
dash.receiveShadow = true;
scene.add(dash);
add(new THREE.BoxGeometry(340, 0.25, 0.4), mats.curb, 0, 0.12, 36.8);
add(new THREE.BoxGeometry(340, 0.25, 0.4), mats.curb, 0, 0.12, 51.2);
flat(110, 7, mats.asphalt, -2, 33, 0.05, [22, 1.4]);             // парковка
for (let x = -54; x <= 50; x += 3.2) add(new THREE.BoxGeometry(0.12, 0.02, 5), mats.curb, x, 0.07, 33, { shadow: false });

// детская площадка
flat(16, 12, mats.rubber, 0, 23, 0.05);
const playColors = [0xe5484d, 0xf0b429, 0x4f8cff, 0x2fbf71];
[[-4, 21], [3, 25], [5, 20], [-3, 26]].forEach(([x, z], i) => {
  const m = new THREE.MeshStandardMaterial({ color: playColors[i], roughness: 0.6 });
  add(new THREE.BoxGeometry(2.2, 1.6 + i * 0.4, 2.2), m, x, 0.8 + i * 0.2, z);
});
add(new THREE.CylinderGeometry(2.4, 2.4, 0.4, 24), new THREE.MeshStandardMaterial({ color: 0xf2e3c2 }), -6, 0.2, 18); // песочница

// машины на парковке (instanced, разные цвета)
const carSpots = [];
const carR = rng(5003);
for (let x = -52; x <= 48; x += 3.2) if (carR() > 0.3) carSpots.push(x + 1.6);
const carBody = new THREE.InstancedMesh(new RoundedBoxGeometry(1.82, 0.62, 4.35, 3, 0.2), new THREE.MeshStandardMaterial({ roughness: 0.28, metalness: 0.55, envMapIntensity: 1.3 }), carSpots.length);
const carTop = new THREE.InstancedMesh(new RoundedBoxGeometry(1.6, 0.56, 2.3, 3, 0.22), new THREE.MeshStandardMaterial({ color: 0x10161d, roughness: 0.04, metalness: 0.9, envMapIntensity: 1.6 }), carSpots.length);
const carWheel = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.34, 0.34, 0.26, 16).rotateZ(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x15171a, roughness: 0.8 }), carSpots.length * 4);
const carPalette = [0xf2f2f0, 0xd9dde2, 0x1d1f24, 0x8a929c, 0x2b4c7e, 0x9b2d2d, 0xe8e2d0, 0x3d4a3f];
const tmp = new THREE.Object3D();
carSpots.forEach((x, i) => {
  const z = 33 + (i % 2 ? 0.3 : -0.3), yaw = (carR() - 0.5) * 0.08;
  tmp.position.set(x, 0.66, z); tmp.rotation.set(0, yaw, 0); tmp.updateMatrix();
  carBody.setMatrixAt(i, tmp.matrix);
  carBody.setColorAt(i, new THREE.Color(carPalette[i % carPalette.length]));
  tmp.position.set(x, 1.18, z - 0.15); tmp.updateMatrix();
  carTop.setMatrixAt(i, tmp.matrix);
  [[-0.86, 1.35], [0.86, 1.35], [-0.86, -1.35], [0.86, -1.35]].forEach(([dx, dz], k) => {
    tmp.position.set(x + dx, 0.34, z + dz); tmp.updateMatrix(); carWheel.setMatrixAt(i * 4 + k, tmp.matrix);
  });
});
tmp.rotation.set(0, 0, 0);
carBody.castShadow = carTop.castShadow = carWheel.castShadow = true;
scene.add(carBody, carTop, carWheel);

// фонари
const lampPos = [];
for (let x = -60; x <= 60; x += 15) lampPos.push([x, 38.5]);
for (let x = -45; x <= 45; x += 22) lampPos.push([x, 13]);
const lampPole = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.08, 0.12, 5, 6), mats.dark, lampPos.length);
const lampHead = new THREE.InstancedMesh(new THREE.SphereGeometry(0.35, 12, 8), mats.lampHead, lampPos.length);
lampPos.forEach(([x, z], i) => {
  tmp.position.set(x, 2.5, z); tmp.updateMatrix(); lampPole.setMatrixAt(i, tmp.matrix);
  tmp.position.y = 5.1; tmp.updateMatrix(); lampHead.setMatrixAt(i, tmp.matrix);
});
lampPole.castShadow = true;
scene.add(lampPole, lampHead);

// деревья: ствол + крона из трёх шаров, у каждого чуть свой оттенок
const treePos = [];
const tr = rng(99);
for (let i = 0; i < 260; i++) {
  const x = (tr() - 0.5) * 420, z = (tr() - 0.5) * 420;
  if (Math.abs(x + 2) < 70 && z > -30 && z < 33) continue;
  if (Math.abs(z - 44) < 11 || Math.abs(x + 82) < 11) continue;
  if (Math.abs(x) > 120 || Math.abs(z) > 140) { if (tr() > 0.5) continue; }
  treePos.push([x, z, 0.8 + tr() * 0.7]);
}
for (let x = -60; x <= 60; x += 7.5) treePos.push([x, 54.5, 0.9], [x + 3.5, 30, 0.75]);
for (let z = -26; z <= 26; z += 8) treePos.push([-72, z, 0.85], [68, z, 0.85]);
const trunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.14, 0.28, 3.6, 7), new THREE.MeshStandardMaterial({ color: 0x4a3b2c, roughness: 1 }), treePos.length);
const leafTex = canvasTex(256, 256, (g, w, h) => {
  g.clearRect(0, 0, w, h);
  const r = rng(31);
  for (let i = 0; i < 1100; i++) {
    const x = r() * w, y = r() * h, sz = 3 + r() * 7, l = 120 + r() * 120;
    g.fillStyle = `rgb(${l},${l},${l})`;
    g.save(); g.translate(x, y); g.rotate(r() * Math.PI);
    g.beginPath(); g.ellipse(0, 0, sz, sz * 0.42, 0, 0, Math.PI * 2); g.fill();
    g.restore();
  }
});
function crownGeometry() {
  const parts = [], r = rng(7);
  for (let i = 0; i < 52; i++) {
    const p = new THREE.PlaneGeometry(1.5, 1.5);
    p.rotateX(r() * Math.PI); p.rotateY(r() * Math.PI); p.rotateZ(r() * Math.PI);
    const v = new THREE.Vector3(r() - 0.5, (r() - 0.5) * 0.85, r() - 0.5).normalize().multiplyScalar(0.3 + r() * 1.5);
    p.translate(v.x, v.y, v.z);
    parts.push(p);
  }
  const g = mergeGeometries(parts);
  // нормали «от центра кроны»: свет ложится как на объёмную крону, листья не мерцают
  const pos = g.attributes.position, nor = g.attributes.normal, n = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) { n.set(pos.getX(i), pos.getY(i) * 1.3, pos.getZ(i)).normalize(); nor.setXYZ(i, n.x, n.y, n.z); }
  return g;
}
const foliageMat = new THREE.MeshStandardMaterial({ map: leafTex, alphaTest: 0.45, side: THREE.DoubleSide, roughness: 0.85 });
const crown = new THREE.InstancedMesh(crownGeometry(), foliageMat, treePos.length * 3);
const crownShade = [];
treePos.forEach(([x, z, s], i) => {
  tmp.position.set(x, 1.6 * s, z); tmp.scale.setScalar(s); tmp.rotation.set(0, 0, 0); tmp.updateMatrix();
  trunk.setMatrixAt(i, tmp.matrix);
  const r = rng(i + 1);
  for (let k = 0; k < 3; k++) {
    tmp.position.set(x + (r() - 0.5) * 1.8 * s, (3.6 + r() * 1.6) * s, z + (r() - 0.5) * 1.8 * s);
    tmp.scale.setScalar(s * (1.05 + r() * 0.5)); tmp.rotation.set(0, r() * Math.PI * 2, 0); tmp.updateMatrix();
    crown.setMatrixAt(i * 3 + k, tmp.matrix);
    crownShade.push(0.82 + r() * 0.3);
  }
});
tmp.scale.setScalar(1);
trunk.castShadow = crown.castShadow = true;
crown.receiveShadow = true;
scene.add(trunk, crown);

// город вокруг: простые дома для масштаба
const cityR = rng(321);
const cityBoxes = [];
for (let i = 0; i < 70; i++) {
  const ang = cityR() * Math.PI * 2, dist = 190 + cityR() * 320;
  const x = Math.cos(ang) * dist, z = Math.sin(ang) * dist;
  if (Math.abs(z - 44) < 20 || Math.abs(x + 82) < 20) continue;
  cityBoxes.push([x, z, 14 + cityR() * 22, 14 + cityR() * 22, 9 + cityR() * cityR() * 55, ang]);
}
const cityWin = (lit) => canvasTex(128, 256, (g, w, h) => {
  g.fillStyle = lit ? '#000' : '#fff'; g.fillRect(0, 0, w, h);
  const r = rng(lit ? 61 : 60);
  for (let row = 0; row < 16; row++) for (let col = 0; col < 6; col++) {
    const x = 8 + col * 20, y = 6 + row * 16;
    if (lit) { if (r() > 0.72) { g.fillStyle = `hsl(${36 + r() * 12},85%,${55 + r() * 20}%)`; g.fillRect(x, y, 12, 9); } }
    else { g.fillStyle = `rgb(${110 + r() * 30},${125 + r() * 30},${145 + r() * 30})`; g.fillRect(x, y, 12, 9); }
  }
});
mats.city.map = cityWin(false);
mats.city.emissiveMap = cityWin(true);
mats.city.emissive = new THREE.Color(0xffd9a0);
mats.city.emissiveIntensity = 0;
const city = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), mats.city, cityBoxes.length);
cityBoxes.forEach(([x, z, w, d, h, ang], i) => {
  tmp.position.set(x, h / 2, z); tmp.scale.set(w, h, d); tmp.rotation.set(0, ang, 0); tmp.updateMatrix();
  city.setMatrixAt(i, tmp.matrix);
  city.setColorAt(i, new THREE.Color().setHSL(0.08 + cityR() * 0.06, 0.12, 0.72 + cityR() * 0.12));
});
tmp.scale.setScalar(1); tmp.rotation.set(0, 0, 0);
city.castShadow = city.receiveShadow = true;
scene.add(city);

// ---------- здание: процедурное или из Unreal (glTF) ----------
const TOWER_TINT = [0xfff0dc, 0xffffff, 0xf6e2cf]; // у каждого блока чуть свой оттенок фасада
const STATUS_COLOR = { free: new THREE.Color(0x2fbf71), reserved: new THREE.Color(0xf0b429), sold: new THREE.Color(0xe5484d) };
const pickables = [];
const slabs = [];       // перекрытия: {mesh, floor}
const towerTops = [];   // крыши: прячем при срезе
const unitBox = new THREE.BoxGeometry(1, 1, 1);
const balconySlab = new THREE.BoxGeometry(1, 0.14, 1);
const railGeo = new THREE.BoxGeometry(1, 1, 0.04);

// Готовая модель блока (например, скачанная с Sketchfab): tower.model = "models/a.glb".
// Модель подгоняется по высоте этажей, поверх неё — невидимые кликабельные квартиры.
// Старый формат материалов (KHR_materials_pbrSpecularGlossiness) — в нём выгружены многие модели Sketchfab.
// Three.js его больше не читает (модель чёрная), поэтому переводим в обычный PBR: цвет/текстура + шероховатость.
class SpecGlossPlugin {
  constructor(parser) { this.parser = parser; this.name = 'KHR_materials_pbrSpecularGlossiness'; }
  getMaterialType(i) { return this.ext(i) ? THREE.MeshStandardMaterial : null; }
  ext(i) { return this.parser.json.materials?.[i]?.extensions?.[this.name]; }
  extendMaterialParams(i, params) {
    const e = this.ext(i);
    if (!e) return Promise.resolve();
    const f = e.diffuseFactor || [1, 1, 1, 1];
    params.color = new THREE.Color().setRGB(f[0], f[1], f[2], THREE.LinearSRGBColorSpace);
    params.opacity = f[3];
    if (f[3] < 1) params.transparent = true;
    params.metalness = 0;
    params.roughness = 1 - (e.glossinessFactor ?? 1) * 0.8;
    const jobs = [];
    if (e.diffuseTexture) jobs.push(this.parser.assignTexture(params, 'map', e.diffuseTexture, THREE.SRGBColorSpace));
    return Promise.all(jobs);
  }
}

async function loadTowerModel(tw) {
  const loader = new GLTFLoader();
  loader.register((parser) => new SpecGlossPlugin(parser));
  const gltf = await loader.loadAsync(tw.model);
  const root = gltf.scene;
  root.rotation.y = THREE.MathUtils.degToRad(tw.modelRotation || 0);
  root.updateMatrixWorld(true);
  const buildingBox = () => {
    const all = new THREE.Box3().setFromObject(root);
    const H = all.max.y - all.min.y;
    const b = new THREE.Box3();
    root.traverse((o) => {
      if (!o.isMesh) return;
      const mb = new THREE.Box3().setFromObject(o);
      const h = mb.max.y - mb.min.y;
      const flat = h < H * 0.04 && mb.min.y < all.min.y + H * 0.05; // участок, газон, дорожки у земли
      if (flat && !tw.modelKeepGround) { o.visible = false; return; }
      if (o.visible && h > H * 0.3) b.union(mb); // габарит — по высоким частям (корпус), без подиума и благоустройства
    });
    return b.isEmpty() ? all : b;
  };
  let box = buildingBox();
  const size = box.getSize(new THREE.Vector3());
  const trim = tw.modelTopTrim ?? 0.06; // доля высоты над последним этажом (крыша, техэтаж)
  const scale = tw.modelScale ?? (tw.floors * FH) / (size.y * (1 - trim));
  root.scale.setScalar(scale);
  root.updateMatrixWorld(true);
  box = buildingBox();
  const c = box.getCenter(new THREE.Vector3());
  root.position.set(tw.x - c.x, 0.5 - box.min.y, tw.z - c.z);
  root.updateMatrixWorld(true);
  box = buildingBox();
  console.info(`Блок ${tw.id}: модель ${box.getSize(new THREE.Vector3()).toArray().map((v) => v.toFixed(1)).join(' × ')} м (Ш × В × Г)`);
  const mats2 = [];
  const parts = [];
  root.traverse((o) => {
    if (!o.isMesh && !o.isLine && !o.isPoints) return; // линии тоже режутся срезом
    if (o.visible) { parts.push(o); o.userData.minY = new THREE.Box3().setFromObject(o).min.y; }
    o.castShadow = o.receiveShadow = !!o.isMesh;
    o.material = Array.isArray(o.material) ? o.material.map((m) => m.clone()) : o.material.clone();
    (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => mats2.push(m));
  });
  scene.add(root);
  tw._root = root;
  const sizeW = box.getSize(new THREE.Vector3());
  // мусор моделей: тонкие линии/провода, торчащие далеко за пределы здания, — прячем
  for (const o of [...parts]) {
    const ob = new THREE.Box3().setFromObject(o), os = ob.getSize(new THREE.Vector3());
    if (os.x > sizeW.x * 1.25 || os.z > sizeW.z * 1.25) { o.visible = false; parts.splice(parts.indexOf(o), 1); }
  }
  const xs = tw.layout.flatMap((sl) => [sl.x - sl.w / 2, sl.x + sl.w / 2]);
  const zs = tw.layout.flatMap((sl) => [sl.z - sl.d / 2, sl.z + sl.d / 2]);
  const W = Math.max(...xs) - Math.min(...xs), D = Math.max(...zs) - Math.min(...zs);
  tw._fit = {
    sx: sizeW.x / W, sz: sizeW.z / D,
    fh: (sizeW.y * (1 - trim)) / tw.floors, base: 0.5,
    clip: new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e6), mats: mats2, parts,
  };
}

function buildProcedural() {
  for (const tw of project.towers) {
    if (tw._fit) continue; // у блока готовая модель — свою коробку не строим
    const xs = tw.layout.flatMap((s) => [s.x - s.w / 2, s.x + s.w / 2]);
    const zs = tw.layout.flatMap((s) => [s.z - s.d / 2, s.z + s.d / 2]);
    const W = Math.max(...xs) - Math.min(...xs), D = Math.max(...zs) - Math.min(...zs);
    const H = tw.floors * FH;
    // цоколь + перекрытия
    add(new THREE.BoxGeometry(W + 1.2, 0.5, D + 1.2), mats.slab, tw.x, 0.25, tw.z);
    for (let f = 1; f <= tw.floors; f++) {
      const s = add(new THREE.BoxGeometry(W + 0.5, 0.22, D + 0.5), mats.slab, tw.x, f * FH + 0.36, tw.z);
      slabs.push({ mesh: s, floor: f });
    }
    // вертикальные пилоны по углам — дают «архитектуру»
    for (const [cx, cz] of [[-W / 2, -D / 2], [W / 2, -D / 2], [-W / 2, D / 2], [W / 2, D / 2]]) {
      const p = add(new THREE.BoxGeometry(0.9, H, 0.9), mats.slab, tw.x + cx, H / 2 + 0.5, tw.z + cz);
      slabs.push({ mesh: p, floor: 0, pylon: true, H, base: 0.5 });
    }
    // крыша: парапет, техэтаж, вход
    const top = new THREE.Group();
    const ry = H + 0.5;
    const parapetMat = mats.slab;
    [[0, D / 2, W + 0.5, 0.25], [0, -D / 2, W + 0.5, 0.25], [W / 2, 0, 0.25, D + 0.5], [-W / 2, 0, 0.25, D + 0.5]].forEach(([x, z, w, d]) => {
      const m = new THREE.Mesh(new THREE.BoxGeometry(w, 1, d), parapetMat);
      m.position.set(tw.x + x, ry + 0.5, tw.z + z); m.castShadow = true; top.add(m);
    });
    const tech = new THREE.Mesh(new THREE.BoxGeometry(W * 0.3, 2.4, D * 0.4), mats.city);
    tech.position.set(tw.x - W * 0.15, ry + 1.2, tw.z); tech.castShadow = true; top.add(tech);
    const roofGarden = new THREE.Mesh(new THREE.BoxGeometry(W * 0.35, 0.3, D * 0.6), mats.rubber);
    roofGarden.position.set(tw.x + W * 0.22, ry + 0.15, tw.z); top.add(roofGarden);
    scene.add(top);
    towerTops.push({ group: top, floors: tw.floors });
    // козырёк входа
    add(new THREE.BoxGeometry(5, 0.2, 2.4), mats.dark, tw.x, FH - 0.2, tw.z + D / 2 + 1.4);
  }

  for (const a of apartments) {
    const { slot, tower: tw, floor } = a;
    const fit = tw._fit;
    const g = new THREE.Group();
    if (fit) {
      // невидимый «объём» квартиры поверх готовой модели: для клика, статусов и ночных окон
      a.overlay = true;
      g.position.set(tw.x + slot.x * fit.sx, fit.base + (floor - 1) * fit.fh, tw.z + slot.z * fit.sz);
      const om = new THREE.MeshStandardMaterial({ transparent: true, opacity: 0, depthWrite: false, emissiveMap: nightMaps[(floor * 7 + a.num * 3) % 3] });
      const ob = new THREE.Mesh(unitBox, om);
      ob.scale.set(slot.w * fit.sx + 0.5, fit.fh - 0.05, slot.d * fit.sz + 0.5); // чуть больше модели, чтобы окна были поверх фасада
      ob.position.y = fit.fh / 2;
      ob.userData.apt = a;
      ob.renderOrder = 2;
      g.add(ob);
      a.mesh = ob; a.group = g;
      scene.add(g);
      pickables.push(ob);
      continue;
    }
    g.position.set(tw.x + slot.x, (floor - 1) * FH + 0.5, tw.z + slot.z);
    const mat = new THREE.MeshStandardMaterial({
      map: facadeMap, roughnessMap: facadeRough, roughness: 1, metalness: 0.0,
      emissiveMap: nightMaps[(floor * 7 + a.num * 3) % 3], emissive: 0x000000, transparent: true, envMapIntensity: 1.1,
    });
    const body = new THREE.Mesh(unitBox, mat);
    body.scale.set(slot.w - 0.1, FH - 0.24, slot.d - 0.1);
    body.position.y = FH / 2 - 0.12;
    body.castShadow = body.receiveShadow = true;
    body.userData.apt = a;
    g.add(body);
    // балкон с остеклённым ограждением на внешней стороне
    if (floor > 1) {
      const dir = Math.sign(slot.z) || 1;
      const bw = slot.w * 0.62, bd = 1.5;
      const bs = new THREE.Mesh(balconySlab, mats.slab);
      bs.scale.set(bw, 1, bd);
      bs.position.set(slot.w * 0.12 * (a.num % 2 ? 1 : -1), 0.07, dir * (slot.d / 2 + bd / 2));
      bs.castShadow = true; bs.receiveShadow = true;
      g.add(bs);
      const rail = new THREE.Mesh(railGeo, mats.glass);
      rail.scale.set(bw, 1.1, 1);
      rail.position.set(bs.position.x, 0.62, dir * (slot.d / 2 + bd));
      g.add(rail);
    }
    a.mesh = body;
    a.group = g;
    scene.add(g);
    pickables.push(body);
  }
}

// Модель из Unreal: меши квартир называются apt_<блок>_<этаж>_<номер>, например apt_A_3_2.
async function buildFromGltf(url) {
  const gltf = await new GLTFLoader().loadAsync(url);
  const root = gltf.scene;
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = o.receiveShadow = true;
    const m = /^apt_([A-Za-z0-9]+)_(\d+)_(\d+)/.exec(o.name);
    if (!m) return;
    const a = byId.get(`${m[1]}-${m[2]}-${m[3]}`);
    if (!a) return;
    o.material = o.material.clone();
    o.material.transparent = true;
    o.userData.apt = a;
    o.userData.baseMap = o.material.map;
    a.mesh = o;
    a.group = o;
    pickables.push(o);
  });
  scene.add(root);
}

// ---------- время суток ----------
const useHdri = () => !!hdri && state.hour >= 8 && state.hour <= 17.25;
const light = { night: 0, day: 1 }; // 0..1
function sunFor(hour) {
  const t = (hour - 6) / 13; // 6:00 → 19:00
  const elev = t >= 0 && t <= 1 ? 58 * Math.sin(Math.PI * t) : -12;
  const az = 95 + 170 * THREE.MathUtils.clamp(t, 0, 1);
  return { elev, az };
}
const sunDir = new THREE.Vector3();
let envTimer = null;
function applyTime() {
  const { elev, az } = sunFor(state.hour);
  sunDir.setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - Math.max(elev, -6)), THREE.MathUtils.degToRad(az));
  skyU.sunPosition.value.copy(sunDir);
  light.day = THREE.MathUtils.smoothstep(elev, -4, 12);
  light.night = 1 - THREE.MathUtils.smoothstep(elev, -6, 6);
  const golden = 1 - THREE.MathUtils.smoothstep(elev, 4, 22);

  sun.position.copy(sunDir).multiplyScalar(260);
  sun.intensity = 5.2 * light.day;
  sun.color.setHSL(0.09, 0.55 + golden * 0.35, 0.92 - golden * 0.25);
  hemi.intensity = 0.55 + 1.05 * light.day;
  hemi.color.set(light.day > 0.2 ? 0xdfefff : 0x5a6fa8);
  skyU.rayleigh.value = 2.2 + golden * 1.2;
  skyU.turbidity.value = 5 + golden * 5;
  stars.material.opacity = light.night * 0.9;
  // днём — фото-небо с облаками; на закате и ночью — физическое небо (меняет цвет вместе с солнцем)
  const day = useHdri();
  sky.visible = !day;
  scene.background = day ? hdri : null;
  scene.backgroundIntensity = 1.0;
  scene.environmentIntensity = day ? 0.9 : 1;
  renderer.toneMappingExposure = useHdri() ? 0.75 : 0.52 + light.night * 0.3;
  bloom.strength = 0.08 + light.night * 0.5;
  bloom.threshold = light.night > 0.5 ? 0.55 : 0.9;
  mats.lampHead.emissiveIntensity = light.night * 2.2;
  mats.city.emissiveIntensity = light.night * 1.1; // окна города вокруг ночью
  const fogDay = new THREE.Color(0xc4d6e6), fogNight = new THREE.Color(0x0e1626);
  scene.fog.color.copy(fogDay).lerp(fogNight, light.night);
  $('timeLabel').textContent = `${String(Math.floor(state.hour)).padStart(2, '0')}:${String(Math.round((state.hour % 1) * 60)).padStart(2, '0')}`;
  clearTimeout(envTimer);
  envTimer = setTimeout(updateEnv, 120);
  paintAll();
}

// ---------- сезоны ----------
const SEASONS = {
  summer: { grass: 0x6f9a52, crowns: [0x7cb35a, 0x8cc466, 0x6aa34c] },
  autumn: { grass: 0x9a965e, crowns: [0xf0a040, 0xe06a3a, 0xf5c84a] },
  winter: { grass: 0xf3f6fa, crowns: [0xe9eef3, 0xdfe6ed, 0xf6f8fa] },
};
let snow = null;
function makeSnow() {
  const n = lowPower ? 2500 : 6000, pos = new Float32Array(n * 3), r = rng(5);
  for (let i = 0; i < n; i++) pos.set([(r() - 0.5) * 300, r() * 140, (r() - 0.5) * 300], i * 3);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  return new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 0.5, transparent: true, opacity: 0.9 }));
}
function applySeason() {
  const s = SEASONS[state.season];
  const winter = state.season === 'winter';
  mats.grass.map = winter ? null : grassPBR.map;
  mats.grass.color.set(winter ? 0xf3f6fa : state.season === 'autumn' ? 0xb8b070 : 0x8fc070); // фото-трава + оттенок сезона
  mats.grass.needsUpdate = true;
  const c = new THREE.Color();
  for (let i = 0; i < crown.count; i++) {
    c.set(s.crowns[i % 3]).multiplyScalar(crownShade[i]);
    crown.setColorAt(i, c);
  }
  crown.instanceColor.needsUpdate = true;
  if (state.season === 'winter' && !snow) { snow = makeSnow(); scene.add(snow); }
  if (snow) snow.visible = state.season === 'winter';
  mats.slab.color.set(state.season === 'winter' ? 0xf7f7f5 : 0xf1ede6);
}

// ---------- внешний вид квартир ----------
function matches(a) {
  if (state.onlyFree && a.status !== 'free') return false;
  if (state.rooms.size && !state.rooms.has(a.rooms)) return false;
  if (a.price > state.priceMax) return false;
  return true;
}

function paint(a) {
  const m = a.mesh;
  if (!m) return;
  const mat = m.material;
  const sliced = a.floor > state.slice;
  a.group.visible = !sliced;
  if (sliced) return;
  const isSel = state.selected === a, isHover = state.hover === a;
  const onTopSlice = state.slice < maxFloor && a.floor === state.slice;
  const ok = matches(a);

  if (a.overlay) {
    mat.map = null;
    if (state.mode === 'status') {
      mat.blending = THREE.NormalBlending;
      mat.color.copy(STATUS_COLOR[a.status]);
      mat.emissive.copy(STATUS_COLOR[a.status]);
      mat.emissiveMap = null;
      mat.opacity = isSel ? 0.85 : isHover ? 0.75 : ok ? 0.6 : 0.05;
      mat.emissiveIntensity = (isSel ? 0.9 : isHover ? 0.7 : 0.35) * (1 + light.night);
    } else if (isSel || isHover) {
      mat.blending = THREE.NormalBlending;
      mat.color.set(0xf0b429); mat.emissive.set(0xf0b429); mat.emissiveMap = null;
      mat.opacity = isSel ? 0.55 : 0.35; mat.emissiveIntensity = 0.6;
    } else if (light.night > 0.05) {
      // ночью поверх фасада модели «загораются» окна
      mat.blending = THREE.AdditiveBlending;
      mat.color.set(0x000000); mat.emissive.set(0xffd9a0);
      mat.emissiveMap = nightMaps[(a.floor * 7 + a.num * 3) % 3];
      mat.opacity = 1; mat.emissiveIntensity = light.night * 0.5;
    } else {
      mat.blending = THREE.NormalBlending; mat.opacity = 0; mat.emissiveIntensity = 0;
    }
    mat.depthWrite = false;
    mat.needsUpdate = true;
    return;
  }
  if (state.mode === 'status') {
    mat.map = null;
    mat.roughnessMap = null;
    mat.roughness = 0.45;
    mat.color.copy(STATUS_COLOR[a.status]);
    mat.opacity = ok || isSel ? 0.94 : 0.16;
    mat.emissive.copy(STATUS_COLOR[a.status]);
    mat.emissiveMap = null;
    mat.emissiveIntensity = (isSel ? 1 : isHover ? 0.75 : ok ? (onTopSlice ? 0.55 : 0.4) : 0) * (1 + light.night);
  } else {
    mat.map = m.userData.baseMap ?? facadeMap;
    mat.roughnessMap = m.userData.baseMap ? null : facadeRough;
    mat.roughness = 1;
    mat.color.set(m.userData.baseMap ? 0xffffff : TOWER_TINT[project.towers.indexOf(a.tower) % TOWER_TINT.length]);
    mat.opacity = 1;
    if (light.night > 0.05 && !m.userData.baseMap) {
      mat.emissive.set(0xffe2b0);
      mat.emissiveMap = nightMaps[(a.floor * 7 + a.num * 3) % 3];
      mat.emissiveIntensity = light.night * (isSel ? 3 : isHover ? 2.4 : 1.6);
    } else {
      mat.emissiveMap = null;
      mat.emissive.set(0x4f8cff);
      mat.emissiveIntensity = isSel ? 0.6 : isHover ? 0.35 : 0;
    }
  }
  mat.depthWrite = mat.opacity > 0.9;
  mat.needsUpdate = true;
}
const paintAll = () => apartments.forEach(paint);

function applySlice() {
  for (const s of slabs) {
    if (s.pylon) {
      const h = Math.min(state.slice * FH, s.H);
      s.mesh.scale.y = h / s.H;
      s.mesh.position.y = s.base + h / 2;
    } else s.mesh.visible = s.floor <= state.slice;
  }
  for (const tt of towerTops) tt.group.visible = state.slice >= tt.floors;
  for (const tw of project.towers) {
    const fit = tw._fit;
    if (!fit) continue;
    const cut = state.slice < tw.floors;
    fit.clip.constant = fit.base + state.slice * fit.fh;
    for (const m of fit.mats) { m.clippingPlanes = cut ? [fit.clip] : null; m.clipShadows = true; m.needsUpdate = true; }
    // детали целиком выше среза прячем: иначе эффект мягких теней (AO) рисует их «призраки»
    for (const o of fit.parts) o.visible = !cut || o.userData.minY < fit.clip.constant;
  }
  $('sliceVal').textContent = state.slice >= maxFloor ? t('all') : state.slice;
  // AO не знает про плоскость среза и рисует «призраки» высоких деталей — на время среза выключаем
  if (gtao) gtao.enabled = state.slice >= maxFloor || !project.towers.some((tw) => tw._fit);
  paintAll();
}

// ---------- карточка квартиры ----------
function planSvg(a) {
  const W = 300, H = Math.round(300 * (a.slot.d / a.slot.w)) || 260;
  const rooms = a.rooms;
  const wall = '#2b2b2b';
  const parts = [];
  const rect = (x, y, w, h, label, fill = '#fff') =>
    parts.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" stroke="${wall}" stroke-width="3"/>` +
      `<text x="${x + w / 2}" y="${y + h / 2 + 4}" text-anchor="middle" font-size="12" fill="#555">${label}</text>`);
  const svc = 80;
  rect(0, 0, svc, H * 0.35, t('bath'), '#eef3f7');
  rect(0, H * 0.35, svc, H * 0.25, t('hall'), '#f7f5f0');
  rect(0, H * 0.6, svc, H * 0.4, t('kitchen'), '#fbf6ec');
  const rw = (W - svc) / rooms;
  for (let i = 0; i < rooms; i++) rect(svc + i * rw, 0, rw, H - 22, `${t('room')} ${i + 1}`);
  parts.push(`<rect x="${svc}" y="${H - 22}" width="${W - svc}" height="22" fill="#e6efe6" stroke="${wall}" stroke-width="2"/>` +
    `<text x="${svc + (W - svc) / 2}" y="${H - 7}" text-anchor="middle" font-size="11" fill="#6a7">${t('balcony')}</text>`);
  return `<svg viewBox="-4 -4 ${W + 8} ${H + 8}">${parts.join('')}</svg>`;
}

function mortgage() {
  const a = state.selected;
  if (!a) return;
  const down = +$('mDown').value / 100, years = +$('mYears').value, rate = +$('mRate').value / 100 / 12;
  const P = a.price * (1 - down), n = years * 12;
  const m = rate > 0 ? (P * rate) / (1 - Math.pow(1 + rate, -n)) : P / n;
  $('mMonthly').textContent = isFinite(m) ? money(m) : '—';
}

function openCard(a) {
  $('cTitle').textContent = `${t('apt')} ${a.tower.id}-${a.floor}-${a.num}`;
  $('cSub').textContent = `${a.tower.name} · ${a.floor} ${t('floorShort')} · ${a.rooms} ${t('roomsShort')}`;
  const b = $('cBadge');
  b.className = `badge ${a.status}`;
  b.textContent = t(a.status);
  $('cPlan').innerHTML = planSvg(a);
  $('cArea').textContent = `${a.area} ${t('m2')}`;
  $('cPrice').textContent = money(a.price);
  $('cPerM2').textContent = money(a.price / a.area);
  mortgage();
  const btn = $('leadForm').querySelector('button');
  btn.disabled = a.status === 'sold';
  btn.textContent = a.status === 'sold' ? t('notAvailable') : t('request');
  $('leadOk').classList.add('hidden');
  $('card').classList.remove('hidden');
}

// белая рамка вокруг выбранной квартиры
const selBox = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(1, 1, 1)), new THREE.LineBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true }));
selBox.renderOrder = 10;
selBox.visible = false;
scene.add(selBox);

function select(a, fly = true) {
  state.selected = a;
  if (a && ue?.active) ue.send({ type: 'select', id: a.id });
  selBox.visible = !!a;
  if (a) {
    if (a.floor > state.slice) { state.slice = a.floor; $('sliceRange').value = a.floor; applySlice(); }
    const bb = new THREE.Box3().setFromObject(a.mesh);
    bb.getCenter(selBox.position);
    bb.getSize(selBox.scale).addScalar(0.3);
    openCard(a);
    if (fly) flyTo(a);
    if (isMobile) $('panel').classList.add('collapsed');
  } else {
    $('card').classList.add('hidden');
  }
  paintAll();
  renderList();
}

// ---------- камера: перелёты и облёт ----------
let flight = null;
let intro = null;
function flyCam(toPos, toTarget, dur = 0.9) {
  flight = { t: 0, dur, fromPos: camera.position.clone(), toPos, fromTarget: controls.target.clone(), toTarget };
}
function flyTo(a) {
  stopTour();
  const p = new THREE.Vector3();
  a.mesh.getWorldPosition(p);
  const out = new THREE.Vector3(0, 0, Math.sign(a.slot.z) || 1); // смотрим на квартиру с её стороны
  const dist = isMobile ? 70 : 52;
  const pos = p.clone().add(out.multiplyScalar(dist)).add(new THREE.Vector3(dist * 0.35, 0, 0));
  pos.y = Math.max(p.y + 12, 8);
  flyCam(pos, p);
}
function stopTour() {
  controls.autoRotate = false;
  $('tourBtn').classList.remove('on');
}
$('tourBtn').onclick = () => {
  const on = !controls.autoRotate;
  if (on) { flyCam(HOME_POS.clone().multiplyScalar(1.15), HOME_TARGET.clone().setX(0), 1.2); }
  controls.autoRotate = on;
  $('tourBtn').classList.toggle('on', on);
};

// ---------- панель ----------
function renderStats() {
  const c = { free: 0, reserved: 0, sold: 0 };
  apartments.forEach((a) => c[a.status]++);
  $('stats').innerHTML = `<div><b style="color:var(--free)">${c.free}</b><span>${t('freeCount')}</span></div>` +
    `<div><b style="color:var(--reserved)">${c.reserved}</b><span>${t('reservedCount')}</span></div>` +
    `<div><b style="color:var(--sold)">${c.sold}</b><span>${t('soldCount')}</span></div>`;
}

function renderList() {
  const list = apartments.filter(matches).sort((x, y) => x.price - y.price);
  $('foundCount').textContent = list.length;
  const frag = document.createDocumentFragment();
  for (const a of list.slice(0, 200)) {
    const el = document.createElement('button');
    el.className = 'item' + (state.selected === a ? ' sel' : '');
    el.innerHTML = `<span class="t">${a.rooms} ${t('roomsShort')} · ${a.area} ${t('m2')}</span><span class="p">${money(a.price)}</span>` +
      `<span class="s">${a.tower.name} · ${a.floor} ${t('floorShort')}</span><span class="s" style="text-align:right">${t(a.status)}</span>`;
    el.onclick = () => select(a);
    frag.appendChild(el);
  }
  $('list').replaceChildren(frag);
}

function applyFilters() {
  if (typeof ue !== 'undefined' && ue.active) ue.send(ueFilter());
  $('priceVal').textContent = money(state.priceMax);
  paintAll();
  renderList();
}

function applyLang() {
  document.documentElement.lang = lang;
  $('langBtn').textContent = lang === 'ru' ? 'UZ' : 'RU';
  document.querySelectorAll('[data-i18n]').forEach((el) => (el.textContent = t(el.dataset.i18n)));
  document.querySelectorAll('[data-i18n-ph]').forEach((el) => (el.placeholder = t(el.dataset.i18nPh)));
  renderStats();
  applyFilters();
  applySlice();
  if (state.selected) openCard(state.selected);
}

// ---------- события ----------
$('projectName').textContent = project.name;
$('projectCity').textContent = project.city;
if (project.credits?.length) {
  const cr = document.createElement('div');
  cr.className = 'credits';
  for (const c of project.credits) {
    const a = document.createElement('a');
    a.href = c.url; a.target = '_blank'; a.rel = 'noopener';
    a.textContent = `${c.text} (${c.license})`;
    cr.appendChild(a);
  }
  $('panel').appendChild(cr);
}
document.title = project.name;

$('modeSeg').onclick = (e) => {
  const b = e.target.closest('button'); if (!b) return;
  state.mode = b.dataset.mode;
  $('modeSeg').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
  paintAll();
};
$('seasonSeg').onclick = (e) => {
  const b = e.target.closest('button'); if (!b) return;
  state.season = b.dataset.season;
  $('seasonSeg').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
  applySeason();
};
const timeRange = $('timeRange');
timeRange.value = state.hour;
timeRange.oninput = () => { state.hour = +timeRange.value; applyTime(); if (ue.active) ue.send({ type: 'time', value: String(state.hour) }); };
$('langBtn').onclick = () => { lang = lang === 'ru' ? 'uz' : 'ru'; localStorage.setItem('lang', lang); applyLang(); };

$('roomChips').onclick = (e) => {
  const b = e.target.closest('button'); if (!b) return;
  const r = +b.dataset.rooms;
  state.rooms.has(r) ? state.rooms.delete(r) : state.rooms.add(r);
  b.classList.toggle('on', state.rooms.has(r));
  applyFilters();
};
const pr = $('priceRange');
pr.min = Math.floor(minPrice / 1000) * 1000; pr.max = Math.ceil(maxPrice / 1000) * 1000; pr.step = 1000; pr.value = pr.max;
state.priceMax = +pr.max;
pr.oninput = () => { state.priceMax = +pr.value; applyFilters(); };
$('onlyFree').onchange = (e) => { state.onlyFree = e.target.checked; applyFilters(); };

const sr = $('sliceRange');
sr.min = 1; sr.max = maxFloor; sr.value = maxFloor;
sr.oninput = () => { state.slice = +sr.value; applySlice(); if (ue.active) ue.send(ueSlice()); };
$('sliceReset').onclick = () => { state.slice = maxFloor; sr.value = maxFloor; applySlice(); };

$('cardClose').onclick = () => select(null);

// ---------- «Фотореализм»: стрим из Unreal (Pixel Streaming) ----------
const ue = createUnrealMode({
  host: $('ue'), statusEl: $('ueStatus'),
  onApartment: (id) => { const a = byId.get(id); if (a) select(a, false); },
  onReady: () => ueSyncAll(),
  onFail: (msg) => { ue.close(); $('ueBtn').classList.remove('on'); document.body.classList.remove('photoreal'); alert(msg); },
});
const ueStatuses = () => ({ type: 'statuses', data: apartments.map((a) => `${a.id}=${a.status}`).join(';') });
const ueFilter = () => ({ type: 'filter', data: apartments.filter(matches).map((a) => a.id).join(';') });
const ueSlice = () => ({ type: 'slice', value: String(state.slice >= maxFloor ? 99 : state.slice) });
function ueSyncAll() {
  ue.send(ueStatuses());
  ue.send(ueFilter());
  ue.send({ type: 'time', value: String(state.hour) });
  ue.send(ueSlice());
  if (state.selected) ue.send({ type: 'select', id: state.selected.id });
}
if (project.unrealAvailable) $('ueBtn').classList.remove('hidden');
$('ueBtn').onclick = () => {
  const on = !ue.active;
  if (on) { ue.open(); ueSyncAll(); } else ue.close();
  $('ueBtn').classList.toggle('on', on);
  $('ueBtn').textContent = on ? t('exitPhotoreal') : '★ ' + t('photoreal');
  document.body.classList.toggle('photoreal', on);
};

// 3D-планировка выбранной квартиры
let closeDh = null;
// переход «фасад → квартира»: камера подлетает к окнам, кадр плавно сменяется, квартира собирается на глазах
let entering = false;
function enterApartment(a) {
  if (!a || entering || closeDh) return;
  entering = true;
  stopTour();
  $('card').classList.add('hidden');
  const p = new THREE.Vector3();
  a.mesh.getWorldPosition(p);
  const out = new THREE.Vector3(0, 0, Math.sign(a.slot.z) || 1);
  flyCam(p.clone().addScaledVector(out, 7).add(new THREE.Vector3(0, 0.6, 0)), p, 0.9);
  setTimeout(() => {
    $('dhTitle').textContent = `${t('apt')} ${a.id} · ${a.rooms} ${t('roomsShort')} · ${a.area} ${t('m2')} · ${money(a.price)}`;
    const dh = $('dh');
    dh.classList.add('fading');
    dh.classList.remove('hidden', 'walking');
    $('dhWalk').textContent = t('walk');
    closeDh = openDollhouse($('dhCanvas'), a, t);
    requestAnimationFrame(() => dh.classList.remove('fading'));
    entering = false;
  }, 750);
}
$('view3dBtn').onclick = () => enterApartment(state.selected);
$('dhBack').onclick = () => {
  const dh = $('dh');
  dh.classList.add('fading');
  setTimeout(() => {
    closeDh?.(); closeDh = null;
    dh.classList.add('hidden');
    dh.classList.remove('fading', 'walking');
    if (state.selected) { openCard(state.selected); flyTo(state.selected); }
  }, 400);
};
$('dhWalk').onclick = () => {
  const on = !$('dh').classList.contains('walking');
  $('dh').classList.toggle('walking', on);
  $('dhWalk').textContent = on ? t('overview') : t('walk');
  closeDh?.walk(on);
};
$('panelHandle').onclick = () => $('panel').classList.toggle('collapsed');

const mg = project.mortgage;
$('mDown').value = mg.downPayment; $('mYears').value = mg.years; $('mRate').value = mg.rate;
['mDown', 'mYears', 'mRate'].forEach((id) => ($(id).oninput = mortgage));

$('leadForm').onsubmit = async (e) => {
  e.preventDefault();
  const a = state.selected;
  const fd = new FormData(e.target);
  const btn = e.target.querySelector('button');
  const ok = $('leadOk');
  btn.disabled = true;
  try {
    const r = await fetch(`${API}/leads`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ apartment: a?.id, name: fd.get('name'), phone: fd.get('phone') }),
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.error || 'Ошибка');
    e.target.reset();
    ok.textContent = t('sent');
    ok.style.color = '';
  } catch (err) {
    ok.textContent = err.message;
    ok.style.color = 'var(--sold)';
  } finally {
    btn.disabled = false;
    ok.classList.remove('hidden');
  }
};

// живые статусы: раз в 15 секунд подтягиваем изменения из админки
async function refreshStatuses() {
  try {
    const r = await fetch(API, { cache: 'no-store' });
    if (!r.ok) return;
    const fresh = await r.json();
    let changed = false;
    for (const raw of fresh.apartments) {
      const a = byId.get(raw.id);
      if (a && (a.status !== raw.status || a.price !== raw.price)) { a.status = raw.status; a.price = raw.price; changed = true; }
    }
    if (changed) {
      if (ue.active) ue.send(ueStatuses());
      paintAll(); renderStats(); renderList();
      if (state.selected) openCard(state.selected);
    }
  } catch { /* сеть пропала — попробуем позже */ }
}
setInterval(refreshStatuses, 15000);

// наведение и клик
const ray = new THREE.Raycaster();
const ptr = new THREE.Vector2();
const tip = $('tooltip');
let downAt = null;
function pick(ev) {
  const r = renderer.domElement.getBoundingClientRect();
  ptr.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ptr, camera);
  const hit = ray.intersectObjects(pickables.filter((p) => p.userData.apt.group.visible), false)[0];
  return hit ? hit.object.userData.apt : null;
}
renderer.domElement.addEventListener('pointermove', (ev) => {
  if (ev.pointerType !== 'mouse') return;
  const a = pick(ev);
  if (a !== state.hover) {
    const prev = state.hover;
    state.hover = a;
    if (prev) paint(prev);
    if (a) paint(a);
  }
  renderer.domElement.style.cursor = a ? 'pointer' : '';
  if (a) {
    tip.style.display = 'block';
    tip.style.left = ev.clientX + 14 + 'px';
    tip.style.top = ev.clientY + 14 + 'px';
    tip.innerHTML = `<b>${a.rooms} ${t('roomsShort')} · ${a.area} ${t('m2')} · ${money(a.price)}</b>${a.tower.name}, ${a.floor} ${t('floorShort')} — ${t(a.status)}`;
  } else tip.style.display = 'none';
});
renderer.domElement.addEventListener('pointerleave', () => (tip.style.display = 'none'));
renderer.domElement.addEventListener('pointerdown', (ev) => { downAt = [ev.clientX, ev.clientY]; intro = null; });
renderer.domElement.addEventListener('pointerup', (ev) => {
  if (!downAt || Math.hypot(ev.clientX - downAt[0], ev.clientY - downAt[1]) > 6) return;
  const a = pick(ev);
  if (a && a === state.selected) enterApartment(a);   // второй клик по выбранной квартире — заходим внутрь
  else if (a) select(a);
});
controls.addEventListener('start', () => { flight = null; intro = null; });

addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
  composer.setSize(innerWidth, innerHeight);
});

// ---------- старт ----------
if (project.model) {
  try { await buildFromGltf(project.model); } catch (err) { console.error('Модель не загрузилась, показываю процедурную', err); buildProcedural(); }
} else {
  await Promise.all(project.towers.filter((tw) => tw.model).map((tw) => loadTowerModel(tw).catch((err) => {
    console.error(`Модель блока ${tw.id} не загрузилась, показываю процедурный`, err);
  })));
  buildProcedural();
}

applySeason();
applyTime();
updateEnv();
applyLang();
if (isMobile) $('panel').classList.add('collapsed');
$('loading').classList.add('done');
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});

// вступительный облёт: камера спускается по дуге к ЖК
intro = { t: 0, from: camera.position.clone() };
const clock = new THREE.Clock();
renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.05);
  if (closeDh || ue.active) return; // пока открыта 3D-планировка или стрим Unreal, свою сцену не рисуем
  if (intro) {
    intro.t = Math.min(1, intro.t + dt / 4.5);
    const k = 1 - Math.pow(1 - intro.t, 3);
    const ang = (1 - k) * 0.9;
    const p = intro.from.clone().lerp(HOME_POS, k);
    p.applyAxisAngle(new THREE.Vector3(0, 1, 0), ang);
    camera.position.copy(p);
    controls.target.copy(HOME_TARGET);
    if (intro.t >= 1) { intro = null; if (EMBED) { controls.autoRotate = true; controls.autoRotateSpeed = 0.9; } }
  }
  if (flight) {
    flight.t = Math.min(1, flight.t + dt / flight.dur);
    const k = 1 - Math.pow(1 - flight.t, 3);
    camera.position.lerpVectors(flight.fromPos, flight.toPos, k);
    controls.target.lerpVectors(flight.fromTarget, flight.toTarget, k);
    if (flight.t >= 1) flight = null;
  }
  if (snow && snow.visible) {
    const p = snow.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) {
      let y = p.getY(i) - dt * 6;
      if (y < 0) y = 140;
      p.setY(i, y);
    }
    p.needsUpdate = true;
  }
  if (selBox.visible) selBox.material.opacity = 0.6 + 0.4 * Math.sin(clock.elapsedTime * 4);
  controls.update();
  composer.render();
});

window.__demo = {
  apartments, state, select, applyTime,
  skipIntro: () => { intro = null; camera.position.copy(HOME_POS); controls.target.copy(HOME_TARGET); },
  render: () => { controls.update(); composer.render(); }, // для проверки, когда вкладка в фоне
  dh: () => closeDh,
  camera, controls, project,
};
