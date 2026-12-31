import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { setupPhoto } from './photo.js';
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
import { rng, kindOf, slotOf, firstFloor, lastFloor, topFloor } from './shared/apartments.mjs';
import { openDollhouse } from './dollhouse.js';
import { createUnrealMode } from './unreal.js';
import { planSvg } from './shared/plan.mjs';

// ---------- тексты ----------
const I18N = {
  ru: {
    kindAll: 'Всё', kindApt: 'Квартиры', kindShop: 'Магазины', kindPh: 'Пентхаусы', shop: 'Магазин', ph: 'Пентхаус', shopWhat: 'вход с улицы', phWhat: 'два уровня, своя терраса', salesHall: 'Торговый зал', living: 'Кухня-гостиная', master: 'Спальня', cabinet: 'Кабинет', terrace: 'Терраса', level: 'уровень', store: 'Склад', streetDoor: 'вход с улицы', day: 'День', evening: 'Вечер', walkStreet: 'Прогулка по улице у дома', walkStreetNote: 'Как витрины выглядят с тротуара', nothingShort: 'Ничего не нашлось',
    sortCheap: 'Сначала дешевле', sortDear: 'Сначала дороже', sortArea: 'Больше площадь', sortFloor: 'Выше этаж', favs: 'Избранное', favAdd: 'В избранное', nothing: 'Ничего не нашлось', reset: 'Сбросить фильтры',
    side0: 'Вид с улицы', side1: 'Правый торец', side2: 'Вид со двора', side3: 'Левый торец', turnLeft: 'Повернуть влево', turnRight: 'Повернуть вправо', spin: 'Крутить дом',
    navHome: 'Обзор', navFlats: 'Подбор', navYard: 'Двор', navGallery: 'Галерея', navWalk: 'Прогулка', sound: 'Звук улицы', yardTitle: 'Двор и окружение', yardWalk: 'Пройтись по улице', renders: 'Фасад и интерьеры', viewN: 'Ракурс',
    photoView: 'Фото', liveView: '3D', facade: 'Фасад', statuses: 'Статусы', rooms: 'Комнат', priceUpTo: 'Цена до', onlyFree: 'Только свободные',
    found: 'Найдено', free: 'Свободна', reserved: 'Бронь', sold: 'Продана', floor: 'Этаж', all: 'Все',
    area: 'Площадь', price: 'Цена', perM2: 'За м²', mortgage: 'Ипотека / рассрочка', down: 'Взнос, %',
    years: 'Лет', rate: 'Ставка, %', monthly: 'В месяц', yourName: 'Ваше имя', request: 'Оставить заявку',
    sent: 'Заявка отправлена. Менеджер скоро свяжется с вами.', roomsShort: 'к.', floorShort: 'эт.',
    apt: 'Квартира', freeCount: 'свободно', reservedCount: 'бронь', soldCount: 'продано', m2: 'м²',
    notAvailable: 'Уже продано', kitchen: 'Кухня', bath: 'С/у', hall: 'Холл', room: 'Комната', balcony: 'Балкон',
    tour: 'Облёт', view3d: 'Смотреть в 3D', back: '← Назад к ЖК', powered: 'Работает на', photoreal: 'Фотореализм', exitPhotoreal: '← 3D-режим',
    walk: 'Прогулка', overview: 'Вид сверху', walkHint: 'Тяните — осмотреться · нажмите на пол — перейти · WASD',
    walkFront: 'Подойти к витринам', walkFrontNote: 'Прогулка по улице, фотокачество', walkShop: 'Зайти в магазин', walkShopNote: 'Пример оформления, фотокачество', walkFlat: 'Прогулка по квартире', walkNote: 'Образец отделки, фотокачество', finish: 'Отделка', noFinish: 'Без отделки', included: 'в цене', progress: 'Ход стройки',
    personal: 'Ваш менеджер: {m}. Он видит, какие квартиры вы открываете по этой ссылке.',
  },
  uz: {
    kindAll: 'Hammasi', kindApt: 'Xonadonlar', kindShop: 'Do‘konlar', kindPh: 'Pentxauslar', shop: 'Do‘kon', ph: 'Pentxaus', shopWhat: 'ko‘chadan kirish', phWhat: 'ikki qavatli, o‘z terrasasi', salesHall: 'Savdo zali', living: 'Oshxona-mehmonxona', master: 'Yotoqxona', cabinet: 'Kabinet', terrace: 'Terrasa', level: 'daraja', store: 'Ombor', streetDoor: 'ko‘chadan kirish', day: 'Kun', evening: 'Kechqurun', walkStreet: 'Uy oldidagi ko‘cha bo‘ylab sayr', walkStreetNote: 'Vitrinalar yo‘lakdan qanday ko‘rinadi', nothingShort: 'Hech narsa topilmadi',
    sortCheap: 'Avval arzoni', sortDear: 'Avval qimmati', sortArea: 'Maydoni kattasi', sortFloor: 'Yuqori qavat', favs: 'Tanlanganlar', favAdd: 'Tanlanganlarga', nothing: 'Bunday xonadon yo‘q', reset: 'Filtrlarni tozalash',
    side0: 'Ko‘cha tomondan', side1: 'O‘ng yon', side2: 'Hovli tomondan', side3: 'Chap yon', turnLeft: 'Chapga burish', turnRight: 'O‘ngga burish', spin: 'Uyni aylantirish',
    navHome: 'Umumiy', navFlats: 'Tanlash', navYard: 'Hovli', navGallery: 'Galereya', navWalk: 'Sayr', sound: 'Ko‘cha ovozi', yardTitle: 'Hovli va atrof', yardWalk: 'Ko‘cha bo‘ylab yurish', renders: 'Fasad va interyerlar', viewN: 'Ko‘rinish',
    photoView: 'Foto', liveView: '3D', facade: 'Fasad', statuses: 'Holati', rooms: 'Xonalar', priceUpTo: 'Narxi gacha', onlyFree: 'Faqat bo‘shlar',
    found: 'Topildi', free: 'Bo‘sh', reserved: 'Bron', sold: 'Sotilgan', floor: 'Qavat', all: 'Hammasi',
    area: 'Maydon', price: 'Narx', perM2: 'm² uchun', mortgage: 'Ipoteka / muddatli to‘lov', down: 'Boshl. to‘lov, %',
    years: 'Yil', rate: 'Foiz, %', monthly: 'Oyiga', yourName: 'Ismingiz', request: 'Ariza qoldirish',
    sent: 'Ariza yuborildi. Menejer tez orada bog‘lanadi.', roomsShort: 'xona', floorShort: 'qavat',
    apt: 'Xonadon', freeCount: 'bo‘sh', reservedCount: 'bron', soldCount: 'sotilgan', m2: 'm²',
    notAvailable: 'Xonadon mavjud emas', kitchen: 'Oshxona', bath: 'Hammom', hall: 'Dahliz', room: 'Xona', balcony: 'Balkon',
    tour: 'Aylanish', view3d: '3D ko‘rish', back: '← Majmuaga qaytish', powered: 'Ishlaydi:', photoreal: 'Fotorealizm', exitPhotoreal: '← 3D rejim',
    walk: 'Sayr', overview: 'Yuqoridan', walkHint: 'Torting — atrofga qarash · polga bosing — o‘tish · WASD',
    walkFront: 'Vitrinalar oldiga', walkFrontNote: 'Ko‘cha bo‘ylab sayr, fotosifat', walkShop: 'Do‘konga kirish', walkShopNote: 'Bezak namunasi, fotosifat', walkFlat: 'Xonadon bo‘ylab sayr', walkNote: 'Pardoz namunasi, fotosifat', finish: 'Pardoz', noFinish: 'Pardozsiz', included: 'narxda', progress: 'Qurilish jarayoni',
    personal: 'Menejeringiz: {m}. U shu havola orqali qaysi xonadonlarni ochganingizni ko‘radi.',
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
const FINISHES = data.finishes || [], PROGRESS = data.progress || [];
const FH = project.floorHeight;
const money = (v) => project.currency + Math.round(v).toLocaleString('ru-RU');

const apartments = [];
const byId = new Map();
for (const raw of data.apartments) {
  const tower = project.towers.find((tw) => tw.id === raw.tower);
  const slot = tower && slotOf(tower, raw);
  if (!slot) continue;
  const a = { ...raw, tower, slot, kind: kindOf(raw), mesh: null, group: null };
  apartments.push(a);
  byId.set(a.id, a);
}
const maxFloor = Math.max(...project.towers.map(topFloor));
const HAS_KINDS = apartments.some((a) => a.kind !== 'apt');
const statusText = (a) => (lang === 'ru' && a.kind !== 'apt' ? { free: 'Свободен', reserved: 'Бронь', sold: 'Продан' }[a.status] : t(a.status));
const unit = (a) => t(a.kind);                                                         // Квартира, Магазин, Пентхаус
const what = (a) => (a.kind === 'shop' ? t('shop') : `${a.kind === 'ph' ? t('ph') + ', ' : ''}${a.rooms} ${t('roomsShort')}`);
// низ и верх помещения внутри блока: магазин в цоколе, жильё этажами, пентхаус над крышей
function spanOf(a, base, fh) {
  const tw = a.tower, top = base + tw.floors * fh;
  return a.kind === 'shop' ? [0, base] : a.kind === 'ph' ? [top, top + fh * 2.36] : [base + (a.floor - firstFloor(tw)) * fh, base + (a.floor - firstFloor(tw) + 1) * fh];
}
const maxPrice = Math.max(...apartments.map((a) => a.price));
const minPrice = Math.min(...apartments.map((a) => a.price));

// ---------- состояние ----------
const state = {
  mode: 'facade', season: 'summer', hour: 15,
  kind: '', rooms: new Set(), priceMax: maxPrice, onlyFree: true,
  slice: maxFloor, hover: null, selected: null,
};
const isMobile = innerWidth < 760;
const gpuName = (() => { try { const c = document.createElement('canvas').getContext('webgl2', { powerPreference: 'high-performance' }), e = c.getExtension('WEBGL_debug_renderer_info'), n = c.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : c.RENDERER); c.getExtension('WEBGL_lose_context')?.loseContext(); return String(n); } catch { return ''; } })();
const lowPower = isMobile || (navigator.hardwareConcurrency || 8) <= 4 || /Intel|SwiftShader|Basic Render|Mali|Adreno|Radeon\(TM\) Graphics/i.test(gpuName); // встроенная видеокарта: без тяжёлых эффектов

// ---------- рендер ----------
const viewer = $('viewer');
const renderer = new THREE.WebGLRenderer({ antialias: !lowPower, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, lowPower ? (isMobile ? 1.5 : 1) : 2));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.shadowMap.autoUpdate = false; // сцена стоит: тени пересчитываем, только когда что-то изменилось
const freshShadows = () => { renderer.shadowMap.needsUpdate = true; };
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
const moon = new THREE.DirectionalLight(0x9db4e8, 0);
moon.position.set(120, 160, 140);
scene.add(moon);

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
  tile: new THREE.MeshStandardMaterial({ ...pavingPBR, color: 0xd6e0e6 }),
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
const playColors = [0xb5764f, 0xd6a64a, 0x7d97a8, 0x8a9a6a];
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
// пятна света под фонарями
const poolTex = canvasTex(128, 128, (g, w) => { const gr = g.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); gr.addColorStop(0, '#ffd9a0'); gr.addColorStop(0.35, '#7a5a34'); gr.addColorStop(1, '#000'); g.fillStyle = gr; g.fillRect(0, 0, w, w); });
const lampPool = new THREE.InstancedMesh(new THREE.PlaneGeometry(17, 17).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: poolTex, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, fog: false }), lampPos.length);
lampPos.forEach(([x, z], i) => { tmp.position.set(x, 0.12, z); tmp.updateMatrix(); lampPool.setMatrixAt(i, tmp.matrix); });
scene.add(lampPool);
lampPole.castShadow = true;
scene.add(lampPole, lampHead);

// город вокруг: кварталы по сетке улиц, окна в натуральную величину (пролёт 3,3 м), у домов цоколь, карниз и крыша
const cityR = rng(321);
const cityFacade = (kind) => {
  const t = canvasTex(256, 256, (g, w, h) => {
    const r = rng(kind === 'lit' ? 61 : 60), c = w / 4;
    g.fillStyle = kind === 'lit' ? '#000' : '#f4f1ec'; g.fillRect(0, 0, w, h);
    for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) {
      const X = x * c, Y = y * c;
      if (kind === 'lit') { if (r() > 0.62) { g.fillStyle = `hsl(${32 + r() * 10},45%,${38 + r() * 34}%)`; g.fillRect(X + 14, Y + 12, 36, 42); } continue; }
      g.fillStyle = 'rgba(70,60,48,.22)'; g.fillRect(X, Y, c, 3);
      g.fillStyle = 'rgba(40,34,28,.55)'; g.fillRect(X + 12, Y + 10, 40, 46);
      const v = 58 + r() * 46, gl = g.createLinearGradient(X, Y + 12, X + 20, Y + 54);
      gl.addColorStop(0, `rgb(${v + 40},${v + 54},${v + 66})`); gl.addColorStop(1, `rgb(${v * 0.6},${v * 0.68},${v * 0.76})`);
      g.fillStyle = gl; g.fillRect(X + 14, Y + 12, 36, 42);
      if (r() > 0.6) { g.fillStyle = 'rgba(235,226,208,.55)'; g.fillRect(X + 14, Y + 12, 8 + r() * 14, 42); } // штора
      g.fillStyle = '#3a342e'; g.fillRect(X + 31, Y + 12, 2, 42);
      g.fillStyle = '#d9d3c8'; g.fillRect(X + 10, Y + 55, 44, 3);
    }
  });
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8;
  return t;
};
Object.assign(mats.city, { map: cityFacade('color'), emissiveMap: cityFacade('lit'), emissive: new THREE.Color(0xffd9a0), emissiveIntensity: 0, vertexColors: true });
mats.city.color.set(0xffffff);
mats.cityRoof = new THREE.MeshStandardMaterial({ roughness: 0.95, vertexColors: true });
const cityWalls = [], cityTops = [];
const cityPiece = (list, w, h, d, x, y, z, color, tile) => {
  const g = new THREE.BoxGeometry(w, h, d), uv = g.attributes.uv, n = g.attributes.normal, c = new Float32Array(uv.count * 3);
  for (let k = 0; k < uv.count; k++) {
    if (tile) uv.setXY(k, uv.getX(k) * Math.round((Math.abs(n.getX(k)) > 0.5 ? d : w) / 3.3) / 4, uv.getY(k) * Math.round(h / 3.3) / 4);
    c.set([color.r, color.g, color.b], k * 3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3));
  g.translate(x, y + h / 2, z);
  list.push(g);
};
const CITY_TONES = ['#d8c7ab', '#c9b79c', '#e0d5c2', '#b99f84', '#cfcac0', '#a98d78', '#d3bfa6'].map((c) => new THREE.Color(c));
const ROOF_TONES = ['#77716a', '#8a837a', '#5f5b57'].map((c) => new THREE.Color(c));
function cityHouse(x, z, w, d, floors) {
  w = Math.round(w / 3.3) * 3.3; d = Math.round(d / 3.3) * 3.3;
  const tone = CITY_TONES[Math.floor(cityR() * CITY_TONES.length)], roof = ROOF_TONES[Math.floor(cityR() * 3)], h = floors * 3.3, dark = tone.clone().multiplyScalar(0.55);
  cityPiece(cityTops, w + 0.5, 4.2, d + 0.5, x, 0, z, dark);
  cityPiece(cityWalls, w, h, d, x, 4.2, z, tone, true);
  cityPiece(cityTops, w + 1.1, 0.7, d + 1.1, x, 4.2 + h, z, tone);
  cityPiece(cityTops, w - 0.6, 0.12, d - 0.6, x, 4.9 + h, z, roof);
  cityPiece(cityTops, 4 + cityR() * 5, 2.4, 4, x + (cityR() - 0.5) * w * 0.4, 4.9 + h, z, roof);
}
// улицы: x = -82 + 176·k, z = 44 + 124·k; наш участок — центральный квартал
const ROADS_X = [-434, -258, -82, 94, 270, 446], ROADS_Z = [-452, -328, -204, -80, 44, 168, 292];
mats.walk = new THREE.MeshStandardMaterial({ ...pavingPBR, color: 0xb9b5ad });
for (const x of ROADS_X) if (x !== -82) flat(14, 1100, mats.asphalt, x, -80, 0.035, [2.8, 220]);
flat(14, 760, mats.asphalt, -82, -550, 0.035, [2.8, 152]); flat(14, 340, mats.asphalt, -82, 340, 0.035, [2.8, 68]);
for (const z of ROADS_Z) if (z !== 44) flat(1100, 14, mats.asphalt, 6, z, 0.036, [220, 2.8]);
flat(500, 14, mats.asphalt, 420, 44, 0.036, [100, 2.8]); flat(500, 14, mats.asphalt, -420, 44, 0.036, [100, 2.8]);
const cityTrees = [];
for (let i = 0; i + 1 < ROADS_X.length; i++) for (let k = 0; k + 1 < ROADS_Z.length; k++) {
  const x0 = ROADS_X[i] + 11, x1 = ROADS_X[i + 1] - 11, z0 = ROADS_Z[k] + 11, z1 = ROADS_Z[k + 1] - 11, own = ROADS_X[i] === -82 && ROADS_Z[k] === -80;
  flat(x1 - x0 + 6, 3.4, mats.walk, (x0 + x1) / 2, z0 - 1.5, 0.05, [50, 1]); flat(x1 - x0 + 6, 3.4, mats.walk, (x0 + x1) / 2, z1 + 1.5, 0.05, [50, 1]);
  flat(3.4, z1 - z0 + 6, mats.walk, x0 - 1.5, (z0 + z1) / 2, 0.051, [1, 34]); flat(3.4, z1 - z0 + 6, mats.walk, x1 + 1.5, (z0 + z1) / 2, 0.051, [1, 34]);
  if (own) { for (let x = x0 + 4; x < x1; x += 9) cityTrees.push([x, z0 + 3]); continue; }
  const front = k === 4 && i >= 1 && i <= 3; // кварталы перед камерой низкие, чтобы не закрывать дом
  const near = Math.abs(i - 2) + Math.abs(k - 3) < 3, tall = 5 + Math.floor(cityR() * 4);
  // дома по периметру квартала, внутри двор с деревьями
  for (const z of front && i === 2 ? [z1 - 9] : [z0 + 9, z1 - 9]) for (let x = x0 + 2; x < x1 - 14;) {
    const w = 23 + Math.floor(cityR() * 5) * 3.3;
    if (x + w > x1) break;
    if (cityR() > 0.14) cityHouse(x + w / 2, z, w, 14, front ? 3 + Math.floor(cityR() * 2) : Math.max(3, tall - 2 + Math.floor(cityR() * 5) + (cityR() > 0.9 ? 8 : 0)));
    x += w + (cityR() > 0.45 ? 1.2 : 9);
  }
  if (!front && cityR() > 0.4) cityHouse((x0 + x1) / 2 + (cityR() - 0.5) * 70, (z0 + z1) / 2, 23, 16.5, 9 + Math.floor(cityR() * 9));
  if (near) for (let x = x0 + 5; x < x1; x += 11) cityTrees.push([x, z0 - 1], [x + 4, z1 + 1], [x + 2, (z0 + z1) / 2 + (cityR() - 0.5) * 34]);
}
const city = new THREE.Group();
for (const [list, mat] of [[cityWalls, mats.city], [cityTops, mats.cityRoof]]) {
  const m = new THREE.Mesh(mergeGeometries(list), mat);
  m.castShadow = m.receiveShadow = true; city.add(m);
}
scene.add(city);

// деревья: ствол + крона из трёх шаров, у каждого чуть свой оттенок
const treePos = [];
const tr = rng(99);
for (const [x, z] of cityTrees) treePos.push([x + (tr() - 0.5) * 2, z, 0.85 + tr() * 0.55]);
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

// дымка у горизонта: прячет границу земли и неба
const haze = new THREE.Mesh(new THREE.CylinderGeometry(1500, 1500, 620, 48, 1, true), new THREE.ShaderMaterial({
  side: THREE.BackSide, transparent: true, depthWrite: false, fog: false, uniforms: { c: { value: scene.fog.color } },
  vertexShader: 'varying float h; void main() { h = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'uniform vec3 c; varying float h; void main() { gl_FragColor = vec4(c, pow(1.0 - smoothstep(0.3, 1.0, h), 1.6)); }',
}));
haze.position.y = 110; haze.renderOrder = -1;
scene.add(haze);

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

// Наш дом (tools/blender/web_house.py): те же модули, что в рендерах. Модуль хранится один раз, на фасаде стоят копии.
let kalitData = null;
const nightU = { value: 0 };
const loadKalit = () => (kalitData ??= Promise.all([fetch('models/kalit/house.json').then((r) => r.json()), fetch('models/kalit/house.bin').then((r) => r.arrayBuffer())]).then(([info, buf]) => {
  const n = info.count, pos = new Float32Array(buf, 0, n * 3), nor = new Int8Array(buf, n * 12, n * 4), col = new Uint8Array(buf, n * 16, n * 4);
  const geo = {};
  for (const [name, groups] of Object.entries(info.modules)) geo[name] = groups.map(([kind, at, cnt]) => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos.subarray(at * 3, (at + cnt) * 3), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(nor.subarray(at * 4, (at + cnt) * 4), 4, true));
    g.setAttribute('color', new THREE.BufferAttribute(col.subarray(at * 4, (at + cnt) * 4), 4, true));
    return [kind, g];
  });
  return { info, geo };
}));
function kalitMaterials() {
  const D = { vertexColors: true, side: THREE.DoubleSide };
  const tune = (m, frag, body, more = (f) => f) => {
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uNight = nightU;
      sh.vertexShader = 'varying vec3 vHouse;\n' + sh.vertexShader.replace('#include <color_vertex>', '#include <color_vertex>\nvColor.rgb *= vColor.rgb;') // цвет хранится под корнем
        .replace('#include <project_vertex>', '#include <project_vertex>\nvHouse = (instanceMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = `varying vec3 vHouse; uniform float uNight;
float hh(vec3 p) { p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float hn(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f);
  return mix(mix(mix(hh(i), hh(i + vec3(1,0,0)), f.x), mix(hh(i + vec3(0,1,0)), hh(i + vec3(1,1,0)), f.x), f.y), mix(mix(hh(i + vec3(0,0,1)), hh(i + vec3(1,0,1)), f.x), mix(hh(i + vec3(0,1,1)), hh(i + vec3(1,1,1)), f.x), f.y), f.z); }
` + more(sh.fragmentShader.replace(frag, body));
    };
    m.customProgramCacheKey = () => frag + body;
    return m;
  };
  const S = (o) => new THREE.MeshStandardMaterial({ ...D, ...o });
  const glass = (o, lo, hi) => tune(S({ color: 0x8fa3ad, roughness: 0.04, metalness: 0.85, transparent: true, depthWrite: false, envMapIntensity: 1.25, ...o }), '#include <opaque_fragment>',
    `float fz = pow(1. - abs(dot(normalize(vViewPosition), normal)), 2.5); diffuseColor.a = mix(${lo}, ${hi}, fz) * (1. - .45 * uNight);\n#include <opaque_fragment>`);
  return {
    // всё непрозрачное одним материалом; вид поверхности лежит в альфе: 1 камень, .8 металл, .6 комната, .4 комната со светом, .2 лампа
    body: tune(S({ roughness: 0.78, metalness: 1 }), '#include <color_fragment>', `diffuseColor.rgb *= vColor.rgb;
float kind = vColor.a, isStone = step(.9, kind), isMetal = step(.7, kind) - isStone, isIn = 1. - step(.7, kind), isLamp = 1. - step(.3, kind), isLit = 1. - step(.5, kind) - isLamp;
vec3 base = diffuseColor.rgb;
if (isStone > .5) diffuseColor.rgb *= .84 + .10 * hn(vHouse * vec3(1.3, 16., 1.3)) + .10 * hn(vHouse * vec3(.9, .16, .9)) + .06 * hn(vHouse * 34.); // слоистость камня, потёки, пыль
diffuseColor.rgb *= 1. - .45 * isIn; // в комнату попадает меньше неба`, (f) => f
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(roughness, .4, isMetal);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = .65 * isMetal;')
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += base * vec3(1., .72, .42) * (isLit * uNight * 1.1 + isLamp * (.35 + uNight * 3.) + isStone * uNight * (exp(-vHouse.y / 3.2) * .55 + .015));')), // у земли фасад подсвечен
    glass: glass({}, '.42', '.95'), rail: glass({ color: 0xa9bdc2 }, '.16', '.8'),
  };
}
async function loadKalitTower(tw) {
  const { info, geo } = await loadKalit(), t = info.towers[tw.model.split('#')[1]], M = kalitMaterials(), root = new THREE.Group(), at = {};
  for (const p of t.place) (at[p[0]] ??= []).push(p);
  const m4 = new THREE.Matrix4(), parts = [];
  for (const [name, list] of Object.entries(at)) for (const [kind, g] of geo[name]) {
    const im = new THREE.InstancedMesh(g, M[kind], list.length);
    list.forEach((p, i) => im.setMatrixAt(i, m4.makeRotationY(p[4]).setPosition(p[1], p[2], p[3])));
    im.castShadow = im.receiveShadow = kind === 'body';
    im.renderOrder = kind === 'rail' ? 1 : 0;
    root.add(im); parts.push(im);
  }
  root.position.set(tw.x, 0.06, tw.z);
  scene.add(root); root.updateMatrixWorld(true);
  for (const o of parts) { o.computeBoundingBox(); o.userData.minY = o.boundingBox.min.y; }
  tw._root = root;
  const xs = tw.layout.flatMap((s) => [s.x - s.w / 2, s.x + s.w / 2]), zs = tw.layout.flatMap((s) => [s.z - s.d / 2, s.z + s.d / 2]);
  tw._fit = { sx: t.w / (Math.max(...xs) - Math.min(...xs)), sz: t.d / (Math.max(...zs) - Math.min(...zs)), fh: t.fh, base: t.base + 0.06, ownNight: true, clip: new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e6), mats: Object.values(M), parts };
}

async function loadTowerModel(tw) {
  if (tw.model.includes('#')) return loadKalitTower(tw);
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
    const tech = new THREE.Mesh(new THREE.BoxGeometry(W * 0.3, 2.4, D * 0.4), mats.dark);
    tech.position.set(tw.x - W * 0.15, ry + 1.2, tw.z); tech.castShadow = true; top.add(tech);
    const roofGarden = new THREE.Mesh(new THREE.BoxGeometry(W * 0.35, 0.3, D * 0.6), mats.rubber);
    roofGarden.position.set(tw.x + W * 0.22, ry + 0.15, tw.z); top.add(roofGarden);
    scene.add(top);
    towerTops.push({ group: top, floors: tw.floors });
    // козырёк входа
    add(new THREE.BoxGeometry(5, 0.2, 2.4), mats.dark, tw.x, FH - 0.2, tw.z + D / 2 + 1.4);
  }

  for (const a of apartments) {
    const { slot, tower: tw } = a, floor = a.floor - firstFloor(tw) + 1;
    if (!tw._fit && a.kind !== 'apt') continue; // простая коробка без цоколя и крыши: магазины и пентхаусы видны в списке
    const fit = tw._fit;
    const g = new THREE.Group();
    if (fit) {
      // невидимый «объём» квартиры поверх готовой модели: для клика, статусов и ночных окон
      a.overlay = true;
      g.position.set(tw.x + slot.x * fit.sx, spanOf(a, fit.base, fit.fh)[0], tw.z + slot.z * fit.sz * (a.kind === 'ph' ? 0.57 : 1));
      const om = new THREE.MeshStandardMaterial({ transparent: true, opacity: 0, depthWrite: false, emissiveMap: nightMaps[(floor * 7 + a.num * 3) % 3] });
      const ob = new THREE.Mesh(unitBox, om);
      const [zA, zB] = spanOf(a, fit.base, fit.fh), pk = a.kind === 'ph' ? 0.66 : 1; if (pk < 1) g.position.x = tw.x + slot.x * fit.sx * pk;
      ob.scale.set(slot.w * fit.sx * pk + 0.5, zB - zA - 0.05, slot.d * fit.sz * (pk < 1 ? 0.57 : 1) + 0.5); // чуть больше модели, чтобы окна были поверх фасада
      ob.position.y = (zB - zA) / 2;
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
  nightU.value = light.night;
  const golden = 1 - THREE.MathUtils.smoothstep(elev, 4, 22);

  sun.position.copy(sunDir).multiplyScalar(260);
  sun.intensity = 5.2 * light.day;
  sun.color.setHSL(0.09, 0.55 + golden * 0.35, 0.92 - golden * 0.25);
  hemi.intensity = 0.55 + 1.05 * light.day + 1.5 * light.night; // ночью город подсвечивает небо
  moon.intensity = 0.9 * light.night;
  lampPool.material.opacity = light.night * 0.55; lampPool.visible = light.night > 0.02;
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
  mats.grass.color.set(winter ? 0xf3f6fa : state.season === 'autumn' ? 0xb8b070 : 0x86a86c); // фото-трава + оттенок сезона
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
const FAV_KEY = 'fav:' + SLUG;
const favs = new Set((() => { try { return JSON.parse(localStorage.getItem(FAV_KEY)) || []; } catch { return []; } })());
const SORTS = { cheap: (x, y) => x.price - y.price, dear: (x, y) => y.price - x.price, area: (x, y) => y.area - x.area || x.price - y.price, floor: (x, y) => y.floor - x.floor || x.price - y.price };
function matches(a) {
  if (state.favOnly) return favs.has(a.id); // избранное видно целиком, даже если квартиру уже продали
  if (state.onlyFree && a.status !== 'free') return false;
  if (state.kind && a.kind !== state.kind) return false;
  if (state.rooms.size && (a.kind === 'shop' || !state.rooms.has(Math.min(a.rooms, 4)))) return false;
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
    } else if (light.night > 0.05 && !a.tower._fit.ownNight) {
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
    m.visible = mat.opacity > 0; // прозрачные объёмы не рисуем, клик по ним всё равно работает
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
let awake = Infinity; const wake = () => { if (awake !== Infinity) awake = Math.max(awake, performance.now() + 1500); }; // до этого времени рисуем каждый кадр
for (const e of ['pointermove', 'pointerdown', 'wheel', 'keydown', 'input', 'click', 'resize']) addEventListener(e, () => wake(), { passive: true });
let turnInfo = '';
let photo = null; // облёт кадрами из Blender
const paintAll = () => { apartments.forEach(paint); freshShadows(); photo?.paint(state.mode === 'status' || state.kind ? 'status' : state.mode, state.slice); wake(); };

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
    const cut = state.slice < lastFloor(tw);
    fit.clip.constant = state.slice < firstFloor(tw) ? fit.base : fit.base + (state.slice - firstFloor(tw) + 1) * fit.fh;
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
// ---------- отделка: меняет цену и платёж ----------
let finish = null;
const fullPrice = (a) => a.price + (finish ? Math.round(finish.per_m2 * a.area) : 0);
function renderFinish(a) {
  const list = a.status === 'free' ? FINISHES : [];
  $('finishBox').classList.toggle('hidden', !list.length);
  $('finishList').replaceChildren(...[null, ...list].map((f) => {
    const b = document.createElement('button'), name = document.createElement('b'), sum = document.createElement('span');
    b.type = 'button'; b.className = f?.id === finish?.id ? 'on' : ''; b.setAttribute('aria-pressed', f?.id === finish?.id);
    name.textContent = f ? f.name : t('noFinish'); sum.textContent = f ? '+' + money(f.per_m2 * a.area) : t('included');
    if (f?.note) b.title = f.note;
    b.append(name, sum);
    b.onclick = () => { finish = f; renderFinish(a); showPrice(a); };
    return b;
  }));
}
function showPrice(a) {
  $('cPrice').textContent = money(fullPrice(a));
  $('cPerM2').textContent = money(fullPrice(a) / a.area);
  mortgage();
}

function mortgage() {
  const a = state.selected;
  if (!a) return;
  const down = +$('mDown').value / 100, years = +$('mYears').value, rate = +$('mRate').value / 100 / 12;
  const P = fullPrice(a) * (1 - down), n = years * 12;
  const m = rate > 0 ? (P * rate) / (1 - Math.pow(1 + rate, -n)) : P / n;
  $('mMonthly').textContent = isFinite(m) ? money(m) : '—';
}

function openCard(a) {
  $('cTitle').textContent = `${unit(a)} ${a.id}`;
  $('cSub').textContent = `${a.tower.name} · ${a.floor} ${t('floorShort')} · ${a.kind === 'shop' ? t('shopWhat') : `${a.rooms} ${t('roomsShort')}`}${a.kind === 'ph' ? ' · ' + t('phWhat') : ''}`;
  const b = $('cBadge');
  b.className = `badge ${a.status}`;
  b.textContent = statusText(a);
  $('cPlan').innerHTML = planSvg({ rooms: a.rooms, w: a.slot.w, d: a.slot.d, kind: a.kind }, t);
  $('view3dBtn').classList.toggle('hidden', a.kind !== 'apt');
  if (project.walk) { // у магазина ведём сразу внутрь образца магазина, у жилья — в квартиру
    const st = a.kind === 'shop' && project.walkStreet, k = (a.num - 1) % 4; $('walkCard').href = st ? `${st}${st.includes('?') ? '&' : '?'}at=${(project.shopInside ? ['-11.25,-8.15', '-4.95,-7.95', '3.25,-7.35', '8.15,-7.65'] : ['-9.9,-3.6', '-3.3,-3.6', '3.3,-3.6', '9.9,-3.6'])[k]},0,-4` : project.walk;   // входим там, откуда снята обложка
    $('walkCard').querySelector('img').src = st ? (project.shopInside ? `/renders/shop${k + 1}.jpg` : '/renders/fasad.jpg?v=2') : '/renders/gostinaya.jpg?v=2';
    $('walkCard').querySelector('b').textContent = t(st ? (project.shopInside ? 'walkShop' : 'walkFront') : 'walkFlat'); $('walkCard').querySelector('small').textContent = t(st ? (project.shopInside ? 'walkShopNote' : 'walkFrontNote') : 'walkNote');
  }
  if (a.status !== 'free') finish = null;
  $('cArea').textContent = `${a.area} ${t('m2')}`;
  renderFinish(a);
  showPrice(a);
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

// ---------- личная ссылка покупателя (?k=…): менеджер видит просмотренные квартиры ----------
const SID = (() => { // случайный номер вкладки для статистики, без личных данных
  let v = sessionStorage.getItem('sid');
  if (!v) { v = Array.from(crypto.getRandomValues(new Uint8Array(12)), (x) => x.toString(16).padStart(2, '0')).join(''); sessionStorage.setItem('sid', v); }
  return v;
})();
function stat(kind, apartment) {
  if (!EMBED) fetch(`${API}/stat`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ s: SID, kind, apartment }), keepalive: true }).catch(() => {});
}
stat('open');
const LINK = EMBED ? null : new URLSearchParams(location.search).get('k');
let watching = null; // { id, ms, since } — время считаем, только пока вкладка на экране
function track(kind, extra = {}) {
  if (!LINK) return null;
  return fetch(`${API}/track`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ k: LINK, kind, ...extra }), keepalive: true })
    .then((r) => (r.ok ? r.json() : null)).catch(() => null);
}
function flushWatch() {
  if (!watching) return;
  if (watching.since) watching.ms += performance.now() - watching.since;
  watching.since = document.hidden ? 0 : performance.now();
  const seconds = Math.round(watching.ms / 1000);
  if (seconds > 0) { track('time', { apartment: watching.id, seconds }); watching.ms = 0; }
}
function watchApt(a) {
  if (!LINK || watching?.id === a?.id) return;
  flushWatch();
  watching = a ? { id: a.id, ms: 0, since: performance.now() } : null;
  if (a) track('view', { apartment: a.id });
}
let personalManager = '';
const showPersonal = () => { if (personalManager) { $('personal').textContent = t('personal').replace('{m}', personalManager); $('personal').classList.remove('hidden'); } };
if (LINK) {
  document.addEventListener('visibilitychange', flushWatch);
  track('open').then((j) => { if (j) { personalManager = j.manager; showPersonal(); } });
}

function placeSelBox(a) {
  const bb = new THREE.Box3().setFromObject(a.mesh);
  bb.getCenter(selBox.position);
  bb.getSize(selBox.scale).addScalar(0.3);
}
function select(a, fly = true) {
  if (a && a !== state.selected) stat('view', a.id);
  watchApt(a);
  state.selected = a;
  if (a && ue?.active) ue.send({ type: 'select', id: a.id });
  selBox.visible = !!a;
  if (a) {
    if (photo?.on && document.body.dataset.tab !== 'flats') setTab('flats');
    if (a.floor > state.slice) { state.slice = a.floor; $('sliceRange').value = a.floor; applySlice(); }
    if (a.mesh) placeSelBox(a);
    openCard(a);
    if (photo?.on && !photo.has(a) && project.live3d !== false) setView(false); // остальные блоки пока только в живом 3D
    if (fly && a.mesh) flyTo(a);
    if (isMobile) $('panel').classList.add('collapsed');
  } else {
    $('card').classList.add('hidden');
  }
  paintAll();
  document.body.classList.toggle('card-open', !!a);
  photo?.select(a);
  renderFavs();
  renderList();
}
let liveReady = false, liveWaiting = false, askLive;
const liveAsked = new Promise((ok) => { askLive = ok; });
function setView(on) {
  liveWaiting = !on && !liveReady;
  if (liveWaiting) { askLive(); $('loading').classList.remove('done'); return; } // 3D ещё собирается
  photo.show(on);
  document.body.classList.toggle('photo-on', on);
  $('viewSeg').querySelectorAll('button').forEach((x) => x.classList.toggle('on', (x.dataset.view === 'photo') === on));
  tip.style.display = 'none';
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
  const list = apartments.filter(matches).sort(SORTS[state.sort || 'cheap']);
  $('foundCount').textContent = list.length;
  const frag = document.createDocumentFragment();
  for (const a of list.slice(0, 200)) {
    const el = document.createElement('button');
    el.className = 'item' + (state.selected === a ? ' sel' : '');
    el.innerHTML = `<span class="t">${what(a)} · ${a.area} ${t('m2')}</span><span class="p">${money(a.price)}</span>` +
      `<span class="s">${favs.has(a.id) ? '<i class="fav-mark">♥</i> ' : ''}${a.tower.name} · ${a.floor} ${t('floorShort')}</span><span class="s" style="text-align:right">${statusText(a)}</span>`;
    el.onclick = () => select(a);
    frag.appendChild(el);
  }
  if (!list.length) {
    const el = document.createElement('div'); el.className = 'empty';
    const text = document.createElement('p'), b = document.createElement('button');
    text.textContent = t('nothing'); b.textContent = t('reset'); b.onclick = resetFilters; el.append(text, b); frag.append(el);
  }
  $('list').replaceChildren(frag);
}
function renderFavs() {
  $('favBtn').classList.toggle('on', !!state.favOnly); $('favBtn').title = t('favs'); $('favBtn').setAttribute('aria-label', t('favs')); $('favBtn').setAttribute('aria-pressed', !!state.favOnly);
  $('favCount').textContent = favs.size || '';
  const on = !!state.selected && favs.has(state.selected.id), b = $('cardFav');
  b.classList.toggle('on', on); b.title = t('favAdd'); b.setAttribute('aria-label', t('favAdd')); b.setAttribute('aria-pressed', on);
}
function setKind(k) {
  state.kind = k; if (k === 'shop') { state.rooms.clear(); $('roomChips').querySelectorAll('button').forEach((x) => x.classList.remove('on')); }
  $('kindChips').querySelectorAll('button').forEach((x) => { const on = x.dataset.kind === k; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on); });
  $('roomField').classList.toggle('hidden', k === 'shop');
}
function resetFilters() {
  state.favOnly = false; setKind(''); state.rooms.clear(); state.priceMax = +$('priceRange').max; $('priceRange').value = state.priceMax;
  $('roomChips').querySelectorAll('button').forEach((x) => x.classList.remove('on'));
  state.onlyFree = $('onlyFree').checked = true;
  applyFilters();
}

function applyFilters() {
  if (typeof ue !== 'undefined' && ue.active) ue.send(ueFilter());
  $('priceVal').textContent = money(state.priceMax);
  paintAll();
  renderList();
  renderFavs();
}

function applyLang() {
  turnInfo = '';
  document.documentElement.lang = lang;
  showPersonal();
  $('langBtn').textContent = lang === 'ru' ? 'UZ' : 'RU';
  document.querySelectorAll('[data-i18n]').forEach((el) => (el.textContent = t(el.dataset.i18n)));
  document.querySelectorAll('[data-i18n-label]').forEach((el) => { el.title = t(el.dataset.i18nLabel); el.setAttribute('aria-label', el.title); });
  document.querySelectorAll('[data-i18n-ph]').forEach((el) => (el.placeholder = t(el.dataset.i18nPh)));
  renderStats();
  applyFilters();
  applySlice();
  renderYard();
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

$('kindField').classList.toggle('hidden', !HAS_KINDS);
$('kindChips').onclick = (e) => { const b = e.target.closest('button'); if (b) { setKind(b.dataset.kind); applyFilters(); } };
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
  $('ueBtn').textContent = on ? t('exitPhotoreal') : t('photoreal');
  document.body.classList.toggle('photoreal', on);
};

// ---------- фотореалистичная прогулка и ход стройки ----------
if (typeof project.walk === 'string' && /^\/[\w/?=&-]*$/.test(project.walk) && !EMBED) {
  for (const id of ['walkBtn', 'walkCard']) { $(id).href = project.walk; $(id).classList.remove('hidden'); }
}
if (PROGRESS.length && !EMBED) $('progressBtn').classList.remove('hidden');
function shotButton(img) { const b = document.createElement('button'); b.type = 'button'; b.className = 'shot-open'; b.setAttribute('aria-label', img.alt || t('renders')); b.append(img); return b; }
function openGallery(withRenders) {
  const months = new Map();
  for (const p of PROGRESS) { if (!months.has(p.month)) months.set(p.month, []); months.get(p.month).push(p); }
  if (!withRenders && !months.size) return;
  const secs = [...months].map(([m, list]) => {
    const sec = document.createElement('section'), h = document.createElement('h3'), grid = document.createElement('div');
    h.textContent = new Date(m + '-15').toLocaleDateString(lang === 'ru' ? 'ru-RU' : 'uz-Latn-UZ', { month: 'long', year: 'numeric' });
    grid.className = 'gallery-grid';
    for (const p of list) {
      const f = document.createElement('figure'), i = document.createElement('img');
      i.src = p.url; i.loading = 'lazy'; i.alt = p.caption || ''; f.append(shotButton(i));
      if (p.caption) { const c = document.createElement('figcaption'); c.textContent = p.caption; f.append(c); }
      grid.append(f);
    }
    sec.append(h, grid); return sec;
  });
  if (withRenders) {
    const sec = document.createElement('section'), grid = document.createElement('div'); grid.className = 'gallery-grid';
    for (const p of places.gallery) { const f = document.createElement('figure'), i = document.createElement('img'), c = document.createElement('figcaption'); i.src = p.img; i.loading = 'lazy'; c.textContent = i.alt = p[lang]; f.append(shotButton(i), c); grid.append(f); }
    sec.append(grid); secs.unshift(sec);
  }
  $('gallery').querySelector('h2').textContent = t(withRenders ? 'renders' : 'progress');
  $('galleryBody').replaceChildren(...secs);
  $('gallery').classList.remove('hidden'); $('galleryClose').focus();
}
$('progressBtn').onclick = () => openGallery(false);
$('galleryClose').onclick = () => $('gallery').classList.add('hidden');
// фото на весь экран: нажатие по снимку в галерее, листание стрелками, кнопками и пальцем
const shots = () => [...$('galleryBody').querySelectorAll('img')];
let shotAt = 0, shotX = null;
function showShot(k) {
  const all = shots(); if (!all.length) return;
  shotAt = (k + all.length) % all.length; const i = all[shotAt];
  $('shotImg').src = i.src; $('shotImg').alt = i.alt; $('shotCap').textContent = [i.alt, `${shotAt + 1} / ${all.length}`].filter(Boolean).join(' · ');
  $('shot').classList.toggle('single', all.length < 2);
  if ($('shot').classList.contains('hidden')) { $('shot').classList.remove('hidden'); $('shotClose').focus(); }
}
function hideShot() { $('shot').classList.add('hidden'); shots()[shotAt]?.closest('button')?.focus(); }
$('galleryBody').addEventListener('click', (e) => { const i = e.target.closest('.shot-open')?.querySelector('img'); if (i) showShot(shots().indexOf(i)); });
$('shotClose').onclick = hideShot; $('shotPrev').onclick = () => showShot(shotAt - 1); $('shotNext').onclick = () => showShot(shotAt + 1);
$('shot').addEventListener('click', (e) => { if (e.target === $('shot')) hideShot(); });
$('shot').addEventListener('touchstart', (e) => { shotX = e.touches.length === 1 ? e.touches[0].clientX : null; }, { passive: true });
$('shot').addEventListener('touchend', (e) => { if (shotX === null) return; const d = e.changedTouches[0].clientX - shotX; shotX = null; if (Math.abs(d) > 45) showShot(shotAt + (d < 0 ? 1 : -1)); }, { passive: true });
document.addEventListener('keydown', (e) => {
  if (!$('shot').classList.contains('hidden')) {
    if (e.key === 'Escape') hideShot(); else if (e.key === 'ArrowLeft') showShot(shotAt - 1); else if (e.key === 'ArrowRight') showShot(shotAt + 1); else return;
    e.stopImmediatePropagation(); e.preventDefault(); return;
  }
  if (e.key === 'Escape') $('gallery').classList.add('hidden');
});

// ---------- нижнее меню: обзор, подбор, двор, галерея, прогулка ----------
let places = { views: [], zones: [], gallery: [] }, zone = null;
function setTab(tab) {
  if (tab === 'gallery') { openGallery(true); return; }
  if (tab !== 'flats' && state.selected) select(null);
  document.body.dataset.tab = tab;
  $('nav').querySelectorAll('button').forEach((b) => { b.classList.toggle('on', b.dataset.tab === tab); b.setAttribute('aria-pressed', b.dataset.tab === tab); });
  $('panel').classList.toggle('hidden', tab !== 'flats'); $('panel').classList.remove('collapsed');
  $('yard').classList.toggle('hidden', tab !== 'yard');
  if (photo?.on) { // в подборе дом сразу раскрашен по статусам, в обзоре чистый
    state.mode = tab === 'flats' ? 'status' : 'facade'; $('modeSeg').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x.dataset.mode === state.mode)); paintAll();
  }
  pickZone(null); mixSound();
}
function pickZone(z) { zone = z; photo?.zone(z); renderYard(); }
function renderYard() {
  $('yardList').replaceChildren(...places.zones.map((z) => {
    const b = document.createElement('button'), h = document.createElement('b'), s = document.createElement('span');
    [h.textContent, s.textContent] = z[lang]; b.append(h, s); b.className = z === zone ? 'on' : ''; b.setAttribute('aria-pressed', z === zone); b.onclick = () => pickZone(z === zone ? null : z); return b;
  }));
}
// звук двора и улицы: по умолчанию выключен, во дворе машины тише, птицы и ветер слышнее; вечером птиц почти нет
const SOUNDS = '/walk/sound/', MIX = { home: [0.34, 0.22, 0.2], flats: [0.2, 0.12, 0.12], yard: [0.12, 0.5, 0.32] };
let tracks = null, fade = 0;
function mixSound() {
  if (!tracks) return;
  const on = $('soundBtn').classList.contains('on') && !document.hidden, m = MIX[document.body.dataset.tab] || MIX.home, night = $('lightSeg').querySelector('.on')?.dataset.light === 'night';
  const want = [m[0], m[1] * (night ? 0.15 : 1), m[2]].map((v) => (on ? v : 0)); clearInterval(fade);
  if (on) tracks.forEach((a) => a.play().catch(() => {}));
  fade = setInterval(() => { let busy = false; tracks.forEach((a, i) => { const d = want[i] - a.volume; if (Math.abs(d) > 0.01) { a.volume = Math.max(0, Math.min(1, a.volume + Math.sign(d) * Math.min(Math.abs(d), 0.02))); busy = true; } else if (!want[i]) a.pause(); }); if (!busy) clearInterval(fade); }, 50);
}
$('soundBtn').onclick = () => {
  tracks ??= ['traffic', 'birds', 'wind'].map((n) => { const a = new Audio(`${SOUNDS}${n}.mp3`); a.loop = true; a.volume = 0; return a; });
  $('soundBtn').setAttribute('aria-pressed', $('soundBtn').classList.toggle('on')); mixSound();
};
document.addEventListener('visibilitychange', mixSound);
$('nav').onclick = (e) => { const b = e.target.closest('button'); if (b) setTab(b.dataset.tab); };
$('panelClose').onclick = () => setTab('home');
if (project.walk && !$('walkBtn').classList.contains('hidden')) { $('navWalk').href = project.walk; $('navWalk').classList.remove('hidden'); }

// 3D-планировка выбранной квартиры
let closeDh = null;
// переход «фасад → квартира»: камера подлетает к окнам, кадр плавно сменяется, квартира собирается на глазах
let entering = false;
function enterApartment(a) {
  if (!a || a.kind !== 'apt' || entering || closeDh) return;
  entering = true;
  stopTour();
  $('card').classList.add('hidden');
  if (a.mesh) {
    const p = new THREE.Vector3();
    a.mesh.getWorldPosition(p);
    const out = new THREE.Vector3(0, 0, Math.sign(a.slot.z) || 1);
    flyCam(p.clone().addScaledVector(out, 7).add(new THREE.Vector3(0, 0.6, 0)), p, 0.9);
  }
  setTimeout(() => {
    $('dhTitle').textContent = `${unit(a)} ${a.id} · ${a.rooms} ${t('roomsShort')} · ${a.area} ${t('m2')} · ${money(a.price)}`;
    const dh = $('dh');
    dh.classList.add('fading');
    dh.classList.remove('hidden', 'walking');
    $('dhWalk').textContent = t('walk');
    track('plan', { apartment: a.id }); stat('plan', a.id);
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
$('sortSel').onchange = (e) => { state.sort = e.target.value; renderList(); };
$('favBtn').onclick = () => { state.favOnly = !state.favOnly; applyFilters(); };
$('cardFav').onclick = () => {
  const a = state.selected; if (!a) return;
  if (!favs.delete(a.id)) favs.add(a.id);
  try { localStorage.setItem(FAV_KEY, JSON.stringify([...favs])); } catch { /* приватное окно: останется до перезагрузки */ }
  applyFilters();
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
      body: JSON.stringify({ k: LINK || undefined, s: SID, finish: finish?.id, apartment: a?.id, name: fd.get('name'), phone: fd.get('phone') }),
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
  showTip(a, ev);
});
function showTip(a, ev) {
  if (a) {
    tip.style.display = 'block';
    tip.style.left = ev.clientX + 14 + 'px';
    tip.style.top = ev.clientY + 14 + 'px';
    tip.innerHTML = `<b>${what(a)} · ${a.area} ${t('m2')} · ${money(a.price)}</b>${a.tower.name}, ${a.floor} ${t('floorShort')} — ${statusText(a)}`;
  } else tip.style.display = 'none';
}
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
// ---------- фото-режим: кадры Blender по кругу ----------
if (project.photo) {
  photo = await setupPhoto({ base: project.photo, apartments, matches, isMobile, onHover: showTip,
    colors: { free: '#2fbf71', reserved: '#f0b429', sold: '#e5484d' }, onPick: (a) => (a === state.selected ? enterApartment(a) : select(a)),
    onTurn: (deg, center) => { // подпись под домом: с какой стороны смотрим
      const key = 'side' + Math.round(deg / 90) % 4;
      if (turnInfo !== key) { turnInfo = key; $('turnSide').textContent = t(key); }
      const f = Math.round(deg / 7.5) % 48; $('strip').querySelectorAll('button').forEach((b) => { const d = Math.abs(b.dataset.view - f), on = Math.min(d, 48 - d) <= 3; if (on !== b.classList.contains('on')) b.classList.toggle('on', on); });
      $('spinBtn').classList.toggle('on', !!photo?.spinning);
    } });
  if (photo) {
    places = await fetch(project.photo + 'places.json').then((r) => (r.ok ? r.json() : places)).catch(() => places);
    $('soundBtn').classList.toggle('hidden', EMBED);
    $('strip').append(...places.views.map((n, i) => { const b = document.createElement('button'), im = document.createElement('img'); b.dataset.view = n; b.setAttribute('aria-label', `${t('viewN')} ${i + 1}`); im.src = `${project.photo}t/${String(n).padStart(3, '0')}.jpg`; im.alt = ''; b.append(im); b.onclick = () => { pickZone(null); photo.to(n); }; return b; }));
    $('strip').classList.toggle('hidden', !places.views.length);
    for (const [tab, list] of [['yard', places.zones], ['gallery', places.gallery]]) $('nav').querySelector(`[data-tab=${tab}]`).classList.toggle('hidden', !list.length);
    if (typeof project.walkStreet === 'string' && /^\/[\w/?=&-]*$/.test(project.walkStreet)) { $('yardWalk').href = project.walkStreet; $('yardWalk').classList.remove('hidden'); }
    $('viewSeg').classList.toggle('hidden', project.live3d === false);
    if (photo.night) { $('lightSeg').classList.remove('hidden'); $('lightSeg').onclick = (e) => { const b = e.target.closest('button'); if (!b) return; $('lightSeg').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b)); photo.light(b.dataset.light === 'night'); mixSound(); }; }
    $('viewSeg').onclick = (e) => { const b = e.target.closest('button'); if (b) setView(b.dataset.view === 'photo'); };
    $('turnL').onclick = () => photo.turn(-3); $('turnR').onclick = () => photo.turn(3);
    $('spinBtn').onclick = () => $('spinBtn').classList.toggle('on', photo.toggleSpin());
    addEventListener('keydown', (e) => { if (photo.on && !/INPUT|SELECT|TEXTAREA/.test(e.target.tagName) && $('dh').classList.contains('hidden')) { if (e.key === 'ArrowLeft') photo.turn(-1); if (e.key === 'ArrowRight') photo.turn(1); } });
    paintAll();
    setView(true);
    if (EMBED) photo.toggleSpin(true);
    applyLang();
    if (!EMBED) setTab('home');
    await photo.first;                          // дом уже на экране: снимаем заставку
    $('loading').classList.add('done');
    await liveAsked;                            // живое 3D тяжёлое: собираем, только когда его попросят
  }
}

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
if (!photo) { document.body.dataset.tab = 'flats'; $('nav').querySelector('[data-tab=home]').classList.add('hidden'); if (isMobile) $('panel').classList.add('collapsed'); }
$('loading').classList.add('done');
liveReady = true; awake = performance.now() + 12000; // первые секунды догружаются текстуры
if (photo && liveWaiting) setView(false);
if (state.selected?.mesh) { const a = state.selected; placeSelBox(a); if (!photo?.on) flyTo(a); }
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});

// вступительный облёт: камера спускается по дуге к ЖК
intro = { t: 0, from: camera.position.clone() };
const clock = new THREE.Clock();
renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.05);
  if (closeDh || ue.active || photo?.on) return; // пока открыта 3D-планировка или стрим Unreal, свою сцену не рисуем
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
  const moved = controls.update();
  if (!moved && !intro && !flight && !selBox.visible && !snow?.visible && !controls.autoRotate && performance.now() > awake) { spF = 0; spT = performance.now(); return; } // ничего не меняется — видеокарта отдыхает
  composer.render();
  if (!intro) watchSpeed();
});

// слабый компьютер: если кадров мало, по шагам снижаем качество, чтобы движение оставалось плавным
let slowStep = 0, spF = 0, spT = performance.now();
function watchSpeed() {
  if (document.hidden || slowStep > 2) { spF = 0; spT = performance.now(); return; }
  const now = performance.now();
  spF++;
  if (now - spT < 2500) return;
  const fps = spF / (now - spT) * 1000;
  spF = 0; spT = now;
  if (fps > 24) return;
  slowStep++;
  if (slowStep === 1) { renderer.setPixelRatio(1); composer.setPixelRatio(1); }
  if (slowStep === 2 && gtao) { gtao.dispose?.(); composer.removePass(gtao); gtao = null; }
  if (slowStep === 3) { renderer.setPixelRatio(0.75); composer.setPixelRatio(0.75); }
}

window.__demo = {
  apartments, state, select, applyTime,
  skipIntro: () => { intro = null; camera.position.copy(HOME_POS); controls.target.copy(HOME_TARGET); },
  render: () => { controls.update(); composer.render(); }, // для проверки, когда вкладка в фоне
  dh: () => closeDh,
  camera, controls, project, scene, renderer,
};
