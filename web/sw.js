/* 《人间》Service Worker：壳缓存 + 只读离线（不缓存 API 写操作） */
const VERSION = "renjian-v0.3.374";
const SHELL = [
  "./", "./index.html", "./styles.css", "./app.js", "./guides.js", "./manifest.webmanifest",
  "./icons/icon.svg", "./icons/icon-maskable.svg", "./icons/icon-192.png", "./icons/icon-512.png",
  "./assets/ink-mountains.svg", "./assets/era-frame.svg", "./assets/hero-seal.svg", "./assets/scene-banner.svg",
  "./assets/scenes/pre_qin.svg",
  "./assets/scenes/portrait_pre_qin.svg",
  "./assets/generated/scene_pre_qin.webp",
  "./assets/generated/terrain_capital.webp",
  "./assets/generated/terrain_city.webp",
  "./assets/generated/terrain_village.webp",
  "./assets/generated/terrain_water.webp",
  "./assets/generated/terrain_coast.webp",
  "./assets/generated/terrain_mountain.webp",
  "./assets/generated/terrain_plain.webp",
  "./assets/generated/terrain_desert.webp",
  "./assets/generated/terrain_steppe.webp",
  "./assets/generated/scene_han_wei.webp",
  "./assets/generated/scene_tang_song.webp",
  "./assets/generated/scene_ming_qing.webp",
  "./assets/generated/scene_modern.webp",
  "./assets/generated/panel_dialogue.webp",
  "./assets/generated/hud_frame.webp",
  "./assets/generated/dialogue_frame.webp",
  "./assets/generated/portrait_frame.webp",
  "./assets/generated/sprite_young_male.webp",
  "./assets/generated/card_young_male.webp",
  "./assets/generated/sprite_young_female.webp",
  "./assets/generated/card_young_female.webp",
  "./assets/generated/sprite_adult_male.webp",
  "./assets/generated/card_adult_male.webp",
  "./assets/generated/sprite_adult_female.webp",
  "./assets/generated/card_adult_female.webp",
  "./assets/generated/sprite_elder_male.webp",
  "./assets/generated/card_elder_male.webp",
  "./assets/generated/sprite_elder_female.webp",
  "./assets/generated/card_elder_female.webp",
  "./assets/scenes/portrait_han_wei.svg",
  "./assets/scenes/portrait_tang_song.svg",
  "./assets/scenes/portrait_ming_qing.svg",
  "./assets/scenes/portrait_modern.svg",
  "./assets/scenes/han_wei.svg",
  "./assets/scenes/tang_song.svg",
  "./assets/scenes/ming_qing.svg",
  "./assets/scenes/modern.svg",
  "./assets/portraits/large_young_male.svg",
  "./assets/portraits/large_young_female.svg",
  "./assets/portraits/large_adult_male.svg",
  "./assets/portraits/large_adult_female.svg",
  "./assets/portraits/large_elder_male.svg",
  "./assets/portraits/large_elder_female.svg", "./ambient-webgl.js",
  "./assets/portraits/young_male.svg",
  "./assets/portraits/young_female.svg",
  "./assets/portraits/adult_male.svg",
  "./assets/portraits/adult_female.svg",
  "./assets/portraits/elder_male.svg",
  "./assets/portraits/elder_female.svg",
  "./world-stage.js", "./world-stage-webgpu.js", "./world3d.js", "./codex3d.js",
  "./household3d.js", "./life3d.js", "./timeline3d.js",
  "./vendor/three/three.core.min.js", "./vendor/three/three.module.min.js",
  "./vendor/three/three.webgpu.min.js", "./vendor/three/three.tsl.min.js",
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  // 页面导航：网络优先，避免旧壳缓存让用户看不到新界面；离线才回退缓存
  if (req.mode === "navigate") {
    event.respondWith(
      fetch(req).then((res) => {
        if (res.ok) { const clone = res.clone(); caches.open(VERSION).then((c) => c.put("./index.html", clone)); }
        return res;
      }).catch(() => caches.match("./index.html").then((hit) => hit || caches.match("./")))
    );
    return;
  }

  // API：网络优先；只读历史（/v1/books/*）不再缓存——它们是账号私有数据，
  // 缓存会导致换账号后串读上一账号的阅读历史。离线仅回退 JSON 占位。
  if (url.pathname.startsWith("/v1/")) {
    event.respondWith(
      fetch(req).catch(() => new Response(
        JSON.stringify({ offline: true }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      ))
    );
    return;
  }

  // 壳：缓存优先，后台更新
  event.respondWith(
    caches.match(req, { ignoreSearch: true }).then((hit) => {
      const network = fetch(req).then((res) => {
        if (res.ok) { const c = res.clone(); caches.open(VERSION).then((x) => x.put(req, c)); }
        return res;
      }).catch(() => hit);
      return hit || network;
    })
  );
});


self.addEventListener("message", (event) => {
  if (event.data && event.data.type === "SKIP_WAITING") self.skipWaiting();
});
