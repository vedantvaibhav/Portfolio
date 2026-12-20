// About Vedant: a real 3D head, a scroll-driven camera that orbits it, eyes
// that follow the cursor, and stickers stuck onto the face as you scroll.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { DecalGeometry } from 'three/examples/jsm/geometries/DecalGeometry.js';
import { makeEyeMaterial } from './eye.js';
import { stickerTexture } from './sticker.js';

const DEG = Math.PI / 180;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (t) => t * t * (3 - 2 * t);
const params = new URLSearchParams(location.search);
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

const canvas = document.getElementById('gl');
const root = document.documentElement;

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
} catch (e) {
  document.body.classList.add('no-webgl');
  throw e;
}
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.75;

const camera = new THREE.PerspectiveCamera(30, 1, 0.01, 50);

// soft studio light: warm key from front-left, cool fill, a rim from behind
const key = new THREE.DirectionalLight(0xfff1e2, 2.2); key.position.set(-1.2, 1.6, 2.2); scene.add(key);
const fill = new THREE.DirectionalLight(0xdfe9ff, 0.8); fill.position.set(1.6, 0.4, 1.2); scene.add(fill);
const rim = new THREE.DirectionalLight(0xffffff, 1.2); rim.position.set(0, 1.5, -2.5); scene.add(rim);
scene.add(new THREE.HemisphereLight(0xf4f1ea, 0x6b7a5a, 0.5));

const head = new THREE.Group();
scene.add(head);

const cfg = await (await fetch('assets/head/scene.json')).json();
const gltf = await new GLTFLoader().loadAsync(cfg.model);
const model = gltf.scene;

// normalise: 1 unit tall, standing on y=0, centred, face toward +Z
model.rotation.y = (cfg.facing || 0) * DEG;
model.updateMatrixWorld(true);
let box = new THREE.Box3().setFromObject(model);
const sz = box.getSize(new THREE.Vector3());
const s = 1 / sz.y;
model.scale.setScalar(s);
model.updateMatrixWorld(true);
box = new THREE.Box3().setFromObject(model);
const c = box.getCenter(new THREE.Vector3());
model.position.sub(new THREE.Vector3(c.x, box.min.y, c.z));
head.add(model);
head.updateMatrixWorld(true);

let skin;
model.traverse((o) => {
  if (!o.isMesh) return;
  skin = skin || o;
  const m = o.material;
  m.roughness = cfg.material?.roughness ?? 0.62;
  m.metalness = 0;
  m.envMapIntensity = 0.7;
  if (m.map) m.map.anisotropy = 8;
  if (cfg.material?.tint) m.color = new THREE.Color(cfg.material.tint);
  m.needsUpdate = true;
});

// ---- raycast helpers on the head mesh ----
const ray = new THREE.Raycaster();
function hitFrom(yaw, pitch, y, z = 0) {
  const aim = new THREE.Vector3(0, y, z);
  const dir = new THREE.Vector3(Math.sin(yaw * DEG) * Math.cos(pitch * DEG), Math.sin(pitch * DEG), Math.cos(yaw * DEG) * Math.cos(pitch * DEG));
  ray.set(aim.clone().addScaledVector(dir, 3), dir.clone().negate());
  const h = ray.intersectObject(model, true)[0];
  if (!h) return null;
  const n = h.face.normal.clone().transformDirection(h.object.matrixWorld);
  return { point: h.point, normal: n };
}
function hitFront(x, y) {
  ray.set(new THREE.Vector3(x, y, 3), new THREE.Vector3(0, 0, -1));
  const h = ray.intersectObject(model, true)[0];
  return h ? { point: h.point, normal: h.face.normal.clone().transformDirection(h.object.matrixWorld) } : null;
}

// ---- eyes ----
const eyes = [];
const eyeMat = makeEyeMaterial(cfg.eyes.iris || {});
// Either explicit eyeball spheres (fitted to the mesh by tools/prep_head.py)
// or a symmetric pair placed by raycasting the face.
const eyeSpecs = cfg.eyes.spheres || [-1, 1].map((side) => {
  const e = cfg.eyes;
  const h = hitFront(side * e.x, e.y);
  return { c: [side * e.x, e.y, (h ? h.point.z : 0.25) - e.radius * (e.inset ?? 0.45)], r: e.radius };
});
for (const spec of eyeSpecs) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(spec.r * (cfg.eyes.scale ?? 1), 48, 32), eyeMat);
  m.position.fromArray(spec.c);
  head.add(m);
  eyes.push(m);
}

// ---- teeth: a curved row behind the mouth so gaps in the mesh read as clenched teeth ----
if (cfg.teeth) {
  const t = cfg.teeth;
  const geo = new THREE.CylinderGeometry(1, 0.96, t.h, 64, 1, true, -t.arc / 2, t.arc);
  // faint seams between teeth, darker toward the back of the arc
  const tc = document.createElement('canvas'); tc.width = 1024; tc.height = 64;
  const tx = tc.getContext('2d');
  const grad = tx.createLinearGradient(0, 0, 1024, 0);
  grad.addColorStop(0, '#9a8f84'); grad.addColorStop(0.3, '#f4efe6'); grad.addColorStop(0.7, '#f4efe6'); grad.addColorStop(1, '#9a8f84');
  tx.fillStyle = grad; tx.fillRect(0, 0, 1024, 64);
  const n = t.teethCount || 16;
  for (let i = 1; i < n; i++) {
    const x = (i / n) * 1024;
    const g2 = tx.createLinearGradient(x - 6, 0, x + 6, 0);
    g2.addColorStop(0, 'rgba(150,130,115,0)'); g2.addColorStop(0.5, 'rgba(150,130,115,.28)'); g2.addColorStop(1, 'rgba(150,130,115,0)');
    tx.fillStyle = g2; tx.fillRect(x - 6, 0, 12, 64);
  }
  const ttex = new THREE.CanvasTexture(tc); ttex.colorSpace = THREE.SRGBColorSpace;
  const mat = new THREE.MeshStandardMaterial({ map: ttex, roughness: 0.35 });
  const teeth = new THREE.Mesh(geo, mat);
  teeth.position.fromArray(t.c);
  teeth.scale.set(t.sx, 1, t.sz);
  teeth.name = 'teeth';
  head.add(teeth);
}

// ---- stickers (placeholders until real art) ----
const stickers = (cfg.stickers || []).map((st, i) => {
  const h = hitFrom(st.yaw, st.pitch, st.y, st.z || 0);
  if (!h) return null;
  const helper = new THREE.Object3D();
  helper.position.copy(h.point);
  helper.lookAt(h.point.clone().add(h.normal));
  helper.rotateZ((st.rot || 0) * DEG);
  const geo = new DecalGeometry(skin, h.point, helper.rotation, new THREE.Vector3(st.w, st.h, st.w));
  const mat = new THREE.MeshStandardMaterial({
    map: stickerTexture(st.label || `sticker ${i + 1}`, st.hue ?? i * 70),
    transparent: true, opacity: 0, roughness: 0.45, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -4,
  });
  const mesh = new THREE.Mesh(geo, mat);
  head.add(mesh);
  return { mesh, point: h.point.clone(), normal: h.normal.clone(), on: 0 };
});

// ---- camera shots ----
// yaw/pitch in degrees around the target, dist from target, sx/sy = where the
// subject sits on screen (fraction of width/height, + moves it left/up).
function shotParams(name) {
  const sh = { ...cfg.shots[name] };
  if (sh.sticker !== undefined && stickers[sh.sticker]) {
    sh.target = stickers[sh.sticker].point.toArray();
  }
  if (innerWidth < 760) { sh.dist *= sh.mobileDist || (sh.sticker !== undefined ? 1.8 : 1.3); sh.sx = 0; sh.sy = (sh.sy || 0) + (sh.mobileSy ?? 0.12); }
  return { yaw: sh.yaw, pitch: sh.pitch, dist: sh.dist, fov: sh.fov || 30, sx: sh.sx || 0, sy: sh.sy || 0,
    tx: sh.target[0], ty: sh.target[1], tz: sh.target[2], fade: sh.fade || 0, works: sh.works || 0 };
}
const KEYS = ['yaw', 'pitch', 'dist', 'fov', 'sx', 'sy', 'tx', 'ty', 'tz', 'fade', 'works'];
const shotEls = [...document.querySelectorAll('[data-shot]')];
let anchors = [];
function measure() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  anchors = shotEls.map((el) => {
    const r = el.getBoundingClientRect();
    const isHero = el.dataset.shot === 'hero';
    return { y: isHero ? 0 : r.top + scrollY + r.height / 2 - h / 2, p: shotParams(el.dataset.shot) };
  });
}
function target(y) {
  if (y <= anchors[0].y) return { ...anchors[0].p };
  for (let i = 0; i < anchors.length - 1; i++) {
    const a = anchors[i], b = anchors[i + 1];
    if (y < b.y) {
      const t = smooth(clamp(((y - a.y) / (b.y - a.y) - 0.15) / 0.7, 0, 1));
      const o = {};
      for (const k of KEYS) o[k] = lerp(a.p[k], b.p[k], t);
      return o;
    }
  }
  return { ...anchors[anchors.length - 1].p };
}

// ---- pointer ----
const pointer = { x: 0, y: 0, last: -1e9 };
addEventListener('pointermove', (e) => {
  pointer.x = (e.clientX / innerWidth) * 2 - 1;
  pointer.y = -(e.clientY / innerHeight) * 2 + 1;
  pointer.last = performance.now();
}, { passive: true });

const entries = [...document.querySelectorAll('.entry')];
let cam = null;
let look = new THREE.Vector2();
let activeEntry = -2;
const tmp = new THREE.Vector3();
const lookPoint = new THREE.Vector3();
const camRight = new THREE.Vector3();
const camUp = new THREE.Vector3();

const capture = params.has('capture');
function frame(t) {
  if (!capture) requestAnimationFrame(frame);
  const tc = target(scrollY);
  if (!cam || reduced) cam = { ...tc };
  else for (const k of KEYS) cam[k] = lerp(cam[k], tc[k], 0.1);

  // pointer (idle wander after 5s)
  const idle = t - pointer.last > 5000;
  const px = idle ? Math.sin(t / 3200) * 0.5 : pointer.x;
  const py = idle ? Math.sin(t / 4100 + 1) * 0.3 : pointer.y;
  look.x = lerp(look.x, px, 0.06);
  look.y = lerp(look.y, py, 0.06);

  const yaw = (cam.yaw + (reduced ? 0 : look.x * 4)) * DEG;
  const pitch = (cam.pitch + (reduced ? 0 : look.y * 2.5)) * DEG;
  const tgt = new THREE.Vector3(cam.tx, cam.ty, cam.tz);
  camera.position.set(
    tgt.x + Math.sin(yaw) * Math.cos(pitch) * cam.dist,
    tgt.y + Math.sin(pitch) * cam.dist,
    tgt.z + Math.cos(yaw) * Math.cos(pitch) * cam.dist,
  );
  camera.lookAt(tgt);
  camera.fov = cam.fov;
  const W = innerWidth, H = innerHeight;
  camera.setViewOffset(W, H, cam.sx * W, -cam.sy * H, W, H);
  camera.updateProjectionMatrix();

  // a little breathing
  head.position.y = reduced ? 0 : Math.sin(t / 1600) * 0.003;

  // eyes: look at the viewer, swung toward the cursor (centre = eye contact)
  const reach = cam.dist * (cfg.eyes.reach ?? 0.55);
  camRight.setFromMatrixColumn(camera.matrixWorld, 0);
  camUp.setFromMatrixColumn(camera.matrixWorld, 1);
  lookPoint.copy(camera.position)
    .addScaledVector(camRight, px * reach * camera.aspect)
    .addScaledVector(camUp, py * reach * (py < 0 ? 0.4 : 0.75) + (cfg.eyes.lift ?? 0) * cam.dist);
  const facing = Math.cos(cam.yaw * DEG) > -0.15;
  for (const e of eyes) {
    e.visible = facing;
    e.getWorldPosition(tmp);
    const d = lookPoint.clone().sub(tmp).normalize();
    // keep the gaze within a cone in front of the face
    const fwd = new THREE.Vector3(0, 0, 1);
    const ang = d.angleTo(fwd);
    const max = (cfg.eyes.maxAngle ?? 32) * DEG;
    if (ang > max) d.lerp(fwd, 1 - max / ang).normalize();
    const goal = tmp.clone().add(d);
    const q0 = e.quaternion.clone();
    e.lookAt(goal);
    const q1 = e.quaternion.clone();
    e.quaternion.copy(q0).slerp(q1, 0.25);
  }

  // résumé state: which entry is in focus; its sticker (and earlier ones) on
  let idx = -1;
  entries.forEach((el, i) => {
    const r = el.getBoundingClientRect();
    if (r.top < H * 0.62 && r.bottom > H * 0.38) idx = i;
  });
  if (idx !== activeEntry) {
    activeEntry = idx;
    entries.forEach((el, i) => el.classList.toggle('active', i === idx));
    document.body.classList.toggle('in-resume', idx >= 0);
  }
  const worksY = anchors.find((a) => a.p.works)?.y ?? 1e9;
  const past = scrollY > worksY - H;
  stickers.forEach((st, i) => {
    if (!st) return;
    const want = (i <= idx || past) ? 1 : 0;
    st.on = lerp(st.on, want, 0.12);
    st.mesh.material.opacity = st.on;
    st.mesh.visible = st.on > 0.01;
  });

  root.style.setProperty('--works-in', cam.works.toFixed(3));
  canvas.style.opacity = (1 - cam.fade).toFixed(3);
  renderer.render(scene, camera);
}

measure();
addEventListener('resize', measure);
addEventListener('load', measure);
document.body.classList.add('ready');
requestAnimationFrame(frame);
if (params.has('debug') || capture) Object.assign(window, { THREE, scene, camera, head, model, eyes, stickers, cfg, pointer, frame, measure });
