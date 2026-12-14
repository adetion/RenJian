/* 《人间》本世行迹 · Three.js 三维卷轴。
 * 从 /v1/life/story 的 places 生成一条可旋转的水墨行迹；无外部模型。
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
function fbm(x, y) { let v = 0, a = .5; for (let i = 0; i < 4; i += 1) { v += a * noise(x, y); x = x * 2.03 + 7.7; y = y * 2.03 + 3.1; a *= .5; } return v; }
function hAt(x, z) { return (fbm(x * .035 + 4, z * .035 + 9) - .5) * 8; }
function escapeText(value) { return String(value == null ? "" : value).replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch] || ch)); }
function disposeScene(scene) { scene.traverse((o) => { o.geometry?.dispose?.(); const m = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : []; for (const x of m) { x.map?.dispose?.(); x.dispose?.(); } }); }
function discTexture() {
  const c = document.createElement("canvas"); c.width = c.height = 128; const g = c.getContext("2d");
  const grad = g.createRadialGradient(64, 64, 0, 64, 64, 64); grad.addColorStop(0, "rgba(255,235,196,.9)"); grad.addColorStop(.3, "rgba(210,173,112,.35)"); grad.addColorStop(1, "rgba(210,173,112,0)");
  g.fillStyle = grad; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export function mountLife3D(host, data, opts = {}) {
  if (host.__life3d) { try { host.__life3d.dispose(); } catch { /* ignore */ } }
  const en = opts.locale === "en";
  const places = (data.places || []).filter((p) => p && p.label).slice(0, 14);
  if (!places.length) { host.innerHTML = `<p class="muted" style="padding:24px 12px">${en ? "No places recorded in this life yet." : "本世尚无行迹可绘。"}</p>`; return null; }
  const renderer = new THREE.WebGLRenderer({ antialias: TIER !== "low", alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(TIER === "high" ? 1.8 : 1.25, window.devicePixelRatio || 1));
  renderer.setClearColor(0x000000, 0);
  renderer.domElement.className = "world3d-canvas";
  host.innerHTML = ""; host.appendChild(renderer.domElement);
  const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0x0d0b08, .0045);
  scene.add(new THREE.AmbientLight(0xf4dcb0, 3.6));
  const key = new THREE.DirectionalLight(0xffe2b8, 5); key.position.set(-30, 60, 35); scene.add(key);
  const rim = new THREE.DirectionalLight(0x7d9d9a, 1.5); rim.position.set(45, 20, -60); scene.add(rim);
  const camera = new THREE.PerspectiveCamera(40, 1, .1, 500);
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2(-2, -2);
  const root = new THREE.Group(); scene.add(root);
  const nodes = []; const markers = [];
  const routePts = [];

  // 地形
  const geo = new THREE.PlaneGeometry(180, 100, TIER === "high" ? 54 : 32, TIER === "high" ? 34 : 20);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position; const colors = new Float32Array(pos.count * 3);
  const low = new THREE.Color(0x1d2523), high = new THREE.Color(0x5f5a45);
  for (let i = 0; i < pos.count; i += 1) {
    const x = pos.getX(i), z = pos.getZ(i); const h = hAt(x, z) - 5; pos.setY(i, h);
    const t = Math.max(0, Math.min(1, (h + 8) / 16)); const c = low.clone().lerp(high, t * .7);
    colors[i * 3] = c.r; colors[i * 3 + 1] = c.g; colors[i * 3 + 2] = c.b;
  }
  geo.setAttribute("color", new THREE.BufferAttribute(colors, 3)); geo.computeVertexNormals();
  root.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95, emissive: 0x231b12, emissiveIntensity: .5 })));

  // 行迹节点
  const n = places.length;
  places.forEach((p, i) => {
    const t = n === 1 ? .5 : i / (n - 1);
    const x = -64 + t * 128;
    const z = Math.sin(i * 1.15 + .4) * 17 + (i % 2 ? 5 : -4);
    const y = hAt(x, z) + 2;
    routePts.push(new THREE.Vector3(x, y + 1.3, z));
    const group = new THREE.Group(); group.position.set(x, y, z);
    group.userData.place = p.label;
    const ring = new THREE.Mesh(new THREE.CircleGeometry(3.4 + Math.min(4, Number(p.visits || 1)) * .35, 32), new THREE.MeshBasicMaterial({ color: 0xb64f3d, transparent: true, opacity: .55, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2; ring.position.y = .06; group.add(ring);
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(.6, .85, 2.8, 8), new THREE.MeshStandardMaterial({ color: 0x9b7a4e, emissive: 0x4b2f1c, emissiveIntensity: .4 }));
    stem.position.y = 1.4; group.add(stem);
    const gem = new THREE.Mesh(new THREE.SphereGeometry(1.3, 16, 12), new THREE.MeshStandardMaterial({ color: 0xe9c17e, emissive: 0x9a5c30, emissiveIntensity: .7 }));
    gem.position.y = 3.4; group.add(gem);
    root.add(group); nodes.push({ group, p });
    const el = document.createElement("button"); el.type = "button"; el.className = "world3d-label life3d-label"; el.textContent = String(p.label).slice(0, 12);
    el.addEventListener("click", () => { const d = host.querySelector("#life3dDetail"); if (d) d.innerHTML = `<b>${escapeText(p.label)}</b><span>${en ? "visited " : "到访 "}${Number(p.visits || 0)}${en ? " times" : " 次"}</span>`; opts.onPlace?.(p); });
    markers.push({ el, obj: group, dy: 7 });
  });
  const route = new THREE.CatmullRomCurve3(routePts);
  const tube = new THREE.Mesh(new THREE.TubeGeometry(route, Math.max(20, n * 10), .13, 5, false), new THREE.MeshBasicMaterial({ color: 0xd2ad70, transparent: true, opacity: .55 }));
  root.add(tube);

  // 星辰/日轮
  const sg = new THREE.BufferGeometry(); const sp = new Float32Array(260 * 3);
  for (let i = 0; i < 260; i += 1) { sp[i * 3] = (Math.random() - .5) * 240; sp[i * 3 + 1] = 30 + Math.random() * 70; sp[i * 3 + 2] = -90 + Math.random() * 40; }
  sg.setAttribute("position", new THREE.BufferAttribute(sp, 3)); root.add(new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xd2ad70, size: .55, transparent: true, opacity: .5 })));
  const sun = new THREE.Sprite(new THREE.SpriteMaterial({ map: discTexture(), transparent: true, depthWrite: false })); sun.position.set(55, 40, -75); sun.scale.set(42, 42, 1); root.add(sun);

  // overlay
  const ui = document.createElement("div"); ui.className = "world3d-ui"; ui.innerHTML = `<div class="world3d-top"><div class="world3d-title"><b>${en ? "A LIFE IN PLACES" : "本 世 行 迹"}</b><span>${en ? "drag · wheel" : "拖拽 · 滚轮 · 行迹成卷"}</span></div></div><div class="world3d-labels life3d-labels"></div><div class="life3d-detail" id="life3dDetail">${en ? "Tap a place to read it." : "点一处行迹，读它。"}</div><div class="world3d-legend"><span><i class="dot capital"></i>${en ? "place" : "行迹"}</span><span><i class="line"></i>${en ? "road of a life" : "一生所经"}</span></div>`;
  host.appendChild(ui);
  const labelLayer = host.querySelector(".life3d-labels");
  if (labelLayer) for (const m of markers) labelLayer.appendChild(m.el);

  let radius = 118, theta = -.35, phi = .86, tr = radius, tt = theta, tp = phi, drag = false, lx = 0, ly = 0, moved = 0;
  function resize() { const w = Math.max(1, host.clientWidth), h = Math.max(1, host.clientHeight); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
  try { new ResizeObserver(resize).observe(host); } catch { /* ignore */ }
  window.addEventListener("resize", resize); resize();
  function down(e) { drag = true; moved = 0; lx = e.clientX; ly = e.clientY; }
  function move(e) { if (!drag) return; const dx = e.clientX - lx, dy = e.clientY - ly; lx = e.clientX; ly = e.clientY; moved += Math.abs(dx) + Math.abs(dy); tt -= dx * .007; tp -= dy * .005; }
  function up() { drag = false; }
  function wheel(e) { e.preventDefault(); tr = Math.max(60, Math.min(230, tr + (e.deltaY > 0 ? 10 : -10))); }
  renderer.domElement.addEventListener("pointerdown", down); renderer.domElement.addEventListener("pointermove", move); window.addEventListener("pointerup", up); renderer.domElement.addEventListener("wheel", wheel, { passive: false });
  let raf = 0, last = 0, disposed = false;
  function loop(now) {
    if (disposed) return; raf = requestAnimationFrame(loop);
    if (document.hidden || now - last < (TIER === "high" ? 22 : 34)) return; last = now;
    theta += (tt - theta) * .08; phi += (tp - phi) * .08; radius += (tr - radius) * .08; phi = Math.max(.3, Math.min(1.25, phi));
    camera.position.set(radius * Math.sin(phi) * Math.sin(theta), Math.max(4, radius * Math.cos(phi)), radius * Math.sin(phi) * Math.cos(theta));
    camera.lookAt(0, 1, 0); renderer.render(scene, camera);
    const w = host.clientWidth, h = host.clientHeight, v = new THREE.Vector3();
    for (const m of markers) { m.obj.getWorldPosition(v); v.y += m.dy; v.project(camera); const px = (v.x * .5 + .5) * w, py = (-v.y * .5 + .5) * h; const vis = v.z < 1 && v.z > -1 && py > 54 && py < h - 26 && px > 26 && px < w - 26; m.el.style.display = vis ? "" : "none"; m.el.style.left = px.toFixed(1) + "px"; m.el.style.top = py.toFixed(1) + "px"; }
  }
  raf = requestAnimationFrame(loop);
  function dispose() { disposed = true; cancelAnimationFrame(raf); window.removeEventListener("resize", resize); window.removeEventListener("pointerup", up); disposeScene(scene); renderer.dispose(); try { renderer.forceContextLoss(); } catch { /* ignore */ } host.innerHTML = ""; host.__life3d = null; }
  const api = { dispose, renderer }; host.__life3d = api; return api;
}
