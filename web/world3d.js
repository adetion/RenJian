/* 《人间》Three.js 世界舞台 v1：3D 水墨天下舆图 + 城池剖景。
 * 纯 ES Module，无构建；只在天下页点击「三维舆图」时动态加载。
 * 所有几何程序化生成，不依赖外部模型/纹理；低端设备自动退回 2D。
 */
import * as THREE from "./vendor/three/three.module.min.js";

const GOLD = 0xd2ad70, ZHU = 0xb64f3d, PAPER = 0xf4ecdd, INK = 0x14110d;
const KIND_COLOR = {
  capital: 0xd9b477, city: 0xb99a66, commandery: 0x8b9c94,
  county: 0x8b9c94, port: 0x5f9096, kingdom: 0xa88ac0, hamlet: 0x6f9a6c,
};
const TIER = (() => {
  try { const forced = localStorage.getItem("renjian.quality"); if (forced === "low" || forced === "mid" || forced === "high") return forced; } catch { /* ignore */ }
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const coarse = matchMedia("(pointer: coarse)").matches;
  const mem = Number(navigator.deviceMemory || 8);
  const cores = Number(navigator.hardwareConcurrency || 4);
  if (reduced) return "low";
  if (mem <= 2 || cores <= 2) return "low";
  if (coarse || /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent)) return "mid";
  return "high";
})();
const DPR_CAP = TIER === "high" ? 1.8 : TIER === "mid" ? 1.35 : 1.0;
const FRAME_MS = TIER === "high" ? 22 : 34;

function hash(x, y) {
  let h = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
  return h - Math.floor(h);
}
function noise(x, y) {
  const xi = Math.floor(x), yi = Math.floor(y);
  const xf = x - xi, yf = y - yi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  return (hash(xi, yi) * (1 - u) + hash(xi + 1, yi) * u) * (1 - v)
    + (hash(xi, yi + 1) * (1 - u) + hash(xi + 1, yi + 1) * u) * v;
}
function fbm(x, y) {
  let v = 0, a = 0.5;
  for (let i = 0; i < 5; i += 1) { v += a * noise(x, y); x = x * 2.03 + 17.13; y = y * 2.03 + 9.71; a *= 0.5; }
  return v;
}
function heightAt(x, z) {
  return (fbm(x * 0.013 + 8, z * 0.013 + 3) - 0.48) * 23 + (fbm(x * 0.045, z * 0.045) - 0.5) * 4;
}
function labelSprite(text, color = "#d8b77d", size = 0.9) {
  const canvas = document.createElement("canvas");
  canvas.width = 512; canvas.height = 128;
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, 512, 128);
  ctx.font = "600 42px 'STKaiti','Kaiti SC','KaiTi','Songti SC',serif";
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.shadowColor = "rgba(0,0,0,.85)"; ctx.shadowBlur = 8;
  ctx.fillStyle = color;
  ctx.fillText(String(text || "").slice(0, 14), 256, 66);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.minFilter = THREE.LinearFilter;
  const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, depthTest: false });
  const sprite = new THREE.Sprite(mat);
  sprite.scale.set(13 * size, 3.25 * size, 1);
  sprite.renderOrder = 30;
  return sprite;
}
function discTexture() {
  const c = document.createElement("canvas"); c.width = c.height = 128;
  const ctx = c.getContext("2d");
  const g = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  g.addColorStop(0, "rgba(255,236,196,.95)"); g.addColorStop(.28, "rgba(210,173,112,.5)"); g.addColorStop(1, "rgba(210,173,112,0)");
  ctx.fillStyle = g; ctx.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function escapeText(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch] || ch));
}
function makeMaterial(color, opts = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.92, metalness: 0.02, ...opts });
}
function disposeScene(scene) {
  scene.traverse((obj) => {
    if (obj.geometry) obj.geometry.dispose?.();
    const mats = obj.material ? (Array.isArray(obj.material) ? obj.material : [obj.material]) : [];
    for (const m of mats) { if (m.map) m.map.dispose?.(); m.dispose?.(); }
  });
}

export function mountWorld3D(host, data, opts = {}) {
  if (host.__world3d) { try { host.__world3d.dispose(); } catch { /* ignore */ } }
  const en = opts.locale === "en";
  const renderer = new THREE.WebGLRenderer({ antialias: TIER !== "low", alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(DPR_CAP, window.devicePixelRatio || 1));
  renderer.setSize(host.clientWidth || 360, host.clientHeight || 340, false);
  renderer.domElement.className = "world3d-canvas";
  renderer.domElement.setAttribute("aria-label", en ? "3D realm map" : "三维天下舆图");
  host.innerHTML = "";
  host.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#0d0a07");
  scene.fog = new THREE.FogExp2(0x111815, 0.0042);
  const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 500);
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2(-2, -2);
  const clock = new THREE.Clock();
  const clickables = [];
  const dynamic = [];
  let markers = [];

  const ambient = new THREE.AmbientLight(0xf2dcae, 3.4);
  const key = new THREE.DirectionalLight(0xffe9c6, 5.2);
  key.position.set(-40, 90, 40);
  const rim = new THREE.DirectionalLight(0x8fb0b0, 1.5); rim.position.set(70, 30, -80);
  const fill = new THREE.DirectionalLight(0xc58b5a, 1.1); fill.position.set(30, 20, 90); scene.add(fill);
  scene.add(ambient, key, rim);

  const root = new THREE.Group(); scene.add(root);
  let mode = "realm";
  let payload = data || {};
  let realmGroup = null, cityGroup = null, streetGroup = null;
  let selectedDistrict = null;
  let nodePositions = new Map();
  let travelMarker = null;
  let radius = 212, theta = -0.55, phi = 0.70, targetRadius = radius, targetTheta = theta, targetPhi = phi;
  let dragging = false, moved = 0, lastX = 0, lastY = 0, lastTap = 0, disposed = false;

  function overlay() {
    const ui = document.createElement("div");
    ui.className = "world3d-ui";
    ui.innerHTML = `<div class="world3d-top">
      <div class="world3d-title"><b>${en ? "REALM IN THREE DIMENSIONS" : "三 维 舆 图"}</b><span>${en ? "drag · wheel · click" : "拖拽 · 滚轮 · 点击"}</span></div>
      <div class="world3d-tabs"><button type="button" data-w3d="realm" class="active">${en ? "Realm" : "天下"}</button><button type="button" data-w3d="city">${en ? "This city" : "本城"}</button><button type="button" data-w3d="street" disabled>${en ? "Street" : "街巷"}</button><button type="button" data-w3d="plane">${en ? "Paper map" : "平面舆图"}</button></div>
    </div>
    <div class="world3d-caveat">${en ? "Interpretive historical stage · not an archaeological reconstruction" : "意境化历史舞台 · 非考古复原"}</div>
    <div class="world3d-streetbar" hidden><b id="world3dStreetName"></b><button type="button" id="world3dEnter">${en ? "Enter this district" : "进入此区"}</button><button type="button" id="world3dBackCity">${en ? "Back to city" : "返回本城"}</button></div>
    <div class="world3d-legend"><span><i class="dot capital"></i>${en ? "capital" : "都邑"}</span><span><i class="dot city"></i>${en ? "city" : "城邑"}</span><span><i class="dot port"></i>${en ? "port" : "津渡"}</span><span><i class="line"></i>${en ? "road" : "道路"}</span></div>
    ${payload.seasonEvent ? `<div class="world3d-event"><b>${en ? "Seasonal event" : "时令之事"} · ${escapeText(payload.seasonEvent.title || "")}</b><span>${escapeText(payload.seasonEvent.body || "")}</span></div>` : ""}
    ${(() => { const f = (payload.feed || []).filter((x) => x && x.scope === "world" && x.title).slice(-3).reverse(); return f.length ? `<div class="world3d-feed"><b>${en ? "Recent events" : "天下近事"}</b>${f.map((x) => `<span>${escapeText(x.title)}</span>`).join("")}</div>` : ""; })()}`;
    const labels = document.createElement("div");
    labels.className = "world3d-labels";
    ui.appendChild(labels);
    host.appendChild(ui);
    ui.querySelectorAll("[data-w3d]").forEach((btn) => btn.addEventListener("click", () => {
      const m = btn.dataset.w3d;
      if (m === "plane") { opts.onPlane?.(); return; }
      setMode(m);
      ui.querySelectorAll("[data-w3d]").forEach((b) => b.classList.toggle("active", b === btn));
    }));
    ui.querySelector("#world3dEnter")?.addEventListener("click", () => { if (selectedDistrict) opts.onDistrict?.(selectedDistrict.districtId); });
    ui.querySelector("#world3dBackCity")?.addEventListener("click", () => setMode("city"));
    return ui;
  }

  function clearGroup(g) {
    if (!g) return;
    while (g.children.length) { const c = g.children.pop(); disposeScene(c); }
    if (g.parent) g.parent.remove(g);
  }

  function clearMarkers() { markers = []; const layer = host.querySelector(".world3d-labels"); if (layer) layer.innerHTML = ""; }
  function addMarker(text, obj, id, type, dy = 9) {
    const layer = host.querySelector(".world3d-labels");
    if (!layer || TIER === "low") return;
    const el = document.createElement("button");
    el.type = "button"; el.className = "world3d-label" + (String(type).startsWith("current") || String(type).startsWith("district-current") ? " current" : "") + (type === "landmark" ? " landmark" : "");
    el.textContent = String(text || "").slice(0, 12);
    el.addEventListener("click", (e) => { e.stopPropagation(); if (String(type).startsWith("district")) chooseDistrict(id); else if (type !== "landmark") opts.onNode?.(id); });
    layer.appendChild(el);
    markers.push({ el, obj, dy });
  }

  function buildRealm() {
    clearGroup(realmGroup);
    realmGroup = new THREE.Group();
    root.add(realmGroup);
    clickables.length = 0;
    const regions = (payload.regions || []).filter((r) => Number.isFinite(Number(r.x)) && Number.isFinite(Number(r.y)));
    const xs = regions.map((r) => Number(r.x)), zs = regions.map((r) => Number(r.y));
    const minX = Math.min(...xs, 0), maxX = Math.max(...xs, 1), minZ = Math.min(...zs, 0), maxZ = Math.max(...zs, 1);
    const project = (x, y) => new THREE.Vector3(
      -64 + (Number(x) - minX) / Math.max(1, maxX - minX) * 128,
      0,
      -46 + (Number(y) - minZ) / Math.max(1, maxZ - minZ) * 92,
    );
    const posOf = new Map(regions.map((r) => [r.regionId, project(r.x, r.y)]));
    nodePositions = posOf;

    // 水墨地形
    const segX = TIER === "high" ? 72 : TIER === "mid" ? 48 : 28;
    const segZ = TIER === "high" ? 54 : TIER === "mid" ? 36 : 20;
    const geo = new THREE.PlaneGeometry(160, 125, segX, segZ);
    geo.rotateX(-Math.PI / 2);
    const positions = geo.attributes.position;
    const colors = new Float32Array(positions.count * 3);
    const cLow = new THREE.Color(0x202a28), cMid = new THREE.Color(0x38433b), cHigh = new THREE.Color(0x6d6a52);
    for (let i = 0; i < positions.count; i += 1) {
      const x = positions.getX(i), z = positions.getZ(i);
      const h = heightAt(x, z);
      positions.setY(i, h);
      const t = Math.max(0, Math.min(1, (h + 18) / 44));
      const c = h < 0 ? cLow.clone().lerp(new THREE.Color(0x1d4a4c), Math.min(1, -h / 15)) : cLow.clone().lerp(cMid, t).lerp(cHigh, Math.max(0, t - .3));
      colors[i * 3] = c.r; colors[i * 3 + 1] = c.g; colors[i * 3 + 2] = c.b;
    }
    geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
    geo.computeVertexNormals();
    const terrain = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .9, metalness: 0, emissive: 0x3a2c1c, emissiveIntensity: .55 }));
    realmGroup.add(terrain);
    try {
      const contour = new THREE.LineSegments(new THREE.WireframeGeometry(geo), new THREE.LineBasicMaterial({ color: 0xd2ad70, transparent: true, opacity: .12 }));
      contour.position.y = .04; realmGroup.add(contour);
    } catch { /* ignore */ }

    const water = new THREE.Mesh(new THREE.PlaneGeometry(160, 125), new THREE.MeshStandardMaterial({ color: 0x12363a, emissive: 0x0a2024, emissiveIntensity: .45, transparent: true, opacity: .55, roughness: .25, metalness: .1 }));
    water.rotation.x = -Math.PI / 2; water.position.y = -5.4; realmGroup.add(water);

    // 水系：一条贯穿舆图的河，给地形一个真正的去处
    try {
      const pts = [];
      for (let i = 0; i <= 32; i += 1) {
        const t = i / 32, x = -78 + t * 156, z = 20 + Math.sin(t * Math.PI * 1.4 + .4) * 19;
        pts.push(new THREE.Vector3(x, heightAt(x, z) + .35, z));
      }
      const river = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 64, 1.25, 6, false), new THREE.MeshStandardMaterial({ color: 0x21484d, emissive: 0x102a2d, emissiveIntensity: .55, roughness: .35, transparent: true, opacity: .9 }));
      realmGroup.add(river);
    } catch { /* ignore */ }

    // 道路
    const seen = new Set();
    for (const r of regions) {
      for (const nid of (r.neighbors || [])) {
        const key2 = [r.regionId, nid].sort().join("|");
        if (seen.has(key2)) continue;
        seen.add(key2);
        const a = posOf.get(r.regionId), b = posOf.get(nid);
        if (!a || !b) continue;
        const pts = [];
        for (let i = 0; i <= 18; i += 1) {
          const t = i / 18, x = a.x + (b.x - a.x) * t, z = a.z + (b.z - a.z) * t;
          pts.push(new THREE.Vector3(x, heightAt(x, z) + 1.4, z));
        }
        const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: GOLD, transparent: true, opacity: .36 }));
        realmGroup.add(line);
      }
    }

    // 都邑节点
    for (const r of regions) {
      const p = posOf.get(r.regionId); if (!p) continue;
      const current = r.regionId === payload.current?.regionId;
      const color = KIND_COLOR[r.kind] || KIND_COLOR.city;
      const group = new THREE.Group();
      group.position.set(p.x, heightAt(p.x, p.z), p.z);
      group.userData.regionId = r.regionId;
      const ring = new THREE.Mesh(new THREE.CircleGeometry(current ? 6.2 : 4.2, 32), new THREE.MeshBasicMaterial({ color: current ? ZHU : 0x6b5436, transparent: true, opacity: current ? .62 : .42, side: THREE.DoubleSide }));
      ring.rotation.x = -Math.PI / 2; ring.position.y = .08; group.add(ring);
      const base = new THREE.Mesh(new THREE.CylinderGeometry(current ? 2.1 : 1.35, current ? 2.8 : 1.8, current ? 7 : 4.4, 10), makeMaterial(color, { emissive: current ? ZHU : 0x2a1d12, emissiveIntensity: current ? .55 : .25 }));
      base.position.y = current ? 3.5 : 2.2; group.add(base);
      const cap = new THREE.Mesh(new THREE.SphereGeometry(current ? 2.0 : 1.2, 16, 12), makeMaterial(current ? 0xf0c17e : color, { emissive: current ? 0xd07a46 : 0x33251a, emissiveIntensity: current ? .7 : .25 }));
      cap.position.y = current ? 8 : 5; group.add(cap);
      realmGroup.add(group);
      clickables.push(group);
      addMarker(String(r.name || r.nameZh || "").split("·").pop().slice(0, 8), group, r.regionId, current ? "current" : "node", current ? 13 : 9);
      if (current) dynamic.push({ obj: cap, baseY: cap.position.y, phase: 0 });
    }
    // 时令事件信标
    const ev = payload.seasonEvent;
    if (ev && ev.regionId && posOf.has(ev.regionId)) {
      const p = posOf.get(ev.regionId); const g = new THREE.Group(); g.position.set(p.x, heightAt(p.x, p.z), p.z);
      const beam = new THREE.Mesh(new THREE.CylinderGeometry(.55, 1.2, 18, 8, 1, true), new THREE.MeshBasicMaterial({ color: ZHU, transparent: true, opacity: .35, side: THREE.DoubleSide, depthWrite: false }));
      beam.position.y = 9; g.add(beam);
      const halo = new THREE.Mesh(new THREE.SphereGeometry(2.6, 16, 12), new THREE.MeshBasicMaterial({ color: 0xe2a25f, transparent: true, opacity: .75 }));
      halo.position.y = 16; g.add(halo);
      realmGroup.add(g); dynamic.push({ obj: halo, baseY: 16, phase: 1.3 });
      addMarker(`${ev.title || "事"}`, g, ev.regionId, "current", 22);
    }

    // 天下事件留下的地景痕迹（只取灾害/兵事/赈济等，不把列传当灾异）
    try {
      const scars = [
        ...(payload.scars || []).filter((x) => x && x.regionId).map((x) => ({ ...x, placeId: x.regionId })),
        ...(payload.feed || []).filter((x) => x && x.placeId && /灾|水|旱|蝗|兵|战|疫|火|饥|赈|崩|乱/i.test(String(x.title || "") + String(x.body || ""))).slice(-4),
      ].slice(-6);
      const used = new Set([ev?.regionId].filter(Boolean));
      for (const f of scars) {
        if (!posOf.has(f.placeId) || used.has(f.placeId)) continue;
        used.add(f.placeId);
        const p = posOf.get(f.placeId); const g = new THREE.Group(); g.position.set(p.x, heightAt(p.x, p.z), p.z);
        const scorch = new THREE.Mesh(new THREE.CircleGeometry(4.2, 20), new THREE.MeshBasicMaterial({ color: 0x2a1710, transparent: true, opacity: .65, side: THREE.DoubleSide })); scorch.rotation.x = -Math.PI / 2; scorch.position.y = .12; g.add(scorch);
        const stone = new THREE.Mesh(new THREE.BoxGeometry(1.6, 3.2, .5), new THREE.MeshStandardMaterial({ color: 0x594b3b, roughness: .95 })); stone.position.set(1.2, 1.6, 0); g.add(stone);
        const banner = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 1.5), new THREE.MeshBasicMaterial({ color: 0x7d3a2e, side: THREE.DoubleSide, transparent: true, opacity: .8 })); banner.position.set(-2, 3, 0); banner.rotation.y = .4; g.add(banner);
        realmGroup.add(g);
        addMarker(String(f.title || "事").slice(0, 8), g, f.placeId, "landmark", 7);
      }
    } catch { /* ignore */ }

    // 星辰
    const starGeo = new THREE.BufferGeometry();
    const starPos = new Float32Array(320 * 3);
    for (let i = 0; i < 320; i += 1) { starPos[i * 3] = (Math.random() - .5) * 340; starPos[i * 3 + 1] = 40 + Math.random() * 110; starPos[i * 3 + 2] = (Math.random() - .5) * 300; }
    starGeo.setAttribute("position", new THREE.BufferAttribute(starPos, 3));
    realmGroup.add(new THREE.Points(starGeo, new THREE.PointsMaterial({ color: 0xd2ad70, size: .55, transparent: true, opacity: .55 })));
    // 日轮
    const sun = new THREE.Sprite(new THREE.SpriteMaterial({ map: discTexture(), transparent: true, depthWrite: false }));
    sun.position.set(-105, 52, -115); sun.scale.set(56, 56, 1); realmGroup.add(sun);
    radius = 212; targetRadius = radius;
  }

  function addPerson(parent, x, z, phase = 0) {
    const person = new THREE.Group();
    const coat = [0x4a3a28, 0x3a4238, 0x5a3a2e, 0x6a563e, 0x2e3532][Math.abs(Math.floor(phase * 7)) % 5];
    const body = new THREE.Mesh(new THREE.CylinderGeometry(.34, .55, 1.9, 6), new THREE.MeshStandardMaterial({ color: coat, roughness: 1 }));
    body.position.y = 1; person.add(body);
    const head = new THREE.Mesh(new THREE.SphereGeometry(.38, 8, 6), new THREE.MeshStandardMaterial({ color: 0x8a6a4c, roughness: 1 }));
    head.position.y = 2.25; person.add(head);
    person.position.set(x, 0, z); parent.add(person);
    dynamic.push({ obj: person, baseY: 0, phase, walk: true, baseX: x, baseZ: z, range: 2.5 + (Math.abs(phase) % 3) });
    return person;
  }

  function cityLandmarkSpec(rid) {
    const specs = {
      wh_changan: [["palace", "未央宫", -18, -22, 1.4], ["palace", "长乐宫", 20, -22, 1.15], ["market", "东市", -34, 22, .9], ["market", "西市", 34, 22, .9]],
      tang_changan: [["pagoda", "大雁塔", 30, -26, 1], ["palace", "宫城", -18, -20, 1.35], ["market", "东市", -36, 24, 1], ["market", "西市", 36, 24, 1], ["water", "曲江", 34, 38, .8]],
      nsong_kaifeng: [["pagoda", "铁塔", 34, -30, 1.1], ["bridge", "州桥", 0, 8, 1], ["temple", "相国寺", -28, -18, 1.1], ["market", "瓦子", 30, 20, .9]],
      ssong_linan: [["water", "西湖", 38, -30, 1.4], ["pagoda", "雷峰塔", 18, -22, .9], ["palace", "大内", -20, -18, 1.3], ["street", "御街", 0, 10, 1]],
      qing_beijing: [["palace", "紫禁城", 0, -20, 1.6], ["street", "棋盘街", 0, 18, 1], ["temple", "国子监", -34, -24, 1], ["market", "琉璃厂", 34, 18, .8]],
      wei_chaoge: [["water", "淇水", 35, -24, 1], ["temple", "社庙", -28, 18, .8]],
    };
    return specs[rid] || [["palace", "宫城", -14, -18, 1.2], ["market", "市集", 32, 20, .8]];
  }

  function buildLandmark(group, spec) {
    const [type, label, x, z, scale] = spec;
    const base = new THREE.Group(); base.position.set(x, 0, z); base.scale.setScalar(scale || 1);
    if (type === "pagoda") {
      for (let i = 0; i < 4; i += 1) {
        const w = 5 - i * .8, h = 2.2;
        const b = new THREE.Mesh(new THREE.CylinderGeometry(w, w + .6, h, 8), new THREE.MeshStandardMaterial({ color: 0x574636, roughness: .95 }));
        b.position.y = 2 + i * 2.6; base.add(b);
        const r = new THREE.Mesh(new THREE.ConeGeometry(w + 1, 2.4, 4), new THREE.MeshStandardMaterial({ color: 0x231812, roughness: .95 }));
        r.rotation.y = Math.PI / 4; r.position.y = 3.3 + i * 2.6; base.add(r);
      }
      const top = new THREE.Mesh(new THREE.ConeGeometry(1.4, 4, 6), new THREE.MeshStandardMaterial({ color: 0x8d6d43, emissive: 0x4a2c16, emissiveIntensity: .3 })); top.position.y = 14; base.add(top);
    } else if (type === "palace") {
      const b = new THREE.Mesh(new THREE.BoxGeometry(20, 6, 14), new THREE.MeshStandardMaterial({ color: 0x5e3026, roughness: .9, emissive: 0x2a0f0b, emissiveIntensity: .35 })); b.position.y = 3; base.add(b);
      const r = new THREE.Mesh(new THREE.ConeGeometry(16, 6, 4), new THREE.MeshStandardMaterial({ color: 0x1a110c, roughness: .9 })); r.rotation.y = Math.PI / 4; r.position.y = 9; base.add(r);
    } else if (type === "market") {
      for (let i = 0; i < 4; i += 1) { const b = new THREE.Mesh(new THREE.BoxGeometry(5, 2.2, 4), new THREE.MeshStandardMaterial({ color: 0x4a3624, roughness: 1 })); b.position.set((i % 2 ? 1 : -1) * 8, 1.1, (i < 2 ? -5 : 5)); base.add(b); }
    } else if (type === "water") {
      const w = new THREE.Mesh(new THREE.PlaneGeometry(28, 18), new THREE.MeshStandardMaterial({ color: 0x1c4449, emissive: 0x0b2225, emissiveIntensity: .45, roughness: .3, transparent: true, opacity: .85 })); w.rotation.x = -Math.PI / 2; w.position.y = .1; base.add(w);
    } else if (type === "temple") {
      const b = new THREE.Mesh(new THREE.BoxGeometry(12, 5, 10), new THREE.MeshStandardMaterial({ color: 0x4e3b29, roughness: .95 })); b.position.y = 2.5; base.add(b);
      const r = new THREE.Mesh(new THREE.ConeGeometry(9, 5, 4), new THREE.MeshStandardMaterial({ color: 0x1d130d, roughness: .9 })); r.rotation.y = Math.PI / 4; r.position.y = 7.5; base.add(r);
    } else if (type === "bridge") {
      const b = new THREE.Mesh(new THREE.BoxGeometry(18, 1.5, 5), new THREE.MeshStandardMaterial({ color: 0x6a563e, roughness: .95 })); b.position.y = 2; base.add(b);
      for (const sx of [-8, 8]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(.7, .9, 3, 6), new THREE.MeshStandardMaterial({ color: 0x4a3a28, roughness: 1 })); p.position.set(sx, 1.5, 0); base.add(p); }
    } else { // street
      const b = new THREE.Mesh(new THREE.PlaneGeometry(8, 34), new THREE.MeshStandardMaterial({ color: 0x57452e, roughness: .95 })); b.rotation.x = -Math.PI / 2; b.position.y = .08; base.add(b);
    }
    group.add(base);
    const marker = new THREE.Group(); marker.position.set(x, 0, z); marker.userData.landmark = label;
    group.add(marker);
    addMarker(label, marker, "", "landmark", 10);
  }

  function cityDeps() {
    clickables.length = 0;
    const ds = (payload.districts || []).filter((d) => d.scope !== "outer").slice(0, 12);
    const current = payload.current || {};
    const cityGroup = new THREE.Group();
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(150, 150, 20, 20), new THREE.MeshStandardMaterial({ color: 0x211b14, roughness: 1 }));
    ground.rotation.x = -Math.PI / 2; cityGroup.add(ground);
    // 道路十字
    const roadMat = new THREE.MeshStandardMaterial({ color: 0x4a3b29, roughness: .95 });
    for (const [w, d, x, z] of [[5, 110, 0, 0], [110, 5, 0, 0]]) {
      const road = new THREE.Mesh(new THREE.PlaneGeometry(w, d), roadMat);
      road.rotation.x = -Math.PI / 2; road.position.set(x, .06, z); cityGroup.add(road);
    }
    // 城墙四段
    const wallMat = new THREE.MeshStandardMaterial({ color: 0x514433, roughness: .95 });
    for (const [x, z, w, d] of [[0, -64, 136, 6], [0, 64, 136, 6], [-64, 0, 6, 122], [64, 0, 6, 122]]) {
      const wall = new THREE.Mesh(new THREE.BoxGeometry(w, 9, d), wallMat); wall.position.set(x, 4.5, z); cityGroup.add(wall);
    }
    // 护城河
    const moatMat = new THREE.MeshStandardMaterial({ color: 0x122f34, emissive: 0x0b2025, emissiveIntensity: .4, roughness: .3, transparent: true, opacity: .85 });
    for (const [x, z, w, d] of [[0, -72, 160, 10], [0, 72, 160, 10], [-72, 0, 10, 160], [72, 0, 10, 160]]) {
      const moat = new THREE.Mesh(new THREE.PlaneGeometry(w, d), moatMat); moat.rotation.x = -Math.PI / 2; moat.position.set(x, -.2, z); cityGroup.add(moat);
    }
    // 城堞
    const crenelMat = new THREE.MeshStandardMaterial({ color: 0x66543d, roughness: .95 });
    for (let i = -60; i <= 60; i += 10) {
      for (const [x, z, w, d] of [[i, -64, 5, 2.2], [i, 64, 5, 2.2], [-64, i, 2.2, 5], [64, i, 2.2, 5]]) {
        const crenel = new THREE.Mesh(new THREE.BoxGeometry(w, 2.2, d), crenelMat); crenel.position.set(x, 10.1, z); cityGroup.add(crenel);
      }
    }
    // 城门楼
    for (const [x, z] of [[0, -64], [0, 64], [-64, 0], [64, 0]]) {
      const gate = new THREE.Mesh(new THREE.BoxGeometry(15, 13, 8), new THREE.MeshStandardMaterial({ color: 0x6f3a2c, roughness: .9 }));
      gate.position.set(x, 7, z); cityGroup.add(gate);
      const roof = new THREE.Mesh(new THREE.ConeGeometry(13, 7, 4), new THREE.MeshStandardMaterial({ color: 0x2a1a12, roughness: .9 }));
      roof.rotation.y = Math.PI / 4; roof.position.set(x, 16, z); cityGroup.add(roof);
    }
    // 区划簇
    ds.forEach((d, i) => {
      const angle = (-Math.PI / 2) + i * (Math.PI * 2 / Math.max(1, ds.length));
      const r = 34;
      const x = Math.cos(angle) * r, z = Math.sin(angle) * r;
      const group = new THREE.Group();
      group.position.set(x, 0, z);
      group.userData.districtId = d.districtId;
      group.userData.kind = d.kind;
      buildDistrictCluster(group, d.kind, i);
      const isCurrent = payload.district && payload.district.districtId === d.districtId;
      if (isCurrent) {
        const halo = new THREE.Mesh(new THREE.CircleGeometry(8, 32), new THREE.MeshBasicMaterial({ color: ZHU, transparent: true, opacity: .45, side: THREE.DoubleSide }));
        halo.rotation.x = -Math.PI / 2; halo.position.y = .12; group.add(halo);
        const beam = new THREE.Mesh(new THREE.CylinderGeometry(.3, .3, 12, 6, 1, true), new THREE.MeshBasicMaterial({ color: 0xe2a25f, transparent: true, opacity: .35, side: THREE.DoubleSide, depthWrite: false }));
        beam.position.y = 6; group.add(beam);
      }
      cityGroup.add(group); clickables.push(group);
      addMarker(d.zh || d.en || "", group, d.districtId, isCurrent ? "district-current" : "district", 14);
    });
    // 中央宫城高台
    const towerMat = new THREE.MeshStandardMaterial({ color: 0x5c2d22, roughness: .9, emissive: 0x2a0f0b, emissiveIntensity: .35 });
    const roofMat = new THREE.MeshStandardMaterial({ color: 0x1c110d, roughness: .9 });
    for (const [w, h, d, y] of [[18, 2, 18, 1], [12, 3, 12, 3.5], [7, 4, 7, 6.5]]) {
      const tier = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), towerMat); tier.position.set(0, y, 0); cityGroup.add(tier);
      const r = new THREE.Mesh(new THREE.ConeGeometry(Math.max(w, d) * .72, 3, 4), roofMat); r.rotation.y = Math.PI / 4; r.position.set(0, y + h / 2 + 1.5, 0); cityGroup.add(r);
    }
    for (const [x, z] of [[-14, -10], [14, -10], [-14, 10], [14, 10]]) {
      const flag = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 3.4), new THREE.MeshBasicMaterial({ color: 0x8f3a2c, side: THREE.DoubleSide })); flag.position.set(x, 8, z); cityGroup.add(flag);
    }
    for (const spec of cityLandmarkSpec(payload.current?.regionId || "")) { try { buildLandmark(cityGroup, spec); } catch { /* ignore */ } }
    for (let i = 0; i < 16; i += 1) { try { addPerson(cityGroup, -50 + (i * 37) % 100, -40 + (i * 53) % 80, i * .8); } catch { /* ignore */ } }
    radius = 132; targetRadius = radius;
    return cityGroup;
  }

  function buildDistrictCluster(group, kind, index) {
    const wood = makeMaterial(0x3b2d22), roof = makeMaterial(0x241812), gold = makeMaterial(0x9a7446);
    const box = (w, h, d, x, z, mat = wood) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); m.position.set(x, h / 2, z); group.add(m); return m; };
    const roofAt = (w, d, x, z, h = 3) => { const m = new THREE.Mesh(new THREE.ConeGeometry(Math.max(w, d) * .78, h, 4), roof); m.rotation.y = Math.PI / 4; m.position.set(x, (h / 2) + 4, z); group.add(m); };
    if (kind === "palace" || kind === "shrine") {
      box(11, 5, 8, 0, 0, makeMaterial(0x5a2f25)); roofAt(13, 10, 0, 0, 4);
      box(4, 3, 3, -8, 4, gold);
    } else if (kind === "temple") {
      box(9, 4, 9, 0, 0); roofAt(11, 11, 0, 0, 4); box(3, 8, 3, 0, 0, makeMaterial(0x6a5638));
    } else if (kind === "market") {
      for (let i = 0; i < 4; i += 1) { const x = (i % 2 ? 1 : -1) * 5, z = (i < 2 ? -1 : 1) * 4; box(4, 2, 3, x, z, makeMaterial(0x4a3624)); roofAt(5, 4, x, z, 2); }
    } else if (kind === "granary") {
      for (let i = 0; i < 3; i += 1) { const c = new THREE.Mesh(new THREE.CylinderGeometry(2.4, 2.8, 5, 10), wood); c.position.set(-5 + i * 5, 2.5, 0); group.add(c); }
    } else if (kind === "field") {
      for (let i = 0; i < 3; i += 1) { const p = new THREE.Mesh(new THREE.PlaneGeometry(12, 2.5), new THREE.MeshStandardMaterial({ color: 0x3f4a2a, roughness: 1 })); p.rotation.x = -Math.PI / 2; p.position.set(0, .1, -5 + i * 4); group.add(p); }
    } else if (kind === "water") {
      const p = new THREE.Mesh(new THREE.PlaneGeometry(14, 10), new THREE.MeshStandardMaterial({ color: 0x1e3a3e, transparent: true, opacity: .8, roughness: .3 })); p.rotation.x = -Math.PI / 2; p.position.y = .1; group.add(p);
    } else if (kind === "military") {
      for (let i = 0; i < 3; i += 1) { const t = new THREE.Mesh(new THREE.ConeGeometry(4, 5, 4), makeMaterial(0x5a4632)); t.position.set(-7 + i * 7, 2.5, 0); group.add(t); }
    } else if (kind === "palace" || kind === "office") {
      box(10, 4, 7, 0, 0); roofAt(12, 9, 0, 0, 3);
    } else if (kind === "port") {
      box(10, 2, 8, 0, 0, makeMaterial(0x3a2b20)); const mast = new THREE.Mesh(new THREE.CylinderGeometry(.3, .3, 10, 5), gold); mast.position.set(0, 5, 0); group.add(mast);
    } else {
      for (let i = 0; i < 3; i += 1) { box(5, 3.2, 4, -6 + i * 6, (i % 2 ? 2 : -2), wood); roofAt(6, 5, -6 + i * 6, (i % 2 ? 2 : -2), 2); }
    }
  }

  function chooseDistrict(id) {
    const d = (payload.districts || []).find((x) => x.districtId === id);
    if (!d) return;
    selectedDistrict = d;
    setMode("street");
  }

  function streetDeps(d) {
    const group = new THREE.Group();
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(110, 80, 18, 14), new THREE.MeshStandardMaterial({ color: 0x241d15, roughness: 1 }));
    ground.rotation.x = -Math.PI / 2; group.add(ground);
    const road = new THREE.Mesh(new THREE.PlaneGeometry(12, 80), new THREE.MeshStandardMaterial({ color: 0x57452e, roughness: .95 }));
    road.rotation.x = -Math.PI / 2; road.position.y = .08; group.add(road);
    // 两侧屋舍/摊铺
    const house = (x, z, w, h, d2, color) => {
      const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d2), new THREE.MeshStandardMaterial({ color, roughness: .95 })); b.position.set(x, h / 2, z); group.add(b);
      const r = new THREE.Mesh(new THREE.ConeGeometry(Math.max(w, d2) * .78, 3, 4), new THREE.MeshStandardMaterial({ color: 0x1a120d, roughness: .95 })); r.rotation.y = Math.PI / 4; r.position.set(x, h + 1.5, z); group.add(r);
    };
    for (let i = 0; i < 5; i += 1) { house(-25, -26 + i * 13, 12, 5 + (i % 2), 9, 0x3a2b20); house(25, -26 + i * 13, 12, 5 + ((i + 1) % 2), 9, 0x2e2720); }
    // 区划主体
    const center = new THREE.Group(); center.position.set(0, 0, -6); center.scale.setScalar(1.5); buildDistrictCluster(center, d.kind, 0); group.add(center);
    // 摊、树、灯、人
    for (let i = 0; i < 6; i += 1) {
      const stall = new THREE.Mesh(new THREE.BoxGeometry(4, 2.2, 2.5), new THREE.MeshStandardMaterial({ color: 0x4a3624, roughness: 1 })); stall.position.set(-9 + (i % 2) * 18, 1.1, -20 + i * 8); group.add(stall);
      const canopy = new THREE.Mesh(new THREE.ConeGeometry(4, 2.4, 4), new THREE.MeshStandardMaterial({ color: 0x6a2f25, roughness: 1 })); canopy.rotation.y = Math.PI / 4; canopy.position.set(stall.position.x, 3.5, stall.position.z); group.add(canopy);
    }
    for (let i = 0; i < 5; i += 1) {
      const tx = -42 + (i * 21) % 84, tz = -34 + (i * 17) % 68;
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(.35, .5, 4, 5), new THREE.MeshStandardMaterial({ color: 0x201812, roughness: 1 })); trunk.position.set(tx, 2, tz); group.add(trunk);
      const crown = new THREE.Mesh(new THREE.ConeGeometry(2.4, 5, 6), new THREE.MeshStandardMaterial({ color: 0x1d2a21, roughness: 1 })); crown.position.set(tx, 5.5, tz); group.add(crown);
    }
    for (let i = 0; i < 8; i += 1) {
      const lamp = new THREE.Mesh(new THREE.SphereGeometry(.4, 8, 6), new THREE.MeshStandardMaterial({ color: 0xf0b36a, emissive: 0xff8438, emissiveIntensity: 1.4 }));
      lamp.position.set(-8 + (i % 2) * 16, 4, -28 + i * 7); group.add(lamp);
    }
    for (let i = 0; i < 14; i += 1) { try { addPerson(group, -8 + (i % 2 ? 1 : -1) * (4 + (i % 3) * 2), -30 + i * 5, i * 1.7); } catch { /* ignore */ } }
    return group;
  }

  function clearTravelMarker() {
    if (!travelMarker) return;
    try { disposeScene(travelMarker.obj); } catch { /* ignore */ }
    travelMarker = null;
  }

  function playTravel(fromId, toId, duration = 2400) {
    const from = nodePositions.get(String(fromId || ""));
    const to = nodePositions.get(String(toId || ""));
    if (!from || !to || from.distanceTo(to) < 1) return false;
    clearTravelMarker();
    const group = new THREE.Group();
    const core = new THREE.Mesh(new THREE.SphereGeometry(1.25, 16, 12), new THREE.MeshBasicMaterial({ color: 0xf0c17e }));
    group.add(core);
    const halo = new THREE.Mesh(new THREE.SphereGeometry(3.2, 16, 12), new THREE.MeshBasicMaterial({ color: 0xd2ad70, transparent: true, opacity: .22, depthWrite: false }));
    group.add(halo);
    const ring = new THREE.Mesh(new THREE.RingGeometry(2.4, 2.9, 24), new THREE.MeshBasicMaterial({ color: 0xe2a25f, transparent: true, opacity: .7, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2; group.add(ring);
    group.position.set(from.x, heightAt(from.x, from.z) + 6, from.z);
    realmGroup?.add(group);
    travelMarker = { obj: group, from: from.clone(), to: to.clone(), start: performance.now(), duration: Math.max(800, Number(duration) || 2400) };
    targetRadius = Math.min(targetRadius, 150);
    return true;
  }

  function setMode(next) {
    if (next === "street" && !selectedDistrict) return;
    mode = next;
    dynamic.length = 0;
    clearMarkers();
    if (realmGroup) { root.remove(realmGroup); disposeScene(realmGroup); realmGroup = null; }
    clearGroup(cityGroup); cityGroup = null;
    clearGroup(streetGroup); streetGroup = null;
    clickables.length = 0;
    if (next === "realm") {
      buildRealm();
      theta = -.55; phi = .76;
    } else if (next === "street") {
      streetGroup = streetDeps(selectedDistrict); root.add(streetGroup);
      addMarker(selectedDistrict.zh || selectedDistrict.en || "", streetGroup, selectedDistrict.districtId, "current", 24);
      theta = -.48; phi = .92; radius = 62;
    } else {
      cityGroup = cityDeps(); root.add(cityGroup);
      addMarker(en ? (payload.current?.name || "This city") : (payload.current?.name || "本城"), cityGroup, payload.current?.regionId || "", "current", 20);
      theta = -.8; phi = .9;
    }
    targetTheta = theta; targetPhi = phi; targetRadius = radius;
    const bar = ui?.querySelector(".world3d-streetbar");
    if (bar) bar.hidden = next !== "street";
    const name = ui?.querySelector("#world3dStreetName");
    if (name) name.textContent = next === "street" ? (selectedDistrict?.zh || selectedDistrict?.en || "") : "";
    const streetBtn = ui?.querySelector('[data-w3d="street"]');
    if (streetBtn) { streetBtn.disabled = !selectedDistrict; streetBtn.classList.toggle("active", next === "street"); }
    ui?.querySelectorAll("[data-w3d]").forEach((b) => b.classList.toggle("active", b.dataset.w3d === next));
  }

  const ui = overlay();
  buildRealm();

  function updateCamera() {
    theta += (targetTheta - theta) * .08; phi += (targetPhi - phi) * .08; radius += (targetRadius - radius) * .08;
    phi = Math.max(.25, Math.min(1.35, phi));
    const x = radius * Math.sin(phi) * Math.sin(theta);
    const y = radius * Math.cos(phi);
    const z = radius * Math.sin(phi) * Math.cos(theta);
    camera.position.set(x, Math.max(6, y), z);
    camera.lookAt(0, 4, 0);
  }

  function onResize() {
    const w = host.clientWidth || 360, h = host.clientHeight || 340;
    renderer.setSize(w, h, false);
    camera.aspect = w / Math.max(1, h); camera.updateProjectionMatrix();
  }
  const ro = new ResizeObserver(onResize); ro.observe(host); onResize();

  function pick(clientX, clientY) {
    const rect = renderer.domElement.getBoundingClientRect();
    pointer.x = ((clientX - rect.left) / Math.max(1, rect.width)) * 2 - 1;
    pointer.y = -((clientY - rect.top) / Math.max(1, rect.height)) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    const hits = raycaster.intersectObjects(clickables, true);
    if (!hits.length) return null;
    let obj = hits[0].object;
    while (obj && !obj.userData?.regionId && !obj.userData?.districtId) obj = obj.parent;
    return obj;
  }

  function onDown(e) {
    if (!e.isPrimary) return; dragging = true; moved = 0; lastX = e.clientX; lastY = e.clientY;
    renderer.domElement.setPointerCapture?.(e.pointerId);
  }
  function onMove(e) {
    if (!dragging) {
      if (TIER !== "low" && e.pointerType !== "touch") {
        const hit = pick(e.clientX, e.clientY);
        renderer.domElement.style.cursor = hit ? "pointer" : "grab";
      }
      return;
    }
    const dx = e.clientX - lastX, dy = e.clientY - lastY; lastX = e.clientX; lastY = e.clientY;
    moved += Math.abs(dx) + Math.abs(dy);
    targetTheta -= dx * .007; targetPhi -= dy * .005;
  }
  function onUp(e) {
    if (!dragging) return; dragging = false;
    if (moved < 6) {
      const hit = pick(e.clientX, e.clientY);
      if (hit?.userData?.regionId) opts.onNode?.(hit.userData.regionId);
      else if (hit?.userData?.districtId) chooseDistrict(hit.userData.districtId);
    }
  }
  function onWheel(e) {
    e.preventDefault();
    targetRadius = Math.max(65, Math.min(230, targetRadius + (e.deltaY > 0 ? 12 : -12)));
  }
  function onDouble(e) {
    const now = Date.now();
    if (now - lastTap < 320) { setMode("city"); lastTap = 0; } else lastTap = now;
    e.preventDefault();
  }
  renderer.domElement.addEventListener("pointerdown", onDown);
  renderer.domElement.addEventListener("pointermove", onMove);
  renderer.domElement.addEventListener("pointerup", onUp);
  renderer.domElement.addEventListener("pointercancel", () => { dragging = false; });
  renderer.domElement.addEventListener("wheel", onWheel, { passive: false });
  renderer.domElement.addEventListener("dblclick", onDouble);

  let lastDraw = 0, raf = 0, fpsFrames = 0, fpsStart = 0, lowQuality = false;
  function loop(now) {
    if (disposed) return;
    raf = requestAnimationFrame(loop);
    if (document.hidden || now - lastDraw < FRAME_MS) return;
    lastDraw = now;
    fpsFrames += 1;
    if (!fpsStart) fpsStart = now;
    if (!lowQuality && now - fpsStart > 3600 && fpsFrames > 12) {
      const fps = fpsFrames / ((now - fpsStart) / 1000);
      host.dataset.fps = fps.toFixed(0);
      if (fps < 20) { lowQuality = true; try { renderer.setPixelRatio(1); renderer.setSize(host.clientWidth || 360, host.clientHeight || 340, false); } catch { /* ignore */ } }
      fpsStart = now; fpsFrames = 0;
    }
    const t = now / 1000;
    for (const d of dynamic) {
      if (d.walk) {
        d.obj.position.x = d.baseX + Math.sin(t * .22 + d.phase) * d.range;
        d.obj.position.z = d.baseZ + Math.cos(t * .17 + d.phase) * d.range * .35;
        d.obj.rotation.y = Math.atan2(Math.cos(t * .22 + d.phase), -Math.sin(t * .17 + d.phase) * .35);
        d.obj.position.y = d.baseY + Math.abs(Math.sin(t * 1.8 + d.phase)) * .14;
      } else {
        d.obj.position.y = d.baseY + Math.sin(t * 1.6 + d.phase) * .35;
      }
    }
    if (travelMarker) {
      const p = Math.max(0, Math.min(1, (now - travelMarker.start) / travelMarker.duration));
      const x = travelMarker.from.x + (travelMarker.to.x - travelMarker.from.x) * p;
      const z = travelMarker.from.z + (travelMarker.to.z - travelMarker.from.z) * p;
      travelMarker.obj.position.set(x, heightAt(x, z) + 6 + Math.sin(p * Math.PI) * 5, z);
      travelMarker.obj.rotation.y = t * 1.2;
      if (p >= 1) clearTravelMarker();
    }
    updateCamera();
    renderer.render(scene, camera);
    if (markers.length) {
      const w = host.clientWidth || 360, h = host.clientHeight || 340;
      const v = new THREE.Vector3();
      for (const m of markers) {
        if (!m.obj) continue;
        m.obj.getWorldPosition(v); v.y += m.dy; v.project(camera);
        const px = (v.x * .5 + .5) * w, py = (-v.y * .5 + .5) * h;
        const visible = v.z < 1 && v.z > -1 && py > 82 && py < h - 24 && px > 26 && px < w - 26;
        m.el.style.display = visible ? "" : "none";
        m.el.style.left = px.toFixed(1) + "px";
        m.el.style.top = py.toFixed(1) + "px";
      }
    }
  }
  raf = requestAnimationFrame(loop);

  function dispose() {
    disposed = true; clearTravelMarker(); cancelAnimationFrame(raf); ro.disconnect();
    renderer.domElement.removeEventListener("pointerdown", onDown);
    renderer.domElement.removeEventListener("pointermove", onMove);
    renderer.domElement.removeEventListener("pointerup", onUp);
    renderer.domElement.removeEventListener("wheel", onWheel);
    renderer.domElement.removeEventListener("dblclick", onDouble);
    disposeScene(scene); renderer.dispose();
    try { renderer.forceContextLoss?.(); } catch { /* ignore */ }
    host.innerHTML = "";
    host.__world3d = null;
  }
  const api = { dispose, setMode, playTravel, setData(next) { payload = next || payload; setMode(mode); }, renderer };
  host.__world3d = api;
  return api;
}
