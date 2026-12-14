/* 实验性 WebGPU 世界舞台：仅在显式开启且浏览器支持 navigator.gpu 时加载。
 * 结构比 WebGL 舞台简单，用于验证 WebGPU 管线；失败由调用方回退 WebGL。
 */
import * as THREE from "./vendor/three/three.webgpu.min.js";
import { color, mix, smoothstep, positionLocal, pass, screenUV, float } from "three/tsl";

function hash(x, y) { const v = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123; return v - Math.floor(v); }
function noise(x, y) { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi; const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf); return (hash(xi, yi) * (1 - u) + hash(xi + 1, yi) * u) * (1 - v) + (hash(xi, yi + 1) * (1 - u) + hash(xi + 1, yi + 1) * u) * v; }
function fbm(x, y) { let v = 0, a = .5; for (let i = 0; i < 4; i += 1) { v += a * noise(x, y); x = x * 2.03 + 9.1; y = y * 2.03 + 3.7; a *= .5; } return v; }
function disposeScene(scene) { scene.traverse((o) => { o.geometry?.dispose?.(); const m = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : []; for (const x of m) { x.map?.dispose?.(); x.dispose?.(); } }); }

export async function startWorldStageWebGPU(canvas, options = {}) {
  if (!canvas || typeof navigator === "undefined" || !navigator.gpu) return null;
  try {
    const renderer = new THREE.WebGPURenderer({ canvas, antialias: false, powerPreference: "high-performance" });
    await renderer.init();
    renderer.setPixelRatio(Math.min(1.25, window.devicePixelRatio || 1));
    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0a0907);
    scene.fog = new THREE.FogExp2(0x0e0c09, .006);
    scene.add(new THREE.AmbientLight(0xf2dcae, 3.2));
    const key = new THREE.DirectionalLight(0xffe1b5, 4.5); key.position.set(-30, 60, 40); scene.add(key);
    const rim = new THREE.DirectionalLight(0x7fa5a5, 1.4); rim.position.set(60, 30, -80); scene.add(rim);
    const camera = new THREE.PerspectiveCamera(44, 1, .1, 500); camera.position.set(0, 14, 62);
    const root = new THREE.Group(); scene.add(root);
    // TSL 后处理：轻微暗角 + 暖冷分离，失败时静默回退直接渲染。
    let post = null;
    try {
      post = new THREE.PostProcessing(renderer);
      const scenePass = pass(scene, camera);
      const base = (typeof scenePass.getTextureNode === "function" ? scenePass.getTextureNode("output") : scenePass);
      let colorNode = base;
      try {
        const d = screenUV.sub(0.5).length();
        const vignette = smoothstep(0.28, 0.82, d).mul(0.42);
        colorNode = base.mul(float(1).sub(vignette));
      } catch { /* keep base */ }
      post.outputNode = colorNode;
    } catch { post = null; }
    let terrain = null, ward = null, currentKey = "";
    function build(terrainName = "plain", season = "") {
      if (terrain) { root.remove(terrain); disposeScene(terrain); }
      const geo = new THREE.PlaneGeometry(260, 200, 44, 32); geo.rotateX(-Math.PI / 2);
      const pos = geo.attributes.position; const colors = new Float32Array(pos.count * 3);
      const low = new THREE.Color(season.includes("春") ? 0x1d3028 : season.includes("秋") ? 0x3a2c1c : season.includes("冬") ? 0x253236 : 0x22271f);
      const mid = new THREE.Color(season.includes("春") ? 0x465a3e : season.includes("秋") ? 0x6b5030 : season.includes("冬") ? 0x46525a : 0x3a3d2c);
      const high = new THREE.Color(season.includes("秋") ? 0x7b5b32 : season.includes("冬") ? 0x6a7478 : 0x3a3122);
      for (let i = 0; i < pos.count; i += 1) {
        const x = pos.getX(i), z = pos.getZ(i); const h = (fbm(x * .02, z * .02) - .5) * 18 - 10; pos.setY(i, h);
        const t = Math.max(0, Math.min(1, (h + 12) / 24)); const c = low.clone().lerp(mid, t).lerp(high, Math.max(0, t - .5));
        colors[i * 3] = c.r; colors[i * 3 + 1] = c.g; colors[i * 3 + 2] = c.b;
      }
      geo.setAttribute("color", new THREE.BufferAttribute(colors, 3)); geo.computeVertexNormals();
      let terrainMat;
      try {
        terrainMat = new THREE.MeshStandardNodeMaterial({ roughness: 1, metalness: 0 });
        terrainMat.colorNode = mix(color(0x1d2523), color(0x8a7a58), smoothstep(-14.0, 10.0, positionLocal.y));
        terrainMat.emissiveNode = color(0x1f1a12).mul(0.35);
      } catch {
        terrainMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, emissive: 0x1f1a12, emissiveIntensity: .5 });
      }
      terrain = new THREE.Mesh(geo, terrainMat); root.add(terrain);
      if (ward) { root.remove(ward); disposeScene(ward); }
      ward = new THREE.Group(); ward.position.set(-8, -5, -20);
      const wood = new THREE.MeshStandardMaterial({ color: 0x30261b, roughness: .95 }); const roof = new THREE.MeshStandardMaterial({ color: 0x17110d, roughness: .95 });
      const add = (w, h0, d, x, z, mat = wood) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h0, d), mat); m.position.set(x, h0 / 2, z); ward.add(m); return m; };
      const roofAt = (w, d, x, z, hh = 3) => { const m = new THREE.Mesh(new THREE.ConeGeometry(Math.max(w, d) * .8, hh, 4), roof); m.rotation.y = Math.PI / 4; m.position.set(x, 4 + hh / 2, z); ward.add(m); };
      for (let i = 0; i < 4; i += 1) { const x = -22 + i * 14; add(11, 3, 9, x, (i % 2 ? 5 : -4)); roofAt(11, 9, x, (i % 2 ? 5 : -4), 3); }
      root.add(ward);
      // 远山剪影
      for (let i = 0; i < 6; i += 1) { const m = new THREE.Mesh(new THREE.ConeGeometry(18 + i * 4, 25 + i * 5, 4), new THREE.MeshBasicMaterial({ color: i < 3 ? 0x1b211c : 0x2a2c22 })); m.position.set(-90 + i * 34, 8, -110 - i * 4); root.add(m); }
    }
    build(options.terrain || "plain", options.season || "");
    const stars = (() => { const g = new THREE.BufferGeometry(); const p = new Float32Array(220 * 3); for (let i = 0; i < 220; i += 1) { p[i * 3] = (Math.random() - .5) * 300; p[i * 3 + 1] = 25 + Math.random() * 90; p[i * 3 + 2] = -120 + Math.random() * 40; } g.setAttribute("position", new THREE.BufferAttribute(p, 3)); return new THREE.Points(g, new THREE.PointsMaterial({ color: 0xd2ad70, size: .6, transparent: true, opacity: .45 })); })(); root.add(stars);
    function resize() { const w = Math.max(1, canvas.clientWidth || window.innerWidth), h = Math.max(1, canvas.clientHeight || window.innerHeight); renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
    window.addEventListener("resize", resize); try { new ResizeObserver(resize).observe(canvas); } catch { /* ignore */ } resize();
    let t = 0, raf = 0, paused = false, disposed = false;
    function start() { if (paused && !disposed) { paused = false; raf = requestAnimationFrame(loop); } else if (!raf && !disposed) raf = requestAnimationFrame(loop); }
    function stop() { paused = true; cancelAnimationFrame(raf); raf = 0; }
    function loop(now) { if (paused || disposed) return; raf = requestAnimationFrame(loop); if (document.hidden || now - t < 34) return; t = now; camera.position.x = Math.sin(now / 9000) * 5; camera.lookAt(0, 3, -20); if (post) { try { post.render(); } catch { post = null; renderer.render(scene, camera); } } else { renderer.render(scene, camera); } }
    canvas.hidden = false; raf = requestAnimationFrame(loop);
    function setScene(opts = {}) { const key = String(opts.terrain || "plain") + "|" + String(opts.season || ""); if (key !== currentKey) { currentKey = key; build(opts.terrain, opts.season); } }
    function dispose() { disposed = true; try { post?.dispose?.(); } catch { /* ignore */ } cancelAnimationFrame(raf); window.removeEventListener("resize", resize); disposeScene(scene); renderer.dispose(); try { renderer.forceContextLoss?.(); } catch { /* ignore */ } canvas.hidden = true; }
    return { setScene, dispose, start, stop, renderer, backend: "webgpu" };
  } catch { return null; }
}
