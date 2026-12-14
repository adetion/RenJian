/* 《人间》三维史册：把一章一生的关键事件铺成一条可旋转的时间长河。 */
import * as THREE from "./vendor/three/three.module.min.js";

const TIER = (() => {
  try { const forced = localStorage.getItem("renjian.quality"); if (forced === "low" || forced === "mid" || forced === "high") return forced; } catch { /* ignore */ }
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return "low";
  if (Number(navigator.deviceMemory || 8) <= 2 || Number(navigator.hardwareConcurrency || 4) <= 2) return "low";
  return matchMedia("(pointer: coarse)").matches ? "mid" : "high";
})();
function hash(x, y) { const v = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123; return v - Math.floor(v); }
function noise(x, y) { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi; const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf); return (hash(xi, yi) * (1 - u) + hash(xi + 1, yi) * u) * (1 - v) + (hash(xi, yi + 1) * (1 - u) + hash(xi + 1, yi + 1) * u) * v; }
function fbm(x, y) { let v = 0, a = .5; for (let i = 0; i < 4; i += 1) { v += a * noise(x, y); x = x * 2.03 + 4.1; y = y * 2.03 + 7.7; a *= .5; } return v; }
function disposeScene(scene) { scene.traverse((o) => { o.geometry?.dispose?.(); const m = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : []; for (const x of m) { x.map?.dispose?.(); x.dispose?.(); } }); }
function escapeText(value) { return String(value == null ? "" : value).replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch] || ch)); }

export function mountTimeline3D(host, data, opts = {}) {
  if (host.__timeline3d) { try { host.__timeline3d.dispose(); } catch { /* ignore */ } }
  const en = opts.locale === "en";
  const externalOnEvent = typeof opts.onEvent === "function" ? opts.onEvent : null;
  const events = (data.events || []).filter((e) => e && (e.title || e.text)).slice(0, 18);
  if (!events.length) { host.innerHTML = `<p class="muted" style="padding:18px 10px">${en ? "No events to map yet." : "此生尚无足够事件可展卷。"}</p>`; return null; }
  const renderer = new THREE.WebGLRenderer({ antialias: TIER !== "low", alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(1.5, window.devicePixelRatio || 1)); renderer.setClearColor(0x000000, 0);
  renderer.domElement.className = "world3d-canvas"; host.innerHTML = ""; host.appendChild(renderer.domElement);
  const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0x0d0b08, .006);
  scene.add(new THREE.AmbientLight(0xf4dcb0, 3.6)); const key = new THREE.DirectionalLight(0xffe2b8, 5); key.position.set(-30, 55, 40); scene.add(key);
  const rim = new THREE.DirectionalLight(0x7d9d9a, 1.5); rim.position.set(45, 20, -60); scene.add(rim);
  const camera = new THREE.PerspectiveCamera(42, 1, .1, 400); const root = new THREE.Group(); scene.add(root);
  const geo = new THREE.PlaneGeometry(150, 80, TIER === "high" ? 44 : 24, TIER === "high" ? 20 : 12); geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position; for (let i = 0; i < pos.count; i += 1) { const x = pos.getX(i), z = pos.getZ(i); pos.setY(i, (fbm(x * .04, z * .04) - .5) * 5 - 2); }
  geo.computeVertexNormals(); root.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0x27302a, roughness: .95, emissive: 0x18201b, emissiveIntensity: .5 })));
  const markers = [], pts = [];
  const domains = ["#d2ad70", "#b64f3d", "#7fa5a5", "#b99a66", "#9b8ab5"];
  const cleanTitle = (e) => { const t = String(e.title || ""); if (!t) return String(e.text || "").slice(0, 10); if (/[a-z]\.[a-z]/i.test(t) || /^[a-z_.]+$/i.test(t)) return String(t.split(".").pop() || e.chapter || "事").slice(0, 10); return t; };
  events.forEach((e, i) => {
    const t = events.length === 1 ? .5 : i / (events.length - 1);
    const x = -64 + t * 128, z = Math.sin(i * 1.45) * 12, y = .5;
    pts.push(new THREE.Vector3(x, y + 1.2, z));
    const g = new THREE.Group(); g.position.set(x, y, z);
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(.3, .45, 3 + (i % 3) * 1.2, 6), new THREE.MeshStandardMaterial({ color: 0x8b6b3f, emissive: 0x3d2815, emissiveIntensity: .5 })); stem.position.y = 2; g.add(stem);
    const gem = new THREE.Mesh(new THREE.SphereGeometry(1.1, 12, 8), new THREE.MeshStandardMaterial({ color: domains[i % domains.length], emissive: 0x5a3a24, emissiveIntensity: .7 })); gem.position.y = 4.2; g.add(gem);
    root.add(g);
    const el = document.createElement("button"); el.type = "button"; el.className = "world3d-label timeline-label"; el.textContent = `${e.age != null ? e.age + (en ? "y " : "岁 ") : ""}${cleanTitle(e)}`.slice(0, 16);
    el.addEventListener("click", () => opts.onEvent?.(e));
    markers.push({ el, obj: g, dy: 6 });
  });
  const route = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 64, .12, 5, false), new THREE.MeshBasicMaterial({ color: 0xd2ad70, transparent: true, opacity: .5 })); root.add(route);
  const stars = (() => { const g = new THREE.BufferGeometry(); const p = new Float32Array(220 * 3); for (let i = 0; i < 220; i += 1) { p[i * 3] = (Math.random() - .5) * 240; p[i * 3 + 1] = 25 + Math.random() * 70; p[i * 3 + 2] = -90 + Math.random() * 40; } g.setAttribute("position", new THREE.BufferAttribute(p, 3)); return new THREE.Points(g, new THREE.PointsMaterial({ color: 0xd2ad70, size: .5, transparent: true, opacity: .45 })); })(); root.add(stars);
  const ui = document.createElement("div"); ui.className = "world3d-ui"; ui.innerHTML = `<div class="world3d-top"><div class="world3d-title"><b>${en ? "LIFE AS A RIVER" : "三 维 史 册"}</b><span>${en ? "drag · wheel · click a mark" : "拖拽 · 滚轮 · 点击节点"}</span></div></div><div class="world3d-labels timeline-labels"></div><div class="timeline-detail" id="timelineDetail"></div>`; host.appendChild(ui);
  const layer = host.querySelector(".timeline-labels"); if (layer) for (const m of markers) layer.appendChild(m.el);
  opts.onEvent = (e) => { try { externalOnEvent?.(e); } catch { /* ignore */ } const d = host.querySelector("#timelineDetail"); if (d) d.innerHTML = `<b>${escapeText((e.age != null ? e.age + (en ? " yrs · " : "岁 · ") : "") + cleanTitle(e))}</b><span>${escapeText(e.text || "")}</span>`; };
  let radius = 106, theta = -.35, phi = .9, tr = radius, tt = theta, tp = phi, drag = false, lx = 0, ly = 0;
  function resize() { const w = Math.max(1, host.clientWidth), h = Math.max(1, host.clientHeight); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
  try { new ResizeObserver(resize).observe(host); } catch { /* ignore */ } window.addEventListener("resize", resize); resize();
  const down = (e) => { drag = true; lx = e.clientX; ly = e.clientY; }; const move = (e) => { if (!drag) return; const dx = e.clientX - lx, dy = e.clientY - ly; lx = e.clientX; ly = e.clientY; tt -= dx * .007; tp -= dy * .005; }; const up = () => { drag = false; }; const wheel = (e) => { e.preventDefault(); tr = Math.max(50, Math.min(190, tr + (e.deltaY > 0 ? 9 : -9))); };
  renderer.domElement.addEventListener("pointerdown", down); renderer.domElement.addEventListener("pointermove", move); window.addEventListener("pointerup", up); renderer.domElement.addEventListener("wheel", wheel, { passive: false });
  let raf = 0, last = 0, disposed = false;
  function loop(now) { if (disposed) return; raf = requestAnimationFrame(loop); if (document.hidden || now - last < (TIER === "high" ? 22 : 34)) return; last = now; theta += (tt - theta) * .08; phi += (tp - phi) * .08; radius += (tr - radius) * .08; phi = Math.max(.25, Math.min(1.25, phi)); camera.position.set(radius * Math.sin(phi) * Math.sin(theta), Math.max(4, radius * Math.cos(phi)), radius * Math.sin(phi) * Math.cos(theta)); camera.lookAt(0, 1, 0); renderer.render(scene, camera); const w = host.clientWidth, h = host.clientHeight, v = new THREE.Vector3(); for (const m of markers) { m.obj.getWorldPosition(v); v.y += m.dy; v.project(camera); const px = (v.x * .5 + .5) * w, py = (-v.y * .5 + .5) * h; const vis = v.z < 1 && v.z > -1 && py > 54 && py < h - 30 && px > 24 && px < w - 24; m.el.style.display = vis ? "" : "none"; m.el.style.left = px.toFixed(1) + "px"; m.el.style.top = py.toFixed(1) + "px"; } }
  raf = requestAnimationFrame(loop);
  function dispose() { disposed = true; cancelAnimationFrame(raf); window.removeEventListener("resize", resize); window.removeEventListener("pointerup", up); disposeScene(scene); renderer.dispose(); try { renderer.forceContextLoss(); } catch { /* ignore */ } host.innerHTML = ""; host.__timeline3d = null; }
  const api = { dispose }; host.__timeline3d = api; return api;
}
