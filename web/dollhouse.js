// 3D-планировка квартиры («кукольный домик»): стены без потолка, мебель, вид с балкона.
// Строится по той же схеме, что и 2D-план в карточке: слева санузел / холл / кухня, справа комнаты.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// ---------- мебель: модели Poly Haven (CC0), 1k-текстуры, грузятся один раз и переиспользуются ----------
const FURN = '/models/furniture/';
const ALPHA = { anthurium_botany_01: 1, calathea_orbifolia_01: 1 };   // листья: прозрачность в отдельной карте
const furnCache = new Map();
const gltfLoader = new GLTFLoader();
const texLoader = new THREE.TextureLoader();
function loadFurniture(id) {
  if (!furnCache.has(id)) {
    furnCache.set(id, gltfLoader.loadAsync(`${FURN}${id}/${id}_1k.gltf`).then((g) => {
      const alpha = ALPHA[id] ? texLoader.load(`${FURN}${id}/textures/${id}_alpha_1k.jpg`) : null;
      if (alpha) alpha.flipY = false;
      g.scene.traverse((o) => {
        if (!o.isMesh) return;
        o.castShadow = o.receiveShadow = true;
        if (alpha && o.material.alphaTest > 0) { o.material.alphaMap = alpha; o.material.alphaTest = 0.5; o.material.side = THREE.DoubleSide; }
      });
      return g.scene;
    }));
  }
  return furnCache.get(id).then((sc) => sc.clone(true));
}

const WALL_H = 2.7, WALL_T = 0.14;

function tex(w, h, draw) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  return t;
}
const woodTex = () => tex(512, 512, (g, w, h) => {
  for (let i = 0; i < 16; i++) {
    const l = 52 + ((i * 37) % 11);
    g.fillStyle = `hsl(30, 38%, ${l}%)`;
    g.fillRect(0, i * 32, w, 32);
    g.fillStyle = 'rgba(0,0,0,.08)';
    g.fillRect(0, i * 32, w, 1.5);
    for (let k = 0; k < 40; k++) { g.fillStyle = `rgba(80,50,20,${Math.random() * 0.06})`; g.fillRect(Math.random() * w, i * 32 + Math.random() * 32, 40 + Math.random() * 90, 1); }
    g.fillStyle = 'rgba(0,0,0,.06)';
    g.fillRect(((i * 173) % w), i * 32, 1.5, 32);
  }
});
const tileTex = () => tex(256, 256, (g, w, h) => {
  g.fillStyle = '#e9e6e1'; g.fillRect(0, 0, w, h);
  g.strokeStyle = '#c9c4bc'; g.lineWidth = 2;
  for (let i = 0; i <= 4; i++) { g.beginPath(); g.moveTo(i * 64, 0); g.lineTo(i * 64, h); g.stroke(); g.beginPath(); g.moveTo(0, i * 64); g.lineTo(w, i * 64); g.stroke(); }
});

export function openDollhouse(host, apt, t) {
  const W = apt.slot.w, D = apt.slot.d, rooms = apt.rooms;
  const svc = W * (80 / 300);
  const zBath = D * 0.35, zHall = D * 0.6;
  const rw = (W - svc) / rooms;

  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.95;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  host.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xe9edf2);
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.75;

  const camera = new THREE.PerspectiveCamera(38, 1, 0.05, 200);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.maxPolarAngle = Math.PI * 0.42;
  controls.minDistance = 4;
  controls.maxDistance = 30;
  controls.target.set(W / 2, 0.6, D / 2);
  camera.position.set(W / 2 + 2.5, 15, D + 5.5);

  // мягкий небесный свет + тёплое солнце из окон (со стороны балкона)
  scene.add(new THREE.HemisphereLight(0xf4f7ff, 0xcdbfae, 0.9));
  const sun = new THREE.DirectionalLight(0xffecd2, 2.8);
  sun.position.set(W / 2 + 5, 11, D + 9);
  sun.target.position.set(W / 2, 0, D / 2);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -10, right: 10, top: 10, bottom: -10 });
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.02;
  sun.shadow.radius = 4;
  scene.add(sun, sun.target);

  // фото-текстуры Poly Haven (CC0); tile — сколько метров занимает один повтор текстуры
  const PBR = (name, tile, extra = {}) => {
    const ld = (sfx, color) => {
      const x = texLoader.load(`/textures/interior/${name}_${sfx}_1k.jpg`);
      x.wrapS = x.wrapT = THREE.RepeatWrapping;
      x.anisotropy = 8;
      if (color) x.colorSpace = THREE.SRGBColorSpace;
      return x;
    };
    // relief: только рельеф и шероховатость, цвет задаём сами (у штукатурки и льна свой оттенок не подходит)
    const { relief, ...rest } = extra;
    const m = new THREE.MeshStandardMaterial({ ...(relief ? {} : { map: ld('diff', true) }), normalMap: ld('nor_gl'), roughnessMap: ld('rough'), ...rest });
    m.userData.tile = tile;
    return m;
  };
  const M = {
    wall: PBR('white_plaster_02', 2.5, { relief: true, color: 0xf3efe8, normalScale: new THREE.Vector2(0.3, 0.3) }),
    wallTop: new THREE.MeshStandardMaterial({ color: 0x2b2f36, roughness: 0.8 }),
    wood: PBR('laminate_floor_02', 2.2, { color: 0xf3e6d6 }),
    tile: PBR('long_white_tiles', 1.6, { color: 0xe8e4dd }),
    bathTile: PBR('long_white_tiles', 1.0, { roughness: 0.6 }),
    marble: PBR('marble_01', 1.4, { roughness: 0.6 }),
    oakV: PBR('white_oak_veneer', 1.2),
    linenTex: PBR('rough_linen', 0.6, { relief: true, color: 0xf4f1ea }),
    throwTex: PBR('rough_linen', 0.6, { relief: true, color: 0x7f8c7a }),
    curtain: PBR('rough_linen', 0.8, { relief: true, color: 0xece4d6, side: THREE.DoubleSide }),
    rugTex: PBR('rough_linen', 0.5, { relief: true, color: 0xcfc4b5 }),
    glass: new THREE.MeshStandardMaterial({ color: 0xcfe3ee, roughness: 0.02, metalness: 0.1, transparent: true, opacity: 0.22, depthWrite: false }),
    frame: new THREE.MeshStandardMaterial({ color: 0x3a3e45, roughness: 0.45, metalness: 0.5 }),
    sill: new THREE.MeshStandardMaterial({ color: 0xf2f0ec, roughness: 0.3 }),
    skirt: new THREE.MeshStandardMaterial({ color: 0xf5f3ef, roughness: 0.5 }),
    fabric: new THREE.MeshStandardMaterial({ color: 0x8d9aa8, roughness: 1 }),
    fabric2: new THREE.MeshStandardMaterial({ color: 0xb9a68c, roughness: 1 }),
    head: new THREE.MeshStandardMaterial({ color: 0x8c8479, roughness: 1 }),
    oak: new THREE.MeshStandardMaterial({ color: 0xb48a5f, roughness: 0.6 }),
    white: new THREE.MeshStandardMaterial({ color: 0xf7f7f5, roughness: 0.35 }),
    matte: new THREE.MeshStandardMaterial({ color: 0xeeece8, roughness: 0.6 }),
    porcelain: new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.12 }),
    dark: new THREE.MeshStandardMaterial({ color: 0x24272c, roughness: 0.35, metalness: 0.2 }),
    blackGlass: new THREE.MeshStandardMaterial({ color: 0x0c0d0f, roughness: 0.08, metalness: 0.3 }),
    steel: new THREE.MeshStandardMaterial({ color: 0xd4d8dc, roughness: 0.22, metalness: 0.9 }),
    mirror: new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.02, metalness: 1 }),
    gap: new THREE.MeshStandardMaterial({ color: 0x9a9893, roughness: 0.8 }),
    rug: new THREE.MeshStandardMaterial({ color: 0xd9cbb8, roughness: 1 }),
    balcony: new THREE.MeshStandardMaterial({ color: 0xd9d6d0, roughness: 0.9 }),
  };
  // всё, что «вырастает» вместе со стенами при сборке
  const WALLISH = new Set([M.wall, M.wallTop, M.glass, M.frame, M.sill, M.skirt, M.bathTile]);

  // текстура в метрах: UV по мировому размеру грани (не растягивается на длинных стенах)
  function worldUV(geo, tile) {
    const p = geo.attributes.position, n = geo.attributes.normal, uv = geo.attributes.uv;
    for (let i = 0; i < p.count; i++) {
      const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i));
      if (ax >= ay && ax >= az) uv.setXY(i, p.getZ(i) / tile, p.getY(i) / tile);
      else if (ay >= az) uv.setXY(i, p.getX(i) / tile, p.getZ(i) / tile);
      else uv.setXY(i, p.getX(i) / tile, p.getY(i) / tile);
    }
    uv.needsUpdate = true;
  }

  const root = new THREE.Group();
  scene.add(root);
  const put = (geo, mat, x, y, z, parent = root) => {
    if (mat.userData.tile) worldUV(geo, mat.userData.tile);
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    m.castShadow = m.receiveShadow = true;
    parent.add(m);
    return m;
  };
  const box = (w, h, d, mat, x, y, z, parent = root) => put(new THREE.BoxGeometry(w, h, d), mat, x, y, z, parent);
  // скруглённый брусок: мягкая мебель, сантехника, бытовая техника
  const rbox = (w, h, d, r, mat, x, y, z) =>
    put(new RoundedBoxGeometry(w, h, d, 4, Math.min(r, w / 2 - 0.001, h / 2 - 0.001, d / 2 - 0.001)), mat, x, y, z);
  const cyl = (r, h, mat, x, y, z, r2 = r) => put(new THREE.CylinderGeometry(r, r2, h, 24), mat, x, y, z);

  // полы
  const floor = (x0, z0, x1, z1, mat) => {
    const g = new THREE.PlaneGeometry(x1 - x0, z1 - z0);
    const tile = mat.userData.tile || 2;
    const uv = g.attributes.uv;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, (x0 + uv.getX(i) * (x1 - x0)) / tile, (z0 + uv.getY(i) * (z1 - z0)) / tile);
    const m = new THREE.Mesh(g, mat);
    m.rotation.x = -Math.PI / 2;
    m.position.set((x0 + x1) / 2, 0.01, (z0 + z1) / 2);
    m.receiveShadow = true;
    root.add(m);
  };
  box(W + 0.4, 0.2, D + 0.4, M.balcony, W / 2, -0.1, D / 2);
  floor(svc, 0, W, D, M.wood);
  floor(0, zBath, svc, zHall, M.wood);
  floor(0, 0, svc, zBath, M.tile);
  floor(0, zHall, svc, D, M.tile);

  // стены: отрезок с проёмами [{c: центр, w: ширина, sill?, head?, glass?, curtains?}]
  function wall(x0, z0, x1, z1, openings = [], h = WALL_H) {
    const horiz = Math.abs(z1 - z0) < 1e-6;
    const L = horiz ? x1 - x0 : z1 - z0;
    const cuts = [...openings].sort((a, b) => a.c - b.c);
    let pos = 0;
    // размер вдоль стены (len), по высоте (hh), поперёк (th) → бокс в мировых осях
    const piece = (len, hh, th, mat, along, y, off = 0) => (horiz
      ? box(len, hh, th, mat, x0 + along, y, z0 + off)
      : box(th, hh, len, mat, x0 + off, y, z0 + along));
    const seg = (a, b, y0, y1) => {
      if (b - a < 0.02 || y1 - y0 < 0.02) return;
      const len = b - a, mid = a + len / 2, hh = y1 - y0;
      piece(len, hh, WALL_T, M.wall, mid, y0 + hh / 2);
      if (y0 === 0 && hh > 1) piece(len, 0.08, WALL_T + 0.024, M.skirt, mid, 0.04);   // плинтус с двух сторон
    };
    for (const o of cuts) {
      const a = o.c - o.w / 2, b = o.c + o.w / 2;
      seg(pos, a, 0, h);
      if (o.sill) seg(a, b, 0, o.sill);
      seg(a, b, o.head ?? 2.1, h);
      if (o.glass) {
        const s0 = o.sill ?? 0, s1 = o.head ?? 2.1, gh = s1 - s0, f = 0.05;
        piece(o.w, gh, 0.02, M.glass, o.c, s0 + gh / 2);
        // рама: по контуру + импост посередине у широких окон
        piece(o.w, f, 0.07, M.frame, o.c, s1 - f / 2);
        piece(o.w, f, 0.07, M.frame, o.c, s0 + f / 2);
        piece(f, gh, 0.07, M.frame, a + f / 2, s0 + gh / 2);
        piece(f, gh, 0.07, M.frame, b - f / 2, s0 + gh / 2);
        if (o.w > 1.3) piece(f * 0.8, gh, 0.07, M.frame, o.c, s0 + gh / 2);
        if (s0 > 0.3) piece(o.w + 0.1, 0.03, WALL_T + 0.12, M.sill, o.c, s0 + 0.015);   // подоконник
      }
      pos = b;
    }
    seg(pos, L, 0, h);
    // тёмный срез сверху стены — как на архитектурных макетах
    if (horiz) box(L, 0.02, WALL_T + 0.01, M.wallTop, x0 + L / 2, h + 0.01, z0);
    else box(WALL_T + 0.01, 0.02, L, M.wallTop, x0, h + 0.01, z0 + L / 2);
  }

  // наружные стены; окна в пол со стороны балкона (z = D)
  const winSide = [];
  for (let i = 0; i < rooms; i++) winSide.push({ c: svc + rw * (i + 0.5), w: Math.min(1.9, rw * 0.6), sill: 0.05, head: 2.4, glass: true });
  winSide.push({ c: svc / 2, w: 1.0, sill: 0.9, head: 2.1, glass: true }); // окно кухни
  wall(0, D, W, D, winSide);
  wall(0, 0, W, 0, rooms > 1 ? [{ c: svc + rw * (rooms - 0.5), w: 1.2, sill: 0.9, glass: true }] : []);
  wall(0, 0, 0, D, [{ c: (zBath + zHall) / 2, w: 0.95 }]);            // входная дверь в холл
  wall(W, 0, W, D, [{ c: D * 0.55, w: 1.2, sill: 0.9, glass: true }]);
  // внутренние
  wall(svc, 0, svc, D, [{ c: (zBath + zHall) / 2, w: 0.9 }, { c: zHall + (D - zHall) * 0.35, w: 1.2 }]);
  wall(0, zBath, svc, zBath, [{ c: svc * 0.55, w: 0.75 }]);
  wall(0, zHall, svc, zHall, [{ c: svc * 0.55, w: 0.9 }]);
  for (let i = 1; i < rooms; i++) wall(svc + rw * i, 0, svc + rw * i, D, [{ c: zHall * 0.62, w: 0.85 }]);

  // шторы у панорамных окон комнат — лён, мягкими складками
  const curtainGeo = (w, h) => {
    const g = new THREE.PlaneGeometry(w, h, 24, 1);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) p.setZ(i, Math.sin((p.getX(i) / w) * Math.PI * 7) * 0.035);
    g.computeVertexNormals();
    return g;
  };
  for (let i = 0; i < rooms; i++) {
    const c = svc + rw * (i + 0.5), ww = Math.min(1.9, rw * 0.6);
    [-1, 1].forEach((s) => {
      const m = put(curtainGeo(0.45, 2.45), M.curtain, c + s * (ww / 2 + 0.12), 1.24, D - WALL_T / 2 - 0.1);
      m.userData.furnPiece = true;
    });
  }

  // санузел: плитка на стенах до 2.1 м
  const tz = (z0, z1) => (z0 + z1) / 2;
  box(0.012, 2.1, zBath - WALL_T, M.bathTile, WALL_T / 2 + 0.006, 1.05, tz(0, zBath));
  box(svc - WALL_T, 2.1, 0.012, M.bathTile, svc / 2, 1.05, WALL_T / 2 + 0.006);
  box(0.012, 2.1, zBath - WALL_T, M.bathTile, svc - WALL_T / 2 - 0.006, 1.05, tz(0, zBath));

  // балкон
  const bw = Math.min(W * 0.62, W - 1), bx = svc + (W - svc) / 2;
  box(bw, 0.12, 1.5, M.balcony, bx, -0.04, D + 0.75);
  box(bw, 1.05, 0.03, M.glass, bx, 0.55, D + 1.5);
  box(0.03, 1.05, 1.5, M.glass, bx - bw / 2, 0.55, D + 0.75);
  box(0.03, 1.05, 1.5, M.glass, bx + bw / 2, 0.55, D + 0.75);
  box(bw, 0.04, 0.05, M.frame, bx, 1.08, D + 1.5);                                 // поручень
  cyl(0.3, 0.03, M.oakV, bx + bw * 0.3, 0.7, D + 0.8);
  cyl(0.025, 0.7, M.dark, bx + bw * 0.3, 0.35, D + 0.8);

  // ---------- мебель ----------
  // модель ставится в «гнездо» (группу) сразу, а грузится асинхронно — анимация сборки уже знает её место.
  // fit — ширина (м), в которую вписать модель; ceil — повесить под потолок (видно в «Прогулке», светит тёплым).
  const ceilingItems = [];
  function model(id, x, z, { rot = 0, y = 0, scale = 1, fit = 0, ceil = false, variant = '' } = {}) {
    const slot = new THREE.Group();
    slot.position.set(x, y, z);
    slot.rotation.y = rot;
    slot.userData.furn = true;
    root.add(slot);
    if (ceil) {
      slot.visible = false;
      ceilingItems.push(slot);
      const lamp = new THREE.PointLight(0xffd6a0, 3.5, 7, 2);
      slot.add(lamp);
      slot.userData.lamp = lamp;
    }
    loadFurniture(id).then((obj) => {
      // в файлах растений лежит несколько вариантов рядом — берём один и ставим в центр гнезда
      if (variant) {
        const keep = obj.children.find((c) => c.name.endsWith('_' + variant)) || obj.children[0];
        obj.clear();
        keep.position.set(0, keep.position.y, 0);
        obj.add(keep);
      }
      const bb = new THREE.Box3().setFromObject(obj), size = bb.getSize(new THREE.Vector3());
      let k = scale;
      if (fit && size.x > fit) k = Math.min(k, fit / size.x);
      obj.scale.multiplyScalar(k);
      if (ceil) {
        slot.position.y = WALL_H - bb.max.y * k;
        slot.userData.lamp.position.y = bb.min.y * k + 0.1;
        obj.traverse((o) => { if (o.isMesh) o.castShadow = false; });
      }
      slot.add(obj);
    }).catch((e) => console.warn('мебель не загрузилась:', id, e));
    return slot;
  }
  // группа «процедурной» мебели: собирается из деталей, при сборке квартиры опускается целиком
  let group = null;
  const begin = (x, z, rot = 0) => {
    group = new THREE.Group();
    group.position.set(x, 0, z);
    group.rotation.y = rot;
    group.userData.furn = true;
    root.add(group);
  };
  const end = () => { group = null; };
  const P = (geo, mat, x, y, z) => put(geo, mat, x, y, z, group || root);
  const B = (w, h, d, mat, x, y, z) => P(new THREE.BoxGeometry(w, h, d), mat, x, y, z);
  const R = (w, h, d, r, mat, x, y, z) => P(new RoundedBoxGeometry(w, h, d, 4, Math.min(r, w / 2 - 0.001, h / 2 - 0.001, d / 2 - 0.001)), mat, x, y, z);
  const C = (r, h, mat, x, y, z, r2 = r) => P(new THREE.CylinderGeometry(r, r2, h, 24), mat, x, y, z);
  // фасад шкафа с щелями между дверцами и ручками; локально: ширина по X, лицом к +Z
  function cabinet(w, h, d, y0, doors, body, handleY) {
    B(w, h, d, body, 0, y0 + h / 2, 0);
    for (let i = 1; i < doors; i++) B(0.004, h - 0.02, 0.004, M.gap, -w / 2 + (w / doors) * i, y0 + h / 2, d / 2 + 0.001);
    for (let i = 0; i < doors; i++) {
      const cx = -w / 2 + (w / doors) * (i + 0.5) + (i % 2 ? -1 : 1) * (w / doors) * 0.38;
      R(0.012, handleY ? 0.012 : 0.16, handleY ? 0.16 : 0.012, 0.005, M.steel, cx, handleY ? y0 + handleY : y0 + h / 2, d / 2 + 0.014)
        .rotation.y = handleY ? Math.PI / 2 : 0;
    }
  }

  // ---- санузел ----
  begin(0.95, 0.45);                                                   // ванна
  R(1.7, 0.56, 0.76, 0.06, M.porcelain, 0, 0.28, 0);
  R(1.56, 0.06, 0.62, 0.03, new THREE.MeshStandardMaterial({ color: 0xbfe0ec, roughness: 0.02, transparent: true, opacity: 0.8 }), 0, 0.5, 0);
  C(0.02, 0.18, M.steel, -0.7, 0.66, -0.3);
  end();
  begin(svc - 0.38, zBath - 0.3, -Math.PI / 2);                        // тумба с раковиной и зеркало
  cabinet(0.6, 0.5, 0.45, 0.35, 2, M.oakV);
  R(0.62, 0.12, 0.47, 0.03, M.porcelain, 0, 0.91, 0);
  C(0.015, 0.2, M.steel, 0, 1.05, -0.17);
  B(0.6, 0.8, 0.02, M.mirror, 0, 1.55, -0.23);
  B(0.64, 0.84, 0.01, M.frame, 0, 1.55, -0.235);
  end();
  begin(0.35, zBath - 0.42, Math.PI / 2);                              // унитаз
  R(0.36, 0.4, 0.5, 0.12, M.porcelain, 0, 0.2, 0.05);
  R(0.38, 0.04, 0.48, 0.1, M.porcelain, 0, 0.42, 0.05);
  R(0.4, 0.38, 0.16, 0.04, M.porcelain, 0, 0.62, -0.24);
  end();

  // ---- холл: шкаф-купе и банкетка ----
  const hz = (zBath + zHall) / 2, hl = Math.min(1.4, zHall - zBath - 0.3);
  begin(0.36, hz - 0.05, Math.PI / 2);
  cabinet(hl, 2.2, 0.6, 0, 2, M.oakV);
  end();
  begin(svc - 0.32, hz + 0.3, -Math.PI / 2);
  R(0.9, 0.12, 0.38, 0.04, M.fabric2, 0, 0.44, 0);
  B(0.86, 0.36, 0.34, M.oakV, 0, 0.19, 0);
  end();

  // ---- кухня: гарнитур вдоль стены, мраморная столешница, техника ----
  const kz0 = zHall + 0.1, kz1 = D - 0.1, kl = kz1 - kz0, kzc = (kz0 + kz1) / 2;
  begin(0.38, kzc, Math.PI / 2);                                       // локально: X — вдоль стены, +Z — в комнату
  const fridgeW = 0.62;
  cabinet(kl - fridgeW, 0.82, 0.6, 0.1, Math.max(2, Math.round((kl - fridgeW) / 0.6)), M.matte, 0.72);
  B(kl - fridgeW, 0.1, 0.56, M.dark, 0, 0.05, -0.02);                 // цоколь
  B(kl - fridgeW + 0.02, 0.04, 0.64, M.marble, 0, 0.94, 0.01);         // столешница
  B(0.56, 0.006, 0.5, M.blackGlass, -(kl - fridgeW) / 2 + 0.5, 0.963, 0); // варочная панель
  B(0.56, 0.5, 0.01, M.blackGlass, -(kl - fridgeW) / 2 + 0.5, 0.55, 0.305); // духовка
  B(0.5, 0.06, 0.42, M.steel, (kl - fridgeW) / 2 - 0.55, 0.93, 0);    // мойка
  C(0.015, 0.3, M.steel, (kl - fridgeW) / 2 - 0.55, 1.1, -0.22);       // смеситель
  B(kl - fridgeW, 0.66, 0.012, M.bathTile, 0, 1.29, -0.3);             // фартук
  // верхние шкафы и вытяжка
  const up = new THREE.Group(); group.add(up); up.position.set(0, 0, -0.15);
  B(kl - fridgeW, 0.7, 0.34, M.matte, 0, 1.97, -0.13);
  for (let i = 1; i < 4; i++) B(0.004, 0.68, 0.004, M.gap, -(kl - fridgeW) / 2 + ((kl - fridgeW) / 4) * i, 1.97, 0.04);
  B(0.6, 0.06, 0.4, M.steel, -(kl - fridgeW) / 2 + 0.5, 1.6, -0.1);    // вытяжка
  R(fridgeW - 0.02, 2.0, 0.64, 0.03, M.steel, (kl - fridgeW) / 2 + fridgeW / 2, 1.0, 0.01); // холодильник
  B(0.012, 0.6, 0.03, M.dark, (kl - fridgeW) / 2 + 0.08, 1.15, 0.34);
  end();
  const kx = svc * 0.62, kz = kzc;
  model('round_wooden_table_01', kx, kz, { scale: 0.72 });                      // круглый стол
  [[-0.6, 0, Math.PI / 2], [0.6, 0, -Math.PI / 2], [0, 0.6, Math.PI]].forEach(([dx, dz, r]) => model('dining_chair_02', kx + dx, kz + dz, { rot: r }));
  model('ceramic_vase_01', kx, kz, { y: 0.73, scale: 0.8 });

  // ---- комнаты: первая — гостиная (если комнат больше одной), остальные — спальни ----
  const living = (x0) => {
    const cx = x0 + rw / 2;
    const big = rw >= 3.4;
    model(big ? 'sofa_03' : 'sofa_02', cx, big ? 0.6 : 0.55, { fit: rw - 1.0 });   // диван у стены, лицом к ТВ
    begin(cx, 1.95);
    R(Math.min(2.2, rw - 0.9), 0.015, 1.7, 0.007, M.rugTex, 0, 0.012, 0);          // ковёр
    end();
    model('modern_coffee_table_01', cx, 1.75, { rot: Math.PI / 2 });            // журнальный стол
    model('ceramic_vase_01', cx + 0.25, 1.75, { y: 0.39, scale: 0.7 });
    const tvW = Math.min(1.9, rw - 0.8);
    model('modern_wooden_cabinet', cx, D * 0.6, { rot: Math.PI, fit: tvW }); // ТВ-тумба
    begin(cx, D * 0.6 - 0.05);
    R(1.3, 0.76, 0.04, 0.01, M.blackGlass, 0, 0.68 * Math.min(1, tvW / 2.44) + 0.43, 0);   // телевизор
    end();
    if (rw >= 2.8) model('modern_arm_chair_01', x0 + 0.65, 1.9, { rot: Math.PI / 2 }); // кресло
    model('anthurium_botany_01', x0 + rw - 0.45, 0.45, { variant: 'b', scale: 1.4 }); // цветок в углу
    model('modern_ceiling_lamp_01', cx, 1.9, { ceil: true });
  };
  const bedroom = (x0, double) => {
    const cx = x0 + rw / 2, bw2 = double ? 1.6 : 1.0;
    begin(cx, 0);
    R(bw2 + 0.1, 0.32, 2.1, 0.04, M.oakV, 0, 0.16, 1.15);                      // основание кровати
    R(bw2, 0.24, 2.0, 0.08, M.linenTex, 0, 0.42, 1.16);                         // матрас
    R(bw2 + 0.06, 0.07, 1.35, 0.035, M.linenTex, 0, 0.56, 1.5).scale.set(1, 1, 1); // одеяло
    R(bw2 + 0.1, 0.05, 0.55, 0.025, M.throwTex, 0, 0.6, 1.88);                  // плед в ногах
    const pillows = double ? [-0.38, 0.38] : [0];
    pillows.forEach((px) => R(0.62, 0.15, 0.38, 0.07, M.linenTex, px, 0.62, 0.38).rotation.x = -0.25);
    R(bw2 + 0.3, 1.1, 0.1, 0.04, M.head, 0, 0.75, 0.1);                         // мягкое изголовье
    end();
    [-1, 1].forEach((s) => model('side_table_01', cx + s * (bw2 / 2 + 0.38), 0.32));   // тумбочки
    model('hanging_picture_frame_01', cx, 0.17, { y: 1.65 });                    // картина над кроватью
    const wl = Math.min(1.8, D * 0.3);
    begin(x0 + rw - 0.38, D * 0.55, -Math.PI / 2);                               // шкаф вдоль стены
    cabinet(wl, 2.3, 0.6, 0, Math.max(2, Math.round(wl / 0.6)), M.matte);
    end();
    model('calathea_orbifolia_01', x0 + 0.4, D - 0.5, { variant: 'a', scale: 1.4 });
    model('modern_ceiling_lamp_01', cx, 1.6, { ceil: true });
  };
  for (let i = 0; i < rooms; i++) {
    const x0 = svc + rw * i;
    if (rooms === 1) { bedroom(x0, true); model('sofa_02', x0 + rw / 2, D - 1.3, { rot: Math.PI, fit: rw - 1.2 }); }
    else if (i === 0) living(x0);
    else bedroom(x0, i === 1);
  }
  root.position.set(0, 0, 0);

  // подписи комнат — HTML поверх канваса
  const labels = [];
  const lab = (text, x, z) => {
    const el = document.createElement('div');
    el.className = 'dh-label';
    el.textContent = text;
    host.appendChild(el);
    labels.push({ el, p: new THREE.Vector3(x, 0.05, z) });
  };
  lab(t('bath'), svc / 2, zBath / 2);
  lab(t('hall'), svc / 2, (zBath + zHall) / 2);
  lab(t('kitchen'), svc / 2, (zHall + D) / 2);
  for (let i = 0; i < rooms; i++) lab(`${t('room')} ${i + 1}`, svc + rw * (i + 0.5), D * 0.5);
  lab(t('balcony'), bx, D + 0.75);

  function resize() {
    const w = host.clientWidth, h = host.clientHeight;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  resize();
  const ro = new ResizeObserver(resize);
  ro.observe(host);

  // на вертикальном экране (телефон) смотрим сбоку: длинная сторона квартиры идёт вдоль экрана,
  // и камера отходит ровно настолько, чтобы квартира поместилась по ширине и высоте
  {
    const aspect = host.clientWidth / Math.max(1, host.clientHeight);
    if (aspect < 0.85) {
      const v = THREE.MathUtils.degToRad(camera.fov), h = 2 * Math.atan(Math.tan(v / 2) * aspect);
      const across = D + 2.4, along = W;            // поперёк экрана — глубина с балконом, вдоль — ширина квартиры
      const dist = Math.max((across / 2 + 0.3) / Math.tan(h / 2), (along / 2) * 0.8 / Math.tan(v / 2));
      const dir = new THREE.Vector3(0.55, 1.5, 0.25).normalize();
      controls.target.set(W / 2, 0.4, D / 2 + 0.6);
      camera.position.copy(controls.target).addScaledVector(dir, dist);
      controls.maxDistance = Math.max(30, dist * 1.4);
    }
  }

  // ---------- «сборка» квартиры на глазах: стены вырастают, мебель опускается на место ----------
  const parts = [];
  root.children.forEach((m) => {
    if (m.userData.furn && !ceilingItems.includes(m)) { parts.push({ m, y: m.position.y, wall: false }); return; }
    if (m.userData.furnPiece) { parts.push({ m, y: m.position.y, wall: false }); return; }
    if (!m.isMesh || (m.geometry.type === 'PlaneGeometry' && !m.material.userData.tile) || m.material === M.balcony) return;
    if (m.geometry.type === 'PlaneGeometry' && (m.material === M.wood || m.material === M.tile)) return;
    const isWall = WALLISH.has(m.material);
    parts.push({ m, y: m.position.y, wall: isWall });
  });
  // стены — по расстоянию от окна (ближние к камере раньше), мебель — по очереди
  let fi = 0;
  parts.forEach((p) => {
    if (p.wall) p.delay = 0.25 + (1 - p.m.position.z / (D + 1.5)) * 0.5;
    else p.delay = 1.0 + Math.min(fi++ * 0.03, 0.9);
  });
  const easeOut = (x) => 1 - Math.pow(1 - x, 3);
  const easeBack = (x) => { const c = 1.6; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  function assemble(time) {
    for (const p of parts) {
      const k = Math.min(1, Math.max(0, (time - p.delay) / (p.wall ? 0.7 : 0.55)));
      if (p.wall) {
        const s = Math.max(0.001, easeOut(k));
        p.m.scale.y = s;
        p.m.position.y = p.y * s;
      } else {
        p.m.visible = k > 0;
        const s = 0.6 + 0.4 * easeBack(k);
        p.m.scale.setScalar(Math.max(0.001, s));
        p.m.position.y = p.y + (1 - easeOut(k)) * 1.6;
      }
    }
  }

  // ---------- камера: заходим со стороны фасада (балкона), затем поднимаемся над квартирой ----------
  const camEnd = camera.position.clone();
  const tgtEnd = controls.target.clone();
  const camStart = new THREE.Vector3(W / 2, 1.6, D + 15);
  const tgtStart = new THREE.Vector3(W / 2, 1.3, D / 2);
  const INTRO = 2.6;
  let introT = 0;
  const t0 = performance.now();   // время, а не кадры: на слабом телефоне анимация не растягивается
  controls.enabled = false;
  labels.forEach((l) => (l.el.style.opacity = 0));
  camera.position.copy(camStart);
  controls.target.copy(tgtStart);
  assemble(0);

  // ---------- прогулка от первого лица ----------
  const ceiling = new THREE.Mesh(new THREE.PlaneGeometry(W, D), new THREE.MeshStandardMaterial({ color: 0xfbfaf8, roughness: 0.95 }));
  ceiling.rotation.x = Math.PI / 2;
  ceiling.position.set(W / 2, WALL_H, D / 2);
  ceiling.receiveShadow = true;
  ceiling.visible = false;
  root.add(ceiling);
  const floors = root.children.filter((m) => m.isMesh && (m.material === M.wood || m.material === M.tile));
  const EYE = 1.6;
  // за окном в «Прогулке» — небо с дымкой у горизонта, а не серый фон
  const bgColor = scene.background;
  const skyTex = (() => {
    const c = document.createElement('canvas'); c.width = 4; c.height = 256;
    const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 256);
    gr.addColorStop(0, '#7fb2e0'); gr.addColorStop(0.45, '#bcd8ef'); gr.addColorStop(0.55, '#e6eef2'); gr.addColorStop(0.6, '#a9b8a0'); gr.addColorStop(1, '#7d8f72');
    g.fillStyle = gr; g.fillRect(0, 0, 4, 256);
    const x = new THREE.CanvasTexture(c); x.colorSpace = THREE.SRGBColorSpace; x.mapping = THREE.EquirectangularReflectionMapping;
    return x;
  })();
  const walk = { on: false, yaw: Math.PI, pitch: -0.05, goal: null, keys: new Set(), down: null, saved: null };
  const ray = new THREE.Raycaster();
  const clampPos = (p) => { p.x = Math.min(W - 0.3, Math.max(0.3, p.x)); p.z = Math.min(D + 1.3, Math.max(0.3, p.z)); return p; };
  function setWalk(on) {
    if (on === walk.on) return;
    walk.on = on;
    introT = INTRO;
    assemble(99);
    ceiling.visible = on;
    ceilingItems.forEach((c) => (c.visible = on));
    scene.background = on ? skyTex : bgColor;
    controls.enabled = !on;
    labels.forEach((l) => (l.el.style.display = on ? 'none' : ''));
    if (on) {
      walk.saved = { pos: camera.position.clone(), tgt: controls.target.clone() };
      // на узком вертикальном экране шире угол по вертикали, иначе по бокам почти ничего не видно
      camera.fov = camera.aspect < 0.85 ? 92 : 70;
            // стоим у ТВ-тумбы в первой комнате и смотрим по диагонали на диван — самый «продающий» ракурс
      camera.position.set(svc + rw - 0.45, EYE, D * 0.6 - 0.55);
      const dx = svc + rw * 0.5 - camera.position.x, dz = 0.8 - camera.position.z;
      walk.yaw = Math.atan2(-dx, -dz); walk.pitch = -0.18; walk.goal = null;
    } else {
      camera.fov = 38;
      camera.position.copy(walk.saved.pos);
      controls.target.copy(walk.saved.tgt);
    }
    camera.updateProjectionMatrix();
  }
  const el = renderer.domElement;
  const onDown = (e) => { if (walk.on) { walk.down = [e.clientX, e.clientY, e.clientX, e.clientY]; el.setPointerCapture(e.pointerId); } };
  const onMove = (e) => {
    if (!walk.on || !walk.down) return;
    walk.yaw += (e.clientX - walk.down[2]) * 0.005;
    walk.pitch = Math.max(-1.1, Math.min(1.1, walk.pitch + (e.clientY - walk.down[3]) * 0.005));
    walk.down[2] = e.clientX; walk.down[3] = e.clientY;
  };
  const onUp = (e) => {
    if (!walk.on || !walk.down) return;
    const moved = Math.hypot(e.clientX - walk.down[0], e.clientY - walk.down[1]);
    walk.down = null;
    if (moved > 6) return;
    // нажатие на пол — идём туда
    const r = el.getBoundingClientRect();
    ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
    const hit = ray.intersectObjects(floors, false)[0];
    if (hit) walk.goal = clampPos(new THREE.Vector3(hit.point.x, EYE, hit.point.z));
  };
  const onKey = (e) => { if (walk.on) { e.type === 'keydown' ? walk.keys.add(e.code) : walk.keys.delete(e.code); } };
  el.addEventListener('pointerdown', onDown);
  el.addEventListener('pointermove', onMove);
  el.addEventListener('pointerup', onUp);
  addEventListener('keydown', onKey);
  addEventListener('keyup', onKey);
  const fwd = new THREE.Vector3(), side = new THREE.Vector3(), look = new THREE.Vector3();

  const clock = new THREE.Clock();
  const v = new THREE.Vector3();
  renderer.setAnimationLoop(() => {
    const dt = Math.min(clock.getDelta(), 0.05);
    if (introT < INTRO && !walk.on) {
      introT = (performance.now() - t0) / 1000;
      const k = Math.min(1, introT / INTRO);
      // первые 40% — подход к фасаду, потом подъём над квартирой
      const e = k < 0.4 ? 0 : easeOut((k - 0.4) / 0.6) ;
      const approach = easeOut(Math.min(1, k / 0.4));
      const near = camStart.clone().lerp(new THREE.Vector3(W / 2, 2.2, D + 7), approach);
      camera.position.lerpVectors(near, camEnd, e);
      controls.target.lerpVectors(tgtStart, tgtEnd, e);
      assemble(introT);
      if (k >= 1) controls.enabled = !walk.on;
      labels.forEach((l) => (l.el.style.opacity = Math.max(0, (k - 0.85) / 0.15)));
    }
    if (walk.on) {
      fwd.set(-Math.sin(walk.yaw), 0, -Math.cos(walk.yaw));
      side.set(-fwd.z, 0, fwd.x);
      const K = walk.keys, sp = 1.8 * dt;
      const mv = new THREE.Vector3();
      if (K.has('KeyW') || K.has('ArrowUp')) mv.add(fwd);
      if (K.has('KeyS') || K.has('ArrowDown')) mv.sub(fwd);
      if (K.has('KeyD') || K.has('ArrowRight')) mv.add(side);
      if (K.has('KeyA') || K.has('ArrowLeft')) mv.sub(side);
      if (mv.lengthSq()) { walk.goal = null; camera.position.addScaledVector(mv.normalize(), sp); clampPos(camera.position); }
      if (walk.goal) {
        const d = walk.goal.clone().sub(camera.position);
        if (d.length() < 0.03) walk.goal = null;
        else camera.position.addScaledVector(d, Math.min(1, dt * 3));
      }
      look.set(
        camera.position.x - Math.sin(walk.yaw) * Math.cos(walk.pitch),
        camera.position.y + Math.sin(walk.pitch),
        camera.position.z - Math.cos(walk.yaw) * Math.cos(walk.pitch));
      camera.lookAt(look);
    } else controls.update();
    renderer.render(scene, camera);
    const w = el.clientWidth, h = el.clientHeight;
    if (!walk.on) for (const l of labels) {
      v.copy(l.p).project(camera);
      l.el.style.transform = `translate(-50%,-50%) translate(${(v.x * 0.5 + 0.5) * w}px, ${(-v.y * 0.5 + 0.5) * h}px)`;
    }
  });

  function close() {
    renderer.setAnimationLoop(null);
    ro.disconnect();
    removeEventListener('keydown', onKey);
    removeEventListener('keyup', onKey);
    labels.forEach((l) => l.el.remove());
    renderer.dispose();
    scene.traverse((o) => { o.geometry?.dispose?.(); });
    el.remove();
  }
  close.walk = setWalk;
  // для проверки, когда вкладка в фоне: поставить анимацию на момент time (сек) и отрисовать кадр
  close.renderNow = (time = 99) => {
    introT = Math.min(time, INTRO);
    const k = introT / INTRO;
    const e = k < 0.4 ? 0 : easeOut((k - 0.4) / 0.6);
    const near = camStart.clone().lerp(new THREE.Vector3(W / 2, 2.2, D + 7), easeOut(Math.min(1, k / 0.4)));
    camera.position.lerpVectors(near, camEnd, e);
    controls.target.lerpVectors(tgtStart, tgtEnd, e);
    assemble(introT);
    if (walk.on) camera.lookAt(camera.position.x - Math.sin(walk.yaw), EYE, camera.position.z - Math.cos(walk.yaw));
    else { camera.lookAt(controls.target); }
    renderer.render(scene, camera);
    return el;
  };
  return close;
}
