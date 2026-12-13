import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { STEPS, PART_INFO } from "./story.js";
import { COMPONENTS, DRILL } from "./components.js";
import { SUBCOMPONENTS } from "./subcomponents.js";
// cameras tuned in Blender (blender/cameras_export.py) override story.js when present
const TUNED = Object.values(import.meta.glob("./cameras.json", { eager: true, import: "default" }))[0] || [];
const camOf = (i) => (TUNED[i] && TUNED[i].title === STEPS[i].title ? TUNED[i] : STEPS[i]);

// ------------------------------------------------------------------ levels: pc › component › sub-component
const DEFS = { ...COMPONENTS, ...SUBCOMPONENTS };
const parentOf = (k) => (k === "pc" ? null : SUBCOMPONENTS[k]?.parent ?? "pc");
const chainOf = (k) => { const c = []; for (let x = k; x; x = parentOf(x)) c.unshift(x); return c; };
const nameOf = (k) => (k === "pc" ? "Ordenador" : DEFS[k].name);
const hashOf = (k) => (k === "pc" ? "#/" : "#/" + k);
const levelOf = (k) => chainOf(k).length - 1; // 0 pc, 1 component, 2 sub-component
// which story opens when this part of this exhibit is clicked
// a part can hold several insides (the PSU's PFC block: capacitor, choke, bridge): the clicked mesh picks one
const childrenOf = (exKey, partId) =>
  Object.keys(SUBCOMPONENTS).filter((k) => SUBCOMPONENTS[k].parent === exKey && SUBCOMPONENTS[k].parts.includes(partId));
function childOf(exKey, partId, meshName) {
  if (exKey === "pc") return DRILL[partId] || null;
  const c = childrenOf(exKey, partId);
  return (meshName && c.find((k) => SUBCOMPONENTS[k].anchor && new RegExp(SUBCOMPONENTS[k].anchor).test(meshName))) || c[0] || null;
}
const partsOf = (k) => SUBCOMPONENTS[k]?.parts ?? Object.keys(DRILL).filter((p) => DRILL[p] === k);
// two kinds of child: "the same thing, bigger" (a CPU in the PC, a chip on the GPU) and a microscope view
// of the material (a transistor in the silicon). The first kind is drawn in its parent with its own model.
const isMicro = (k) => (levelOf(k) >= 3 || !!DEFS[k].micro) && !DEFS[k].same;
const sameKids = (k) => (k === "pc" ? Object.keys(COMPONENTS)
  : Object.keys(SUBCOMPONENTS).filter((c) => SUBCOMPONENTS[c].parent === k && !isMicro(c)));
const meshName = (m) => m?.userData.hostName ?? m?.name;
const NEAR = [0.01, 0.002, 0.0005, 0.0003], FAR = [20, 10, 5, 3]; // per level: pc, component, inside, microscopic (and deeper)
const lvl = (k) => Math.min(levelOf(k), NEAR.length - 1);

const clamp01 = (x) => Math.min(1, Math.max(0, x));
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2); // easeInOutCubic
const smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };

// ------------------------------------------------------------------ scene
const canvas = document.getElementById("scene");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setClearColor(0x000000, 0);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.85;

const camera = new THREE.PerspectiveCamera(32, 1, 0.002, 20);

// lights live in a rig so that, during the PC → component morph, the lighting can
// follow the reference frame and nothing "jumps" when the frame is swapped
const rig = new THREE.Group();
scene.add(rig);
const key = new THREE.DirectionalLight(0xffffff, 2.4);
key.position.set(1.2, 2.0, 1.4);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -1, right: 1, top: 1, bottom: -1, near: 0.1, far: 6 });
key.shadow.bias = -0.0004;
rig.add(key, key.target);
const rim = new THREE.DirectionalLight(0x9cc0ff, 1.3);
rim.position.set(-1.5, 0.8, -1.2);
rig.add(rim);
rig.add(new THREE.HemisphereLight(0xffffff, 0xd9e1ec, 0.9));
function setRig(q) {
  rig.quaternion.copy(q);
  scene.environmentRotation.setFromQuaternion(q);
}

// soft floor: contact shadow + a faint blue halo
const floor = new THREE.Mesh(
  new THREE.CircleGeometry(2.4, 64).rotateX(-Math.PI / 2),
  new THREE.ShadowMaterial({ color: 0x1b2a44, opacity: 0.16, transparent: true })
);
floor.receiveShadow = true;
scene.add(floor);
const glow = new THREE.Mesh(
  new THREE.CircleGeometry(0.9, 64).rotateX(-Math.PI / 2),
  new THREE.MeshBasicMaterial({ map: radialTexture(), transparent: true, depthWrite: false, opacity: 0.7 })
);
scene.add(glow);
const FLOOR_OP = 0.16, GLOW_OP = 0.7;
function setFloor(y, size) {
  floor.position.y = y;
  glow.position.y = y + 0.0001;
  glow.scale.setScalar(size);
  floor.scale.setScalar(Math.max(1, size));
}
function radialTexture() {
  const c = document.createElement("canvas");
  c.width = c.height = 256;
  const g = c.getContext("2d");
  const grd = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  grd.addColorStop(0, "rgba(47,107,255,0.22)");
  grd.addColorStop(0.5, "rgba(47,107,255,0.05)");
  grd.addColorStop(1, "rgba(47,107,255,0)");
  g.fillStyle = grd;
  g.fillRect(0, 0, 256, 256);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// ------------------------------------------------------------------ airflow particles (PC view)
const AIR_N = 500;
const airGeo = new THREE.BufferGeometry();
const airPos = new Float32Array(AIR_N * 3);
const airSpeed = new Float32Array(AIR_N);
function resetAir(i, randomZ) {
  airPos[i * 3] = (Math.random() - 0.5) * 0.17;
  airPos[i * 3 + 1] = 0.1 + Math.random() * 0.34;
  airPos[i * 3 + 2] = randomZ ? (Math.random() - 0.5) * 0.44 : 0.21;
  airSpeed[i] = 0.12 + Math.random() * 0.1;
}
for (let i = 0; i < AIR_N; i++) resetAir(i, true);
airGeo.setAttribute("position", new THREE.BufferAttribute(airPos, 3));
const airMat = new THREE.PointsMaterial({ color: 0x2f6bff, size: 0.004, transparent: true, opacity: 0, depthWrite: false });
const air = new THREE.Points(airGeo, airMat);
scene.add(air);

// ------------------------------------------------------------------ exhibits (the PC, or one component)
// models are Draco-compressed at export (blender/gears_lib.py write_glb); decoder lives in public/draco
// "/" locally, "/gears/" on GitHub Pages (vite.config.js `base`)
const BASE = import.meta.env.BASE_URL;
const loader = new GLTFLoader().setDRACOLoader(new DRACOLoader().setDecoderPath(BASE + "draco/"));
const BLUE = new THREE.Color(0x2f6bff);
const exhibits = {};
const pending = {};
let active = null;

function setupExhibit(key, gltf, steps) {
  const root = gltf.scene;
  const ex = { key, root, steps, parts: {}, rotors: [], pickables: [], cams: [], standins: new Map() };
  root.traverse((o) => {
    if (o.name.startsWith("PART_")) {
      const id = o.name.slice(5);
      ex.parts[id] = {
        id, obj: o, base: o.position.clone(), explode: new THREE.Vector3(...(o.userData.explode || [0, 0, 0])),
        label: o.userData.label || id, mats: [], meshes: [], t: 0, hl: 0, fade: 1, shadow: true,
      };
    }
    if (o.userData.spin) ex.rotors.push(o);
  });
  for (const p of Object.values(ex.parts)) {
    p.obj.traverse((m) => {
      if (!m.isMesh) return;
      m.castShadow = true;
      m.receiveShadow = true;
      m.userData.partId = p.id;
      let mat = m.material.clone();
      mat.userData.srcId = m.material.uuid;
      if (mat.name === "glass") {
        mat = new THREE.MeshPhysicalMaterial({
          color: 0xa9c4dc, roughness: 0.04, metalness: 0, transparent: true, opacity: 0.14,
          depthWrite: false, envMapIntensity: 1.5, clearcoat: 1, side: THREE.DoubleSide,
        });
        m.castShadow = false;
        p.glass = mat;
      }
      mat.userData.baseEmissive = mat.emissive.clone();
      mat.userData.baseIntensity = mat.emissiveIntensity;
      mat.userData.baseOpacity = mat.opacity;
      mat.userData.baseTransparent = mat.transparent;
      // fades use dithered alpha: the part keeps writing depth, so a half-faded lid never shows the chips
      // under it, and switching opacity never recompiles a shader (opacity 1 renders fully solid)
      if (!mat.transparent) mat.alphaHash = true;
      m.material = mat;
      p.mats.push(mat);
      p.meshes.push(m);
      ex.pickables.push(m);
    });
  }
  return ex;
}

// fade a whole part (0 = gone, 1 = solid); used by the morph transition
function setFade(p, a) {
  if (a === p.fade) return;
  p.fade = a;
  for (const m of p.mats) {
    if (m === p.glass) continue;
    m.opacity = m.userData.baseOpacity * a;
    if (m.userData.baseTransparent) m.depthWrite = a > 0.6;
  }
  const sh = a > 0.5;
  if (sh !== p.shadow) {
    p.shadow = sh;
    for (const m of p.meshes) if (m.material !== p.glass) m.castShadow = sh;
  }
  p.obj.visible = a > 0.003;
}

function setExplode(ex, explode) {
  for (const p of Object.values(ex.parts)) {
    const t = explode[p.id] ?? explode["*"] ?? 0;
    p.obj.position.copy(p.base).addScaledVector(p.explode, t);
  }
  ex.root.updateMatrixWorld(true);
}
function applyT(ex) {
  for (const p of Object.values(ex.parts)) p.obj.position.copy(p.base).addScaledVector(p.explode, p.t);
  ex.root.updateMatrixWorld(true);
}

function boxOf(objs) {
  const b = new THREE.Box3();
  objs.forEach((o) => { o.updateMatrixWorld(true); b.expandByObject(o); });
  return b;
}

// Frame each component step automatically from its focus parts.
function autoCams(ex, def) {
  const aspect = innerWidth / innerHeight;
  const vfov = THREE.MathUtils.degToRad(camera.fov);
  const wide = innerWidth > 720;
  // usable share of the viewport: on desktop the text lives on the left
  const hfov = 2 * Math.atan(Math.tan(vfov / 2) * aspect * (wide ? 0.62 : 0.95));
  const fit = Math.min(wide ? vfov : vfov * 0.62, hfov);
  ex.cams = ex.steps.map((s) => {
    setExplode(ex, s.explode || {});
    const all = boxOf([ex.root]).getBoundingSphere(new THREE.Sphere());
    const focus = s.focus?.length ? boxOf(s.focus.map((id) => ex.parts[id].obj)).getBoundingSphere(new THREE.Sphere()) : all;
    const r = Math.max(focus.radius, all.radius * 0.6); // keep context around the focus
    const dist = (r / Math.sin(fit / 2)) * (s.zoom ?? 1) * (def.zoom ?? 1);
    const dir = new THREE.Vector3(...(s.view ?? def.view)).normalize();
    return { cam: focus.center.clone().addScaledVector(dir, dist).toArray(), target: focus.center.toArray() };
  });
  applyT(ex);
}

// compile every shader of an exhibit before it is first shown (parked far away, out of the frustum)
async function warmUp(ex) {
  if (ex.key === "pc") { ex.root.visible = false; return; }
  ex.root.position.set(1e4, 1e4, 1e4);
  ex.root.visible = true;
  try { await renderer.compileAsync(ex.root, camera, scene); } catch (e) { /* older drivers: compile lazily */ }
  ex.root.visible = false;
  ex.root.position.copy(ex.basePos);
  ex.root.updateMatrixWorld(true);
}

function getExhibit(key, onProgress) {
  if (exhibits[key]) return Promise.resolve(exhibits[key]);
  if (pending[key]) return pending[key];
  const url = DEFS[key]?.model ? `${BASE}models/${DEFS[key].model}.glb` // shared models (deep_*.glb)
    : key === "pc" ? `${BASE}models/pc.glb`
    : SUBCOMPONENTS[key] ? `${BASE}models/sub_${key.replaceAll("/", "_")}.glb` : `${BASE}models/comp_${key}.glb`;
  pending[key] = new Promise((res, rej) => loader.load(url, res, onProgress, rej)).then(async (gltf) => {
    loaded.add(key);
    showLoadPct();
    const ex = setupExhibit(key, gltf, key === "pc" ? STEPS : DEFS[key].steps);
    // every piece that opens into "the same thing, bigger" is drawn with that thing's own model,
    // so nothing changes shape when it is opened
    const kids = sameKids(key);
    const kidEx = await Promise.all(kids.map((k) => getExhibit(k)));
    kidEx.forEach((c) => installStandins(ex, c));
    if (key === "pc") {
      ex.cams = STEPS.map((_, i) => camOf(i));
      ex.floorY = -0.0145;
      ex.floorSize = 1;
    } else {
      // lift the component so that even fully exploded it stays above the floor
      setExplode(ex, { "*": 1 });
      const exploded = boxOf([ex.root]);
      setExplode(ex, {});
      const assembled = boxOf([ex.root]);
      const size = exploded.getSize(new THREE.Vector3()).length();
      ex.root.position.y = -Math.min(exploded.min.y, assembled.min.y) + Math.min(0.004, size * 0.03);
      ex.root.updateMatrixWorld(true);
      ex.floorY = 0;
      ex.floorSize = Math.max(0.03, exploded.getSize(new THREE.Vector3()).length());
      autoCams(ex, DEFS[key]);
    }
    ex.basePos = ex.root.position.clone();
    scene.add(ex.root);
    // registered only once warm: a second caller must wait for the same promise
    return warmUp(ex).then(() => (exhibits[key] = ex));
  });
  return pending[key];
}

// ------------------------------------------------------------------ stand-ins: a child's model drawn inside its parent
// first load: the PC needs every "same thing" model below it (its pieces are those models)
const loaded = new Set();
const LOAD_TOTAL = 1 + Object.keys(DEFS).filter((k) => !isMicro(k)).length;
let pcFrac = 0;
function showLoadPct() {
  if (loaderEl.classList.contains("done")) return;
  const pct = Math.round(100 * Math.min(1, (loaded.size + (loaded.has("pc") ? 0 : pcFrac)) / LOAD_TOTAL));
  document.getElementById("loader-pct").textContent = pct + "%";
}

const shownIn = (o, root) => { for (let x = o; x && x !== root; x = x.parent) if (!x.visible) return false; return true; };
function cloneMat(src) {
  const c = src.clone();
  const u = src.userData;
  c.userData = { ...u, baseEmissive: u.baseEmissive.clone() };
  c.opacity = u.baseOpacity;
  c.emissive.copy(u.baseEmissive);
  c.emissiveIntensity = u.baseIntensity;
  return c;
}
// the child's visible geometry (or just its `match` parts), at rest, in the child's root frame,
// merged per source material: a stand-in costs a handful of draw calls however detailed it is
function standinParts(C) {
  if (C.standin) return C.standin;
  const match = DEFS[C.key]?.match;
  setExplode(C, {});
  const inv = C.root.matrixWorld.clone().invert();
  const groups = new Map(), loose = [], rotors = [];
  const rotorOf = (o) => { for (let x = o; x && x !== C.root; x = x.parent) if (x.userData.spin) return x; return null; };
  for (const r of match ? match.map((id) => C.parts[id].obj) : [C.root]) r.traverse((m) => {
    if (!m.isMesh || !shownIn(m, C.root) || m.material === C.parts[m.userData.partId]?.glass) return;
    const rot = rotorOf(m);
    if (rot) { if (!rotors.some((x) => x.src === rot)) rotors.push({ src: rot, rel: inv.clone().multiply(rot.matrixWorld) }); return; }
    const rel = inv.clone().multiply(m.matrixWorld);
    if (rel.determinant() < 0) return loose.push({ m, rel }); // mirrored: keep as is (baking would turn it inside out)
    const g = m.geometry;
    const sig = m.material.userData.srcId + "|" + Object.keys(g.attributes).sort().join() + "|" + !!g.index;
    if (!groups.has(sig)) groups.set(sig, { mat: m.material, geos: [] });
    groups.get(sig).geos.push(g.clone().applyMatrix4(rel));
  });
  const merged = [];
  for (const { mat, geos } of groups.values()) {
    const geo = geos.length > 1 ? mergeGeometries(geos, false) : geos[0];
    if (geo) merged.push({ geo, mat });
    else for (const g of geos) merged.push({ geo: g, mat });
  }
  applyT(C);
  return (C.standin = { merged, loose, rotors });
}

// where the child sits on its parent's piece: rotation among the 24 axis-aligned ones and a uniform
// scale fitted on the footprint (pins, legs or balls under the child may stick out below it)
function fitStandin(host, C) {
  const pb = boxOf([host]);
  const match = DEFS[C.key]?.match;
  const cb = boxOf(match ? match.map((id) => C.parts[id].obj) : [C.root]);
  const ps = pb.getSize(new THREE.Vector3()), cs = cb.getSize(new THREE.Vector3());
  const pc = pb.getCenter(new THREE.Vector3()), cc = cb.getCenter(new THREE.Vector3());
  const turn = DEFS[C.key]?.turn;
  const cands = turn ? [new THREE.Quaternion().setFromEuler(new THREE.Euler(...turn.map((t) => (t * Math.PI) / 2)))] : AXES;
  let best = null;
  for (const q of cands) {
    const r = ps.clone().applyQuaternion(q);
    const rs = [Math.abs(r.x), Math.abs(r.y), Math.abs(r.z)].map((v) => Math.max(v, 1e-6));
    const lr = [cs.x, cs.y, cs.z].map((v, i) => Math.log(Math.max(v, 1e-6) / rs[i]));
    const ax = [0, 1, 2].sort((a, b) => rs[b] - rs[a]);
    const ls = (lr[ax[0]] + lr[ax[1]]) / 2;
    const err = Math.abs(lr[ax[0]] - ls) + Math.abs(lr[ax[1]] - ls) + 0.35 * Math.abs(lr[ax[2]] - ls)
      + 0.08 * 2 * Math.acos(Math.min(1, Math.abs(q.w)));
    if (!best || err < best.err) best = { q, s: Math.exp(ls), err };
  }
  const pos = cc.clone().sub(pc.clone().multiplyScalar(best.s).applyQuaternion(best.q));
  return new THREE.Matrix4().compose(pos, best.q, new THREE.Vector3(best.s, best.s, best.s));
}

function installStandins(ex, C) {
  const d = DEFS[C.key];
  const re = d.anchor && new RegExp(d.anchor);
  const st = standinParts(C);
  ex.root.updateMatrixWorld(true);
  for (const id of partsOf(C.key)) {
    const p = ex.parts[id];
    if (!p) continue;
    for (const host of re ? p.meshes.filter((m) => re.test(m.name)) : [p.obj]) {
      if (ex.standins.has(host)) continue;
      const M = fitStandin(host, C);
      const S = new THREE.Group();
      S.name = "STANDIN_" + C.key;
      const mats = new Map();
      const matOf = (src) => { if (!mats.has(src)) mats.set(src, cloneMat(src)); return mats.get(src); };
      const add = (o, rel) => { rel.decompose(o.position, o.quaternion, o.scale); S.add(o); };
      for (const { geo, mat } of st.merged) S.add(new THREE.Mesh(geo, matOf(mat)));
      for (const { m, rel } of st.loose) add(new THREE.Mesh(m.geometry, matOf(m.material)), rel);
      S.userData.rotors = [];
      for (const { src, rel } of st.rotors) {
        const r = src.clone(true);
        r.traverse((m) => { if (m.isMesh) m.material = matOf(m.material); });
        add(r, rel);
        ex.rotors.push(r);
        S.userData.rotors.push([r, src]);
      }
      // the stand-in hangs where the host hangs, so it follows the parent's explode
      const attach = host === p.obj ? p.obj : host.parent;
      const world = M.clone().invert().multiply(C.root.matrixWorld);
      attach.matrixWorld.clone().invert().multiply(world).decompose(S.position, S.quaternion, S.scale);
      host.traverse((m) => {
        if (!m.isMesh) return;
        m.visible = false;
        const i = ex.pickables.indexOf(m);
        if (i >= 0) ex.pickables.splice(i, 1);
      });
      attach.add(S);
      S.traverse((m) => {
        if (!m.isMesh) return;
        m.castShadow = m.receiveShadow = true;
        m.userData.partId = p.id;
        m.userData.hostName = host.name;
        p.meshes.push(m);
        if (!p.mats.includes(m.material)) p.mats.push(m.material);
        ex.pickables.push(m);
      });
      S.updateMatrixWorld(true);
      ex.standins.set(host, { S, key: C.key });
    }
  }
}

// ------------------------------------------------------------------ captions: text on the background + leader line
const story = document.getElementById("story");
const rail = document.getElementById("rail");
const leader = document.getElementById("leader");
const leaderLine = leader.querySelector("line");
const leaderDot = leader.querySelector(".dot");
const leaderEnd = leader.querySelector(".end");
let sections = [];
let railBtns = [];

function renderStory(ex) {
  story.innerHTML = "";
  rail.innerHTML = "";
  ex.steps.forEach((s, i) => {
    const sec = document.createElement("section");
    sec.className = "step" + (ex.key === "pc" && i === 0 ? " hero" : "");
    sec.innerHTML = s.html;
    // a step that focuses a part with its own inside story gets a way in
    const inner = ex.key === "pc" ? [] : (s.focus || []).flatMap((id) => childrenOf(ex.key, id).map((k) => [id, k]));
    if (inner.length) {
      const btns = inner.map(([id, k]) => `<button class="drill" data-drill="${id}" data-child="${k}">${
        inner.length > 1 ? nameOf(k) : `Ver por dentro: ${nameOf(k).toLowerCase()}`} →</button>`).join("");
      sec.querySelector(".card")?.insertAdjacentHTML("beforeend",
        `<div class="drills">${inner.length > 1 ? `<span>Ver por dentro</span>` : ""}${btns}</div>`);
    }
    story.appendChild(sec);
    const b = document.createElement("button");
    b.innerHTML = `<span>${s.title}</span><i></i>`;
    b.onclick = () => goStep(i);
    rail.appendChild(b);
  });
  sections = [...story.children];
  railBtns = [...rail.children];
  story.querySelectorAll("[data-back]").forEach((b) => (b.onclick = goBack));
  story.querySelectorAll("[data-drill]").forEach((b) => (b.onclick = () => openChild(b.dataset.drill, null, b.dataset.child)));
  story.querySelectorAll("[data-goto]").forEach((b) => (b.onclick = () => goStep(+b.dataset.goto)));
  shown = -1;
}

// ------------------------------------------------------------------ steps: one gesture = one step
let step = 0;          // target step
let progress = 0;      // displayed (fractional) step
let tween = null;      // { from, to, t0, dur }
let shown = -1;        // caption currently on screen
let grow = 0;          // leader line length 0..1
let busy = false;      // morph in progress: input is ignored

function goStep(i) {
  if (busy || !active) return;
  i = THREE.MathUtils.clamp(i, 0, active.steps.length - 1);
  if (i === step) return;
  step = i;
  const dist = Math.abs(i - progress);
  tween = { from: progress, to: i, t0: performance.now(), dur: Math.min(1900, 950 + (dist - 1) * 260) };
  railBtns.forEach((b, k) => b.classList.toggle("active", k === i));
}
function jumpTo(i) {
  step = i;
  progress = i;
  tween = null;
  railBtns.forEach((b, k) => b.classList.toggle("active", k === i));
}

let wheelAcc = 0, lastWheel = 0, wheelUsed = false, lockUntil = 0;
addEventListener("wheel", (e) => {
  e.preventDefault();
  const now = performance.now();
  if (now - lastWheel > 200) { wheelAcc = 0; wheelUsed = false; } // a new gesture starts after a pause
  lastWheel = now;
  if (wheelUsed || now < lockUntil) return;
  const dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
  wheelAcc += dy;
  if (Math.abs(wheelAcc) > 24) {
    wheelUsed = true;
    lockUntil = now + 450;
    goStep(step + Math.sign(wheelAcc));
  }
}, { passive: false });

let touch0 = null;
addEventListener("touchstart", (e) => {
  const t = e.touches[0];
  touch0 = e.touches.length === 1 ? { x: t.clientX, y: t.clientY } : null;
}, { passive: true });
addEventListener("touchend", (e) => {
  if (!touch0) return;
  const t = e.changedTouches[0];
  const dx = t.clientX - touch0.x, dy = t.clientY - touch0.y;
  touch0 = null;
  if (Math.abs(dy) > 40 && Math.abs(dy) > Math.abs(dx) * 1.2) goStep(step + (dy < 0 ? 1 : -1));
}, { passive: true });

addEventListener("keydown", (e) => {
  if (e.key === "Escape" && active && active.key !== "pc") return goBack();
  const next = ["ArrowDown", "PageDown", " ", "ArrowRight"].includes(e.key);
  const prev = ["ArrowUp", "PageUp", "ArrowLeft"].includes(e.key);
  if (next || prev) { e.preventDefault(); goStep(step + (next ? 1 : -1)); }
  if (e.key === "Home") goStep(0);
  if (e.key === "End" && active) goStep(active.steps.length - 1);
});

function sampleState(ex, p) {
  const n = ex.steps.length;
  const i = Math.min(Math.floor(p), n - 1);
  const j = Math.min(i + 1, n - 1);
  const f = p - i;
  const A = ex.steps[i], B = ex.steps[j];
  const lerp = (a, b) => a + (b - a) * f;
  const explode = {}, focus = {};
  for (const id of Object.keys(ex.parts)) {
    explode[id] = lerp(A.explode[id] ?? A.explode["*"] ?? 0, B.explode[id] ?? B.explode["*"] ?? 0);
    focus[id] = lerp(A.focus?.includes(id) ? 1 : 0, B.focus?.includes(id) ? 1 : 0);
  }
  const v = (a) => new THREE.Vector3(...a);
  // camera: interpolate the target linearly and the offset on a sphere, so the path arcs around the model
  const tA = v(ex.cams[i].target), tB = v(ex.cams[j].target);
  const target = tA.clone().lerp(tB, f);
  const cam = target.clone().add(arcOffset(v(ex.cams[i].cam).sub(tA), v(ex.cams[j].cam).sub(tB), f));
  return {
    explode, focus, cam, target,
    air: lerp(A.air ?? 0, B.air ?? 0),
    fan: lerp(A.fan ?? 1, B.fan ?? 1),
    sway: lerp(A.sway ?? 0, B.sway ?? 0),
  };
}
function arcOffset(a, b, f) {
  const la = a.length(), lb = b.length();
  const q = new THREE.Quaternion().setFromUnitVectors(a.clone().normalize(), b.clone().normalize());
  const dir = a.clone().normalize().applyQuaternion(new THREE.Quaternion().slerp(q, f));
  return dir.multiplyScalar(la * Math.pow(lb / la, f));
}

// ------------------------------------------------------------------ navigation (#/cpu, #/gpu, …)
const crumbs = document.getElementById("crumbs");
// Ordenador › Procesador › Chiplet › Transistor: every ancestor is a link, the current level is not
function renderCrumbs(key) {
  const chain = chainOf(key);
  const up = `<a class="up" href="${hashOf(parentOf(key))}" aria-label="Subir a ${nameOf(parentOf(key))}">←</a>`;
  // on narrow screens only the parent and the current level stay (.far collapses the rest)
  crumbs.innerHTML = up + chain.map((k, i) => {
    const far = i < chain.length - 2 ? ' class="far"' : "";
    const farSep = i <= chain.length - 2 ? ' class="far"' : ""; // the separator before the parent goes too
    return (i ? `<i${farSep}>›</i>` : "") + (i === chain.length - 1
      ? `<span aria-current="page">${nameOf(k)}</span>` : `<a href="${hashOf(k)}"${far}>${nameOf(k)}</a>`);
  }).join("");
}
const loaderEl = document.getElementById("loader");
const busyEl = document.getElementById("busy");
const returnStep = {}; // child key → parent step to return to
const fromPart = {};   // child key → { part, mesh } it was opened from
let navChain = Promise.resolve();

function goBack() {
  if (active && active.key !== "pc") location.hash = hashOf(parentOf(active.key));
}
function openChild(partId, mesh, childKey) {
  const child = active && (childKey || childOf(active.key, partId, meshName(mesh)));
  if (!child || busy) return;
  fromPart[child] = { part: partId, mesh: meshName(mesh), clicked: true, ray: mesh ? lastRay : null };
  location.hash = hashOf(child);
}


function route() {
  const m = location.hash.match(/^#\/([\w/]+)/);
  const key = m && DEFS[m[1]] ? m[1] : "pc";
  navChain = navChain.then(() => show(key)).catch((err) => {
    console.error(err);
    busyEl.textContent = "Error cargando el modelo";
    busyEl.classList.add("on");
  });
}
addEventListener("hashchange", route);

function enter(ex) {
  active = ex;
  ex.root.visible = true;
  renderStory(ex);
  document.body.classList.toggle("component", ex.key !== "pc");
  document.title = ["GEARS", ...chainOf(ex.key).slice(1).map(nameOf)].join(" · ");
  if (ex.key !== "pc") renderCrumbs(ex.key);
  camera.near = NEAR[lvl(ex.key)];
  camera.far = FAR[lvl(ex.key)];
  camera.updateProjectionMatrix();
  setShadow(shadowOf(ex));
  setFloor(ex.floorY, ex.floorSize);
  resetOrbit();
  hovered = null;
  tooltip.classList.remove("show");
  preloadChildren(ex.key);
}

async function show(key) {
  if (!active) {
    // first load: always start from the whole PC
    const pc = await getExhibit("pc", (ev) => {
      if (ev.total) { pcFrac = ev.loaded / ev.total; showLoadPct(); }
    });
    enter(pc);
    jumpTo(0);
    snapCamera = true;
    loaderEl.classList.add("done");
    if (key === "pc") return;
    await new Promise((r) => setTimeout(r, 500));
  }
  if (active.key === key) return;
  // walk up to the common ancestor, then down to the target: pc › cpu › substrate
  const from = chainOf(active.key), to = chainOf(key);
  let c = 0;
  while (c < from.length && c < to.length && from[c] === to[c]) c++;
  const legs = [];
  for (let i = from.length - 1; i >= c; i--) legs.push([from[i - 1], from[i], -1]);
  for (let i = c; i < to.length; i++) legs.push([to[i - 1], to[i], +1]);
  for (let i = 0; i < legs.length; i++) await morph(...legs[i], { last: i === legs.length - 1, quick: legs.length > 1 });
}

// with ~100 stories, load only what can be opened from here: the children of the current exhibit
let preloadQueue = [];
function preloadChildren(key) {
  const idle = !preloadQueue.length;
  preloadQueue = key === "pc" ? Object.keys(COMPONENTS)
    : Object.keys(SUBCOMPONENTS).filter((k) => SUBCOMPONENTS[k].parent === key);
  const next = () => preloadQueue.length && getExhibit(preloadQueue.shift()).catch(() => {}).then(() => setTimeout(next, 50));
  if (idle) setTimeout(next, 300);
}

// ------------------------------------------------------------------ morph: the PC turns into the component (and back)
// Both exhibits are shown in the component's frame. The PC is placed with a transform M that lays the
// clicked part exactly over the detailed model; the camera, lights and "up" vector start in the PC's
// (transformed) frame and glide to the component's, while the rest of the PC dissolves away.
const AXES = (() => {
  const out = [];
  const e = new THREE.Euler();
  const seen = new Set();
  for (const x of [0, 1, 2, 3]) for (const y of [0, 1, 2, 3]) for (const z of [0, 1, 2, 3]) {
    e.set((x * Math.PI) / 2, (y * Math.PI) / 2, (z * Math.PI) / 2);
    const q = new THREE.Quaternion().setFromEuler(e);
    const m = new THREE.Matrix4().makeRotationFromQuaternion(q).elements.map((v) => Math.round(v)).join();
    if (!seen.has(m)) { seen.add(m); out.push(q); }
  }
  return out; // the 24 axis-aligned rotations
})();

function alignment(pcEx, anchor, comp) {
  const pb = boxOf([anchor]);
  // `match`: the child's parts that correspond to the parent's piece (a VRM phase: the choke, not the MOSFET)
  const match = DEFS[comp.key]?.match;
  const cb = boxOf(match ? match.map((id) => comp.parts[id].obj) : [comp.root]);
  const ps = pb.getSize(new THREE.Vector3()), cs = cb.getSize(new THREE.Vector3());
  const pc = pb.getCenter(new THREE.Vector3()), cc = cb.getCenter(new THREE.Vector3());
  let best = null;
  for (const q of AXES) {
    const r = ps.clone().applyQuaternion(q);
    const rs = new THREE.Vector3(Math.abs(r.x), Math.abs(r.y), Math.abs(r.z)).max(new THREE.Vector3(1e-4, 1e-4, 1e-4));
    const lr = [cs.x / rs.x, cs.y / rs.y, cs.z / rs.z].map(Math.log);
    const s = Math.exp((lr[0] + lr[1] + lr[2]) / 3);
    const ls = Math.log(s);
    const err = lr.reduce((a, v) => a + Math.abs(v - ls), 0) + 0.08 * 2 * Math.acos(Math.min(1, Math.abs(q.w)));
    if (!best || err < best.err) best = { q, s, err };
  }
  const pos = cc.clone().sub(pc.clone().multiplyScalar(best.s).applyQuaternion(best.q));
  const M = new THREE.Matrix4().compose(pos, best.q, new THREE.Vector3(best.s, best.s, best.s));
  return { M, q: best.q, s: best.s, pos };
}

// a stand-in is an exact (rotated, uniformly scaled) copy of the child: the frame change is read off it
function standinAlign(S, comp) {
  S.updateMatrixWorld(true);
  const M = comp.root.matrixWorld.clone().multiply(S.matrixWorld.clone().invert());
  const pos = new THREE.Vector3(), q = new THREE.Quaternion(), sc = new THREE.Vector3();
  M.decompose(pos, q, sc);
  return { M, q, s: sc.x, pos };
}
// microscope: the sample is a speck inside the piece, just under the surface where the eye looks,
// a fraction of the piece's local thickness; the camera then dives into it
const probe = new THREE.Raycaster();
function sampleAlign(par, anchor, comp, eye, ray) {
  const pb = boxOf([anchor]);
  const ps = pb.getSize(new THREE.Vector3());
  const big = Math.max(ps.x, ps.y, ps.z), small = Math.max(Math.min(ps.x, ps.y, ps.z), big * 0.01);
  const origin = ray ? ray.origin : eye;
  const dir = ray ? ray.dir : pb.getCenter(new THREE.Vector3()).sub(eye).normalize();
  probe.set(origin, dir);
  probe.near = 0; probe.far = Infinity;
  const hits = probe.intersectObject(anchor, true).filter((h) => shownIn(h.object, par.root));
  let P, thick = small;
  if (hits.length) {
    P = hits[0].point;
    const exit = hits.find((h) => h.distance > hits[0].distance + small * 1e-3);
    if (exit) thick = Math.min(exit.distance - hits[0].distance, big);
  } else P = pb.getCenter(new THREE.Vector3()).addScaledVector(dir, -small / 2);
  const size = Math.min(0.8 * thick, 0.25 * big);
  const center = P.clone().addScaledVector(dir, size * 0.6);
  const cb = boxOf([comp.root]);
  const cs = cb.getSize(new THREE.Vector3());
  const s = Math.max(cs.x, cs.y, cs.z) / size;
  const pos = cb.getCenter(new THREE.Vector3()).sub(center.multiplyScalar(s));
  const M = new THREE.Matrix4().compose(pos, IDENT, new THREE.Vector3(s, s, s));
  return { M, q: IDENT, s, pos };
}

const IDENT = new THREE.Quaternion();
const UP = new THREE.Vector3(0, 1, 0);

// the object of the parent that turns into the child: the whole part, or (with an anchor regex)
// the clicked mesh inside it, e.g. one RAM chip out of eight
function morphAnchor(parent, partId, childKey, meshName) {
  const re = DEFS[childKey]?.anchor && new RegExp(DEFS[childKey].anchor);
  const part = parent.parts[partId];
  if (!re) return part.obj;
  const cands = part.meshes.filter((m) => re.test(m.name));
  return cands.find((m) => m.name === meshName) || cands[0] || part.obj;
}
function shadowOf(ex) {
  return ex.key === "pc" ? 1 : THREE.MathUtils.clamp(ex.floorSize * 0.8, 0.04, 1);
}
const KEY_POS = key.position.clone();
function setShadow(e) {
  const z = Math.max(1, e);
  key.position.copy(KEY_POS).multiplyScalar(z);
  Object.assign(key.shadow.camera, { left: -e, right: e, top: e, bottom: -e, near: 0.1 * z, far: 6 * z });
  key.shadow.camera.updateProjectionMatrix();
}

function morph(parentKey, compKey, dir, opts = { last: true }) {
  return new Promise(async (resolve) => {
    busy = true;
    hoverArmed = false;
    hovered = null;
    tooltip.classList.remove("show");
    canvas.style.cursor = "default";
    document.body.classList.add("morphing");
    showBusy(true);
    const [pc, comp] = await Promise.all([getExhibit(parentKey), getExhibit(compKey)]);
    showBusy(false);
    const fp = fromPart[compKey];
    const partId = fp && partsOf(compKey).includes(fp.part) ? fp.part : partsOf(compKey)[0];
    const focusStep = pc.steps.findIndex((s) => s.focus?.includes(partId));
    if (dir > 0) {
      // clicked: come back to the same step; opened by URL: to the step that explains this part
      returnStep[compKey] = fp?.clicked || focusStep < 0 ? step : focusStep;
    } else {
      // the parent reappears in the pose of the step it will land on
      const S = sampleState(pc, returnStep[compKey] ?? Math.max(0, focusStep));
      for (const p of Object.values(pc.parts)) p.t = S.explode[p.id];
    }
    const backStep = returnStep[compKey] ?? Math.max(0, focusStep);

    // freeze both exhibits in the poses used for the alignment
    for (const p of Object.values(pc.parts)) p.t = p.t ?? 0;
    applyT(pc);
    const compStart = Object.fromEntries(Object.values(comp.parts).map((p) => [p.id, dir > 0 ? 0 : p.t]));
    if (dir > 0) for (const p of Object.values(comp.parts)) p.t = 0;
    setExplode(comp, {});
    const anchor = morphAnchor(pc, partId, compKey, fp?.mesh);
    // same thing, bigger: the piece already is the child's model → swap them, no cross-fade
    const sti = pc.standins.get(anchor);
    const micro = !sti && isMicro(compKey);
    let A;
    if (sti) A = standinAlign(sti.S, comp);
    else if (micro) {
      // the way back lands on the same speck the dive started from
      const eye = dir > 0 ? camera.position.clone() : new THREE.Vector3(...pc.cams[backStep].cam);
      A = dir < 0 && fp?.sample ? fp.sample : sampleAlign(pc, anchor, comp, eye, dir > 0 ? fp?.ray : null);
    } else A = alignment(pc, anchor, comp);
    fromPart[compKey] = { part: partId, mesh: anchor.name, sample: micro ? A : null };
    const stParts = sti && new Set(DEFS[compKey].match ?? Object.keys(comp.parts));
    if (sti) {
      sti.S.visible = false;
      // the fan keeps turning through the swap
      if (dir > 0) for (const [r, src] of sti.S.userData.rotors) src.quaternion.copy(r.quaternion);
    }
    applyT(comp);
    const pcT = Object.fromEntries(Object.values(pc.parts).map((p) => [p.id, p.t]));

    // the parent's own placement (components are lifted above the floor) goes under the alignment
    new THREE.Matrix4().compose(A.pos, A.q, new THREE.Vector3(A.s, A.s, A.s))
      .multiply(new THREE.Matrix4().makeTranslation(pc.basePos))
      .decompose(pc.root.position, pc.root.quaternion, pc.root.scale);
    pc.root.updateMatrixWorld(true);
    pc.root.visible = comp.root.visible = true;
    air.visible = false;
    const lv = [lvl(parentKey), lvl(compKey)];
    camera.near = Math.min(NEAR[lv[0]] * A.s, NEAR[lv[1]]);
    camera.far = Math.max(FAR[lv[0]] * A.s, FAR[lv[1]]);
    camera.updateProjectionMatrix();
    const sh0 = shadowOf(pc) * A.s, sh1 = shadowOf(comp);

    // camera endpoints
    const upPC = UP.clone().applyQuaternion(A.q);
    let c0, t0, c1, t1, up0, up1, rig0, rig1;
    if (dir > 0) {
      c0 = camera.position.clone().applyMatrix4(A.M);
      t0 = camTarget.clone().applyMatrix4(A.M);
      c1 = new THREE.Vector3(...comp.cams[0].cam);
      t1 = new THREE.Vector3(...comp.cams[0].target);
      up0 = upPC; up1 = UP.clone(); rig0 = A.q; rig1 = IDENT;
      for (const p of Object.values(comp.parts)) setFade(p, 0);
    } else {
      c0 = camera.position.clone();
      t0 = camTarget.clone();
      const pcc = pc.cams[backStep];
      c1 = new THREE.Vector3(...pcc.cam).applyMatrix4(A.M);
      t1 = new THREE.Vector3(...pcc.target).applyMatrix4(A.M);
      up0 = UP.clone(); up1 = upPC; rig0 = IDENT; rig1 = A.q;
      setRig(IDENT);
      for (const p of Object.values(pc.parts)) setFade(p, 0);
    }
    const qUp = new THREE.Quaternion().setFromUnitVectors(up0, up1);
    const d0 = c0.distanceTo(t0), d1 = c1.distanceTo(t1);
    const zoomTo = Math.abs(Math.log(d0 / d1)) > 0.3;
    const qRig = rig0.clone();
    const floorPC = { y: pc.floorY, s: pc.floorSize };

    const DUR = opts.quick ? 1500 : 2100; // a multi-level jump: shorter legs
    const start = performance.now();
    morphing = [pc, comp];
    morphFrame = () => {
      const raw = clamp01((performance.now() - start) / DUR);
      const u = ease(raw);
      const m = dir > 0 ? u : 1 - u; // 0 = whole PC, 1 = component (eased: drives motion)
      const x = dir > 0 ? raw : 1 - raw; // same, linear: drives the fades, so the swap takes ~0.8 s, not a snap

      // camera, up vector, light rig
      // what is in the middle of the screen stays put while the distance shrinks geometrically
      const left = zoomTo ? (d0 * Math.pow(d1 / d0, u) - d1) / (d0 - d1) : 1 - u;
      const tgt = t1.clone().lerp(t0, left);
      camera.position.copy(tgt).add(arcOffset(c0.clone().sub(t0), c1.clone().sub(t1), u));
      const dist = camera.position.distanceTo(tgt);
      camera.near = dist * 0.01;
      camera.far = dist * 60;
      camera.updateProjectionMatrix();
      camera.up.copy(up0).applyQuaternion(new THREE.Quaternion().slerp(qUp, u));
      camera.lookAt(tgt);
      setRig(qRig.clone().slerp(rig1, u));

      // the rest of the PC opens out and dissolves; the clicked part cross-fades into the detailed model
      // the rest of the parent opens out a little and dissolves early, before anything can sweep past the camera
      const away = smooth(0.0, 0.5, m), gone = smooth(0.0, 0.3, x);
      for (const p of Object.values(pc.parts)) {
        if (p.id === partId) {
          p.t = pcT[p.id];
          // microscope: the piece stays solid until the speck inside it fills the view, then melts away
          setFade(p, micro ? 1 - smooth(0.45, 0.75, m) : 1 - smooth(0.32, 0.68, x));
          // opened from one mesh (one chip of eight): its siblings leave with the rest of the parent
          if (anchor !== p.obj) for (const me of p.meshes) if (me !== anchor) me.material.opacity = me.material.userData.baseOpacity * Math.min(p.fade, 1 - gone);
        } else {
          p.t = pcT[p.id] + away * 0.25;
          setFade(p, 1 - gone);
        }
        if (p.glass) p.glass.opacity = 0.14 * (1 - THREE.MathUtils.smoothstep(p.t, 0.1, 0.8)) * (1 - away);
        p.hl *= 0.9;
        for (const mt of p.mats) if (mt !== p.glass) mt.emissiveIntensity = Math.max(mt.userData.baseIntensity, p.hl * 0.3);
      }
      applyT(pc);
      const reassemble = smooth(0.6, 1, m); // leaving: the component closes up before it turns back
      for (const p of Object.values(comp.parts)) {
        p.t = compStart[p.id] * reassemble;
        p.hl *= 0.9;
        setFade(p, stParts?.has(p.id) ? 1 : micro ? smooth(0.4, 0.7, m) : smooth(0.3, 0.66, x));
      }
      applyT(comp);

      // floor: dips out while the frame changes
      const fl = Math.abs(1 - 2 * m);
      floor.material.opacity = FLOOR_OP * fl * fl;
      glow.material.opacity = GLOW_OP * fl * fl;
      if (m < 0.5) setFloor(new THREE.Vector3(0, floorPC.y, 0).applyMatrix4(A.M).y, floorPC.s * A.s);
      else setFloor(comp.floorY, comp.floorSize);
      setShadow(sh0 * Math.pow(sh1 / sh0, m));

      if (raw < 1) return;
      morphing = null;
      // ---- done: swap frames (visually identical) and hand over to the step story
      morphFrame = null;
      pc.root.position.copy(pc.basePos);
      pc.root.quaternion.identity();
      pc.root.scale.setScalar(1);
      setRig(IDENT);
      camera.up.copy(UP);
      floor.material.opacity = FLOOR_OP;
      glow.material.opacity = GLOW_OP;
      for (const p of Object.values(pc.parts)) { p.t = pcT[p.id]; setFade(p, 1); }
      applyT(pc);
      for (const p of Object.values(comp.parts)) setFade(p, 1);
      if (sti) {
        sti.S.visible = true;
        if (dir < 0) for (const [r, src] of sti.S.userData.rotors) r.quaternion.copy(src.quaternion);
      }
      if (dir > 0) {
        pc.root.visible = false;
        enter(comp);
        jumpTo(0);
        camPos.copy(c1);
        camTarget.copy(t1);
      } else {
        comp.root.visible = false;
        enter(pc);
        jumpTo(backStep);
        const pcc = pc.cams[backStep];
        camPos.set(...pcc.cam);
        camTarget.set(...pcc.target);
        camera.position.copy(camPos);
        camera.lookAt(camTarget);
      }
      if (opts.last) {
        document.body.classList.remove("morphing");
        busy = false;
      }
      resolve();
    };
  });
}
let morphFrame = null;
let morphing = null; // [parent, child] while a morph runs
let busyTimer = 0;
function showBusy(on) {
  clearTimeout(busyTimer);
  if (on) busyTimer = setTimeout(() => { busyEl.textContent = "Cargando…"; busyEl.classList.add("on"); }, 150);
  else busyEl.classList.remove("on");
}

// ------------------------------------------------------------------ pointer: parallax, hover, click
const pointer = new THREE.Vector2(0, 0);
const ndc = new THREE.Vector2(-9, -9);
const raycaster = new THREE.Raycaster();
const tooltip = document.getElementById("tooltip");
let hovered = null;
let hoveredMesh = null;
let hoverArmed = true; // false after a morph until the pointer moves
let lastRay = null;
let hoverKey = "";
addEventListener("pointermove", (e) => {
  hoverArmed = true;
  if (!drag) pointer.set(e.clientX / innerWidth - 0.5, e.clientY / innerHeight - 0.5);
  ndc.set((e.clientX / innerWidth) * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  tooltip.style.left = e.clientX + "px";
  tooltip.style.top = e.clientY + "px";
});
addEventListener("pointerleave", () => ndc.set(-9, -9));

function pick() {
  if (ndc.x < -2 || !active || busy || !hoverArmed) return null;
  const el = document.elementFromPoint(((ndc.x + 1) / 2) * innerWidth, ((1 - ndc.y) / 2) * innerHeight);
  if (el && el.closest("#rail, #back, button, a")) return null;
  raycaster.setFromCamera(ndc, camera);
  const hits = raycaster.intersectObjects(active.pickables, false);
  // the glass panel is see-through: only pick it when nothing else is behind it
  const solid = hits.filter((h) => h.object.userData.partId !== "glass");
  const hit = solid[0] || (active.parts.glass?.obj.visible ? hits[0] : null);
  hoveredMesh = hit ? hit.object : null;
  if (hit) lastRay = { origin: raycaster.ray.origin.clone(), dir: raycaster.ray.direction.clone() };
  return hit ? hit.object.userData.partId : null;
}

function tooltipHtml(id) {
  const p = active.parts[id];
  const child = childOf(active.key, id, meshName(hoveredMesh));
  if (active.key === "pc") {
    const info = PART_INFO[id] || {};
    const drill = child ? `<em>Clic para desmontarlo</em>` : "";
    return `<b>${p.label}</b>${info.short ? `<small>${info.short}</small>` : ""}${drill}`;
  }
  const i = active.steps.findIndex((s) => s.focus?.includes(id));
  const hint = clickAction(id) === "drill" ? `Clic para ver por dentro: ${nameOf(child).toLowerCase()}` : i >= 0 ? `Clic para ver qué hace` : "";
  return `<b>${p.label}</b>${hint ? `<em>${hint}</em>` : ""}`;
}
// in a component: first click explains the part (its step), the next one opens its inside
function clickAction(id) {
  if (!childOf(active.key, id, meshName(hoveredMesh))) return "step";
  if (active.key === "pc") return "drill";
  const i = active.steps.findIndex((s) => s.focus?.includes(id));
  return i < 0 || active.steps[step].focus?.includes(id) ? "drill" : "step";
}

// ------------------------------------------------------------------ orbit: click + drag rotates freely
let drag = null;
let dragged = false;
const orbit = { yaw: 0, pitch: 0, y: 0, p: 0 }; // y/p = smoothed values actually applied
canvas.style.touchAction = "none"; // touch: horizontal drag orbits, vertical swipe changes step
canvas.style.cursor = "grab";
canvas.addEventListener("pointerdown", (e) => {
  if (e.button !== 0) return;
  drag = { x: e.clientX, y: e.clientY, id: e.pointerId, touch: e.pointerType === "touch" };
  dragged = false;
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener("pointermove", (e) => {
  if (!drag || e.pointerId !== drag.id || busy) return;
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  if (!dragged && Math.hypot(dx, dy) < 4) return;
  if (!dragged) {
    dragged = true;
    canvas.style.cursor = "grabbing";
    tooltip.classList.remove("show");
  }
  drag.x = e.clientX;
  drag.y = e.clientY;
  const speed = (2 * Math.PI) / Math.max(600, innerWidth * 0.8); // ~one full turn per screen width
  orbit.yaw -= dx * speed;
  if (!drag.touch) orbit.pitch += dy * speed;
});
const endDrag = (e) => {
  if (!drag || e.pointerId !== drag.id) return;
  drag = null;
  canvas.style.cursor = "grab";
  if (dragged) hovered = null; // force the hover state to refresh
};
canvas.addEventListener("pointerup", endDrag);
canvas.addEventListener("pointercancel", endDrag);
canvas.addEventListener("dblclick", () => {
  orbit.yaw = orbit.pitch = 0; // back to the story's camera
});
function resetOrbit() {
  orbit.yaw = orbit.pitch = orbit.y = orbit.p = 0;
}

canvas.addEventListener("click", () => {
  if (dragged) return (dragged = false);
  if (!hovered || !active || busy) return;
  if (clickAction(hovered) === "drill") return openChild(hovered, hoveredMesh);
  if (active.key === "pc") return;
  const i = active.steps.findIndex((s) => s.focus?.includes(hovered));
  if (i >= 0) goStep(i);
});

// ------------------------------------------------------------------ leader line
const proj = new THREE.Vector3();
function anchorOf(ex, ids) {
  const b = boxOf(ids.map((id) => ex.parts[id].obj));
  b.getCenter(proj).project(camera);
  if (proj.z > 1) return null;
  return { x: ((proj.x + 1) / 2) * innerWidth, y: ((1 - proj.y) / 2) * innerHeight };
}
function updateCaptions(dt) {
  // the caption of the target step appears once the camera has nearly arrived
  const want = busy || !active ? -1 : Math.abs(progress - step) < 0.28 ? step : -1;
  if (want !== shown) {
    sections.forEach((s, i) => s.classList.toggle("show", i === want));
    shown = want;
    grow = 0;
    document.body.classList.toggle("captioned", want > 0 || (want === 0 && active.key !== "pc"));
  }
  const s = shown >= 0 ? active.steps[shown] : null;
  const a = s && s.focus?.length ? anchorOf(active, s.focus) : null;
  const head = a && sections[shown].querySelector("h2");
  if (!a || !head) {
    grow = 0;
    leader.classList.remove("on");
    return;
  }
  grow = Math.min(1, grow + dt / 0.55);
  const kick = sections[shown].querySelector(".kicker") || head;
  const r1 = kick.getBoundingClientRect(), r2 = head.getBoundingClientRect();
  const pad = 30;
  const box = {
    l: Math.min(r1.left, r2.left) - pad, r: Math.max(r1.left + kickerWidth(kick), r2.left + textWidth(head)) + pad,
    t: r1.top, b: r2.bottom,
  };
  // attach to the closest point of the heading block
  const ex = Math.min(Math.max(a.x, box.l), box.r);
  const ey = Math.min(Math.max(a.y, box.t + 6), box.b - 6);
  const g = ease(grow);
  const x2 = a.x + (ex - a.x) * g, y2 = a.y + (ey - a.y) * g;
  leaderLine.setAttribute("x1", a.x);
  leaderLine.setAttribute("y1", a.y);
  leaderLine.setAttribute("x2", x2);
  leaderLine.setAttribute("y2", y2);
  leaderDot.setAttribute("cx", a.x);
  leaderDot.setAttribute("cy", a.y);
  leaderEnd.setAttribute("cx", x2);
  leaderEnd.setAttribute("cy", y2);
  leaderEnd.style.opacity = g > 0.98 ? 1 : 0;
  leader.classList.add("on");
}
// width of the text itself (block elements span the whole column)
const range = document.createRange();
function textWidth(el) {
  range.selectNodeContents(el);
  return range.getBoundingClientRect().width;
}
const kickerWidth = textWidth;

// ------------------------------------------------------------------ loop
const clock = new THREE.Clock();
const camPos = new THREE.Vector3(0.9, 0.5, 0.9);
const camTarget = new THREE.Vector3(0, 0.22, 0);
let snapCamera = true;

function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.fov = w / h < 1 ? 46 : 32;
  if (w > 720) camera.setViewOffset(w, h, -w * 0.16, 0, w, h);
  else camera.clearViewOffset();
  camera.updateProjectionMatrix();
  for (const k of Object.keys(exhibits)) if (k !== "pc" && exhibits[k] !== active) autoCams(exhibits[k], DEFS[k]);
  if (active && active.key !== "pc" && !busy) autoCams(active, DEFS[active.key]);
}
addEventListener("resize", resize);
resize();

renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.05);
  const time = clock.elapsedTime;
  if (!active) return renderer.render(scene, camera);

  if (morphFrame) {
    morphFrame();
    for (const ex of morphing || []) for (const r of ex.rotors) r.rotateY(-dt * 6);
    updateCaptions(dt);
    return renderer.render(scene, camera);
  }

  // step tween
  if (tween) {
    const t = clamp01((performance.now() - tween.t0) / tween.dur);
    progress = tween.from + (tween.to - tween.from) * ease(t);
    if (t >= 1) tween = null;
  }
  const S = sampleState(active, progress);
  const k = snapCamera ? 1 : 1 - Math.pow(0.004, dt);
  snapCamera = false;

  // camera
  const desired = S.cam.clone();
  const off = desired.clone().sub(S.target);
  off.applyAxisAngle(UP, Math.sin(time * 0.25) * 0.35 * S.sway - pointer.x * 0.12);
  off.y += pointer.y * 0.05 * off.length();
  // user orbit on top of the scripted camera
  orbit.y += (orbit.yaw - orbit.y) * (1 - Math.pow(1e-6, dt));
  orbit.p += (orbit.pitch - orbit.p) * (1 - Math.pow(1e-6, dt));
  off.applyAxisAngle(UP, orbit.y);
  const sph = new THREE.Spherical().setFromVector3(off);
  // keep the requested pitch within reach of the poles so dragging past them doesn't "stick"
  orbit.pitch = THREE.MathUtils.clamp(orbit.pitch, sph.phi - Math.PI + 0.05, sph.phi - 0.05);
  sph.phi = THREE.MathUtils.clamp(sph.phi - orbit.p, 0.02, Math.PI - 0.02);
  off.setFromSpherical(sph);
  desired.copy(S.target).add(off);
  camPos.lerp(desired, k);
  camTarget.lerp(S.target, k);
  camera.position.copy(camPos);
  camera.lookAt(camTarget);

  // hover
  const hid = drag && dragged ? null : pick();
  if (hid !== hovered || (hid && hoverKey !== hid + ":" + step + ":" + meshName(hoveredMesh))) {
    hovered = hid;
    hoverKey = hid + ":" + step + ":" + meshName(hoveredMesh);
    if (hid) {
      tooltip.innerHTML = tooltipHtml(hid);
      tooltip.classList.add("show");
      canvas.style.cursor = active.key !== "pc" || DRILL[hid] ? "pointer" : "grab";
    } else {
      tooltip.classList.remove("show");
      canvas.style.cursor = drag && dragged ? "grabbing" : "grab";
    }
  }

  // parts
  for (const p of Object.values(active.parts)) {
    p.t += (S.explode[p.id] - p.t) * k;
    p.obj.position.copy(p.base).addScaledVector(p.explode, p.t);
    const target = Math.max(S.focus[p.id] * 0.55, hovered === p.id ? 0.4 : 0);
    p.hl += (target - p.hl) * k;
    for (const m of p.mats) {
      if (m === p.glass) continue;
      m.emissive.copy(m.userData.baseEmissive).lerp(BLUE, p.hl * 0.12);
      m.emissiveIntensity = Math.max(m.userData.baseIntensity, p.hl * 0.3);
    }
    if (p.glass) {
      p.glass.opacity = 0.14 * (1 - THREE.MathUtils.smoothstep(p.t, 0.1, 0.8));
      p.obj.visible = p.glass.opacity > 0.003;
    }
  }
  active.root.updateMatrixWorld(true);

  // fans
  for (const r of active.rotors) r.rotateY(-dt * 6 * S.fan);

  // airflow (PC only; front +Z → back -Z)
  airMat.opacity = S.air * 0.7;
  air.visible = active.key === "pc" && S.air > 0.01;
  if (air.visible) {
    for (let i = 0; i < AIR_N; i++) {
      airPos[i * 3 + 2] -= airSpeed[i] * dt * 2;
      airPos[i * 3 + 1] += dt * 0.02;
      if (airPos[i * 3 + 2] < -0.23) resetAir(i, false);
    }
    airGeo.attributes.position.needsUpdate = true;
  }

  updateCaptions(dt);
  renderer.render(scene, camera);
});

route();

// dev-only probe for automated checks (blender-free visual QA); stripped from production builds
if (import.meta.env.DEV) {
  window.__gears = {
    get state() {
      return { key: active?.key, step, progress, busy, morphing: !!morphFrame, shown,
        cam: camera.position.toArray().map((v) => +v.toFixed(4)), target: camTarget.toArray().map((v) => +v.toFixed(4)),
        near: camera.near, far: camera.far };
    },
    goStep, exhibits, DEFS, getExhibit, alignment, morphAnchor, partsOf, boxOf, THREE, renderer, scene, camera, SUBCOMPONENTS, COMPONENTS, DRILL,
    // slow motion for frame-by-frame filming in a software-rendered browser: app time runs f times slower
    slow(f) {
      const real = (window.__realNow ||= performance.now.bind(performance));
      const r0 = real(), s0 = performance.now();
      performance.now = () => s0 + (real() - r0) / f;
    },
    project(key, partId) { // screen position of a part of the active exhibit
      const p = active?.parts[partId]; if (!p) return null;
      const b = boxOf([p.obj]); const c = b.getCenter(new THREE.Vector3()).project(camera);
      return { x: (c.x + 1) / 2 * innerWidth, y: (1 - c.y) / 2 * innerHeight, z: c.z };
    },
  };
}
