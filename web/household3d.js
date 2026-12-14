/* 《人间》家宅星图 · Three.js 家户关系三维视图。
 * 输入 /v1/family/lifecycle：member 姓名、配偶、子女；不读取隐私数据。
 */
import * as THREE from "./vendor/three/three.module.min.js";

const TIER = (() => {
  try { const forced = localStorage.getItem("renjian.quality"); if (forced === "low" || forced === "mid" || forced === "high") return forced; } catch { /* ignore */ }
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return "low";
  if (Number(navigator.deviceMemory || 8) <= 2 || Number(navigator.hardwareConcurrency || 4) <= 2) return "low";
  return matchMedia("(pointer: coarse)").matches ? "mid" : "high";
})();
function hash(x, y) { const v = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123; return v - Math.floor(v); }
function noise(x, y) { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi; const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf); return (hash(xi, yi) * (1 - u) + hash(xi + 1, yi) * u) * (1 - v) + (hash(xi, yi + 1) * (1 - u) + hash(xi + 1, yi + 1) * u) * v; }
function fbm(x, y) { let v = 0, a = .5; for (let i = 0; i < 4; i += 1) { v += a * noise(x, y); x = x * 2.03 + 5.1; y = y * 2.03 + 8.3; a *= .5; } return v; }
function escapeText(value) { return String(value == null ? "" : value).replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch] || ch)); }
function disposeScene(scene) { scene.traverse((o) => { o.geometry?.dispose?.(); const m = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : []; for (const x of m) { x.map?.dispose?.(); x.dispose?.(); } }); }
function discTexture() {
  const c = document.createElement("canvas"); c.width = c.height = 128; const g = c.getContext("2d");
  const grad = g.createRadialGradient(64, 64, 0, 64, 64, 64); grad.addColorStop(0, "rgba(255,235,196,.9)"); grad.addColorStop(.3, "rgba(210,173,112,.35)"); grad.addColorStop(1, "rgba(210,173,112,0)");
  g.fillStyle = grad; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export function mountHousehold3D(host, data, opts = {}) {
  if (host.__house3d) { try { host.__house3d.dispose(); } catch { /* ignore */ } }
  const en = opts.locale === "en";
  const members = (data.members || []).slice(0, 12);
  const playerId = opts.playerId || "";
  if (!members.length) { host.innerHTML = `<p class="muted" style="padding:24px 12px">${en ? "No household members to chart." : "暂无家人可入星图。"}</p>`; return null; }
  const renderer = new THREE.WebGLRenderer({ antialias: TIER !== "low", alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(TIER === "high" ? 1.8 : 1.25, window.devicePixelRatio || 1));
  renderer.setClearColor(0x000000, 0);
  renderer.domElement.className = "world3d-canvas";
  host.innerHTML = ""; host.appendChild(renderer.domElement);
  const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0x0d0b08, .005);
  scene.add(new THREE.AmbientLight(0xf4dcb0, 3.4));
  const key = new THREE.DirectionalLight(0xffe2b8, 4.8); key.position.set(-30, 55, 40); scene.add(key);
  const rim = new THREE.DirectionalLight(0x7d9d9a, 1.4); rim.position.set(50, 20, -60); scene.add(rim);
  const camera = new THREE.PerspectiveCamera(42, 1, .1, 500);
  const root = new THREE.Group(); scene.add(root);
  const markers = [];
  const nodes = [];

  // 家宅地面：同心圆与四向道路
  const floor = new THREE.Mesh(new THREE.CircleGeometry(48, 64), new THREE.MeshStandardMaterial({ color: 0x211b14, roughness: .95, emissive: 0x1a130d, emissiveIntensity: .5 }));
  floor.rotation.x = -Math.PI / 2; root.add(floor);
  for (const r of [16, 30, 42]) {
    const ring = new THREE.Mesh(new THREE.RingGeometry(r - .12, r + .12, 64), new THREE.MeshBasicMaterial({ color: 0xd2ad70, transparent: true, opacity: r === 30 ? .3 : .16, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2; ring.position.y = .05; root.add(ring);
  }
  for (const [x, z, w, d] of [[0, 0, 3, 86], [0, 0, 86, 3]]) {
    const road = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshBasicMaterial({ color: 0x5b472e, transparent: true, opacity: .5 }));
    road.rotation.x = -Math.PI / 2; road.position.y = .03; root.add(road);
  }
  // 祖堂
  const hall = new THREE.Mesh(new THREE.BoxGeometry(12, 4, 8), new THREE.MeshStandardMaterial({ color: 0x3b251b, roughness: .95, emissive: 0x1f110b, emissiveIntensity: .4 }));
  hall.position.set(0, 2, -34); root.add(hall);
  const roof = new THREE.Mesh(new THREE.ConeGeometry(9, 5, 4), new THREE.MeshStandardMaterial({ color: 0x1a110b, roughness: .95 }));
  roof.rotation.y = Math.PI / 4; roof.position.set(0, 6.5, -34); root.add(roof);

  // 成员节点
  const n = members.length;
  members.forEach((m, i) => {
    const isPlayer = m.characterId === playerId || (!playerId && !m.isNpc);
    const t = n === 1 ? 0 : i / (n - 1);
    const ang = -Math.PI / 2 + t * Math.PI * 2;
    const rad = isPlayer ? 0 : 18 + (i % 3) * 7;
    const x = Math.cos(ang) * rad, z = Math.sin(ang) * rad;
    const y = .3;
    const group = new THREE.Group(); group.position.set(x, y, z); group.userData.member = m;
    const ring = new THREE.Mesh(new THREE.CircleGeometry(isPlayer ? 6 : 3.2, 32), new THREE.MeshBasicMaterial({ color: isPlayer ? 0xb64f3d : 0x9b7a4e, transparent: true, opacity: isPlayer ? .5 : .3, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2; ring.position.y = .02; group.add(ring);
    const base = new THREE.Mesh(new THREE.CylinderGeometry(isPlayer ? 1.7 : 1, isPlayer ? 2.2 : 1.4, isPlayer ? 3.2 : 2.2, 8), new THREE.MeshStandardMaterial({ color: isPlayer ? 0xc9a15e : 0x8d7554, emissive: isPlayer ? 0x6b2a1e : 0x2c2116, emissiveIntensity: .6 }));
    base.position.y = isPlayer ? 1.6 : 1.1; group.add(base);
    const gem = new THREE.Mesh(new THREE.SphereGeometry(isPlayer ? 1.6 : .9, 16, 12), new THREE.MeshStandardMaterial({ color: isPlayer ? 0xf2c481 : 0xd2ad70, emissive: isPlayer ? 0xb65a34 : 0x59401f, emissiveIntensity: .7 }));
    gem.position.y = isPlayer ? 4.1 : 2.9; group.add(gem);
    root.add(group); nodes.push({ group, m });
    const el = document.createElement("button"); el.type = "button"; el.className = "world3d-label" + (isPlayer ? " current" : ""); el.textContent = String(m.name || "").slice(0, 10);
    el.addEventListener("click", () => { const d = host.querySelector("#householdDetail"); if (d) d.innerHTML = `<b>${escapeText(m.name || "")}</b><span>${isPlayer ? (en ? "this life" : "此身") : (en ? "household kin" : "同户家人")}</span>`; opts.onMember?.(m); });
    markers.push({ el, obj: group, dy: isPlayer ? 7.5 : 5.2 });
  });
  // 关系线：所有非玩家成员连到玩家/户主
  const centerNode = nodes.find((x) => x.m.characterId === playerId) || nodes.find((x) => !x.m.isNpc) || nodes[0];
  for (const n2 of nodes) {
    if (n2 === centerNode) continue;
    const a = centerNode.group.position, b = n2.group.position;
    const mid = new THREE.Vector3((a.x + b.x) / 2, 2 + Math.min(6, a.distanceTo(b) * .12), (a.z + b.z) / 2);
    const curve = new THREE.QuadraticBezierCurve3(new THREE.Vector3(a.x, 1, a.z), mid, new THREE.Vector3(b.x, 1, b.z));
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 16, .09, 5, false), new THREE.MeshBasicMaterial({ color: 0xd2ad70, transparent: true, opacity: .4 }));
    root.add(tube);
  }
  // 星尘
  const sg = new THREE.BufferGeometry(); const sp = new Float32Array(240 * 3);
  for (let i = 0; i < 240; i += 1) { sp[i * 3] = (Math.random() - .5) * 220; sp[i * 3 + 1] = 25 + Math.random() * 70; sp[i * 3 + 2] = -80 + Math.random() * 40; }
  sg.setAttribute("position", new THREE.BufferAttribute(sp, 3)); root.add(new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xd2ad70, size: .5, transparent: true, opacity: .45 })));
  const sun = new THREE.Sprite(new THREE.SpriteMaterial({ map: discTexture(), transparent: true, depthWrite: false })); sun.position.set(52, 38, -70); sun.scale.set(40, 40, 1); root.add(sun);

  const ui = document.createElement("div"); ui.className = "world3d-ui"; ui.innerHTML = `<div class="world3d-top"><div class="world3d-title"><b>${en ? "HOUSEHOLD CONSTELLATION" : "家 宅 星 图"}</b><span>${en ? "drag · wheel · kin lines" : "拖拽 · 滚轮 · 亲缘连线"}</span></div></div><div class="world3d-labels house3d-labels"></div><div class="house3d-detail" id="householdDetail">${en ? "Tap a member." : "点一位家人。"}</div><div class="world3d-legend"><span><i class="dot capital"></i>${en ? "you" : "此身"}</span><span><i class="dot city"></i>${en ? "kin" : "家人"}</span><span><i class="line"></i>${en ? "bond" : "亲缘"}</span></div>`;
  host.appendChild(ui);
  const layer = host.querySelector(".house3d-labels"); if (layer) for (const m of markers) layer.appendChild(m.el);

  let radius = 96, theta = -.45, phi = .92, tr = radius, tt = theta, tp = phi, drag = false, lx = 0, ly = 0;
  function resize() { const w = Math.max(1, host.clientWidth), h = Math.max(1, host.clientHeight); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
  try { new ResizeObserver(resize).observe(host); } catch { /* ignore */ }
  window.addEventListener("resize", resize); resize();
  function down(e) { drag = true; lx = e.clientX; ly = e.clientY; }
  function move(e) { if (!drag) return; const dx = e.clientX - lx, dy = e.clientY - ly; lx = e.clientX; ly = e.clientY; tt -= dx * .007; tp -= dy * .005; }
  function up() { drag = false; }
  function wheel(e) { e.preventDefault(); tr = Math.max(45, Math.min(190, tr + (e.deltaY > 0 ? 9 : -9))); }
  renderer.domElement.addEventListener("pointerdown", down); renderer.domElement.addEventListener("pointermove", move); window.addEventListener("pointerup", up); renderer.domElement.addEventListener("wheel", wheel, { passive: false });
  let raf = 0, last = 0, disposed = false;
  function loop(now) {
    if (disposed) return; raf = requestAnimationFrame(loop);
    if (document.hidden || now - last < (TIER === "high" ? 22 : 34)) return; last = now;
    theta += (tt - theta) * .08; phi += (tp - phi) * .08; radius += (tr - radius) * .08; phi = Math.max(.25, Math.min(1.25, phi));
    camera.position.set(radius * Math.sin(phi) * Math.sin(theta), Math.max(4, radius * Math.cos(phi)), radius * Math.sin(phi) * Math.cos(theta));
    camera.lookAt(0, 2, 0); renderer.render(scene, camera);
    const w = host.clientWidth, h = host.clientHeight, v = new THREE.Vector3();
    for (const m of markers) { m.obj.getWorldPosition(v); v.y += m.dy; v.project(camera); const px = (v.x * .5 + .5) * w, py = (-v.y * .5 + .5) * h; const vis = v.z < 1 && v.z > -1 && py > 54 && py < h - 26 && px > 24 && px < w - 24; m.el.style.display = vis ? "" : "none"; m.el.style.left = px.toFixed(1) + "px"; m.el.style.top = py.toFixed(1) + "px"; }
  }
  raf = requestAnimationFrame(loop);
  function dispose() { disposed = true; cancelAnimationFrame(raf); window.removeEventListener("resize", resize); window.removeEventListener("pointerup", up); disposeScene(scene); renderer.dispose(); try { renderer.forceContextLoss(); } catch { /* ignore */ } host.innerHTML = ""; host.__house3d = null; }
  const api = { dispose, renderer }; host.__house3d = api; return api;
}
