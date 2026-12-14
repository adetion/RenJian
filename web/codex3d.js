/* 《人间》风物志 · 三维区域小品：按地形/城邑类型生成一帧可旋转山水。
 * 仅表现层，不声称考古复原。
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
function fbm(x, y) { let v = 0, a = .5; for (let i = 0; i < 4; i += 1) { v += a * noise(x, y); x = x * 2.03 + 6.7; y = y * 2.03 + 2.9; a *= .5; } return v; }
function escapeText(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch] || ch));
}
function disposeScene(scene) { scene.traverse((o) => { o.geometry?.dispose?.(); const m = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : []; for (const x of m) { x.map?.dispose?.(); x.dispose?.(); } }); }

export function mountCodex3D(host, region, opts = {}) {
  if (host.__codex3d) { try { host.__codex3d.dispose(); } catch { /* ignore */ } }
  if (TIER === "low") { host.innerHTML = `<p class="muted" style="padding:18px 10px">${opts.locale === "en" ? "This device keeps the paper gazetteer." : "此设备保留纸面风物志。"}</p>`; return null; }
  const en = opts.locale === "en";
  const renderer = new THREE.WebGLRenderer({ antialias: TIER !== "low", alpha: true, powerPreference: "low-power" });
  renderer.setPixelRatio(Math.min(1.5, window.devicePixelRatio || 1));
  renderer.setClearColor(0x000000, 0);
  renderer.domElement.className = "world3d-canvas";
  host.innerHTML = ""; host.appendChild(renderer.domElement);
  const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0x0d0b08, .008);
  scene.add(new THREE.AmbientLight(0xf2dcae, 3.8)); const key = new THREE.DirectionalLight(0xffe1b5, 5.2); key.position.set(-30, 55, 35); scene.add(key);
  const rim = new THREE.DirectionalLight(0x7d9d9a, 1.5); rim.position.set(45, 20, -60); scene.add(rim);
  const camera = new THREE.PerspectiveCamera(42, 1, .1, 400); const root = new THREE.Group(); scene.add(root);
  const terrainType = String(region.terrain || "plain");
  const palette = terrainType === "water" || terrainType === "coast" ? [0x15363a, 0x1f5054] : terrainType === "desert" || terrainType === "steppe" ? [0x3e321f, 0x75603b] : terrainType === "mountain" ? [0x1c2524, 0x4d4e3c] : [0x1d2a22, 0x4d5a3c];
  const geo = new THREE.PlaneGeometry(140, 100, TIER === "high" ? 48 : 28, TIER === "high" ? 32 : 18); geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i += 1) { const x = pos.getX(i), z = pos.getZ(i); pos.setY(i, (fbm(x * .025 + 3, z * .025 + 8) - .5) * (terrainType === "mountain" ? 34 : 10) - 4); }
  geo.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({ color: palette[1], roughness: .95, emissive: palette[0], emissiveIntensity: .6 }); root.add(new THREE.Mesh(geo, mat));
  if (terrainType === "water" || terrainType === "coast") {
    const w = new THREE.Mesh(new THREE.PlaneGeometry(150, 110), new THREE.MeshStandardMaterial({ color: 0x1c555a, emissive: 0x0a2c30, emissiveIntensity: .5, transparent: true, opacity: .75, roughness: .25 })); w.rotation.x = -Math.PI / 2; w.position.y = -2; root.add(w);
  }
  // 山峦
  for (let i = 0; i < (terrainType === "mountain" ? 8 : 4); i += 1) {
    const m = new THREE.Mesh(new THREE.ConeGeometry(10 + (i % 3) * 4, 16 + (i % 4) * 6, 4), new THREE.MeshStandardMaterial({ color: palette[0], roughness: .95 }));
    m.position.set(-55 + i * 18, 4, -38 - (i % 3) * 8); m.rotation.y = .3; root.add(m);
  }
  // 城邑/村落剪影
  const city = new THREE.Group(); city.position.set(0, 0, -2);
  if (["capital", "city", "commandery", "county", "kingdom"].includes(String(region.kind))) {
    const wall = new THREE.Mesh(new THREE.BoxGeometry(34, 4, 22), new THREE.MeshStandardMaterial({ color: 0x4b3d2c, roughness: 1 })); wall.position.y = 2; city.add(wall);
    for (let i = 0; i < 3; i += 1) { const b = new THREE.Mesh(new THREE.BoxGeometry(9, 4, 7), new THREE.MeshStandardMaterial({ color: 0x39281d, roughness: 1 })); b.position.set(-10 + i * 10, 4, 0); city.add(b); const r = new THREE.Mesh(new THREE.ConeGeometry(7, 3, 4), new THREE.MeshStandardMaterial({ color: 0x1a110b, roughness: 1 })); r.rotation.y = Math.PI / 4; r.position.set(-10 + i * 10, 7.5, 0); city.add(r); }
  } else {
    for (let i = 0; i < 5; i += 1) { const b = new THREE.Mesh(new THREE.BoxGeometry(5, 2.6, 4), new THREE.MeshStandardMaterial({ color: 0x3a2d20, roughness: 1 })); b.position.set(-16 + i * 8, 1.3, (i % 2 ? 5 : -4)); city.add(b); }
  }
  root.add(city);
  // 树/田
  for (let i = 0; i < 10; i += 1) { const tx = -50 + (i * 23) % 100, tz = -30 + (i * 17) % 60; const trunk = new THREE.Mesh(new THREE.CylinderGeometry(.25, .35, 3, 5), new THREE.MeshStandardMaterial({ color: 0x241a12 })); trunk.position.set(tx, 1.5, tz); root.add(trunk); const crown = new THREE.Mesh(new THREE.ConeGeometry(1.8, 4, 5), new THREE.MeshStandardMaterial({ color: 0x24311f })); crown.position.set(tx, 4, tz); root.add(crown); }
  const ui = document.createElement("div"); ui.className = "world3d-ui"; ui.innerHTML = `<div class="world3d-top"><div class="world3d-title"><b>${String(region.nameZh || region.name || "").slice(0, 16)}</b><span>${en ? "drag · wheel" : "拖拽 · 滚轮"} · ${escapeText(region.terrainLabel || "")}</span></div></div><div class="world3d-legend"><span>${escapeText((region.customs || []).slice(0, 3).join(" · "))}</span><span style="margin-left:auto">${en ? "interpretive, not a reconstruction" : "意境化，非复原"}</span></div>`;
  host.appendChild(ui);
  let radius = 92, theta = -.4, phi = .9, tr = radius, tt = theta, tp = phi, drag = false, lx = 0, ly = 0;
  function resize() { const w = Math.max(1, host.clientWidth), h = Math.max(1, host.clientHeight); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
  try { new ResizeObserver(resize).observe(host); } catch { /* ignore */ } window.addEventListener("resize", resize); resize();
  const down = (e) => { drag = true; lx = e.clientX; ly = e.clientY; }; const move = (e) => { if (!drag) return; const dx = e.clientX - lx, dy = e.clientY - ly; lx = e.clientX; ly = e.clientY; tt -= dx * .007; tp -= dy * .005; }; const up = () => { drag = false; }; const wheel = (e) => { e.preventDefault(); tr = Math.max(45, Math.min(170, tr + (e.deltaY > 0 ? 8 : -8))); };
  renderer.domElement.addEventListener("pointerdown", down); renderer.domElement.addEventListener("pointermove", move); window.addEventListener("pointerup", up); renderer.domElement.addEventListener("wheel", wheel, { passive: false });
  let raf = 0, last = 0, disposed = false;
  function loop(now) { if (disposed) return; raf = requestAnimationFrame(loop); if (document.hidden || now - last < (TIER === "high" ? 22 : 34)) return; last = now; theta += (tt - theta) * .08; phi += (tp - phi) * .08; radius += (tr - radius) * .08; phi = Math.max(.25, Math.min(1.25, phi)); camera.position.set(radius * Math.sin(phi) * Math.sin(theta), Math.max(4, radius * Math.cos(phi)), radius * Math.sin(phi) * Math.cos(theta)); camera.lookAt(0, 2, 0); renderer.render(scene, camera); }
  raf = requestAnimationFrame(loop);
  function dispose() { disposed = true; cancelAnimationFrame(raf); window.removeEventListener("resize", resize); window.removeEventListener("pointerup", up); disposeScene(scene); renderer.dispose(); try { renderer.forceContextLoss(); } catch { /* ignore */ } host.innerHTML = ""; host.__codex3d = null; }
  const api = { dispose }; host.__codex3d = api; return api;
}
