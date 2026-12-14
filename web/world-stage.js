/* 《人间》Three.js 世界舞台背景：程序化水墨远山、城郭剪影、雾气与星尘。
 * 作为手游模式的环境底，不承载正文；低端设备/减少动效时直接跳过。
 */
import * as THREE from "./vendor/three/three.module.min.js";

const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const coarse = () => matchMedia("(pointer: coarse)").matches;
const lowEnd = () => { try { if (localStorage.getItem("renjian.quality") === "low") return true; } catch { /* ignore */ } return reduced() || Number(navigator.deviceMemory || 8) <= 2 || Number(navigator.hardwareConcurrency || 4) <= 2; };

function h(x, y) { const v = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123; return v - Math.floor(v); }
function noise(x, y) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  return (h(xi, yi) * (1 - u) + h(xi + 1, yi) * u) * (1 - v) + (h(xi, yi + 1) * (1 - u) + h(xi + 1, yi + 1) * u) * v;
}
function fbm(x, y) { let v = 0, a = 0.5; for (let i = 0; i < 4; i += 1) { v += a * noise(x, y); x = x * 2.03 + 11.7; y = y * 2.03 + 7.3; a *= 0.5; } return v; }
function ridge(x, seed) { return Math.abs(fbm(x * 0.012 + seed, seed * 2.1) - 0.5) * 2; }
function disposeScene(scene) {
  scene.traverse((o) => { o.geometry?.dispose?.(); const m = o.material ? (Array.isArray(o.material) ? o.material : [o.material]) : []; for (const x of m) { x.map?.dispose?.(); x.dispose?.(); } });
}
function spriteDisc(color = "rgba(255,235,190,.95)") {
  const c = document.createElement("canvas"); c.width = c.height = 128;
  const g = c.getContext("2d"); const grad = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grad.addColorStop(0, color); grad.addColorStop(.25, "rgba(210,173,112,.4)"); grad.addColorStop(1, "rgba(210,173,112,0)");
  g.fillStyle = grad; g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function worldTextSprite(text, color = "#f0d3a4", size = 1) {
  const c = document.createElement("canvas"); c.width = 512; c.height = 128;
  const ctx = c.getContext("2d");
  ctx.clearRect(0, 0, 512, 128);
  ctx.font = "600 42px 'STKaiti','Kaiti SC','KaiTi','Songti SC',serif";
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.shadowColor = "rgba(0,0,0,.9)"; ctx.shadowBlur = 10;
  ctx.fillStyle = color;
  ctx.fillText(String(text || "").slice(0, 18), 256, 64);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  sp.scale.set(13 * size, 3.25 * size, 1);
  return sp;
}

// 双腿：髋部为枢轴，便于程序化步态摆动（近似骨骼，无需 SkinnedMesh 的移动端开销）
function figureLegs(mat) {
  const mk = () => new THREE.Mesh(new THREE.CylinderGeometry(.14, .17, 1.05, 5), mat);
  const legL = mk(); legL.position.y = -.52;
  const legR = mk(); legR.position.y = -.52;
  const hipL = new THREE.Group(); hipL.position.set(-.2, 1.05, 0); hipL.add(legL);
  const hipR = new THREE.Group(); hipR.position.set(.2, 1.05, 0); hipR.add(legR);
  return { hipL, hipR };
}


export function startWorldStage(canvas, options = {}) {
  if (!canvas || lowEnd()) return null;
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: true, powerPreference: "low-power" });
  } catch { return null; }
  renderer.setPixelRatio(Math.min(1.25, window.devicePixelRatio || 1));
  try { renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.45; } catch { /* ignore */ }
  const scene = new THREE.Scene();
  scene.background = null;
  renderer.setClearColor(0x000000, 0);
  const ambient = new THREE.AmbientLight(0xffe6bd, 4.6); scene.add(ambient);
  const keyLight = new THREE.DirectionalLight(0xffe1b5, 6.4); keyLight.position.set(-30, 60, 40); scene.add(keyLight);
  const rimLight = new THREE.DirectionalLight(0x7fa5a5, 1.6); rimLight.position.set(60, 30, -80); scene.add(rimLight);
  scene.fog = new THREE.FogExp2(0x0e0c09, 0.012);
  const camera = new THREE.PerspectiveCamera(44, 1, 0.1, 500);
  camera.position.set(0, 13, 62);
  const root = new THREE.Group(); scene.add(root);
  let sky = null;
  try {
    sky = new THREE.Mesh(new THREE.SphereGeometry(320, 32, 18), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      uniforms: { top: { value: new THREE.Color(0x07080a) }, bottom: { value: new THREE.Color(0x2b2217) }, glow: { value: new THREE.Color(0x8a5b32) } },
      vertexShader: "varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }",
      fragmentShader: "varying vec3 vP; uniform vec3 top; uniform vec3 bottom; uniform vec3 glow; void main(){ float h = normalize(vP).y; vec3 c = mix(bottom, top, smoothstep(-0.08, 0.55, h)); float g = smoothstep(0.0, 0.32, h) * (1.0 - smoothstep(0.32, 0.8, h)); c = mix(c, glow, g * 0.35); gl_FragColor = vec4(c, 1.0); }",
    }));
    sky.renderOrder = -5; scene.add(sky);
  } catch { sky = null; }
  const sun = new THREE.Sprite(new THREE.SpriteMaterial({ map: spriteDisc(), transparent: true, depthWrite: false }));
  sun.position.set(48, 34, -92); sun.scale.set(58, 58, 1); root.add(sun);
  // 远山剪影：两层折线山脊，给舞台一个真正的天际线
  function ridgeMesh(points, color, z, opacity = 1) {
    const shape = new THREE.Shape();
    shape.moveTo(points[0][0], -40);
    for (const p of points) shape.lineTo(p[0], p[1]);
    shape.lineTo(points[points.length - 1][0], -40);
    shape.closePath();
    const geo = new THREE.ShapeGeometry(shape);
    const mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color, transparent: opacity < 1, opacity, depthWrite: false }));
    mesh.position.z = z; mesh.renderOrder = -2; return mesh;
  }
  const ridgeA = []; for (let x = -180; x <= 180; x += 12) ridgeA.push([x, 12 + ridge(x, 1.2) * 32]);
  const ridgeB = []; for (let x = -180; x <= 180; x += 10) ridgeB.push([x, 2 + ridge(x, 4.7) * 22]);
  root.add(ridgeMesh(ridgeA, 0x1b211c, -110));
  root.add(ridgeMesh(ridgeB, 0x2a2c22, -85, 0.94));
  const atmosphere = new THREE.Group(); root.add(atmosphere);
  (() => {
    const wallMat = new THREE.MeshStandardMaterial({ color: 0x27231b, roughness: 1 });
    for (let i = 0; i < 24; i += 1) {
      if (i > 9 && i < 14) continue;
      const wall = new THREE.Mesh(new THREE.BoxGeometry(10, 6 + (i % 3), 4), wallMat);
      wall.position.set(-115 + i * 10, 1, -58); atmosphere.add(wall);
    }
    const gate = new THREE.Mesh(new THREE.BoxGeometry(12, 10, 7), new THREE.MeshStandardMaterial({ color: 0x3c2a1e, roughness: .95 }));
    gate.position.set(0, 3, -58); atmosphere.add(gate);
    for (let i = 0; i < 14; i += 1) {
      const tx = -80 + (i * 13) % 160, tz = -32 + (i * 17) % 70;
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(.35, .5, 5, 5), new THREE.MeshStandardMaterial({ color: 0x201812, roughness: 1 }));
      trunk.position.set(tx, .8, tz); atmosphere.add(trunk);
      const crown = new THREE.Mesh(new THREE.ConeGeometry(2.5 + (i % 3) * .7, 6 + (i % 2) * 2, 6), new THREE.MeshStandardMaterial({ color: 0x1d2a21, roughness: 1 }));
      crown.position.set(tx, 5, tz); atmosphere.add(crown);
    }
    for (let i = 0; i < 10; i += 1) {
      const lamp = new THREE.Mesh(new THREE.SphereGeometry(.35, 8, 6), new THREE.MeshStandardMaterial({ color: 0xf0b36a, emissive: 0xff8a3c, emissiveIntensity: 1.3 }));
      lamp.position.set(-42 + i * 9, 4.2, -36 + (i % 3) * 8); atmosphere.add(lamp);
      trackFlicker(lamp, 1.3);
    }
    // 近景：灯笼、旗幡、柴垛、门柱，让全屏前景有层次
    for (let i = 0; i < 6; i += 1) {
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(.16, .2, 8, 6), new THREE.MeshStandardMaterial({ color: 0x2b2117, roughness: 1 }));
      pole.position.set(-28 + i * 11, -2, 24); atmosphere.add(pole);
      const lantern = new THREE.Mesh(new THREE.SphereGeometry(.62, 12, 8), new THREE.MeshStandardMaterial({ color: 0xf0b36a, emissive: 0xff7b32, emissiveIntensity: 1.8, transparent: true, opacity: .92 }));
      lantern.position.set(-28 + i * 11, 2.3, 24); atmosphere.add(lantern);
      trackFlicker(lantern, 1.8);
      const flag = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 1.8), new THREE.MeshBasicMaterial({ color: 0x7d3328, side: THREE.DoubleSide, transparent: true, opacity: .82 }));
      flag.position.set(-19 + i * 11, 1.2, 20); flag.rotation.y = -.3; atmosphere.add(flag);
      trackSway(flag, i * .7);
    }
    for (let i = 0; i < 4; i += 1) {
      const stack = new THREE.Mesh(new THREE.CylinderGeometry(.6, .7, 3, 5), new THREE.MeshStandardMaterial({ color: 0x4a3823, roughness: 1 }));
      stack.position.set(18 + i * 2, -1, 18 - i); stack.rotation.z = Math.PI / 2; atmosphere.add(stack);
    }
  })();
  const stars = (() => {
    const g = new THREE.BufferGeometry(); const p = new Float32Array(220 * 3);
    for (let i = 0; i < 220; i += 1) { p[i * 3] = (Math.random() - .5) * 300; p[i * 3 + 1] = 25 + Math.random() * 90; p[i * 3 + 2] = -120 + Math.random() * 40; }
    g.setAttribute("position", new THREE.BufferAttribute(p, 3));
    return new THREE.Points(g, new THREE.PointsMaterial({ color: 0xd2ad70, size: .6, transparent: true, opacity: .45 }));
  })(); root.add(stars);

  let ward = null, terrain = null, currentMode = "", currentSeason = "", currentEvent = "", currentProps = "", currentFocus = "", currentActors = "", currentRegion = "", targetCamZ = 62;
  let crowd = [];
  let crowdMesh = null;
  let actorFigures = [], fxList = [], bubbleList = [];
  let rain = null, snow = null;
  let flickerList = [], swayList = [], bobList = [];
  const trackFlicker = (mesh, base = 1) => flickerList.push({ mesh, base });
  const trackSway = (mesh, phase = 0) => swayList.push({ mesh, phase, base: mesh.rotation.y });
  const trackBob = (mesh) => bobList.push({ mesh, baseY: mesh.position.y });
  function buildTerrain(terrainName = "plain", season = "") {
    if (terrain) { root.remove(terrain); disposeScene(terrain); }
    flickerList = []; swayList = []; bobList = [];
    const geo = new THREE.PlaneGeometry(260, 200, 42, 32); geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position; const colors = new Float32Array(pos.count * 3);
    const low = new THREE.Color(season.includes("春") ? 0x1d3028 : season.includes("秋") ? 0x3a2c1c : season.includes("冬") ? 0x253236 : (terrainName === "water" || terrainName === "coast" ? 0x1a3034 : 0x22271f));
    const mid = new THREE.Color(season.includes("春") ? 0x465a3e : season.includes("秋") ? 0x6b5030 : season.includes("冬") ? 0x46525a : (terrainName === "desert" || terrainName === "steppe" ? 0x4a3c25 : 0x3a3d2c));
    const high = new THREE.Color(season.includes("秋") ? 0x7b5b32 : season.includes("冬") ? 0x6a7478 : 0x3a3122);
    for (let i = 0; i < pos.count; i += 1) {
      const x = pos.getX(i), z = pos.getZ(i); const hgt = (fbm(x * .02, z * .02) - .5) * 16; pos.setY(i, hgt - 10);
      const t = Math.max(0, Math.min(1, (hgt + 8) / 20)); const c = low.clone().lerp(mid, t).lerp(high, Math.max(0, t - .55));
      colors[i * 3] = c.r; colors[i * 3 + 1] = c.g; colors[i * 3 + 2] = c.b;
    }
    geo.setAttribute("color", new THREE.BufferAttribute(colors, 3)); geo.computeVertexNormals();
    terrain = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 0, emissive: 0x3a2c1c, emissiveIntensity: 1.0 }));
    // 前景地景：道路、草簇、石块、田埂，让全屏舞台不空
    const detail = new THREE.Group();
    const pathMat = new THREE.MeshStandardMaterial({ color: 0x4b3b27, roughness: 1 });
    const road = new THREE.Mesh(new THREE.PlaneGeometry(12, 110, 1, 1), pathMat); road.rotation.x = -Math.PI / 2; road.position.set(2, -7.4, 24); detail.add(road);
    const roadEdge = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 108), new THREE.MeshStandardMaterial({ color: 0x30291e, roughness: 1 })); roadEdge.rotation.x = -Math.PI / 2; roadEdge.position.set(-4, -7.35, 24); detail.add(roadEdge);
    const grassMat = new THREE.MeshStandardMaterial({ color: 0x2c3d28, roughness: 1 });
    const stoneMat = new THREE.MeshStandardMaterial({ color: 0x4a4638, roughness: 1 });
    for (let i = 0; i < 42; i += 1) {
      const gx = -38 + (i * 37 % 76), gz = -18 + (i * 29 % 58);
      const tuft = new THREE.Mesh(new THREE.ConeGeometry(.35 + (i % 3) * .16, 1.2 + (i % 4) * .4, 4), grassMat);
      tuft.position.set(gx, -7.2, gz); detail.add(tuft);
      if (i % 5 === 0) { const stone = new THREE.Mesh(new THREE.DodecahedronGeometry(.45 + (i % 3) * .15, 0), stoneMat); stone.position.set(gx + 2, -7.05, gz + 1); stone.rotation.y = i; detail.add(stone); }
    }
    for (let i = 0; i < 16; i += 1) {
      const post = new THREE.Mesh(new THREE.CylinderGeometry(.1, .12, 2.2, 5), pathMat);
      post.position.set(-6 + (i * 13 % 34), -6.2, 8 + (i % 5) * 4); detail.add(post);
    }
    const fence = new THREE.Mesh(new THREE.PlaneGeometry(34, 1.4), new THREE.MeshStandardMaterial({ color: 0x3a3023, roughness: 1, side: THREE.DoubleSide }));
    fence.position.set(0, -5.4, 28); detail.add(fence);
    terrain.add(detail);
    root.add(terrain);
  }
  function buildWard(kind = "residential", event = "", props = [], focus = "", actors = [], regionId = "", self = null) {
    if (ward) { root.remove(ward); disposeScene(ward); }
    flickerList = []; swayList = []; bobList = [];
    ward = new THREE.Group(); ward.position.set(-8, 2, -35);
    const wood = new THREE.MeshStandardMaterial({ color: 0x634b31, roughness: .92 });
    const roof = new THREE.MeshStandardMaterial({ color: 0x3a2417, roughness: .92 });
    const add = (w, h0, d, x, z, mat = wood) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h0, d), mat); m.position.set(x, h0 / 2, z); ward.add(m); return m; };
    const roofAt = (w, d, x, z, hh = 3) => { const m = new THREE.Mesh(new THREE.ConeGeometry(Math.max(w, d) * .8, hh, 4), roof); m.rotation.y = Math.PI / 4; m.position.set(x, 4 + hh / 2, z); ward.add(m); };
    const stallAt = (x, z, w = 8) => {
      const table = new THREE.Mesh(new THREE.BoxGeometry(w, 1.1, 3.4), wood); table.position.set(x, .55, z); ward.add(table);
      const canopy = new THREE.Mesh(new THREE.ConeGeometry(w * .72, 2.2, 4), new THREE.MeshStandardMaterial({ color: 0x7a3328, roughness: .92 })); canopy.rotation.y = Math.PI / 4; canopy.position.set(x, 2.4, z); ward.add(canopy);
      const goods = new THREE.Mesh(new THREE.BoxGeometry(w * .7, .5, 1.6), new THREE.MeshStandardMaterial({ color: 0x8b6b3f, roughness: 1 })); goods.position.set(x, 1.35, z); ward.add(goods);
    };
    if (kind === "market") {
      for (let i = 0; i < 8; i += 1) { const x = -26 + (i % 4) * 16, z = i < 4 ? -9 : 8; stallAt(x, z, 8 + (i % 3) * 1.5); }
      for (let i = 0; i < 6; i += 1) { const crate = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1.1, 1.4), new THREE.MeshStandardMaterial({ color: 0x5a4632, roughness: 1 })); crate.position.set(-24 + i * 9, .55, -15 + (i % 3) * 3); ward.add(crate); }
      const cart = new THREE.Group();
      cart.add((() => { const b = new THREE.Mesh(new THREE.BoxGeometry(6, 1, 4), wood); b.position.y = 1.2; return b; })());
      const wheelL = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.1, .4, 10), new THREE.MeshStandardMaterial({ color: 0x3a2a1b, roughness: 1 })); wheelL.rotation.z = Math.PI / 2; wheelL.position.set(-2.6, .5, 2.2); cart.add(wheelL);
      const wheelR = wheelL.clone(); wheelR.position.set(2.6, .5, 2.2); cart.add(wheelR);
      cart.position.set(22, 0, -4); ward.add(cart);
    } else if (kind === "temple" || kind === "shrine") {
      add(18, 7, 14, 0, 0); roofAt(18, 14, 0, 0, 8); add(6, 16, 6, 0, 0, new THREE.MeshStandardMaterial({ color: 0x4b3524 }));
      for (let i = 0; i < 6; i += 1) { const p = new THREE.Mesh(new THREE.CylinderGeometry(.5, .6, 6, 8), new THREE.MeshStandardMaterial({ color: 0x5a3020, roughness: 1 })); p.position.set(-11 + i * 4.4, 3, 8); ward.add(p); }
      for (let i = 0; i < 3; i += 1) { const step = new THREE.Mesh(new THREE.BoxGeometry(14, .5, 2.4), new THREE.MeshStandardMaterial({ color: 0x574636, roughness: 1 })); step.position.set(0, .25 + i * .5, 8); ward.add(step); }
      const censer = new THREE.Mesh(new THREE.CylinderGeometry(.9, 1.1, 1.6, 8), new THREE.MeshStandardMaterial({ color: 0x8b6b3f, emissive: 0x3d2815, emissiveIntensity: .5 })); censer.position.set(0, .8, 10); ward.add(censer); trackFlicker(censer, .5);
    } else if (kind === "palace") {
      add(38, 6, 15, 0, -2, new THREE.MeshStandardMaterial({ color: 0x3b211a })); roofAt(38, 15, 0, -2, 6); add(10, 13, 9, -28, 2);
      for (let i = 0; i < 8; i += 1) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.8, .9, 8, 10), new THREE.MeshStandardMaterial({ color: 0x8a3a2e, roughness: .9 })); c.position.set(-16 + i * 4.6, 4, 7); ward.add(c); }
    } else if (kind === "water" || kind === "ferry" || kind === "port") {
      add(42, .8, 10, 0, 4, new THREE.MeshStandardMaterial({ color: 0x2a3f40 }));
      add(8, 2, 8, -20, 4); add(6, 9, 3, 18, 0);
      const boat = new THREE.Group();
      const hull = new THREE.Mesh(new THREE.BoxGeometry(7, 1.4, 2.6), new THREE.MeshStandardMaterial({ color: 0x4a2f1e, roughness: 1 })); hull.position.y = .7; boat.add(hull);
      const mast = new THREE.Mesh(new THREE.CylinderGeometry(.14, .16, 5, 6), new THREE.MeshStandardMaterial({ color: 0x2b2117, roughness: 1 })); mast.position.set(0, 3.2, 0); boat.add(mast);
      const sail = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 2.6), new THREE.MeshBasicMaterial({ color: 0x8a6a45, side: THREE.DoubleSide, transparent: true, opacity: .85 })); sail.position.set(.4, 3, 0); boat.add(sail);
      boat.position.set(24, .2, -2); ward.add(boat);
      trackBob(boat); trackSway(sail, 1.4);
    } else {
      for (let i = 0; i < 6; i += 1) { const x = -30 + i * 12; add(10, 3, 8, x, (i % 2 ? 6 : -5)); roofAt(10, 8, x, (i % 2 ? 6 : -5), 3); }
      const wall = new THREE.Mesh(new THREE.BoxGeometry(34, 2.2, 1.4), new THREE.MeshStandardMaterial({ color: 0x4a3a28, roughness: 1 })); wall.position.set(-2, 1.1, 2); ward.add(wall);
      const gate = new THREE.Mesh(new THREE.BoxGeometry(3, 3.4, 1.6), new THREE.MeshStandardMaterial({ color: 0x3a2417, roughness: 1 })); gate.position.set(-2, 1.7, 2.2); ward.add(gate);
      const well = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.2, 1.3, 10), new THREE.MeshStandardMaterial({ color: 0x574636, roughness: 1 })); well.position.set(18, .65, -2); ward.add(well);
      const tree = new THREE.Mesh(new THREE.ConeGeometry(2.6, 5, 6), new THREE.MeshStandardMaterial({ color: 0x1d2a21, roughness: 1 })); tree.position.set(26, 2.5, 4); ward.add(tree);
    }
    // 众生剪影：市集/里巷/城门前的行人 —— InstancedMesh 身体+头两套实例，廉价呈现数十人
    crowd = [];
    crowdMesh = null;
    const coat = [0x4a3a28, 0x3a4238, 0x5a3a2e, 0x6a563e, 0x2e3532];
    const count = kind === "market" ? 48 : 24;
    const bodyGeo = new THREE.CylinderGeometry(.55, .8, 2.6, 6);
    const headGeo = new THREE.SphereGeometry(.55, 8, 6);
    const bodyMat = new THREE.MeshStandardMaterial({ roughness: 1 });
    const headMat = new THREE.MeshStandardMaterial({ roughness: 1 });
    const bodies = new THREE.InstancedMesh(bodyGeo, bodyMat, count);
    const heads = new THREE.InstancedMesh(headGeo, headMat, count);
    const dummy = new THREE.Object3D();
    const bodyColor = new THREE.Color(), headColor = new THREE.Color(0x8a6a4c);
    for (let i = 0; i < count; i += 1) {
      const phase = Math.random() * Math.PI * 2;
      const sc = i < 6 ? 1.4 : 1;
      const x = -30 + (i * 37 % 60), z = 6 + (i * 23 % 24);
      dummy.position.set(x, 1.3, z); dummy.scale.set(sc, sc, sc); dummy.rotation.set(0, 0, 0); dummy.updateMatrix();
      bodies.setMatrixAt(i, dummy.matrix);
      bodyColor.setHex(coat[i % coat.length]); bodies.setColorAt(i, bodyColor);
      dummy.position.set(x, 3.0, z); dummy.updateMatrix();
      heads.setMatrixAt(i, dummy.matrix);
      heads.setColorAt(i, headColor);
      crowd.push({ x, z, phase, sc, angle: Math.random() * Math.PI * 2, speed: 0.12 + Math.random() * 0.3 });
    }
    bodies.instanceMatrix.needsUpdate = true; heads.instanceMatrix.needsUpdate = true;
    if (bodies.instanceColor) bodies.instanceColor.needsUpdate = true;
    if (heads.instanceColor) heads.instanceColor.needsUpdate = true;
    ward.add(bodies); ward.add(heads);
    crowdMesh = { bodies, heads, dummy };
    // 时令/公共事件在街巷留下的临时地景
    const ev = String(event || "");
    if (/赈|灾|粮|relief/i.test(ev)) {
      const sackMat = new THREE.MeshStandardMaterial({ color: 0x8b6b3f, roughness: 1 });
      for (let i = 0; i < 5; i += 1) { const sack = new THREE.Mesh(new THREE.SphereGeometry(1.1, 8, 6), sackMat); sack.scale.y = .7; sack.position.set(-12 + i * 3.2, .8, -8 + (i % 2) * 2.5); ward.add(sack); }
      const tent = new THREE.Mesh(new THREE.ConeGeometry(5, 3.5, 4), new THREE.MeshStandardMaterial({ color: 0x5a3b29, roughness: 1 })); tent.position.set(10, 3, 0); ward.add(tent);
      const banner = new THREE.Mesh(new THREE.PlaneGeometry(4, 2.2), new THREE.MeshBasicMaterial({ color: 0x9d3d31, side: THREE.DoubleSide })); banner.position.set(10, 7, 2); ward.add(banner); trackSway(banner, .9);
    } else if (/战|兵|军|war/i.test(ev)) {
      for (let i = 0; i < 3; i += 1) { const flag = new THREE.Mesh(new THREE.PlaneGeometry(2, 3), new THREE.MeshBasicMaterial({ color: 0x7a3328, side: THREE.DoubleSide })); flag.position.set(-18 + i * 8, 5, -4); ward.add(flag); trackSway(flag, i * 1.1); }
    } else if (/祭|节|婚|festival/i.test(ev)) {
      for (let i = 0; i < 4; i += 1) { const lamp = new THREE.Mesh(new THREE.SphereGeometry(.4, 8, 6), new THREE.MeshStandardMaterial({ color: 0xf0b36a, emissive: 0xff7f32, emissiveIntensity: 1.5 })); lamp.position.set(-14 + i * 9, 5, 3); ward.add(lamp); trackFlicker(lamp, 1.5); }
    }
    // 实时场景道具：随本轮动作/行动结果变化
    const propSet = new Set((props || []).map(String));
    const propMat = (color) => new THREE.MeshStandardMaterial({ color, roughness: .95 });
    if (propSet.has("field")) {
      for (let i = 0; i < 4; i += 1) { const f = new THREE.Mesh(new THREE.PlaneGeometry(18, 2.2), propMat(0x33452a)); f.rotation.x = -Math.PI / 2; f.position.set(-18 + i * 3, .12, 6); ward.add(f); }
    }
    if (propSet.has("grain")) {
      for (let i = 0; i < 4; i += 1) { const sack = new THREE.Mesh(new THREE.SphereGeometry(.9, 8, 6), propMat(0x8b6b3f)); sack.scale.y = .7; sack.position.set(13 + (i % 2) * 2, .7, -7 + (i > 1 ? 2 : -1)); ward.add(sack); }
    }
    if (propSet.has("stall")) {
      const table = new THREE.Mesh(new THREE.BoxGeometry(8, 1.2, 4), propMat(0x4a3624)); table.position.set(12, .6, 8); ward.add(table);
      const canopy = new THREE.Mesh(new THREE.ConeGeometry(6, 2.5, 4), propMat(0x6a2f25)); canopy.rotation.y = Math.PI / 4; canopy.position.set(12, 3.2, 8); ward.add(canopy);
    }
    if (propSet.has("fire") || propSet.has("pot")) {
      const fire = new THREE.Mesh(new THREE.ConeGeometry(1.4, 2.6, 6), new THREE.MeshStandardMaterial({ color: 0xe0702a, emissive: 0xff5a1a, emissiveIntensity: 1.4 })); fire.position.set(-10, 1.3, 7); ward.add(fire);
      trackFlicker(fire, 1.4);
      const pot = new THREE.Mesh(new THREE.CylinderGeometry(1.3, 1.6, 1.6, 8), propMat(0x5a4632)); pot.position.set(-10, 3.2, 7); ward.add(pot);
    }
    if (propSet.has("scroll") || propSet.has("brush")) {
      const table = new THREE.Mesh(new THREE.BoxGeometry(5, .8, 3), propMat(0x4a3624)); table.position.set(11, .4, -5); ward.add(table);
      for (let i = 0; i < 3; i += 1) { const scroll = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 1.1), new THREE.MeshBasicMaterial({ color: 0xd8c8ac, side: THREE.DoubleSide })); scroll.rotation.x = -Math.PI / 2; scroll.position.set(10 + i * 1.2, 1, -5); ward.add(scroll); }
    }
    if (propSet.has("water")) {
      const pool = new THREE.Mesh(new THREE.CircleGeometry(4, 24), new THREE.MeshStandardMaterial({ color: 0x21484d, emissive: 0x0e2528, emissiveIntensity: .5, roughness: .3 })); pool.rotation.x = -Math.PI / 2; pool.position.set(-15, .1, -6); ward.add(pool);
    }
    if (propSet.has("wood") || propSet.has("axe")) {
      for (let i = 0; i < 3; i += 1) { const log = new THREE.Mesh(new THREE.CylinderGeometry(.5, .6, 3.4, 6), propMat(0x3a2a1b)); log.rotation.z = Math.PI / 2; log.position.set(14, .6 + i * .7, 4); ward.add(log); }
    }
    if (propSet.has("cloth") || propSet.has("needle")) {
      const cloth = new THREE.Mesh(new THREE.PlaneGeometry(4, 3), new THREE.MeshStandardMaterial({ color: 0x526b62, side: THREE.DoubleSide, roughness: 1 })); cloth.rotation.x = -Math.PI / 2; cloth.position.set(-13, .12, 5); ward.add(cloth);
    }
    if (propSet.has("blocked")) {
      const cloth = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 2.4), new THREE.MeshBasicMaterial({ color: 0x7d3a2e, side: THREE.DoubleSide })); cloth.position.set(0, 2.2, 3); ward.add(cloth);
    }
    if (propSet.has("lamp")) {
      for (let i = 0; i < 3; i += 1) { const lamp = new THREE.Mesh(new THREE.SphereGeometry(.4, 8, 6), new THREE.MeshStandardMaterial({ color: 0xf0b36a, emissive: 0xff8438, emissiveIntensity: 1.6 })); lamp.position.set(-14 + i * 9, 3.4, -2); ward.add(lamp); trackFlicker(lamp, 1.6); }
    }
    if (propSet.has("people")) {
      for (let i = 0; i < 4; i += 1) { const p = new THREE.Group(); const b = new THREE.Mesh(new THREE.CylinderGeometry(.35, .5, 2, 6), propMat(0x4a3a28)); b.position.y = 1; p.add(b); const h = new THREE.Mesh(new THREE.SphereGeometry(.4, 8, 6), propMat(0x8a6a4c)); h.position.y = 2.2; p.add(h); p.position.set(-8 + i * 5, 0, 7); ward.add(p); }
    }
    if (propSet.has("coin") || propSet.has("item")) {
      for (let i = 0; i < 4; i += 1) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.28, .28, .08, 10), new THREE.MeshStandardMaterial({ color: 0xb08a4a, emissive: 0x3d2815, emissiveIntensity: .4 })); c.rotation.x = Math.PI / 2; c.position.set(12 + (i % 2) * .6, .7, 2 + Math.floor(i / 2) * .6); ward.add(c); }
    }
    if (propSet.has("road")) {
      const road = new THREE.Mesh(new THREE.PlaneGeometry(24, 4), propMat(0x57452e)); road.rotation.x = -Math.PI / 2; road.position.set(0, .08, 3); ward.add(road);
    }
    if (propSet.has("bucket")) {
      const bucket = new THREE.Mesh(new THREE.CylinderGeometry(.9, 1.1, 1.2, 8), propMat(0x4a3a28)); bucket.position.set(-8, .6, 2); ward.add(bucket);
    }
    if (propSet.has("hoe")) {
      const handle = new THREE.Mesh(new THREE.CylinderGeometry(.12, .12, 5, 5), propMat(0x6a563e)); handle.rotation.z = .4; handle.position.set(6, 2, 5); ward.add(handle);
    }
    if (propSet.has("scale")) {
      const stand = new THREE.Mesh(new THREE.CylinderGeometry(.16, .2, 3.4, 6), propMat(0x4a3a28)); stand.position.set(9, 1.7, 4); ward.add(stand);
      const beam = new THREE.Mesh(new THREE.BoxGeometry(4, .16, .16), propMat(0x8b6b3f)); beam.position.set(9, 3.3, 4); ward.add(beam);
    }
    // 城池地标：让舞台与所在都城有可辨认的轮廓
    const landmarks = {
      tang_changan: { label: "大雁塔", kind: "pagoda", x: -24, z: 12 },
      wh_changan: { label: "未央宫", kind: "palace", x: -25, z: 8 },
      nsong_kaifeng: { label: "铁塔", kind: "pagoda", x: 24, z: 10 },
      ssong_linan: { label: "西湖", kind: "water", x: 24, z: 12 },
      qing_beijing: { label: "紫禁城", kind: "palace", x: -24, z: 8 },
      wei_chaoge: { label: "淇水", kind: "water", x: 26, z: 10 },
    };
    const lm = landmarks[regionId];
    if (lm) {
      if (lm.kind === "pagoda") {
        for (let i = 0; i < 4; i += 1) { const b = new THREE.Mesh(new THREE.CylinderGeometry(2.4 - i * .35, 2.8 - i * .35, 1.6, 6), new THREE.MeshStandardMaterial({ color: 0x574636, roughness: .95 })); b.position.set(lm.x, 2 + i * 2.1, lm.z); ward.add(b); const r = new THREE.Mesh(new THREE.ConeGeometry(3.2 - i * .4, 2, 4), new THREE.MeshStandardMaterial({ color: 0x1a110b, roughness: .95 })); r.rotation.y = Math.PI / 4; r.position.set(lm.x, 3.2 + i * 2.1, lm.z); ward.add(r); }
      } else if (lm.kind === "palace") {
        add(22, 6, 12, lm.x, lm.z, new THREE.MeshStandardMaterial({ color: 0x4e2a22, roughness: .95 })); roofAt(22, 12, lm.x, lm.z, 5);
      } else {
        const w = new THREE.Mesh(new THREE.PlaneGeometry(26, 16), new THREE.MeshStandardMaterial({ color: 0x21484d, emissive: 0x0e2528, emissiveIntensity: .45, roughness: .3, transparent: true, opacity: .8 })); w.rotation.x = -Math.PI / 2; w.position.set(lm.x, .1, lm.z); ward.add(w);
      }
    }
    // 本轮动作焦点
    if (focus) {
      const ring = new THREE.Mesh(new THREE.RingGeometry(3.2, 3.6, 32), new THREE.MeshBasicMaterial({ color: 0xe2a25f, transparent: true, opacity: .7, side: THREE.DoubleSide })); ring.rotation.x = -Math.PI / 2; ring.position.set(0, .1, 0); ward.add(ring);
      const glow = new THREE.Mesh(new THREE.CylinderGeometry(.2, .2, 6, 6, 1, true), new THREE.MeshBasicMaterial({ color: 0xe2a25f, transparent: true, opacity: .22, side: THREE.DoubleSide, depthWrite: false })); glow.position.set(0, 3, 0); ward.add(glow);
    }
    actorFigures = []; fxList = []; bubbleList = [];
    const actorCoats = [0x3a4238, 0x5a3a2e, 0x4a3a28, 0x2e3532];
    for (let i = 0; i < Math.min(5, (actors || []).length); i += 1) {
      const name = String(actors[i] || "").slice(0, 12);
      const p = new THREE.Group();
      const robe = new THREE.Mesh(new THREE.CylinderGeometry(.45, .72, 2.1, 7), propMat(actorCoats[i % actorCoats.length]));
      robe.position.y = 1.05; p.add(robe);
      const body = new THREE.Mesh(new THREE.CylinderGeometry(.36, .5, 1.2, 7), propMat(0x2c2118)); body.position.y = 2.4; p.add(body);
      const head = new THREE.Mesh(new THREE.SphereGeometry(.42, 10, 8), propMat(0x9a7856)); head.position.y = 3.25; p.add(head);
      const armL = new THREE.Mesh(new THREE.CylinderGeometry(.12, .15, 1.4, 5), propMat(actorCoats[i % actorCoats.length])); armL.position.set(-.58, 2.2, 0); armL.rotation.z = .22; p.add(armL);
      const armR = armL.clone(); armR.position.x = .58; armR.rotation.z = -.22; p.add(armR);
      const legs = figureLegs(propMat(0x241b12)); p.add(legs.hipL); p.add(legs.hipR);
      const label = worldTextSprite(name, "#e8d4b0", .46); label.position.y = 4.6; p.add(label);
      p.position.set(-5 + i * 3.1, 1.5, -5 + (i % 2) * 2.4);
      p.userData.baseY = p.position.y;
      p.userData.phase = i * 1.37; p.userData.name = name; p.userData.armL = armL; p.userData.armR = armR; p.userData.legL = legs.hipL; p.userData.legR = legs.hipR; p.userData.talkUntil = 0;
      ward.add(p); actorFigures.push(p);
    }
    // 玩家自身：始终在舞台中景；性别/年龄决定衣色、发式与身高
    try {
      const info = self || {};
      const female = String(info.gender || "").toLowerCase() === "female";
      const age = Number(info.ageGy || 18);
      const stage = age < 16 ? "young" : age >= 55 ? "elder" : "adult";
      const scale = stage === "young" ? 1.1 : stage === "elder" ? 1.58 : 1.72;
      const me = new THREE.Group();
      const robe = new THREE.Mesh(new THREE.CylinderGeometry(.55, .9, 3, 8), new THREE.MeshStandardMaterial({ color: female ? 0x6a3a46 : 0x5a3a2e, roughness: 1 }));
      robe.position.y = 1.5; me.add(robe);
      const head = new THREE.Mesh(new THREE.SphereGeometry(.52, 12, 10), new THREE.MeshStandardMaterial({ color: 0xa9825e, roughness: 1 })); head.position.y = 3.5; me.add(head);
      const hair = new THREE.Mesh(new THREE.SphereGeometry(.55, 12, 8), new THREE.MeshStandardMaterial({ color: 0x17120e, roughness: 1 })); hair.scale.set(1, .55, 1); hair.position.y = 3.82; me.add(hair);
      if (female) { const bun = new THREE.Mesh(new THREE.SphereGeometry(.26, 10, 8), new THREE.MeshStandardMaterial({ color: 0x17120e, roughness: 1 })); bun.position.set(0, 4.18, -.18); me.add(bun); }
      const armL = new THREE.Mesh(new THREE.CylinderGeometry(.13, .17, 1.6, 6), new THREE.MeshStandardMaterial({ color: female ? 0x5a303a : 0x4a2f24, roughness: 1 })); armL.position.set(-.72, 2.4, 0); armL.rotation.z = .2; me.add(armL);
      const armR = armL.clone(); armR.position.x = .72; armR.rotation.z = -.2; me.add(armR);
      const meLegs = figureLegs(new THREE.MeshStandardMaterial({ color: 0x241b12, roughness: 1 })); me.add(meLegs.hipL); me.add(meLegs.hipR);
      me.position.set(10, 10, 6); me.scale.set(scale, scale, scale); me.userData.baseY = 10;
      const terrace = new THREE.Mesh(new THREE.CylinderGeometry(3.4, 3.8, 1.2, 12), new THREE.MeshStandardMaterial({ color: 0x3a2c1e, roughness: 1 })); terrace.position.set(10, 9.4, 6); ward.add(terrace);
      me.userData.phase = 3.1; me.userData.name = String(info.name || "你"); me.userData.armL = armL; me.userData.armR = armR; me.userData.legL = meLegs.hipL; me.userData.legR = meLegs.hipR; me.userData.talkUntil = 0;
      ward.add(me); actorFigures.push(me);
      const tag = worldTextSprite(String(info.name || "你"), "#f5ddb5", .42); tag.position.y = 5.2; me.add(tag);
    } catch { /* ignore */ }
    root.add(ward);
  }

  function resize() {
    const w = Math.max(1, canvas.clientWidth || window.innerWidth);
    const hgt = Math.max(1, canvas.clientHeight || window.innerHeight);
    renderer.setSize(w, hgt, false);
    camera.aspect = w / Math.max(1, hgt); camera.updateProjectionMatrix();
  }
  window.addEventListener("resize", resize, { passive: true });
  try { new ResizeObserver(resize).observe(canvas); } catch { /* ignore */ }
  resize();
  let px = 0, py = 0, tx = 0, ty = 0, last = 0, raf = 0, paused = false;
  let fpsStart = 0, fpsFrames = 0, fpsLow = false;
  const onPointer = (e) => { if (e.pointerType === "touch") return; tx = (e.clientX / window.innerWidth - .5) * 2; ty = (e.clientY / window.innerHeight - .5) * 2; };
  window.addEventListener("pointermove", onPointer, { passive: true });
  function loop(now) {
    if (paused) return; raf = requestAnimationFrame(loop);
    if (document.hidden || now - last < 34) return; last = now;
    const t = now / 1000;
    fpsFrames += 1;
    if (!fpsStart) fpsStart = now;
    if (!fpsLow && now - fpsStart > 3600 && fpsFrames > 12) {
      const fps = fpsFrames / ((now - fpsStart) / 1000);
      canvas.dataset.fps = fps.toFixed(0);
      if (fps < 20) { fpsLow = true; try { renderer.setPixelRatio(1); resize(); } catch { /* ignore */ } }
      fpsStart = now; fpsFrames = 0;
    }
    px += (tx - px) * .02; py += (ty - py) * .02;
    camera.position.x = px * 9; camera.position.y = 18 - py * 3;
    camera.lookAt(px * 3, -5, -34);
    sun.position.x = 58 - px * 5;
    if (crowdMesh) {
      const d = crowdMesh.dummy;
      for (let i = 0; i < crowd.length; i += 1) {
        const p = crowd[i];
        p.angle += Math.sin(t * .3 + p.phase) * .022;
        p.x += Math.cos(p.angle) * p.speed;
        p.z += Math.sin(p.angle) * p.speed;
        if (p.x < -32 || p.x > 32) p.angle = Math.PI - p.angle;
        if (p.z < 4 || p.z > 30) p.angle = -p.angle;
        const y = Math.abs(Math.sin(t * 6 + p.phase)) * .22;
        d.position.set(p.x, 1.3 + y, p.z); d.scale.set(p.sc, p.sc, p.sc); d.rotation.set(0, p.angle, 0); d.updateMatrix();
        crowdMesh.bodies.setMatrixAt(i, d.matrix);
        d.position.set(p.x, 3.0 + y, p.z); d.updateMatrix();
        crowdMesh.heads.setMatrixAt(i, d.matrix);
      }
      crowdMesh.bodies.instanceMatrix.needsUpdate = true;
      crowdMesh.heads.instanceMatrix.needsUpdate = true;
    }
    for (const a of actorFigures) {
      a.position.y = (a.userData.baseY || 0) + 0.02 + Math.abs(Math.sin(t * 1.1 + a.userData.phase)) * .045;
      a.rotation.y = Math.sin(t * .28 + a.userData.phase) * .12;
      const talk = a.userData.talkUntil && now < a.userData.talkUntil;
      const swing = talk ? Math.sin(t * 8 + a.userData.phase) * .5 : Math.sin(t * .8 + a.userData.phase) * .05;
      if (a.userData.armR) a.userData.armR.rotation.x = swing;
      if (a.userData.armL) a.userData.armL.rotation.x = -swing * .6;
      const gait = Math.sin(t * 5 + a.userData.phase) * (talk ? .12 : .34);
      if (a.userData.legR) a.userData.legR.rotation.x = gait;
      if (a.userData.legL) a.userData.legL.rotation.x = -gait;
    }
    for (const f of flickerList) {
      const m = f.mesh; if (!m || !m.material) continue;
      const n = 0.82 + 0.18 * Math.sin(t * 11 + f.base * 7) * Math.sin(t * 3.7 + f.base * 3);
      m.material.emissiveIntensity = f.base * n;
    }
    for (const s of swayList) {
      const m = s.mesh; if (!m) continue;
      m.rotation.y = s.base + Math.sin(t * 1.6 + s.phase) * .18;
      m.rotation.z = Math.sin(t * 2.1 + s.phase) * .05;
    }
    for (const b of bobList) {
      const m = b.mesh; if (!m) continue;
      m.position.y = b.baseY + Math.sin(t * .9 + b.baseY) * .12;
      m.rotation.z = Math.sin(t * .7 + b.baseY) * .03;
    }
    for (const f of fxList) { const p = Math.min(1, (now - f.start) / f.life); f.sprite.position.y += .025; f.sprite.material.opacity = 1 - p; if (p >= 1) { root.remove(f.sprite); f.sprite.material.map?.dispose?.(); f.sprite.material.dispose?.(); f.dead = true; } }
    fxList = fxList.filter((f) => !f.dead);
    for (const b of bubbleList) {
      const p = Math.min(1, (now - b.start) / b.life);
      b.sprite.position.x = b.actor.position.x; b.sprite.position.z = b.actor.position.z;
      b.sprite.position.y = b.actor.position.y + 5.4 + Math.sin(now / 500) * .12;
      b.sprite.material.opacity = p > .78 ? Math.max(0, (1 - p) / .22) : 1;
    }
    bubbleList = bubbleList.filter((b) => {
      if (now - b.start < b.life) return true;
      try { ward?.remove(b.sprite); b.sprite.material?.map?.dispose?.(); b.sprite.material?.dispose?.(); } catch { /* ignore */ }
      return false;
    });
    const cloud = rain || snow;
    if (cloud) {
      const arr = cloud.geometry.attributes.position.array;
      const vel = cloud.userData.vel || null;
      const fall = cloud === rain ? 0.9 : 0.18;
      for (let i = 0; i < arr.length; i += 3) {
        arr[i + 1] -= fall;
        if (vel) { const v = vel[i / 3]; arr[i] += v * 0.05; arr[i + 2] += v * 0.02; }
        if (arr[i + 1] < -5) { arr[i + 1] = 45; arr[i] = (Math.random() - .5) * (cloud === rain ? 190 : 170); arr[i + 2] = -70 + Math.random() * (cloud === rain ? 100 : 90); }
      }
      cloud.geometry.attributes.position.needsUpdate = true;
    }
    renderer.render(scene, camera);
  }
  function start() { if (paused) { paused = false; raf = requestAnimationFrame(loop); } else if (!raf) raf = requestAnimationFrame(loop); }
  function stop() { paused = true; cancelAnimationFrame(raf); raf = 0; }
  const state = { active: false };

  function clearWorldOverlays() {
    for (const f of fxList) { try { ward?.remove(f.sprite); f.sprite.material?.map?.dispose?.(); f.sprite.material?.dispose?.(); } catch { /* ignore */ } }
    for (const b of bubbleList) { try { ward?.remove(b.sprite); b.sprite.material?.map?.dispose?.(); b.sprite.material?.dispose?.(); } catch { /* ignore */ } }
    fxList = []; bubbleList = [];
  }

  function showEffects(effects = [], natural = {}) {
    if (!ward) return;
    const labels = [];
    if (natural && (natural.actionId || natural.matchedActionId)) labels.push(`${natural.actionLabel || natural.matchedAlias || ""}`);
    for (const e of (effects || []).slice(0, 4)) if (e && e.label) labels.push(String(e.label).slice(0, 18));
    labels.slice(0, 4).forEach((label, i) => {
      const sprite = worldTextSprite(label, i % 2 ? "#f0c17e" : "#e8b48a", .62);
      sprite.position.set(-4 + i * 2.6, 8, 4);
      ward.add(sprite);
      fxList.push({ sprite, start: performance.now(), life: 2200 + i * 180 });
    });
  }

  function speak(name = "", text = "") {
    if (!ward) return;
    const speaker = String(name || "").trim();
    const line = String(text || "").replace(/\s+/g, " ").trim().slice(0, 26);
    let actor = actorFigures.find((a) => a.userData.name && (a.userData.name === speaker || a.userData.name.includes(speaker) || speaker.includes(a.userData.name)));
    if (!actor) {
      try {
        const female = /妫|母|妇|女|姑|姐|妹|娘|妃|后|氏|婆|嫂|婢|媪|姬/.test(speaker);
        const elder = /老|翁|丈|父|祖|叟|妪|婆|太/.test(speaker);
        const g = new THREE.Group();
        const robe = new THREE.Mesh(new THREE.CylinderGeometry(.45, .72, 2.4, 7), new THREE.MeshStandardMaterial({ color: female ? 0x6a3a46 : 0x4a3a28, roughness: 1 })); robe.position.y = 1.2; g.add(robe);
        const head = new THREE.Mesh(new THREE.SphereGeometry(.44, 10, 8), new THREE.MeshStandardMaterial({ color: 0x9a7856, roughness: 1 })); head.position.y = 2.75; g.add(head);
        if (elder) { const beard = new THREE.Mesh(new THREE.ConeGeometry(.18, .8, 6), new THREE.MeshStandardMaterial({ color: 0xd8ccb8, roughness: 1 })); beard.position.set(0, 2.2, -.28); beard.rotation.x = Math.PI; g.add(beard); }
        const gLegs = figureLegs(new THREE.MeshStandardMaterial({ color: 0x241b12, roughness: 1 })); g.add(gLegs.hipL); g.add(gLegs.hipR);
        g.position.set(-10, 2.4, -7); g.scale.set(1.55, 1.55, 1.55);
        g.userData.baseY = 2.4; g.userData.phase = 1.1; g.userData.name = speaker || "来人"; g.userData.legL = gLegs.hipL; g.userData.legR = gLegs.hipR; g.userData.talkUntil = 0;
        const tag = worldTextSprite(g.userData.name, "#f0d3a4", .42); tag.position.y = 4.4; g.add(tag);
        ward.add(g); actorFigures.push(g); actor = g;
      } catch { /* ignore */ }
    }
    if (!actor) return;
    actor.userData.talkUntil = performance.now() + 2800;
    const sprite = worldTextSprite(`${actor.userData.name || speaker}：${line}`, "#f4e3c2", .52);
    sprite.position.copy(actor.position); sprite.position.y += 5.4;
    ward.add(sprite);
    bubbleList.push({ sprite, actor, start: performance.now(), life: 3000 });
  }

  let sceneCalls = 0;
  function setScene(opts = {}) {
    sceneCalls += 1;
    if (opts.night) {
      scene.fog.color.set(0x05070a); sun.position.y = 60; sun.scale.set(42, 42, 1);
      try { ambient.intensity = 6.0; keyLight.intensity = 7.0; rimLight.intensity = 2.4; if (sky) { sky.material.uniforms.top.value.setHex(0x0d1b2e); sky.material.uniforms.bottom.value.setHex(0x3a4e63); sky.material.uniforms.glow.value.setHex(0x93a9b8); } } catch { /* ignore */ }
    } else {
      scene.fog.color.set(0x17120c); sun.position.y = 38; sun.scale.set(64, 64, 1);
      try { ambient.intensity = 12.0; keyLight.intensity = 14.0; rimLight.intensity = 4.2; if (sky) { sky.material.uniforms.top.value.setHex(0x1a2230); sky.material.uniforms.bottom.value.setHex(0x8a6038); sky.material.uniforms.glow.value.setHex(0xf0b46a); } } catch { /* ignore */ }
    }
    const mode = opts.terrain || "plain";
    const season = opts.season || "";
    const event = String(opts.event || "");
    const props = Array.isArray(opts.props) ? opts.props.map(String) : [];
    const focus = String(opts.focus || "");
    const actors = Array.isArray(opts.actors) ? opts.actors.map(String) : [];
    const propsKey = props.join("|"), actorsKey = actors.join("|"), regionKey = String(opts.regionId || "");
    targetCamZ = focus ? 54 : 62;
    if (mode !== currentMode || season !== currentSeason || event !== currentEvent || propsKey !== currentProps || actorsKey !== currentActors || focus !== currentFocus || regionKey !== currentRegion) {
      try { buildTerrain(mode, season); buildWard(opts.districtKind || "residential", event, props, focus, actors, regionKey, opts.self || null); currentMode = mode; currentSeason = season; currentEvent = event; currentProps = propsKey; currentActors = actorsKey; currentFocus = focus; currentRegion = regionKey; } catch (err) { try { window.__stageBuildError = String((err && err.stack) || err); } catch (e) { /* ignore */ } }
    }
    if (rain) { root.remove(rain); disposeScene(rain); rain = null; }
    if (snow) { root.remove(snow); disposeScene(snow); snow = null; }
    const weather = String(opts.weather || "");
    if (/雨|rain/i.test(weather)) {
      const n = 700; const g = new THREE.BufferGeometry(); const p = new Float32Array(n * 3); const vel = new Float32Array(n);
      for (let i = 0; i < n; i += 1) { p[i * 3] = (Math.random() - .5) * 190; p[i * 3 + 1] = Math.random() * 45; p[i * 3 + 2] = -70 + Math.random() * 100; vel[i] = 0.3 + Math.random() * 0.9; }
      g.setAttribute("position", new THREE.BufferAttribute(p, 3));
      rain = new THREE.Points(g, new THREE.PointsMaterial({ color: 0x9fb4b8, size: .22, transparent: true, opacity: .55 })); rain.userData.vel = vel; root.add(rain);
      try { scene.fog.color.set(0x0a1014); scene.fog.density = 0.016; keyLight.intensity = 8; ambient.intensity = 7; } catch { /* ignore */ }
    } else if (/雪|snow/i.test(weather)) {
      const n = 460; const g = new THREE.BufferGeometry(); const p = new Float32Array(n * 3); const vel = new Float32Array(n);
      for (let i = 0; i < n; i += 1) { p[i * 3] = (Math.random() - .5) * 170; p[i * 3 + 1] = Math.random() * 45; p[i * 3 + 2] = -60 + Math.random() * 90; vel[i] = 0.1 + Math.random() * 0.3; }
      g.setAttribute("position", new THREE.BufferAttribute(p, 3));
      snow = new THREE.Points(g, new THREE.PointsMaterial({ color: 0xf0e6d2, size: .35, transparent: true, opacity: .65 })); snow.userData.vel = vel; root.add(snow);
      try { scene.fog.color.set(0x1a2026); scene.fog.density = 0.014; } catch { /* ignore */ }
    }
    canvas.hidden = false; state.active = true; resize(); start(); requestAnimationFrame(resize);
  }
  function dispose() {
    stop(); window.removeEventListener("resize", resize); window.removeEventListener("pointermove", onPointer);
    disposeScene(scene); renderer.dispose(); try { renderer.forceContextLoss(); } catch { /* ignore */ }
    canvas.hidden = true; state.active = false;
  }
  function debugInfo() {
    const v = new THREE.Vector3();
    const actors = actorFigures.map((a) => {
      a.getWorldPosition(v); v.project(camera);
      return { name: a.userData.name || "", x: Math.round((v.x * .5 + .5) * canvas.clientWidth), y: Math.round((-v.y * .5 + .5) * canvas.clientHeight), z: Number(v.z.toFixed(3)) };
    });
    return { calls: sceneCalls, ward: ward ? ward.position.toArray() : null, actors, camera: camera.position.toArray(), canvas: [canvas.clientWidth, canvas.clientHeight], sceneChildren: root.children.length };
  }
  return { setScene, showEffects, speak, debugInfo, dispose, start, stop, state };
}
