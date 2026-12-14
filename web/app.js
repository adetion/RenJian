/* 《人间》手机优先 PWA 前端
 * 纯原生 ES Module，无构建步骤。所有叙事来自服务端 /v1/command 的 SSE 流；
 * 服务不可用时进入「离线骨架」，保证不白屏。
 */
"use strict";

import { GUIDE_CATEGORIES } from "./guides.js?v=0.3.374";

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

const APP_VERSION = "0.3.374";

const STORAGE = {
  token: "renjian.token",
  player: "renjian.player",
  lang: "renjian.lang",
  fontScale: "renjian.fontScale",
  theme: "renjian.theme",
  contrast: "renjian.contrast",
  autoTranslate: "renjian.autoTranslate",
  ttsVoice: "renjian.ttsVoice",
  ttsEnabled: "renjian.ttsEnabled",
  gameMode: "renjian.gameMode",
};

const I18N = {
  zh: {
    brand: "人间",
    place: "地点",
    next: "距夜半",
    inputPlaceholder: "可直接说：去市集看看 / 给母亲请安 / 下田…",
    send: "发送",
    incarnate: "降生",
    start: "开始这一日",
    male: "男", female: "女",
    chooseGender: "先选择此世性别，天命不可重掷。",
    rebirth: "转世",
    rebirthHint: "入幽冥，带着记忆转世。先选择下一世性别。",
    overlayHint: "天地玄黄 · 汝其临凡",
    overlayTiny: "建议竖屏、单手使用；天命不可重掷。",
    books: {
      now: "当下", family: "家谱", relations: "关系", chronicle: "史册",
      bag: "行囊", memory: "宿忆", society: "世相", world: "天下", market: "市井", settings: "设定", lives: "纪元史",
    },
    market: { encounters: "可遇之人", board: "榜文", letters: "信匣", feed: "往来", proposals: "议婚", sync: "同席", travel: "行路", market: "市集", caravan: "行商" },
    approach: "搭话",
    post: "张贴",
    writeLetter: "写信",
    sendLetter: "寄出",
    empty: "此处暂无。",
    offline: "你不在时，此身停在原处。",
    reconnecting: "正在重连……",
    newText: "有新文本 ↓",
    continueHint: "（继续）",
    networkError: "网络暂不稳定。",
    settings: {
      font: "字号", theme: "纸色", lang: "语言", follow: "跟随系统",
      small: "小", normal: "标准", large: "大",
      paper: "宣纸", night: "夜间", auto: "自动",
      autoTranslate: "自动翻译非当前语言",
    },
    deaths: "——",
  },
  en: {
    brand: "Renjian",
    place: "Place",
    next: "to midnight",
    inputPlaceholder: "Say it freely: go to the market / greet Mother / work the field…",
    send: "Send",
    incarnate: "Be born",
    start: "Begin this day",
    male: "Male", female: "Female",
    chooseGender: "Choose the sex of this life first; fate cannot be rerolled.",
    rebirth: "Rebirth",
    rebirthHint: "Enter the underworld carrying memory. Choose the sex of your next life first.",
    overlayHint: "Heaven and earth are dark; you are about to enter the mortal world.",
    overlayTiny: "Portrait, one hand. Your fate cannot be rerolled.",
    books: {
      now: "Now", family: "Family", relations: "Relations", chronicle: "Chronicle",
      bag: "Bag", memory: "Past Lives", society: "World", world: "Realm", market: "Market", settings: "Settings", lives: "Era Lives",
    },
    market: { encounters: "Strangers", board: "Notices", letters: "Letters", feed: "Ties", proposals: "Marriage", sync: "Gathering", travel: "Travel", market: "Market", caravan: "Caravan" },
    approach: "Speak",
    post: "Post",
    writeLetter: "Write",
    sendLetter: "Send",
    empty: "Nothing here yet.",
    offline: "While you were away, this life stayed where you left it.",
    reconnecting: "Reconnecting…",
    newText: "New text ↓",
    continueHint: "(continue)",
    networkError: "The network is briefly unstable.",
    settings: {
      font: "Text size", theme: "Paper", lang: "Language", follow: "System",
      small: "S", normal: "M", large: "L",
      paper: "Rice paper", night: "Night", auto: "Auto",
      autoTranslate: "Auto-translate non-current language",
    },
    deaths: "—",
  },
};

const state = {
  lang: localStorage.getItem(STORAGE.lang) || "zh",
  gameMode: localStorage.getItem(STORAGE.gameMode) !== "read",
  mode: "incarnate",
  realm: "public",
  gender: "",
  premise: "",
  birthOffer: null,
  token: localStorage.getItem(STORAGE.token) || "",
  playerId: localStorage.getItem(STORAGE.player) || "",
  character: null,
  world: null,
  screen: "incarnate",
  busy: false,
  online: navigator.onLine,
  pendingChunks: 0,
  lastScrollTop: 0,
  drawer: null,
  marketTab: "encounters",
  social: null,
  season: null,
  causality: null,
  actions: null,
  activity: null,
  feedUnread: 0,
  lastActions: [],
  lastSceneId: "",
  lastSceneText: "",
  lastSceneNodes: [],
  dailyAnnounced: "",
  pendingCommand: null,
  syncFrame: null,
  syncSince: 0,
  syncTimer: null,
  syncSocket: null,
  syncSocketFrame: null,
  demo: null,
};

const t = () => I18N[state.lang] || I18N.zh;

function visitorId() {
  try {
    let id = localStorage.getItem("renjian.visitorId");
    if (!id) {
      id = (typeof crypto !== "undefined" && crypto.randomUUID) ? crypto.randomUUID() : ("v-" + Date.now().toString(36) + Math.random().toString(36).slice(2));
      localStorage.setItem("renjian.visitorId", id);
    }
    return id;
  } catch { return "anonymous"; }
}

// ---------------------------------------------------------------------------
// API
// ---------------------------------------------------------------------------

function localizeError(message) {
  const text = String(message || "");
  const rules = [
    [/年幼，尚不能议婚/, "Too young to discuss marriage (possible from fifteen)."],
    [/对方年幼|尚不能议婚/, "That person is too young to marry."],
    [/年幼，尚不能生育/, "Too young to have a child (possible from sixteen)."],
    [/配偶年幼/, "Your spouse is too young for a child."],
    [/年幼，尚不能过继/, "Too young to adopt (possible from twenty)."],
    [/年幼，尚不能分家/, "Too young to divide the household (possible from eighteen)."],
    [/年幼，尚不能主持族会/, "Too young to preside over a clan meeting (possible from eighteen)."],
    [/年幼，尚不能主持族议/, "Too young to preside over a clan meeting (possible from sixteen)."],
    [/提亲须经媒妁|请媒说合/, "Marriage must be arranged through a matchmaker and elders; you cannot propose directly."],
    [/尚不可与外人搭话|年幼.*搭话/, "Too young to speak with strangers."],
    [/年幼.*入市|不能独自入市/, "Too young to trade alone."],
    [/年幼.*远行|不能独自远行/, "Too young to travel alone."],
    [/已有婚配/, "Already married."],
    [/尚无婚配/, "Not yet married."],
    [/同姓不婚/, "Marriage between the same surname is forbidden."],
    [/五服之内/, "Too close in kinship to marry."],
    [/钱不够/, "Not enough money."],
    [/此物不在你行囊中/, "That item is not in your bag."],
    [/只能赠予同户、同宗或盟族之人/, "You may give only to household, clan, or allied kin."],
    [/此事|不存在|无法/, "This action is not possible now."],
    [/此生已终/, "This life has ended."],
    [/尚无婚配，不能生育/, "No spouse; a child is not possible."],
  ];
  for (const [re, en] of rules) if (re.test(text)) return en;
  return text;
}

function apiBase() {
  const q = new URLSearchParams(location.search);
  return q.get("api") || "";
}

function apiUrl(path) {
  return `${apiBase()}${path}`;
}

function authHeaders(extra = {}) {
  const h = { "Content-Type": "application/json", "Accept-Language": state.lang, ...extra };
  if (state.token) h.Authorization = `Bearer ${state.token}`;
  return h;
}

async function api(path, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), options.timeoutMs || 60000);
  let res;
  try {
    res = await fetch(apiUrl(path), {
      cache: "no-store",
      ...options,
      signal: options.signal || controller.signal,
      headers: authHeaders(options.headers || {}),
    });
  } catch (err) {
    if (err && err.name === "AbortError") {
      throw new Error(state.lang === "en" ? "The network is slow; the request timed out. Try again." : "网络太慢，请求超时了；稍后再试。");
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
  if (res.status === 401) {
    clearSession();
    window.dispatchEvent(new CustomEvent("renjian-session-expired"));
    throw new Error("unauthorized");
  }
  if (!res.ok) {
    let detail = `http ${res.status}`;
    try {
      const body = await res.json();
      if (body && body.detail) detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      else if (body && body.error && body.error.message) detail = body.error.message;
    } catch { /* ignore */ }
    if (state.lang === "en") detail = localizeError(detail);
    throw new Error(detail);
  }
  const type = res.headers.get("content-type") || "";
  if (type.includes("application/json")) return res.json();
  return res.text();
}

/** 解析 SSE 流：data: {...}\n\n；event: done 结束。 */
async function streamCommand(path, body, onBlock, onDone, onDelta) {
  const controller = new AbortController();
  const guard = setTimeout(() => controller.abort(), 60000);
  let res;
  try {
    res = await fetch(apiUrl(path), {
      method: "POST",
      headers: authHeaders({ Accept: "text/event-stream", "Accept-Language": state.lang }),
      body: JSON.stringify(body),
      signal: controller.signal,
    });
    if (!res.ok) throw new Error(`http ${res.status}`);
    const reader = res.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buf = "";
    let sawDone = false;
    const doneHandler = (meta) => { sawDone = true; if (onDone) onDone(meta); };
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      let idx;
      while ((idx = buf.indexOf("\n\n")) >= 0) {
        const chunk = buf.slice(0, idx);
        buf = buf.slice(idx + 2);
        parseEvent(chunk, onBlock, doneHandler, onDelta);
      }
    }
    if (buf.trim()) parseEvent(buf, onBlock, doneHandler, onDelta);
    if (!sawDone) throw new Error("stream interrupted before done");
  } finally {
    clearTimeout(guard);
  }
}

function parseEvent(raw, onBlock, onDone, onDelta) {
  let event = "message";
  const dataLines = [];
  for (const line of raw.split("\n")) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
  }
  const data = dataLines.join("\n");
  if (event === "done") {
    let meta = null;
    try { meta = data ? JSON.parse(data) : null; } catch { meta = null; }
    onDone && onDone(meta);
    return;
  }
  // open 帧是场景元信息（sceneId/地点/降级），不是正文块；不能当 block 渲染
  if (event === "open") return;
  if (event === "error") {
    try { const obj = JSON.parse(data); onBlock({ body: [{ text: `（${obj.message || "叙事失败"}）`, style: "system" }], continue_hint: false }); } catch { /* ignore */ }
    onDone && onDone();
    return;
  }
  if (!data) return;
  if (event === "delta") {
    try { const obj = JSON.parse(data); if (obj.text) onDelta && onDelta(String(obj.text)); } catch { /* ignore */ }
    return;
  }
  try {
    const obj = JSON.parse(data);
    onBlock(obj);
  } catch {
    /* 忽略非 JSON 心跳 */
  }
}

// ---------------------------------------------------------------------------
// 初始化
// ---------------------------------------------------------------------------

function clearSession() {
  if (state.presenceTimer) { clearInterval(state.presenceTimer); state.presenceTimer = null; }
  if (state.worldBadgeTimer) { clearInterval(state.worldBadgeTimer); state.worldBadgeTimer = null; }
  const worldTab = document.querySelector('#tabs .tab[data-book="world"]');
  if (worldTab) worldTab.classList.remove("has-unread");
  state.token = "";
  state.playerId = "";
  state.worldUnreadPrev = null;
  state.character = null;
  localStorage.removeItem(STORAGE.token);
  localStorage.removeItem(STORAGE.player);
}

function renderBirthAccount() {
  const el = $("#birthAccountFields");
  if (el) el.hidden = !!state.token;
  const login = $("#loginBtn");
  if (login) login.hidden = !!state.token;
}

function renderAuthEntry() {
  const el = $("#authEntry");
  if (el) el.hidden = !!state.token;
  renderBirthAccount();
}

async function boot() {
  applyPrefs();
  applyGameMode();
  registerSW();
  bindUI();
  showClockPlaceholder();

  renderAuthEntry();
  if (!state.token) {
    showOverlay(t().overlayHint);
    maybeShowArrival();
    loadStageVerse();
    return;
  }
  if (!state.heroTimer) state.heroTimer = setInterval(refreshHero, 60000);
  await maybeUpgradeAuth();
  let data;
  try {
    data = await api("/v1/bootstrap");
  } catch (err) {
    // 401 会清空 token：不要用“离线”糊过去，回到可恢复的降生/恢复入口。
    if (!state.token) {
      showOverlay(state.lang === "en"
        ? "This session has ended. Use a recovery code to return, or begin a new life."
        : "此身与世间断了线。可用恢复码回到原账号，或重新降生。");
      maybeShowArrival();
      loadStageVerse();
      return;
    }
    hideOverlay();
    renderOfflineSkeleton();
    return;
  }
  state.character = data.character || data.player?.character || data.player || null;
  state.world = data.world || data;
  state.season = data.season || null;
  state.causality = data.causality || null;
  hideOverlay();
  renderBootstrap(data);
  maybeOfferRebirth();
  setTimeout(cleanEchoInScene, 600);
  // 辅助数据失败不能把已经加载好的“当下”整页清掉。
  await Promise.allSettled([refreshSocial(), loadHomecoming(), loadSceneFallback(), refreshActivity(), loadActions()]);
}

async function openSpectate() {
  const panel = $("#spectatePanel");
  if (!panel) return;
  panel.hidden = false;
  document.body.classList.add("spectate-open");
  state.spectate = { data: null, index: 0, chosen: null };
  const body = $("#spectateBody");
  body.innerHTML = `<p class="muted">${state.lang === "en" ? "Reading the public side of history…" : "正在读公开的历史切片……"}</p>`;
  try {
    const data = await api("/v1/spectate");
    state.spectate.data = data;
    renderSpectate();
  } catch { body.innerHTML = `<p class="muted">${t().offline}</p>`; }
}

function renderSpectate() {
  const body = $("#spectateBody");
  const s = state.spectate;
  if (!body || !s || !s.data) return;
  const en = state.lang === "en";
  const d = s.data.demo || {};
  const steps = d.steps || [];
  const step = steps[s.index] || null;
  const stories = (s.data.stories || []).map((st) => `
    <article class="spectate-story">
      <div class="spectate-era">${escapeHtml(st.era || "")}</div>
      <h3>${escapeHtml(st.title || "")}</h3>
      <p>${escapeHtml(st.excerpt || "")}</p>
      <small>${escapeHtml(st.source || "")}</small>
    </article>`).join("");
  const done = Math.max(0, Math.min(s.index, steps.length));
  const progress = `<div class="spectate-progress">${steps.map((_, i) => `<i class="${i < done ? "on" : ""}"></i>`).join("")}<small>${en ? "Life " : "第 "}${Math.min(s.index + 1, steps.length)}${en ? " / " : " / "}${steps.length}${en ? "" : " 段"}</small></div>`;
  let demoHtml = `<div class="spectate-demo">
    <div class="spectate-demo-head"><span class="spectate-seal">游</span><div><b>${escapeHtml(d.title || "")}</b><small>${escapeHtml(d.era || "")}</small></div></div>
    ${progress}
    <p class="spectate-intro">${escapeHtml(d.intro || "")}</p>`;
  if (step) {
    demoHtml += `<div class="spectate-scene"><span class="spectate-age">${escapeHtml(step.age || "")}${en ? "" : "岁"}</span><p>${escapeHtml(step.scene || "")}</p></div>`;
    if (s.chosen) {
      demoHtml += `<div class="spectate-result">${escapeHtml(s.chosen)}</div>
        <div class="spectate-actions">
          <button class="btn primary" data-spectate-next="1">${en ? (s.index + 1 < steps.length ? "Continue" : "Finish") : (s.index + 1 < steps.length ? "继续这一生" : "看完这一生")}</button>
        </div>`;
    } else {
      demoHtml += `<div class="spectate-actions">${(step.choices || []).map((c) => `<button class="btn" data-spectate-choice="${escapeHtml(c.id)}">${escapeHtml(c.label)}</button>`).join("")}</div>`;
    }
  } else {
    demoHtml += `<div class="spectate-artifact"><b>${escapeHtml((d.artifact || {}).title || "")}</b><p>${escapeHtml((d.artifact || {}).text || "")}</p></div>
      <p class="spectate-cta">${escapeHtml(d.cta || "")}</p>
      <div class="spectate-footer"><button class="btn" data-spectate-restart="1">${en ? "Walk it again" : "再走一遍"}</button><button class="btn primary" data-spectate-birth="1">${en ? "Descend into this life" : "降生，进入自己的人生"}</button></div>`;
  }
  demoHtml += `</div>`;
  body.innerHTML = demoHtml + `<div class="spectate-public-title">${en ? "Public history" : "公开历史切片"}</div>` + (stories || `<p class="muted">${en ? "Nothing public yet." : "此刻没有可旁观的事。"}</p>`);
  body.querySelectorAll("[data-spectate-choice]").forEach((btn) => btn.addEventListener("click", () => {
    const stepNow = steps[state.spectate.index] || {};
    const choice = (stepNow.choices || []).find((c) => c.id === btn.dataset.spectateChoice);
    state.spectate.chosen = choice ? choice.result : "";
    renderSpectate();
  }));
  body.querySelector("[data-spectate-next]")?.addEventListener("click", () => {
    state.spectate.index += 1;
    state.spectate.chosen = null;
    renderSpectate();
  });
  body.querySelector("[data-spectate-restart]")?.addEventListener("click", () => {
    state.spectate.index = 0;
    state.spectate.chosen = null;
    renderSpectate();
  });
  body.querySelector("[data-spectate-birth]")?.addEventListener("click", () => {
    $("#spectatePanel").hidden = true;
    document.body.classList.remove("spectate-open");
    const start = $("#startBtn");
    if (start) start.focus();
  });
}

function updateGenderUI() {
  const en = state.lang === "en";
  $$(".gender-btn").forEach((b) => {
    b.classList.toggle("selected", b.dataset.gender === state.gender);
    b.textContent = b.dataset.gender === "male" ? t().male : t().female;
  });
  const gh = $("#genderHint");
  if (gh) gh.textContent = state.gender ? "" : t().chooseGender;
  const btn = $("#startBtn");
  if (btn) btn.disabled = !state.gender;
}

function revealBirthFlow() {
  const flow = $("#birthFlow");
  if (!flow) return;
  flow.hidden = false;
  requestAnimationFrame(() => flow.classList.add("revealed"));
  try { bindBirthOfferUI(); loadBirthOffers(); } catch { /* ignore */ }
  try { maybeHandleInvite(); } catch { /* ignore */ }
}

async function maybeHandleInvite() {
  const q = new URLSearchParams(location.search);
  const code = (q.get("invite") || "").trim();
  if (!code) return;
  const el = $("#offerCode");
  if (el) el.value = code;
  try {
    const o = await api("/v1/family/child/offers/lookup?code=" + encodeURIComponent(code));
    selectBirthOffer({ ...o, inviteCode: code });
  } catch { /* ignore */ }
}

async function loadBirthOffers() {
  const box = $("#openOffers");
  if (!box) return;
  const en = state.lang === "en";
  let data = null;
  try { data = await api("/v1/family/child/offers/open"); } catch { data = null; }
  const offers = (data && data.offers) || [];
  if (!offers.length) {
    box.innerHTML = `<p class="tiny">${en ? "No open newborns right now." : "此刻没有开放待领的新生儿。"}</p>`;
    return;
  }
  box.innerHTML = offers.map((o) => `
    <button type="button" class="offer-card" data-offer-id="${escapeHtml(o.offerId)}">
      <b>${escapeHtml(o.familyName || o.clanName || "")}${en ? "'s child" : "家之子"}</b>
      <small>${escapeHtml(o.fatherName || "")} · ${escapeHtml(o.motherName || "")} · ${escapeHtml(o.homeTown || "")}</small>
    </button>`).join("");
  box.querySelectorAll("[data-offer-id]").forEach((b) => b.addEventListener("click", () => {
    const o = offers.find((x) => x.offerId === b.dataset.offerId);
    if (o) selectBirthOffer(o);
  }));
}

function selectBirthOffer(offer) {
  state.birthOffer = offer || null;
  const en = state.lang === "en";
  const summary = $("#offerSummary");
  const clear = $("#offerClear");
  const btn = $("#startBtn");
  if (offer) {
    if (summary) {
      summary.hidden = false;
      summary.textContent = en
        ? `You will be born as a child of ${offer.familyName || offer.clanName || ""}.`
        : `你将投生为${offer.familyName || offer.clanName || ""}之子。`;
    }
    if (clear) clear.hidden = false;
    ["#genderChoice", "#genderHint", "#realmChoice", "#privateDynastyWrap", "#dynastyWarning", ".premise-wrap"].forEach((sel) => {
      const el = document.querySelector(sel);
      if (el) el.hidden = true;
    });
    if (btn) { btn.disabled = false; btn.textContent = en ? "Be born as this child" : "认领此身降生"; }
  } else {
    if (summary) { summary.hidden = true; summary.textContent = ""; }
    if (clear) clear.hidden = true;
    ["#genderChoice", "#genderHint", "#realmChoice", ".premise-wrap"].forEach((sel) => {
      const el = document.querySelector(sel);
      if (el) el.hidden = false;
    });
    if (btn) { btn.disabled = !state.gender; btn.textContent = t().incarnate; }
  }
}

function clearBirthOffer() { selectBirthOffer(null); }

function bindBirthOfferUI() {
  const lookup = $("#offerLookup");
  if (lookup && !lookup._bound) {
    lookup._bound = true;
    lookup.addEventListener("click", async () => {
      const code = ($("#offerCode")?.value || "").trim();
      if (!code) return;
      try {
        const o = await api("/v1/family/child/offers/lookup?code=" + encodeURIComponent(code));
        selectBirthOffer({ ...o, inviteCode: code });
      } catch (e) {
        appendText(`（${e.message || "无效邀请"}）`);
      }
    });
  }
  const clr = $("#offerClear");
  if (clr && !clr._bound) { clr._bound = true; clr.addEventListener("click", clearBirthOffer); }
}

async function maybeShowArrival() {
  const card = $("#arrivalCard");
  if (!card) return;
  let data = null;
  try { data = await api("/v1/preheat?visitor_id=" + encodeURIComponent(visitorId())); } catch { /* 预加载失败时按普通入口 */ }
  if (data && (data.phase === "launched" || data.available === false)) {
    card.hidden = true;
    revealBirthFlow();
    loadStageVerse();
    return;
  }
  if (!data) {
    try { data = await api("/v1/arrival"); } catch { revealBirthFlow(); return; }
  }
  card.dataset.layout = data.layout || "chronicle";
  const seal = card.querySelector(".arrival-seal");
  if (seal && data.personal?.seal) seal.textContent = data.personal.seal;
  $("#arrivalTitle").textContent = state.lang === "en" ? "Primordial · Genesis" : "上古·创世纪";
  $("#arrivalLine").textContent = state.lang === "en"
    ? ((data.personal?.memory || "Before you enter, the old epoch leaves one last fragment.") + " This is only an interlude; it is not recorded.")
    : ((data.personal?.memory || "入世前，上古只留下几片残页。") + "这只是插曲，不会记录。");
  const verse = document.querySelector(".verse");
  if (verse) verse.textContent = state.lang === "en" ? "The third year of King Cheng." : "周成王三年";
  card.hidden = false;
  // 这里只作为注册/登录前的小插曲；不写 localStorage，不倒计时，也不强制停留。
  const finish = () => {
    card.hidden = true;
    revealBirthFlow();
    loadStageVerse();
  };
  $("#arrivalEnter")?.addEventListener("click", finish, { once: true });
  $("#arrivalExplore")?.addEventListener("click", () => { openRelicPanel(data); }, { once: true });
}

async function openEpochTree() {
  const en = state.lang === "en";
  let data = null;
  try { data = await api("/v1/preheat/family-tree"); } catch { /* ignore */ }
  const families = (data && data.families) || [];
  const deep = families.map((f, fi) => `<section class="tree-family"><div class="tree-family-head"><b>${escapeHtml(f.name)}</b><small>${escapeHtml(f.home || (en ? "ancient line" : "上古旧地"))}</small></div><div class="tree-members">${(f.members || []).map((m, mi) => `<button class="tree-node" type="button" data-tree-member='${escapeHtml(JSON.stringify(m))}' style="--delay:${(fi * 3 + mi) * 20}ms"><span>${escapeHtml(m.name)}</span><i>${escapeHtml(m.stage || "待考")}</i><em>${m.birthYear != null ? `${m.birthYear}—${m.deathYear != null ? m.deathYear : "?"}` : ""}</em></button>`).join("")}</div></section>`).join("");
  const back = document.createElement("div");
  back.className = "tree-backdrop";
  back.innerHTML = `<div class="tree-shell"><div class="tree-top"><div><b>${en ? "Primordial Family Tree" : "上古纪元家族树"}</b><small>${en ? "A long image of the fading lines" : "将退去诸族的世系长图"}</small></div><button class="close" id="treeClose" aria-label="关闭家族树">×</button></div><div class="tree-scroll">${deep || `<p class="muted">${en ? "No lines remain." : "没有留下家族线。"}</p>`}</div><div class="tree-foot"><button class="btn" id="treeSave">${en ? "Save long image" : "保存长图"}</button><button class="btn primary" id="treeDone">${en ? "Back" : "回到残页"}</button></div></div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.querySelector("#treeClose").addEventListener("click", close);
  back.querySelector("#treeDone").addEventListener("click", close);
  back.querySelectorAll("[data-tree-member]").forEach((b) => b.addEventListener("click", () => {
    try { openRelicDetail("person", JSON.parse(b.dataset.treeMember), { stages: [], fams: [] }); } catch { /* ignore */ }
  }));
  back.querySelector("#treeSave").addEventListener("click", () => {
    const canvas = document.createElement("canvas");
    const w = 900, h = 220 + families.length * 210;
    canvas.width = w; canvas.height = h;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#15130e"; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = "#e2c88f"; ctx.font = "30px serif"; ctx.fillText(en ? "Primordial Family Tree" : "上古纪元家族树", 40, 60);
    ctx.fillStyle = "#9d8d70"; ctx.font = "15px serif"; ctx.fillText(en ? "Primordial · Genesis" : "上古·创世纪", 40, 90);
    let y = 140;
    for (const f of families) {
      ctx.fillStyle = "#e2c88f"; ctx.font = "20px serif"; ctx.fillText(f.name, 40, y);
      ctx.fillStyle = "#baa98d"; ctx.font = "13px serif"; ctx.fillText((f.members || []).map((m) => m.name).join("  "), 120, y);
      y += 210;
    }
    const a = document.createElement("a");
    a.download = "renjian-primordial-family-tree.png";
    a.href = canvas.toDataURL("image/png");
    a.click();
  });
}

function openRelicDetail(type, item, extra = {}) {
  if (!item) return;
  const en = state.lang === "en";
  const carrierLabel = { inscription: "铭刻", record: "结绳/簿册", rubbing: "拓片", oral: "口述", letter: "残简", contract: "契刻" };
  const stageName = type === "artifact" ? ((extra.stages || []).find((s) => s.code === item.stage)?.stage || item.stage || "待考") : "";
  const familyName = (extra.fams || []).find((f) => f.id === item.familyId)?.name || item.familyId || "";
  let title = item.title || item.name || item.stage || "上古遗存";
  let kicker = en ? "PRIMORDIAL FRAGMENT" : "上古遗存";
  let body = "";
  if (type === "artifact") {
    body = `<div class="rel-det-meta"><span>${escapeHtml(carrierLabel[item.carrier] || item.carrier || "残片")}</span><span>${escapeHtml(stageName)}</span><span>${escapeHtml(familyName)}</span>${item.residueCandidate ? `<span class="rel-residue">${en ? "residue candidate" : "残留候选"}</span>` : ""}</div>
      <p class="rel-det-full">${escapeHtml(item.body || "")}</p>
      <div class="rel-det-source">${en ? "Source" : "来源"}：${escapeHtml(item.source || "——")}</div>`;
  } else if (type === "stage") {
    kicker = en ? "PRIMORDIAL STAGE" : "上古阶段";
    title = item.stage || "待考";
    body = `<div class="rel-det-meta"><span>${escapeHtml(String(item.startYear || 0))}—${escapeHtml(String(item.endYear || 0))}</span><span>${escapeHtml(item.pressure || "")}</span>${item.deep ? `<span>${en ? "deep memory" : "深层记忆"}</span>` : ""}</div>
      <p class="rel-det-full">${escapeHtml(item.summary || "")}</p>`;
  } else if (type === "person") {
    kicker = en ? "PRIMORDIAL PERSON" : "上古人物";
    title = item.name || "无名";
    body = `<div class="rel-det-meta"><span>${escapeHtml(item.role || "")}</span><span>${escapeHtml(item.stage || "待考")}</span><span>${escapeHtml(String(item.birthYear ?? "?"))}—${escapeHtml(String(item.deathYear ?? "?"))}</span></div>
      <p class="rel-det-full">${escapeHtml(item.bio || (en ? "No further record." : "没有更多记载。"))}</p>`;
  } else if (type === "family") {
    kicker = en ? "PRIMORDIAL LINE" : "上古家族线";
    title = item.name || "无名家族";
    body = `<div class="rel-det-meta"><span>${escapeHtml(item.meta?.home || "")}</span><span>${escapeHtml(item.mainStage || "")}</span></div>
      <p class="rel-det-full">${escapeHtml(item.meta?.fate || "")}</p><div class="rel-det-members" id="relDetMembers"><span class="muted">${en ? "Reading members…" : "正在读取族人……"}</span></div>`;
  }
  const back = document.createElement("div");
  back.className = "relic-detail-backdrop";
  back.innerHTML = `<article class="relic-detail-card" role="dialog" aria-modal="true">
    <div class="rel-det-top"><div><div class="rel-det-kicker">${kicker}</div><h2>${escapeHtml(title)}</h2></div><button class="close" id="relDetClose" aria-label="关闭详情">×</button></div>
    <div class="rel-det-body">${body}</div>
    <div class="rel-det-foot"><button class="btn primary" id="relDetDone">${en ? "Close" : "合上"}</button></div>
  </article>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.querySelector("#relDetClose").addEventListener("click", close);
  back.querySelector("#relDetDone").addEventListener("click", close);
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  if (type === "family") {
    (async () => {
      try {
        const tree = await api("/v1/preheat/family-tree");
        const fam = (tree.families || []).find((f) => f.id === item.id);
        const box = back.querySelector("#relDetMembers");
        if (!box) return;
        box.innerHTML = (fam?.members || []).map((m) => `<button class="rel-det-member" type="button" data-person='${escapeHtml(JSON.stringify(m))}'><b>${escapeHtml(m.name)}</b><span>${escapeHtml(m.role || "")} · ${escapeHtml(m.stage || "待考")}</span></button>`).join("") || `<span class="muted">${en ? "No members." : "没有留下族人。"}</span>`;
        box.querySelectorAll("[data-person]").forEach((b) => b.addEventListener("click", () => {
          try { openRelicDetail("person", JSON.parse(b.dataset.person), { stages: [], fams: extra.fams }); } catch { /* ignore */ }
        }));
      } catch { /* ignore */ }
    })();
  }
}

function openRelicPanel(data) {
  const en = state.lang === "en";
  const layout = data.layout || "chronicle";
  const maxArts = layout === "oracle" ? 6 : layout === "lineage" ? 7 : 8;
  const arts = (data.artifacts || []).slice(0, maxArts);
  const stages = data.stages || [];
  const seenFams = new Set();
  const fams = (data.families || []).filter((f) => {
    if (!f.name || seenFams.has(f.name)) return false;
    seenFams.add(f.name); return true;
  });
  const carrierLabel = { inscription: "铭刻", record: "结绳/簿册", rubbing: "拓片", oral: "口述", letter: "残简", contract: "契刻" };
  const back = document.createElement("div");
  back.className = "relic-backdrop";
  back.innerHTML = `<div class="relic-shell" data-layout="${escapeHtml(layout)}" role="dialog" aria-modal="true">
    <div class="relic-top"><span class="relic-seal">上古</span><div><b>${en ? "Fragments of the Primordial Epoch" : "上古纪元残页"}</b><small>${en ? "Primordial · Genesis" : "上古·创世纪"}　·　${en ? "read once" : "只此一次"}</small></div><button class="close" id="relicClose" aria-label="关闭残页">×</button></div>
    <div class="relic-intro">${en ? "Before the new epoch, the old world leaves only fragments. Read them; then they are gone." : "新纪元开启之前，上古只留下这些残页。读完之后，它们不再出现。"}</div>
    ${data.personal ? `<div class="relic-personal"><span>${en ? "YOUR PRIMORDIAL MEMORY" : "属于你的上古记忆"}</span><b>${escapeHtml(data.personal.familyName)}</b><em>${escapeHtml(data.personal.artifactTitle)}</em>${data.personal.epithet ? `<small>${escapeHtml(data.personal.epithet)} · ${escapeHtml(data.personal.seal || "末")}</small>` : ""}${(data.personal.fragments || []).length ? `<div class="relic-fragments">${data.personal.fragments.map((x) => `<span>${escapeHtml(x.label)}：${escapeHtml(x.title)}</span>`).join("")}</div>` : ""}</div>` : ""}
    <div class="relic-stages">${stages.map((x, i) => `<button class="relic-stage" type="button" data-stage-index="${i}"><span>${escapeHtml(x.stage)}</span><i>第 ${escapeHtml(String(x.startYear || 0))}${x.startYear === x.endYear ? "" : "—" + escapeHtml(String(x.endYear || 0))} 纪</i></button>`).join("")}</div>
    <div class="relic-families">${fams.slice(0, 8).map((f, i) => `<button class="relic-family" type="button" data-family-index="${i}">${escapeHtml(f.name)}</button>`).join("")}</div>
    <div class="relic-grid">${arts.map((a, i) => `<article class="relic-card" data-artifact-index="${i}" tabindex="0" role="button">
      <div class="relic-card-top"><span>${String(i + 1).padStart(2, "0")}</span><em>${escapeHtml(carrierLabel[a.carrier] || "残片")}</em></div>
      <h3>${escapeHtml(a.title)}</h3>
      <p>${escapeHtml(a.body)}</p>
      <small>${escapeHtml(a.source || "")}</small>
      <span class="relic-card-more">${en ? "Read in full" : "细看"}</span>
    </article>`).join("")}</div>
    <div class="relic-foot"><span>${en ? "The new epoch begins after this." : "此后，新纪元开启。"}</span><button class="btn" id="relicTree">${en ? "Family tree" : "家族树长图"}</button><button class="btn primary" id="relicDone">${en ? "Enter the new epoch" : "入新纪元"}</button></div>
  </div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.querySelector("#relicClose").addEventListener("click", close);
  back.querySelector("#relicDone").addEventListener("click", () => { close(); $("#arrivalEnter")?.click(); });
  back.querySelector("#relicTree").addEventListener("click", () => openEpochTree());
  back.querySelectorAll("[data-artifact-index]").forEach((el) => el.addEventListener("click", () => {
    openRelicDetail("artifact", arts[Number(el.dataset.artifactIndex)], { stages, fams });
  }));
  back.querySelectorAll("[data-stage-index]").forEach((el) => el.addEventListener("click", () => {
    openRelicDetail("stage", stages[Number(el.dataset.stageIndex)], { arts, fams });
  }));
  back.querySelectorAll("[data-family-index]").forEach((el) => el.addEventListener("click", () => {
    openRelicDetail("family", fams[Number(el.dataset.familyIndex)], { arts, fams });
  }));
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
}

async function loadStageVerse() {
  try {
    const st = await api("/v1/stage");
    const verse = document.querySelector(".verse");
    const ov = $("#overlay");
    if (st && ov) {
      ov.dataset.era = st.eraTag || "pre_qin";
      ov.dataset.dynasty = st.dynasty || "";
    }
    if (verse && st && st.dynasty) verse.textContent = state.lang === "en"
      ? (st.clockLabelEn || "The Mortal World")
      : (st.dynasty + "·" + (st.stage || "待考") + "。");
    if (st && st.dynasty) {
      const clock = $("#clockLabel");
      if (clock) clock.textContent = state.lang === "en"
        ? (st.clockLabelEn || ((st.fourLayer?.dynastyEn || st.dynasty || "") + " · " + (st.fourLayer?.reignEn || st.yearLabel || "")))
        : (st.clockLabel || ((st.dynasty || "") + "·" + (st.yearLabel || st.stage || "待考")));
      const place = $("#placeLabel");
      if (place) place.textContent = state.lang === "en" ? "Before entering" : "入世之前";
    }
  } catch { /* ignore */ }
}

function showOverlay(hint, mode = "incarnate") {
  const ov = $("#overlay");
  ov.hidden = false;
  document.body.classList.add("overlay-open");
  state.mode = mode;
  state.gender = "";
  const strip = $("#heroStrip");
  if (strip) strip.hidden = true;
  const en = state.lang === "en";
  const verse = document.querySelector(".verse");
  if (verse) verse.textContent = mode === "rebirth" ? (en ? "The wheel turns. You return." : "轮转不息，你又将入世。") : (en ? "The Mortal World, Year 3 of King Cheng." : "周成王三年");
  $("#overlayHint").textContent = hint || (mode === "rebirth" ? t().rebirthHint : t().overlayHint);
  $("#startBtn").textContent = mode === "rebirth" ? t().rebirth : (state.token ? t().start : t().incarnate);
  $("#overlayTiny").textContent = t().overlayTiny;
  updateGenderUI();
  renderBirthAccount();
  if (mode === "rebirth") showRebirthFlow();
}

function showRebirthFlow() {
  const flow = $("#birthFlow");
  if (flow) {
    flow.hidden = false;
    requestAnimationFrame(() => flow.classList.add("revealed"));
  }
  // 重生只选此世性别；世界/朝代/户籍/邀请皆随上一世延续，无需重选。
  ["#worldSectionHead", "#realmChoice", "#privateDynastyWrap", "#dynastyWarning", ".premise-wrap", "#birthClaim"].forEach((sel) => {
    const el = document.querySelector(sel);
    if (el) el.hidden = true;
  });
  ["#genderChoice", "#genderHint"].forEach((sel) => {
    const el = document.querySelector(sel);
    if (el) el.hidden = false;
  });
}

function chooseGender(g) {
  if (g !== "male" && g !== "female") return;
  state.gender = g;
  updateGenderUI();
}

function hideOverlay() {
  $("#overlay").hidden = true;
  document.body.classList.remove("overlay-open");
  renderHeroSummary();
}

function gameModeOn() {
  return localStorage.getItem(STORAGE.gameMode) !== "read";
}

function applyGameMode() {
  const on = gameModeOn();
  state.gameMode = on;
  document.body.classList.toggle("game-mode", on);
  const bg = $("#gameModeBg");
  const sprite = $("#gameSprite");
  const hud = $("#gameHud");
  if (bg) bg.hidden = !on || !state.character;
  if (sprite) sprite.hidden = !on || !state.character;
  if (hud) hud.hidden = !on || !state.character;
  if (!on) {
    if (bg) bg.hidden = true;
    if (sprite) sprite.hidden = true;
    if (hud) hud.hidden = true;
  }
}

function characterAge(c, wc) {
  if (c.ageGy !== undefined && c.ageGy !== null) return Number(c.ageGy);
  if (c.birthGy !== undefined && wc && wc.gameYear !== undefined) {
    return Math.max(0, Number(wc.gameYear) - Number(c.birthGy) + Math.max(0, (Number(wc.month || 1) - 1) / 12));
  }
  return null;
}

function renderGameHud() {
  const c = state.character || {};
  const dead = c.lifeState === "dead" || c.lifeState === "sealed";
  const on = gameModeOn() && !!c.name && !dead;
  const hud = $("#gameHud");
  if (!hud) return;
  hud.hidden = !on;
  const bg = $("#gameModeBg");
  if (bg) bg.hidden = !on;
  const sprite = $("#gameSprite");
  if (sprite) sprite.hidden = !on;
  if (!on) return;
  const en = state.lang === "en";
  const age = characterAge(c, state.worldClock || {}) ?? 0;
  const stage = age < 16 ? "young" : (age >= 55 ? "elder" : "adult");
  const gender = c.gender === "female" ? "female" : "male";
  const small = `assets/generated/sprite_${stage}_${gender}.webp`;
  const card = `assets/generated/card_${stage}_${gender}.webp`;
  const hp = $("#gameHudPortrait"); if (hp) hp.src = small;
  const sp = $("#gameSprite"); if (sp) sp.src = small;
  if (sp) sp.dataset.card = card;
  const name = $("#gameHudName"); if (name) name.textContent = (en ? (c.nameEn || c.name) : c.name) || "";
  const meta = $("#gameHudMeta");
  if (meta) meta.textContent = `${c.gender === "female" ? (en ? "F" : "女") : (en ? "M" : "男")} · ${Math.round(age * 10) / 10}${en ? "yrs" : "岁"} · ${en ? "Life " + (c.incarnationIndex || 1) : "第" + (c.incarnationIndex || 1) + "世"}`;
  const placeText = state.currentPlace || $("#heroPlace")?.textContent || "";
  const place = $("#gameHudPlace");
  if (place) { place.textContent = placeText; place.hidden = !placeText; }
  const fat = Number(state.activity?.fatigue || 0);
  const spirit = Math.max(0, Math.min(100, 100 - fat));
  const bar = $("#gameHudFatigue");
  if (bar) bar.style.width = `${Math.max(4, Math.min(100, spirit))}%`;
  const ft = $("#gameHudFatigueText");
  if (ft) ft.textContent = en ? `spirit ${Math.round(spirit)}` : `精神 ${Math.round(spirit)}`;
  const clock = $("#gameHudClock");
  if (clock) {
    const wc = state.worldClock || {};
    const label = en ? (wc.displayEn || wc.display_en || wc.display) : (wc.display || wc.yearLabel);
    clock.textContent = label || ($("#clockLabel")?.textContent || "——");
  }
  renderTracker();
  renderStageHud();
}

function renderTracker() {
  const el = $("#goalTracker");
  if (!el) return;
  const pending = Array.isArray(state.pendingThreads) ? state.pendingThreads.map(String).filter(Boolean) : [];
  if (!pending.length) { el.hidden = true; return; }
  el.hidden = false;
  const text = $("#goalTrackerText");
  if (text) text.textContent = pending.slice(0, 3).join(" · ");
}

function stageHudVisible() {
  return document.body.classList.contains("game-mode") && document.body.classList.contains("world-stage-on") && !$("#sceneStage")?.hidden;
}

function renderStageHud() {
  const hud = $("#stageHud");
  if (!hud) return;
  const c = state.character || {};
  if (!c.name) { hud.hidden = true; return; }
  hud.hidden = false;
}

function stageFeedPush(text, kind = "info") {
  if (!stageHudVisible()) return false;
  const feed = $("#stageFeed");
  if (!feed || !text) return false;
  const el = document.createElement("span");
  el.className = `stage-feed-line ${kind}`;
  el.textContent = String(text).replace(/^[〔\[]+|[〕\]]+$/g, "").slice(0, 80);
  feed.prepend(el);
  if (kind === "result" || kind === "interact") {
    try { state.worldStage?.showEffects?.([{ label: String(text).replace(/^[〔\[]+|[〕\]]+$/g, "") }], {}); } catch { /* ignore */ }
  }
  while (feed.children.length > 3) feed.lastElementChild.remove();
  setTimeout(() => { el.classList.add("out"); setTimeout(() => el.remove(), 320); }, 4200);
  return true;
}

function bindStageHud() {
  document.getElementById("actionFab")?.addEventListener("click", () => { void openActionSheet(); });
  const fab = document.getElementById("navFab");
  fab?.addEventListener("click", () => {
    const bar = fab.closest(".bottombar");
    const open = !bar?.classList.contains("nav-open");
    bar?.classList.toggle("nav-open", open);
    fab.setAttribute("aria-expanded", open ? "true" : "false");
  });
  document.querySelectorAll("#tabs .tab").forEach((tab) => tab.addEventListener("click", () => fab?.closest(".bottombar")?.classList.remove("nav-open")));
  document.querySelectorAll("[data-quick]").forEach((btn) => btn.addEventListener("click", () => {
    fab?.closest(".bottombar")?.classList.remove("nav-open");
    const q = btn.dataset.quick;
    if (q === "life") void openLifeStory();
    else if (q === "codex") void openCodex();
    else if (q === "institutions") void openInstitutions();
    else if (q === "worldmap") document.querySelector('#tabs .tab[data-book="world"]')?.click();
  }));
}

function setGameMode(on) {
  localStorage.setItem(STORAGE.gameMode, on ? "game" : "read");
  applyGameMode();
  renderGameHud();
  if (on) { ensureWorldStage(); }
  else { stopWorldStage(); }
  if (state.character) setTimeout(() => scrollToBottom(false), 80);
}

function renderHeroSummary() {
  const el = $("#heroStrip");
  if (!el) return;
  const c = state.character || {};
  if (!c.name || c.lifeState === "dead" || c.lifeState === "sealed" || $("#overlay")?.hidden === false) { el.hidden = true; return; }
  const en = state.lang === "en";
  const wc = state.worldClock || {};
  // 服务端已按人生时钟推进 ageGy（童年/少年加速）；只有缺字段时才用世界钟兜底
  const age = characterAge(c, wc);
  const ageText = age === undefined || age === null ? "—" : (Math.round(age * 10) / 10).toString();
  const portraitAge = Number(age || 0);
  const portraitStage = portraitAge < 16 ? "young" : (portraitAge >= 55 ? "elder" : "adult");
  const portraitGender = c.gender === "female" ? "female" : "male";
  const portraitEl = $("#heroPortrait");
  if (portraitEl) {
    const src = `assets/generated/sprite_${portraitStage}_${portraitGender}.webp`;
    if (!portraitEl.src.endsWith(src)) portraitEl.src = src;
    portraitEl.dataset.large = `assets/generated/card_${portraitStage}_${portraitGender}.webp`;
    portraitEl.dataset.stage = portraitStage;
  }
  const largeEl = $("#portraitLarge");
  if (largeEl) largeEl.src = `assets/portraits/large_${portraitStage}_${portraitGender}.svg`;
  $("#heroName").textContent = `${en ? "I" : "我"} · ${(en ? (c.nameEn || c.name) : c.name) || (en ? "Unnamed" : "无名")}`;
  const life = c.incarnationIndex || wc.incarnation || 1;
  const sex = c.gender === "female" ? (en ? "F" : "女") : (c.gender === "male" ? (en ? "M" : "男") : "");
  $("#heroMeta").textContent = `${sex ? sex + " · " : ""}${ageText} ${en ? "yrs" : "岁"} · ${en ? "Life " + life : "第" + life + "世"}`;
  const place = state.currentPlace || (en ? "Zongzhou" : "宗周");
  $("#heroPlace").textContent = place;
  el.hidden = false;
}

function setGameBackground() {
  const img = $("#gameModeBgImg");
  if (!img) return;
  const terrain = state.localProfile && state.localProfile.terrain;
  const era = document.documentElement.dataset.era || "pre_qin";
  img.src = terrain ? `assets/generated/terrain_${terrain}.webp` : `assets/generated/scene_${era}.webp`;
}

function renderLocalProfile(profile) {
  state.localProfile = profile || null;
  const el = $("#localProfile");
  if (!el) return;
  if (!profile) { el.hidden = true; return; }
  const en = state.lang === "en";
  el.hidden = false;
  $("#localTerrain").textContent = en ? (profile.terrainEn || profile.terrain || "") : (profile.terrainZh || profile.terrain || "");
  const customs = Array.isArray(profile.customs) ? profile.customs.slice(0, 4) : [];
  $("#localCustoms").innerHTML = customs.map((c) => `<i>${escapeHtml(c)}</i>`).join("");
  document.body.dataset.terrain = profile.terrain || "";
  setGameBackground();
}

async function loadLocalProfile() {
  if (!state.token) return;
  try {
    const data = await api("/v1/world/map");
    const cur = data.current || data.region || null;
    if (cur) {
      renderLocalProfile(cur.profile || cur);
      if (cur.name) {
        state.currentPlace = cur.name;
        state.district = data.district || null;
        document.body.dataset.districtKind = (data.district && data.district.kind) || "";
        const place = $("#gameHudPlace");
        if (place) { place.textContent = cur.name; place.hidden = false; }
        refreshAmbientForDistrict();
        const chip = $("#localDistrict");
        if (chip) {
          chip.hidden = !(data.district && data.district.zh);
          chip.textContent = (data.district && data.district.zh) || "";
        }
        ensureWorldStage();
        refreshWorldStage();
      }
    }
  } catch { /* ignore */ }
}

function worldStagePreferred() {
  try {
    if (localStorage.getItem("renjian.worldStage") === "0") return false;
    if (navigator.connection && navigator.connection.saveData) return false;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return false;
    return true;
  } catch { return true; }
}

async function ensureWorldStage() {
  if (state.worldStage || !state.token || !worldStagePreferred()) return;
  if (!document.body.classList.contains("game-mode")) return;
  if (state.worldStageLoading) return;
  const canvas = document.getElementById("worldStageCanvas");
  if (!canvas) return;
  state.worldStageLoading = true;
  try {
    let stage = null;
    let backend = "webgl";
    if (webgpuPreferred()) {
      try {
        const wgpu = await import(`./world-stage-webgpu.js?v=${APP_VERSION}`);
        stage = await wgpu.startWorldStageWebGPU(canvas);
        if (stage) backend = "webgpu";
      } catch { stage = null; }
    }
    if (!stage) {
      const mod = await import(`./world-stage.js?v=${APP_VERSION}`);
      stage = mod.startWorldStage(canvas);
      backend = "webgl";
    }
    if (!stage) {
      // 真机 WebGL 不可用/低端降级时，不能让整个舞台和 HUD 消失；
      // 用 CSS 天穹/山脊保底，动作、对白、交互仍在同一全屏舞台内。
      backend = "css";
      stage = { setScene() {}, start() {}, stop() {}, dispose() {}, backend: "css", fallback: true };
    }
    state.worldStage = stage;
    try { window.__worldStage = stage; } catch { /* ignore */ }
    state.worldStageBackend = backend;
    document.body.dataset.stageBackend = backend;
    document.body.classList.add("world-stage-on");
    const frame = document.getElementById("sceneStage");
    if (frame) { frame.hidden = false; frame.inert = false; }
    refreshWorldStage();
    renderStageHud();
    if (state.drawer && stage.stop) { try { stage.stop(); } catch { /* ignore */ } }
    setTimeout(() => { try { refreshWorldStage(); } catch { /* ignore */ } }, 300);
  } catch { /* keep 2D background */ }
  finally { state.worldStageLoading = false; }
}

function webgpuPreferred() {
  try {
    if (localStorage.getItem("renjian.webgpu") !== "1") return false;
    if (!navigator.gpu) return false;
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return false;
    if (Number(navigator.deviceMemory || 8) <= 2 || Number(navigator.hardwareConcurrency || 4) <= 2) return false;
    return true;
  } catch { return false; }
}

const STAGE_MODES = ["compact", "expanded", "immersive"];
function stageMode() {
  try { const v = localStorage.getItem("renjian.stageMode"); return STAGE_MODES.includes(v) ? v : "compact"; } catch { return "compact"; }
}
function nextStageMode(mode) { return STAGE_MODES[(STAGE_MODES.indexOf(mode) + 1) % STAGE_MODES.length]; }

function applyStageMode() {
  const mode = stageMode();
  document.body.classList.toggle("stage-expanded", mode === "expanded" || mode === "immersive");
  document.body.classList.toggle("stage-immersive", mode === "immersive");
  const btn = document.getElementById("stageModeBtn");
  if (btn) btn.textContent = mode === "immersive" ? "字幕" : (mode === "expanded" ? "收起" : "展开");
  requestAnimationFrame(() => { try { window.dispatchEvent(new Event("resize")); } catch { /* ignore */ } });
}

function setStageMode(mode) {
  try { localStorage.setItem("renjian.stageMode", STAGE_MODES.includes(mode) ? mode : "compact"); } catch { /* ignore */ }
  applyStageMode();
}

function pulseStage() {
  const frame = document.getElementById("sceneStage");
  if (!frame || frame.hidden) return;
  frame.classList.remove("stage-pulse");
  void frame.offsetWidth;
  frame.classList.add("stage-pulse");
  setTimeout(() => frame.classList.remove("stage-pulse"), 900);
}

function bindStageControls() {
  document.getElementById("stageModeBtn")?.addEventListener("click", () => setStageMode(nextStageMode(stageMode())));
  document.getElementById("stageMapBtn")?.addEventListener("click", () => {
    const tab = document.querySelector('#tabs .tab[data-book="world"]');
    if (tab) tab.click();
  });
  document.getElementById("sceneStagePlace")?.addEventListener("click", () => {
    const tab = document.querySelector('#tabs .tab[data-book="world"]');
    if (tab) tab.click();
  });
  document.getElementById("sceneStageWeather")?.addEventListener("click", () => {
    const tab = document.querySelector('#tabs .tab[data-book="world"]');
    if (tab) tab.click();
  });
  document.getElementById("sceneStageActors")?.addEventListener("click", (e) => {
    const name = e.currentTarget?.dataset.actor || "";
    if (!name) return;
    const input = document.getElementById("input");
    if (input) { input.value = state.lang === "en" ? "Ask " + name : "问" + name; input.focus(); }
  });
  const canvas = document.getElementById("worldStageCanvas");
  canvas?.addEventListener("dblclick", () => setStageMode(nextStageMode(stageMode())));
  applyStageMode();
}

function refreshWorldStage() {
  if (!state.worldStage) return;
  try {
    const stage = state.stage || {};
    const terrain = stage.terrain || (state.localProfile && (state.localProfile.terrain || state.localProfile.terrainZh)) || "plain";
    const kind = stage.districtKind || (state.district && state.district.kind) || "";
    const clock = state.worldClock || state.world || {};
    const gs = Number(clock.gameSeconds ?? clock.game_seconds ?? 0);
    const hour = gs > 0 ? (gs % 86400) / 3600 : null;
    const computedNight = hour != null ? (hour < 6 || hour >= 18) : document.documentElement.dataset.theme === "night";
    const night = typeof stage.night === "boolean" ? stage.night : computedNight;
    const currentRegion = (state.worldData && state.worldData.current && state.worldData.current.regionId) || (state.stage && state.stage.regionId) || "";
    const scar = (state.worldData && state.worldData.scars || []).find((x) => x && x.regionId === currentRegion);
    const ev = (state.stage && state.stage.event) || (scar && scar.title) || (state.worldData && state.worldData.seasonEvent && state.worldData.seasonEvent.title) || "";
    const realtime = localStorage.getItem("renjian.realtimeStage") !== "0";
    state.worldStage.setScene({ terrain, districtKind: kind, night, hour, weather: (stage.weather || ""), season: (stage.season || ""), event: ev, props: realtime ? (stage.props || []) : [], focus: realtime ? (stage.focus || "") : "", actors: realtime ? (stage.actors || []) : [], regionId: stage.regionId || "", self: state.character ? { name: state.character.name || "", gender: state.character.gender || "", ageGy: Number(state.character.ageGy || 0) } : null });
    const place = document.getElementById("sceneStagePlace");
    if (place) place.textContent = (state.currentPlace || "") + (state.district && state.district.zh ? " · " + state.district.zh : "");
    const actorBtn = document.getElementById("sceneStageActors");
    if (actorBtn) {
      const actorNames = (stage.actors || []).filter((n) => n && n !== (state.character && state.character.name));
      actorBtn.hidden = !actorNames.length;
      actorBtn.textContent = actorNames.length ? (state.lang === "en" ? "Ask " + actorNames[0] : "问 " + actorNames[0]) : "";
      actorBtn.dataset.actor = actorNames[0] || "";
    }
    const weather = document.getElementById("sceneStageWeather");
    if (weather) {
      const w = (state.stage && state.stage.weather) || (state.world && (state.world.weather || state.world.weatherZh));
      const currentRegion = (state.worldData && state.worldData.current && state.worldData.current.regionId) || (state.stage && state.stage.regionId) || "";
      const scar = (state.worldData && state.worldData.scars || []).find((x) => x && x.regionId === currentRegion);
      const ev = (state.stage && state.stage.event) || (scar && scar.title) || (state.worldData && state.worldData.seasonEvent && state.worldData.seasonEvent.title) || "";
      weather.textContent = [ev, w ? String(w) : ""].filter(Boolean).join(" · ");
    }
  } catch (err) { try { window.__stageError = String((err && err.stack) || err); } catch { /* ignore */ } }
}

function stopWorldStage() {
  if (!state.worldStage) return;
  try { state.worldStage.dispose(); } catch { /* ignore */ }
  state.worldStage = null;
  state.worldStageBackend = "";
  delete document.body.dataset.stageBackend;
  document.body.classList.remove("world-stage-on");
  const frame = document.getElementById("sceneStage");
  if (frame) { frame.hidden = true; frame.inert = true; }
}

function applyEraTheme(eraTag) {
  const raw = String(eraTag || "").toLowerCase();
  const known = /^(pre_qin|han_wei|tang_song|ming_qing|modern)$/.test(raw) ? raw : "pre_qin";
  if (document.documentElement.dataset.era === known) return;
  document.documentElement.dataset.era = known;
  setGameBackground();
  const fig = document.querySelector("#sceneIllustration");
  const ill = fig && fig.querySelector("img");
  if (ill) {
    fig.classList.add("switching");
    ill.src = `assets/scenes/${known}.svg`;
    setTimeout(() => fig.classList.remove("switching"), 500);
  }
}

function openGreatDetail(eventId) {
  const en = state.lang === "en";
  const data = state.worldData || {};
  const ev = (data.great && ((data.great.events || []).concat(data.great.history || [])).find((x) => x.id === eventId)) || null;
  if (!ev) return;
  const back = document.createElement("div");
  back.className = "institution-backdrop";
  back.innerHTML = `<div class="institution-sheet" role="dialog" aria-modal="true"><div class="institution-head"><div><div class="institution-kicker">${en ? "GREAT EVENT" : "天 下 大 事"}</div><h2>${escapeHtml(ev.label || "")}</h2></div><button class="institution-close" id="greatDetailClose">✕</button></div>
  <p class="institution-sub">${escapeHtml(ev.phase || "")} · ${ev.fund} / ${ev.target} · ${escapeHtml(ev.effect || "")}</p>
  <div class="event-progress"><i style="width:${Math.round((Number(ev.progress) || 0) * 100)}%"></i></div>
  <div class="section-title">${en ? "Top contributors" : "出力者"}</div>
  ${(ev.topContributors || []).map((t) => `<div class="row"><span class="k">${escapeHtml(t.name || "")}</span><span class="v">${t.amount}</span></div>`).join("") || `<p class="muted">${en ? "No one yet." : "尚无人出力。"}</p>`}
  <div class="row"><span class="k">${en ? "You" : "你已出"}</span><span class="v">${ev.myContribution || 0}</span></div>
  <div class="actions"><button class="btn primary" id="greatDetailClose2">${en ? "Close" : "收起"}</button></div></div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.querySelector("#greatDetailClose").addEventListener("click", close);
  back.querySelector("#greatDetailClose2").addEventListener("click", close);
}

function openLocalHistoryDetail(index) {
  const en = state.lang === "en";
  const h = ((state.worldData && state.worldData.publicEvent && state.worldData.publicEvent.history) || [])[index];
  if (!h) return;
  const back = document.createElement("div");
  back.className = "institution-backdrop";
  back.innerHTML = `<div class="institution-sheet" role="dialog" aria-modal="true"><div class="institution-head"><div><div class="institution-kicker">${en ? "PAST LOCAL EVENT" : "已 了 地 方 事"}</div><h2>${escapeHtml(h.label || "")}</h2></div><button class="institution-close" id="localHistClose">✕</button></div>
  <p class="institution-sub">${h.fund} · ${h.contributors || 0} ${en ? "givers" : "人出力"}</p>
  <div class="section-title">${en ? "Top contributors" : "出力者"}</div>
  ${(h.topContributors || []).map((t) => `<div class="row"><span class="k">${escapeHtml(t.name || "")}</span><span class="v">${t.amount}</span></div>`).join("") || `<p class="muted">${en ? "No one." : "无记录。"}</p>`}
  <div class="actions"><button class="btn primary" id="localHistClose2">${en ? "Close" : "收起"}</button></div></div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.querySelector("#localHistClose").addEventListener("click", close);
  back.querySelector("#localHistClose2").addEventListener("click", close);
}

function openLocalEventDetail() {
  const en = state.lang === "en";
  const ev = (state.worldData && state.worldData.publicEvent) || null;
  if (!ev) return;
  const back = document.createElement("div");
  back.className = "institution-backdrop";
  back.innerHTML = `<div class="institution-sheet" role="dialog" aria-modal="true"><div class="institution-head"><div><div class="institution-kicker">${en ? "LOCAL EVENT" : "地 方 公 共 事 件"}</div><h2>${escapeHtml(ev.label || "")}</h2></div><button class="institution-close" id="localDetailClose">✕</button></div>
  <p class="institution-sub">${escapeHtml(ev.region || "")} · ${escapeHtml(ev.phase || "")} · ${ev.fund} / ${ev.target} · ${escapeHtml(ev.effect || "")}</p>
  <div class="event-progress"><i style="width:${Math.round((Number(ev.progress) || 0) * 100)}%"></i></div>
  <div class="section-title">${en ? "Top contributors" : "出力者"}</div>
  ${(ev.topContributors || []).map((t) => `<div class="row"><span class="k">${escapeHtml(t.name || "")}</span><span class="v">${t.amount}</span></div>`).join("") || `<p class="muted">${en ? "No one yet." : "尚无人出力。"}</p>`}
  <div class="row"><span class="k">${en ? "You" : "你已出"}</span><span class="v">${ev.myContribution || 0}</span></div>
  <div class="actions"><button class="btn primary" id="localDetailClose2">${en ? "Close" : "收起"}</button></div></div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.querySelector("#localDetailClose").addEventListener("click", close);
  back.querySelector("#localDetailClose2").addEventListener("click", close);
}

async function openMarriageCandidates() {
  const en = state.lang === "en";
  let data;
  try { data = await api("/v1/family/marriage_candidates"); } catch (err) {
    await uiDialog({ title: en ? "Marriage" : "议婚", message: err.message || (en ? "No candidates." : "暂时没有合适人家。"), confirmText: en ? "OK" : "知道了", cancelText: en ? "Close" : "关闭" });
    return;
  }
  const back = document.createElement("div");
  back.className = "institution-backdrop";
  const candidates = data.candidates || [];
  back.innerHTML = `<div class="institution-sheet marriage-sheet" role="dialog" aria-modal="true">
    <div class="institution-head"><div><div class="institution-kicker">${en ? "MATCHMAKER" : "媒 妁"}</div><h2>${en ? "Candidates" : "议婚"}</h2></div><button class="institution-close" id="marryClose">✕</button></div>
    <p class="institution-sub">${escapeHtml(data.echoNote || (en ? "The matchmaker brings a few names." : "媒人带来几家名帖；同姓、五服之内不会出现。"))}</p>
    <div class="marriage-list">${candidates.map((c) => `<div class="marriage-cand"><div><b>${escapeHtml(c.name)}</b><span>${c.ageGy}${en ? "y" : "岁"} · ${escapeHtml(c.hint || "")}</span></div><button class="btn primary" data-marry-cand="${escapeHtml(c.candidateId)}">${en ? "Propose" : "提亲"}</button></div>`).join("") || `<p class="muted">${en ? "No candidates now." : "暂无可议之人。"}</p>`}</div>
    <p class="muted">${en ? "Same surname and close kin are excluded. A match changes your household and your story." : "同姓不婚、五服之内不通婚；成婚会改变家户与往后故事。"}</p>
  </div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.querySelector("#marryClose").addEventListener("click", close);
  back.querySelectorAll("[data-marry-cand]").forEach((b) => b.addEventListener("click", async () => {
    b.disabled = true;
    try {
      const r = await api("/v1/family/marry", { method: "POST", body: JSON.stringify({ candidateId: b.dataset.marryCand, locale: state.lang }) });
      close();
      appendText(r.message || (en ? "You are wed." : "你成婚了。"));
      renderSociety();
    } catch (err) { b.disabled = false; appendText(`（${err.message || "无法成婚"}）`); }
  }));
}

async function openLifeStory() {
  const en = state.lang === "en";
  let data;
  try { data = await api("/v1/life/story"); } catch (err) { await uiDialog({ title: en ? "Life story" : "本世生平", message: err.message || (en ? "Could not read life story." : "生平读取失败。"), confirmText: en ? "OK" : "知道了", cancelText: en ? "Close" : "关闭" }); return; }
  const back = document.createElement("div");
  back.className = "institution-backdrop";
  const chapters = data.chapters || [];
  const turns = data.turningPoints || [];
  const unresolved = data.unresolved || {};
  const ml = data.mainline || {};
  back.innerHTML = `<div class="institution-sheet life-story-sheet" role="dialog" aria-modal="true">
    <div class="institution-head"><div><div class="institution-kicker">${en ? "A LIFE IN CHAPTERS" : "本 世 生 平"}</div><h2>${en ? "Life story" : "生平"}</h2></div><div class="life-story-actions"><button class="btn" id="lifeStoryRead">${en ? "Read aloud" : "朗读"}</button><button class="institution-close" id="lifeStoryClose" aria-label="关闭">✕</button></div></div>
    <p class="institution-sub">${escapeHtml(data.theme || (en ? "An ordinary life, told only from what happened." : "只从已经发生的事里，抽出这一生的线索。"))} ${data.ageGy ? ` · ${data.ageGy}${en ? " yrs" : "岁"} · ${escapeHtml(data.phase || "")}` : ""}</p>
    ${ml.title ? `<div class="life-mainline"><div class="life-mainline-head"><b>${escapeHtml(ml.title)}</b><span>${escapeHtml(en ? (ml.stage && ml.stage.en) || "" : (ml.stage && ml.stage.zh) || "")} · ${en ? "conflict" : "冲突"} ${ml.conflict || 0}/5</span></div><p>${escapeHtml(ml.stakes || "")}</p><div class="life-stage-track">${[0,1,2,3].map((i) => `<i class="${i <= (ml.step || 0) ? "on" : ""}"></i>`).join("")}</div><small>${escapeHtml(en ? (ml.stage && ml.stage.meaning) || "" : (ml.stage && ml.stage.meaning) || "")}${ml.nextHint ? ` · ${escapeHtml(ml.nextHint)}` : ""}</small>${ml.epilogue ? `<div class="life-mainline-outcomes"><b>${en ? "What remains" : "留下的余波"}</b>${escapeHtml(ml.epilogue)}</div>` : ""}${ml.step >= 3 ? `<div class="life-mainline-seal">${en ? "closed" : "已收束"}</div>` : ""}</div>` : ""}
    <div class="life-chapters">${chapters.map((c) => `<section class="life-chapter"><h3>${escapeHtml(en ? c.titleEn : c.titleZh)}</h3>${(c.beats || []).length ? (c.beats || []).map((b) => `<p><b>${b.age != null ? b.age + (en ? "y" : "岁") : ""}</b> ${escapeHtml(b.text)}</p>`).join("") : `<p class="muted">${en ? "No record yet." : "尚无记述。"}</p>`}</section>`).join("")}</div>
    ${(data.places || []).length ? `<div class="section-title">${en ? "Places of this life" : "本世行迹"}</div><div class="life-places">${(data.places || []).map((p) => `<span>${escapeHtml(p.label)}<i>${p.visits}</i></span>`).join("")}</div>
    <div class="world-map-toolbar"><button type="button" class="btn" id="life3dToggle">${en ? "3D journey" : "三维行迹"}</button><span>${en ? "A scroll of this life" : "这一生走过的路，展开成卷"}</span></div>
    <div class="world3d-host" id="life3dHost" style="height:340px" hidden></div>` : ""}
    <div class="section-title">${en ? "Turning points" : "关键转折"}</div>
    <div class="life-turns">${turns.length ? turns.map((t) => `<div class="life-turn"><span>${t.age != null ? t.age + (en ? "y" : "岁") : ""}</span><p>${escapeHtml(t.text)}</p></div>`).join("") : `<p class="muted">${en ? "No turning point yet." : "尚无转折。"}</p>`}</div>
    <div class="section-title">${en ? "Unfinished" : "未了之事"}</div>
    <div class="life-unresolved">${(unresolved.threads || []).map((t) => `<div class="life-thread"><b>${escapeHtml(t.title || "")}</b><span>${escapeHtml(t.stakes || "")} · ${t.step || 0}/3</span></div>`).join("")}${(unresolved.consequences || []).map((c) => `<div class="life-thread"><span>${escapeHtml(c.summary || "")}</span></div>`).join("")}${unresolved.debtBei ? `<div class="life-thread"><b>${en ? "Debt" : "欠款"}</b><span>${unresolved.debtBei} ${en ? "bei" : "贝"}</span></div>` : ""}${!(unresolved.threads || []).length && !(unresolved.consequences || []).length && !unresolved.debtBei ? `<p class="muted">${en ? "Nothing pressing." : "暂时没有压身的事。"}</p>` : ""}</div>
    <p class="muted">${en ? "Only happened facts are used; the story is assembled from events, choices, debts and unfinished threads." : "只使用已发生的事实；由事件、抉择、债务与未了线索拼成。"}</p>
  </div>`;
  document.body.appendChild(back);
  const life3dHost = back.querySelector("#life3dHost");
  const life3dToggle = back.querySelector("#life3dToggle");
  const disposeLife3d = () => {
    if (state.life3d) { try { state.life3d.dispose(); } catch { /* ignore */ } state.life3d = null; }
    if (life3dHost) life3dHost.hidden = true;
    if (life3dToggle) life3dToggle.textContent = en ? "3D journey" : "三维行迹";
  };
  life3dToggle?.addEventListener("click", async () => {
    if (state.life3d) { disposeLife3d(); return; }
    life3dToggle.disabled = true; life3dToggle.textContent = en ? "Loading…" : "加载中…";
    try {
      if (!life3dHost.clientHeight) life3dHost.style.height = window.innerWidth < 620 ? "300px" : "340px";
      const mod = await import(`./life3d.js?v=${APP_VERSION}`);
      life3dHost.hidden = false;
      state.life3d = mod.mountLife3D(life3dHost, data, { locale: state.lang });
      if (state.life3d) life3dHost.scrollIntoView({ block: "center", behavior: "smooth" });
      life3dToggle.textContent = state.life3d ? (en ? "Hide 3D journey" : "收起三维行迹") : (en ? "3D journey" : "三维行迹");
    } catch (err) { disposeLife3d(); appendText(`（${en ? "3D journey unavailable" : "三维行迹不可用"}：${err.message || ""}）`); life3dToggle.textContent = en ? "3D journey" : "三维行迹"; }
    finally { life3dToggle.disabled = false; }
  });
  const close = () => { disposeLife3d(); back.remove(); };
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.querySelector("#lifeStoryClose").addEventListener("click", close);
  back.querySelector("#lifeStoryRead")?.addEventListener("click", () => {
    const parts = [];
    if (data.theme) parts.push(data.theme);
    for (const c of chapters) for (const b of (c.beats || [])) parts.push(b.text);
    for (const t of turns) parts.push(t.text);
    try { stopTts(""); } catch { /* ignore */ }
    speakFallback((en ? "Life story. " : "本世生平。") + parts.join(en ? ". " : "。"));
  });
}

async function openCodex() {
  const en = state.lang === "en";
  if (state.codex3d) { try { state.codex3d.dispose(); } catch { /* ignore */ } state.codex3d = null; }
  let data;
  try { data = await api("/v1/codex"); } catch (err) { await uiDialog({ title: en ? "Local gazetteer" : "风物志", message: err.message || (en ? "Could not read the gazetteer." : "风物志读取失败。"), confirmText: en ? "OK" : "知道了", cancelText: en ? "Close" : "关闭" }); return; }
  const back = document.createElement("div");
  back.className = "institution-backdrop";
  const groups = data.modules || [];
  const all = groups.flatMap((g) => g.regions || []);
  back.innerHTML = `<div class="institution-sheet codex-sheet" role="dialog" aria-modal="true">
    <div class="institution-head"><div><div class="institution-kicker">${en ? "GAZETTEER" : "山 河 风 物"}</div><h2>${en ? "Local gazetteer" : "风物志"}</h2></div><button class="institution-close" id="codexClose" aria-label="关闭">✕</button></div>
    <p class="institution-sub">${en ? "Terrain, customs, products and sources of all regions." : "全部地域的地形、习俗、物产与史源。"}</p>
    <input class="codex-search" id="codexSearch" placeholder="${en ? "Search region or custom…" : "搜索地名或习俗…"}" />
    <div class="codex-groups" id="codexGroups">${groups.map((g) => `<section class="codex-group"><h3>${escapeHtml(g.module)}</h3>${(g.regions || []).map((r) => `<button type="button" class="codex-region" data-codex-region="${escapeHtml(r.regionId)}"><b>${escapeHtml(r.nameZh)}</b><span>${escapeHtml(r.terrainLabel)} · ${escapeHtml((r.customs || []).join(" · "))}</span>${r.specialty ? `<i>${escapeHtml(r.specialty)}</i>` : ""}</button>`).join("")}</section>`).join("")}</div>
    <div id="codexDetail" class="codex-detail" hidden></div>
  </div>`;
  document.body.appendChild(back);
  const close = () => { if (state.codex3d) { try { state.codex3d.dispose(); } catch { /* ignore */ } state.codex3d = null; } back.remove(); };
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.querySelector("#codexClose").addEventListener("click", close);
  const search = back.querySelector("#codexSearch");
  const groupsBox = back.querySelector("#codexGroups");
  const detail = back.querySelector("#codexDetail");
  search?.addEventListener("input", () => {
    const q = String(search.value || "").trim();
    const match = all.filter((r) => !q || [r.nameZh, r.terrainLabel, r.specialty, ...(r.customs || [])].join(" ").includes(q));
    groupsBox.innerHTML = match.length ? groups.map((g) => {
      const rows = (g.regions || []).filter((r) => match.includes(r));
      return rows.length ? `<section class="codex-group"><h3>${escapeHtml(g.module)}</h3>${rows.map((r) => `<button type="button" class="codex-region" data-codex-region="${escapeHtml(r.regionId)}"><b>${escapeHtml(r.nameZh)}</b><span>${escapeHtml(r.terrainLabel)} · ${escapeHtml((r.customs || []).join(" · "))}</span>${r.specialty ? `<i>${escapeHtml(r.specialty)}</i>` : ""}</button>`).join("")}</section>` : "";
    }).join("") : `<p class="muted">${en ? "No match." : "无匹配。"}</p>`;
  });
  back.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-codex-region]");
    if (!btn) return;
    const r = all.find((x) => x.regionId === btn.dataset.codexRegion);
    if (!r) return;
    detail.hidden = false;
    if (state.codex3d) { try { state.codex3d.dispose(); } catch { /* ignore */ } state.codex3d = null; }
    detail.innerHTML = `<div class="codex-detail-head"><b>${escapeHtml(r.nameZh)}</b><button class="btn" id="codexDetailClose">${en ? "Close" : "收起"}</button></div><p>${escapeHtml(r.terrainLabel)} · ${escapeHtml((r.customs || []).join(" · "))}</p><p class="muted">${escapeHtml(r.note || "")}</p><p class="muted">${en ? "Source" : "史源"}：${escapeHtml(r.source || "")}</p><p class="muted" id="codexDistrictNote">${en ? "Districts" : "城中区划"}：${r.districtCount || 0}</p><div class="world-map-toolbar"><button type="button" class="btn" id="codex3dToggle">${en ? "3D gazetteer" : "三维风物"}</button><span>${en ? "a diorama of terrain and city" : "把这一方山水，展开成一帧"}</span></div><div class="world3d-host" id="codex3dHost" style="height:300px" hidden></div><div class="codex-districts" id="codexDistricts"></div>`;
    const codex3dHost = detail.querySelector("#codex3dHost");
    const codex3dToggle = detail.querySelector("#codex3dToggle");
    codex3dToggle?.addEventListener("click", async () => {
      if (state.codex3d) { try { state.codex3d.dispose(); } catch { /* ignore */ } state.codex3d = null; codex3dHost.hidden = true; codex3dToggle.textContent = en ? "3D gazetteer" : "三维风物"; return; }
      codex3dToggle.disabled = true; codex3dToggle.textContent = en ? "Loading…" : "加载中…";
      try {
        const mod = await import(`./codex3d.js?v=${APP_VERSION}`);
        codex3dHost.hidden = false;
        state.codex3d = mod.mountCodex3D(codex3dHost, r, { locale: state.lang });
        codex3dToggle.textContent = state.codex3d ? (en ? "Hide 3D gazetteer" : "收起三维风物") : (en ? "3D gazetteer" : "三维风物");
      } catch { codex3dHost.hidden = true; codex3dToggle.textContent = en ? "3D gazetteer" : "三维风物"; }
      finally { codex3dToggle.disabled = false; }
    });
    detail.querySelector("#codexDetailClose")?.addEventListener("click", () => { if (state.codex3d) { try { state.codex3d.dispose(); } catch { /* ignore */ } state.codex3d = null; } detail.hidden = true; });
    api(`/v1/codex/${encodeURIComponent(r.regionId)}?locale=${state.lang}`).then((dd) => {
      const box = document.getElementById("codexDistricts");
      if (!box) return;
      box.innerHTML = (dd.districts || []).map((d) => `<span class="codex-district ${d.scope === "outer" ? "outer" : ""}">${districtIcon(d.kind)}${escapeHtml(d.name)}</span>`).join("");
    }).catch(() => {});
    detail.scrollIntoView({ block: "nearest", behavior: "smooth" });
  });
}

async function openInstitutions() {
  const en = state.lang === "en";
  let data;
  let econ = null;
  try {
    const [inst, eco] = await Promise.all([
      api("/v1/world/institutions"),
      api("/v1/world/economy").catch(() => null),
    ]);
    data = inst; econ = eco;
  } catch (err) { await uiDialog({ title: en ? "Institutions" : "制度", message: err.message || (en ? "Could not read institutions." : "制度读取失败。"), confirmText: en ? "OK" : "知道了", cancelText: en ? "Close" : "关闭" }); return; }
  const back = document.createElement("div");
  back.className = "institution-backdrop";
  const cats = data.categories || [];
  back.innerHTML = `<div class="institution-sheet" role="dialog" aria-modal="true">
    <div class="institution-head">
      <div><div class="institution-kicker">${escapeHtml(data.stage?.dynasty || "")}</div><h2>${en ? "Institutions" : "朝代制度"}</h2></div>
      <button class="institution-close" id="institutionClose" aria-label="关闭">✕</button>
    </div>
    <p class="institution-sub">${en ? "Fourteen dimensions of polity, military, economy and custom. Disputed points are marked." : "政体、官制、军制、经济、金融、法律、礼制、民风等十四类；有争议处标注。"}</p>
    ${econ && econ.known ? `<div class="institution-economy"><b>${en ? "Currency" : "通行"}</b><span>${escapeHtml(en ? (econ.currencyEn || econ.currency || "") : (econ.currency || ""))}</span><b>${en ? "Prices" : "物价"}</b><span>×${Number(econ.priceIndex || 1).toFixed(2)}</span><br/><b>${en ? "Credit" : "信用"}</b><span>${escapeHtml(en ? (econ.creditEn || econ.credit || "") : (econ.credit || ""))}</span><b>${en ? "Market" : "市场"}</b><span>${escapeHtml(en ? (econ.marketEn || econ.market || "") : (econ.market || ""))}</span></div>` : ""}
    <div class="institution-grid">${cats.map((c) => `<section class="institution-card"><h3>${escapeHtml(en ? c.en : c.zh)}</h3><p>${escapeHtml(c.text || "")}</p></section>`).join("")}</div>
    ${data.caveat ? `<p class="institution-caveat">${en ? "Caveat" : "史学说明"}：${escapeHtml(data.caveat)}</p>` : ""}
  </div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.querySelector("#institutionClose").addEventListener("click", close);
}

function openPortraitModal() {
  const modal = $("#portraitModal");
  if (!modal) return;
  const c = state.character || {};
  const en = state.lang === "en";
  const p = $("#heroPortrait");
  const large = $("#portraitLarge");
  if (large && p && p.dataset.large) large.src = p.dataset.large;
  $("#portraitModalName").textContent = (en ? (c.nameEn || c.name) : c.name) || (en ? "Unnamed" : "无名");
  $("#portraitModalMeta").textContent = en
    ? `${Math.round(Number(c.ageGy || 0) * 10) / 10} yrs · Life ${c.incarnationIndex || 1}`
    : `${Math.round(Number(c.ageGy || 0) * 10) / 10} 岁 · 第${c.incarnationIndex || 1}世`;
  $("#portraitModalPlace").textContent = state.currentPlace || $("#heroPlace")?.textContent || "";
  modal.hidden = false;
  document.body.classList.add("portrait-open");
}
function closePortraitModal() {
  const modal = $("#portraitModal");
  if (modal) modal.hidden = true;
  document.body.classList.remove("portrait-open");
}

async function refreshWorldBadge() {
  if (!state.token) return;
  const tab = document.querySelector('#tabs .tab[data-book="world"]');
  if (!tab) return;
  try {
    const [letters, invites] = await Promise.all([
      api("/v1/letters").catch(() => null),
      api("/v1/world/parties/invites").catch(() => null),
    ]);
    const unread = Number((letters && letters.unread) || 0);
    const pending = Number(((invites && invites.invites) || []).length);
    const prev = state.worldUnreadPrev;
    state.worldUnread = unread + pending;
    tab.classList.toggle("has-unread", state.worldUnread > 0);
    if (typeof prev === "number" && state.worldUnread > prev) {
      showWorldToast(state.lang === "en" ? "New letters; open the letter box." : "有新书信；去信匣看看。");
    }
    state.worldUnreadPrev = state.worldUnread;
  } catch { /* 离线不提示 */ }
}

function ensureWorldBadge() {
  if (!state.token) return;
  refreshWorldBadge();
  if (!state.worldBadgeTimer) state.worldBadgeTimer = setInterval(refreshWorldBadge, 60000);
}

function ensurePresenceHeartbeat() {
  if (!state.token) return;
  const beat = () => {
    if (!state.token) return;
    api("/v1/world/presence", { method: "POST", body: JSON.stringify({ activity: "在世" }) }).catch(() => {});
  };
  if (!state.presenceTimer) {
    beat();
    state.presenceTimer = setInterval(beat, 60000);
  }
}

async function refreshHero() {
  if (!state.token) return;
  try {
    const life = await api("/v1/life");
    if (life.character) state.character = { ...(state.character || {}), ...life.character };
    if (life.worldClock) updateClockFrom(life.worldClock);
    renderHeroSummary();
  } catch { /* ignore */ }
  await refreshSocial();
}

async function refreshSocial() {
  if (!state.token) return;
  try {
    state.social = await api("/v1/social/state");
  } catch { state.social = null; }
  applySocialUI();
  if (state.lastActions && state.lastActions.length) setChips(state.lastActions);
  if (state.social && state.social.stage === "infant" && !$("#scene").children.length) {
    appendBlocks([{
      body: [{
        text: state.lang === "en"
          ? "I am still in swaddling. There is only the ceiling and the firelight; my mother's voice is near."
          : "我尚在襁褓。眼前只有帐顶与火光，耳边是母亲的声音。",
        style: "prologue",
      }],
      continue_hint: false,
    }]);
  }
}

function applySocialUI() {
  const en = state.lang === "en";
  const caps = (state.social && state.social.capabilities) || {};
  const marketTab = document.querySelector('#tabs .tab[data-book="market"]');
  const canSocial = !!(caps.canSocialize || caps.canMeetNeighbors || caps.canMeetStrangers);
  if (marketTab) marketTab.hidden = !canSocial;
  if (!canSocial && state.drawer === "market") closeDrawer();
  const lock = $("#socialLock");
  if (lock) {
    const reason = (state.social && state.social.reasons && state.social.reasons.social) || (en ? "You are too young for this." : "年幼，尚不可如此。");
    if (!caps.canSpeak) {
      lock.hidden = false;
      lock.textContent = reason;
    } else {
      lock.hidden = true;
      lock.textContent = "";
    }
  }
  // 襁褓不能言语：只藏输入框与发送键，动作盘（✦）与册页（☰）仍须可用，否则婴儿无任何动作入口。
  const canSpeak = !!caps.canSpeak;
  const inputEl = $("#input");
  const sendBtn = document.querySelector(".composer .send");
  if (inputEl) inputEl.hidden = !canSpeak;
  if (sendBtn) sendBtn.hidden = !canSpeak;
  if (state.social && !canSocial && state.marketTab === "encounters") state.marketTab = "board";
}

function showClockPlaceholder() {
  $("#clockLabel").textContent = state.lang === "en" ? "— year — month — day" : "—— 年 ——月 ——日";
  $("#placeLabel").textContent = state.lang === "en" ? "Not yet in the world" : "尚未入世";
  $("#nextLabel").textContent = "";
}

function setOpeningThemeLabel(btn) {
  const en = state.lang === "en";
  const night = document.documentElement.dataset.theme === "night";
  btn.textContent = en ? (night ? "Night" : "Paper") : (night ? "夜" : "素");
  btn.setAttribute("aria-label", en
    ? (night ? "Switch to paper opening" : "Switch to night opening")
    : (night ? "切换浅色初始页" : "切换夜色初始页"));
}

function applyStaticI18n() {
  const en = state.lang === "en";
  document.documentElement.lang = en ? "en" : "zh-CN";
  const brand = document.querySelector(".brand");
  const brandText = brand?.querySelector(".brand-text");
  if (brandText) brandText.textContent = t().brand;
  else if (brand) brand.textContent = t().brand;
  $$("#tabs .tab").forEach((b) => {
    const label = t().books[b.dataset.book];
    const span = b.querySelector(".tab-label");
    if (span) { if (label) span.textContent = label; }
    else if (label) b.textContent = label;
  });
  const langBtn = $("#langBtn");
  if (langBtn) { langBtn.textContent = en ? "EN/中" : "中/EN"; langBtn.setAttribute("aria-label", en ? "Switch language" : "切换语言"); }
  const accountBtn = $("#accountBtn");
  if (accountBtn) { accountBtn.textContent = en ? "Account" : "账号"; accountBtn.setAttribute("aria-label", en ? "Account" : "账号"); }
  const themeBtn = $("#overlayThemeBtn");
  if (themeBtn) setOpeningThemeLabel(themeBtn);
  const loginBtn = $("#loginBtn");
  if (loginBtn) loginBtn.textContent = en ? "Sign in" : "已有账号？登录";
  const guideBtn = $("#guideBtn");
  if (guideBtn) guideBtn.textContent = en ? "Guide · All systems" : "初入人间 · 全攻略";
  const arrivalTitle = $("#arrivalTitle");
  if (arrivalTitle) arrivalTitle.textContent = en ? "Primordial · Genesis" : "上古·创世纪";
  const arrivalExplore = $("#arrivalExplore");
  if (arrivalExplore) arrivalExplore.textContent = en ? "Remember the epoch" : "追忆上古纪元";
  const arrivalEnter = $("#arrivalEnter");
  if (arrivalEnter) arrivalEnter.textContent = en ? "Enter" : "入世";
  const placeLabel = $("#placeLabel");
  if (placeLabel && (!state.worldClock || !state.worldClock.displayEn)) placeLabel.textContent = en ? "Before entering" : "入世之前";
  const input = $("#input");
  if (input) { input.placeholder = t().inputPlaceholder; input.setAttribute("aria-label", en ? "Enter command" : "输入命令"); }
  const hint = $("#newTextHint");
  if (hint) hint.textContent = t().newText;
  const close = $("#drawerClose");
  if (close) close.setAttribute("aria-label", en ? "Close" : "关闭");
  const verse = document.querySelector(".verse");
  if (verse) verse.textContent = en ? "The Mortal World, Year 3 of King Cheng." : "周成王三年";
  const oh = $("#overlayHint");
  if (oh) oh.textContent = t().overlayHint;
  const ot = $("#overlayTiny");
  if (ot) ot.textContent = t().overlayTiny;
  const start = $("#startBtn");
  if (start) start.textContent = state.mode === "rebirth" ? t().rebirth : (state.token ? t().start : t().incarnate);
  updateGenderUI();
}

function setupDynastyPicker() {
  const picker = $("#dynastyPicker");
  const trigger = $("#dynastyTrigger");
  const menu = $("#dynastyMenu");
  const select = $("#dynastySelect");
  const text = $("#dynastyTriggerText");
  if (!picker || !trigger || !menu || !select || picker.dataset.ready === "1") return;
  picker.dataset.ready = "1";
  const close = () => {
    picker.classList.remove("open");
    menu.hidden = true;
    trigger.setAttribute("aria-expanded", "false");
  };
  const sync = () => {
    const opt = select.options[select.selectedIndex];
    text.textContent = opt ? opt.textContent : "当前世界（默认）";
    [...menu.querySelectorAll(".dynasty-option")].forEach((b) => b.classList.toggle("selected", b.dataset.value === select.value));
  };
  for (const opt of Array.from(select.options)) {
    const btn = document.createElement("button");
    btn.type = "button"; btn.className = "dynasty-option"; btn.dataset.value = opt.value;
    btn.textContent = opt.textContent; btn.setAttribute("role", "option");
    btn.addEventListener("click", () => {
      select.value = opt.value;
      sync();
      select.dispatchEvent(new Event("change", { bubbles: true }));
      close();
      trigger.focus();
    });
    menu.appendChild(btn);
  }
  trigger.addEventListener("click", (ev) => {
    ev.stopPropagation();
    const open = menu.hidden;
    menu.hidden = !open;
    picker.classList.toggle("open", open);
    trigger.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) {
      sync();
      menu.querySelector(".dynasty-option.selected")?.scrollIntoView({ block: "nearest" });
    }
  });
  document.addEventListener("click", (ev) => { if (!picker.contains(ev.target)) close(); });
  picker.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") { close(); trigger.focus(); }
  });
  sync();
}

function updateDynastyWarning() {
  const warn = $("#dynastyWarning");
  if (!warn) return;
  warn.hidden = state.realm !== "private";
  const en = state.lang === "en";
  warn.textContent = en
    ? "The time-travel world is isolated: only players of the same dynasty can meet."
    : "穿越与共世互不相通：每一世的轮回只与同朝代玩家来往，不进入共世。";
}

async function incarnate() {
  const btn = $("#startBtn");
  btn.disabled = true;
  btn.textContent = "……";
  let pendingRecovery = "";
  try {
    if (state.birthOffer && !state.token) {
      const ru = ($("#regUsername")?.value || "").trim();
      const rp = $("#regPassword")?.value || "";
      if (!ru || !rp) {
        const regErr = $("#regError");
        if (regErr) { regErr.textContent = "认领待产的孩子需先注册账号（填账号与密码）。"; regErr.hidden = false; }
        btn.disabled = false; btn.textContent = t().incarnate; return;
      }
    }
    if (!state.token) {
      const ru = ($("#regUsername")?.value || "").trim();
      const rp = $("#regPassword")?.value || "";
      const rm = ($("#regMemory")?.value || "").trim();
      if (ru || rp) {
        const regErr = $("#regError");
        if (regErr) regErr.hidden = true;
        if (!ru || !rp) {
          if (regErr) { regErr.textContent = "账号与密码需同时填写；留空则游客降生。"; regErr.hidden = false; }
          btn.disabled = false; btn.textContent = t().incarnate; return;
        }
        if (ru.length < 6 || rp.length < 8) {
          if (regErr) { regErr.textContent = "账号至少 6 位，密码至少 8 位。"; regErr.hidden = false; }
          btn.disabled = false; btn.textContent = t().incarnate; return;
        }
        if (!/[A-Za-z]/.test(rp) || !/[0-9]/.test(rp)) {
          if (regErr) { regErr.textContent = "密码不能是纯数字或纯字母，需同时包含字母和数字。"; regErr.hidden = false; }
          btn.disabled = false; btn.textContent = t().incarnate; return;
        }
        const rc = ($("#regConfirm")?.value || "");
        if (rc !== rp) {
          if (regErr) { regErr.textContent = "两次密码不一致。"; regErr.hidden = false; }
          btn.disabled = false; btn.textContent = t().incarnate; return;
        }
        try {
          const reg = await api("/v1/auth/register", { method: "POST", body: JSON.stringify({
            username: ru, password: rp, memory_code: rm || undefined,
            email: ($("#regEmail")?.value || "").trim() || undefined,
            phone: ($("#regPhone")?.value || "").trim() || undefined,
            device: "phone", locale: state.lang,
          }) });
          state.token = reg.token;
          state.playerId = reg.playerId;
          localStorage.setItem(STORAGE.token, state.token);
          localStorage.setItem(STORAGE.player, state.playerId || "");
          pendingRecovery = reg.recoveryCode || "";
          renderAuthEntry();
          { const sb = $("#startBtn"); if (sb) sb.textContent = t().incarnate; }
        } catch (e) {
          if (regErr) { regErr.textContent = e.message || "注册失败"; regErr.hidden = false; }
          btn.disabled = false; btn.textContent = t().incarnate; return;
        }
      }
    }
    const claim = state.birthOffer;
    const data = await api("/v1/incarnate", {
      method: "POST",
      body: JSON.stringify({
        player_name: `客-${Math.floor(Math.random() * 9000 + 1000)}`,
        device: "phone",
        locale: state.lang,
        gender: claim ? undefined : (state.gender || undefined),
        premise: claim ? undefined : (state.premise || ((document.querySelector("#premiseInput")?.value || "").trim() || undefined)),
        firstDynasty: claim ? "current" : (state.realm === "private" ? (document.querySelector("#dynastySelect")?.value || "tang") : "current"),
        birthOfferCode: claim && claim.inviteCode ? claim.inviteCode : undefined,
        birthOfferId: claim && !claim.inviteCode ? claim.offerId : undefined,
      }),
    });
    const token = data.token || data.player?.token;
    const playerId = data.player_id || data.player?.id || data.player?.player_id;
    if (token) { state.token = token; localStorage.setItem(STORAGE.token, token); }
    if (playerId) { state.playerId = playerId; localStorage.setItem(STORAGE.player, playerId); }
    if (!token && state.playerId) {
      state.token = `dev-${state.playerId}`;
      localStorage.setItem(STORAGE.token, state.token);
    }
    state.character = data.character || data.player?.character || null;
    state.world = data.world || null;
    state.season = data.season || state.season || null;
    if (data.worldClock) state.worldClock = data.worldClock;
    if (!state.heroTimer) state.heroTimer = setInterval(refreshHero, 60000);
    hideOverlay();
    renderBootstrap(data);
    await refreshSocial();
    await refreshActivity();
    await loadActions();
    await refreshSocialFeed();
    if (data.identityNotice) appendBlocks([{ body: [{ text: data.identityNotice, style: "chronicle" }], continue_hint: false }]);
    const card = buildFateCard(data);
    appendBlocks([{ kind: "daily", body: [{ text: card, style: "chronicle" }], continue_hint: false }]);
    if (data.historicalProfile && data.historicalProfile.summary) {
      const hp = data.historicalProfile;
      const bits = [hp.summary, hp.appearance, hp.temperament, hp.speechStyle].filter(Boolean).join("　");
      appendBlocks([{ body: [{ text: (state.lang === "en" ? "[Historical figure] " : "〔史实人物〕") + bits, style: "chronicle" }], continue_hint: false }]);
    }
    appendBlocks([{
      body: [{
        text: state.lang === "en"
          ? "I have not opened my eyes yet. The world arrives first as sound: the stove, footsteps, wind at the door."
          : "我还没有睁眼。世间的声音先到了：灶火、脚步，风从门缝里过去。",
        style: "prologue",
      }],
      continue_hint: false,
    }]);
    await appendPrologueHook();
    await appendDailyHook();
    if (pendingRecovery) showRecoveryCode(pendingRecovery);
    setChips([{ label: t().start, command: "看" }]);
  } catch (err) {
    // 如果角色已经创建成功，辅助接口失败不能把“当下”清成离线提示。
    const alreadyBorn = !!state.character;
    hideOverlay();
    if (alreadyBorn) {
      appendBlocks([{ body: [{ text: offlineBirthText(), style: "chronicle" }] }]);
      appendBlocks([{ body: [{ text: state.lang === "en" ? "The life is born; some later details are still loading." : "此身已经降生；部分后情还在读取。", style: "sys" }] }]);
    } else if (!state.token) {
      showOverlay(state.lang === "en" ? "This session has ended. Use a recovery code, or begin a new life." : "此身与世间断了线。可用恢复码回到原账号，或重新降生。");
      maybeShowArrival();
    } else {
      renderOfflineSkeleton();
      appendBlocks([{ kind: "daily", body: [{ text: offlineBirthText(), style: "chronicle" }] }]);
    }
  } finally {
    btn.disabled = false;
    btn.textContent = t().incarnate;
  }
}

async function appendPrologueHook() {
  const en = state.lang === "en";
  try {
    const p = await api("/v1/prologue");
    if (!p || p.completed) return;
    const steps = (p.steps || []).map((x) => `${x.done ? "✓" : "○"} ${x.label}`).join("　");
    appendBlocks([{ body: [{ text: en ? `Prologue · first day: ${steps}` : `序卷 · 第一日：${steps}`, style: "chronicle" }], continue_hint: false }]);
  } catch { /* ignore */ }
}

async function appendDailyHook() {
  const en = state.lang === "en";
  try {
    const d = await api("/v1/daily");
    if (!d || !Array.isArray(d.tasks)) return;
    const lines = d.tasks.map((x) => `${x.done ? "✓" : "○"} ${x.label}`).join("　");
    appendBlocks([{
      body: [{
        text: en
          ? `Today: ${lines}. Small acts, not chores — finish them for standing and memory.`
          : `今日三事：${lines}。不是签到；做完了，留下名望与一段记忆。`,
        style: "chronicle",
      }],
      continue_hint: false,
    }]);
  } catch { /* ignore */ }
}

async function loadArtistAssets() {
  try {
    const resp = await fetch("assets/artist/manifest.json", { cache: "no-cache" });
    if (!resp.ok) return;
    const manifest = await resp.json();
    const a = (manifest && manifest.assets) || {};
    const root = document.documentElement;
    if (a.hudFrame) root.style.setProperty("--artist-hud-frame", `url("assets/artist/${a.hudFrame}")`);
    if (a.dialogueFrame) root.style.setProperty("--artist-dialogue-frame", `url("assets/artist/${a.dialogueFrame}")`);
    if (a.portraitFrame) root.style.setProperty("--artist-portrait-frame", `url("assets/artist/${a.portraitFrame}")`);
    state.artistAssets = Boolean(a.hudFrame || a.dialogueFrame || a.portraitFrame || (a.portraits && Object.keys(a.portraits).length));
    if (state.drawer === "settings") renderSettings();
  } catch { /* 无画师资产时保持程序化 fallback */ }
}

document.addEventListener("keydown", (ev) => {
  if (ev.key !== "Escape") return;
  const modals = Array.from(document.querySelectorAll(".institution-backdrop"));
  if (modals.length) {
    modals[modals.length - 1].remove();
    return;
  }
  if (state.drawer) closeDrawer();
});

function showWorldToast(text) {
  if (!text) return;
  let el = document.getElementById("worldToast");
  if (!el) {
    el = document.createElement("div");
    el.id = "worldToast";
    el.className = "world-toast";
    document.body.appendChild(el);
  }
  el.innerHTML = `<span>告</span><p>${escapeHtml(text)}</p>`;
  el.classList.add("show");
  clearTimeout(showWorldToast._t);
  showWorldToast._t = window.setTimeout(() => el.classList.remove("show"), 8000);
}

function appendDramaHook(drama) {
  const scene = $("#scene");
  if (!scene || !drama || !drama.question || !(drama.choices || []).length) return;
  if (scene.querySelector(`[data-contract-live="${drama.contractId}"]`)) return;
  const en = state.lang === "en";
  const card = document.createElement("section");
  card.className = "drama-live";
  card.dataset.contractLive = drama.contractId || "";
  card.innerHTML = `<div class="drama-live-head"><span class="drama-seal">${en ? "F" : "命"}</span><b>${en ? "A choice only you face" : "只属于你的抉择"}</b></div>
    <div class="drama-question">${escapeHtml(drama.question || "")}</div>
    <div class="drama-stakes">${escapeHtml(drama.stakes || "")}</div>
    <div class="actions">${(drama.choices || []).map((c) => `<button class="btn" data-live-choice="${escapeHtml(c.id)}" data-live-contract="${escapeHtml(drama.contractId)}" title="${escapeHtml(c.hint || "")}">${escapeHtml(c.label || "")}</button>`).join("")}</div>`;
  scene.appendChild(card);
  card.querySelectorAll("[data-live-choice]").forEach((btn) => btn.addEventListener("click", async () => {
    try {
      const r = await api("/v1/drama/choose", { method: "POST", body: JSON.stringify({ contractId: btn.dataset.liveContract, choiceId: btn.dataset.liveChoice }) });
      card.remove();
      if (r && r.stage) { state.stage = r.stage; try { refreshWorldStage(); pulseStage(); } catch { /* ignore */ } }
      appendBlocks([{ body: [
        { text: `${en ? "[Fate] " : "〔命途〕"}${r.message}`, style: "chronicle" },
        ...(r.hook ? [{ text: `${en ? "What follows: " : "余波："}${r.hook}`, style: "inner" }] : []),
      ], continue_hint: false }]);
      continueAfterDramaChoice();
    } catch (err) { appendText(`（${err.message || (en ? "Choice failed" : "选择失败")}）`); }
  }));
  if (isNearBottom()) scrollToBottom(false);
}

function continueAfterDramaChoice() {
  window.setTimeout(() => {
    if (!state.busy) continueStory();
  }, 1200);
}

function buildFateCard(data) {
  const c = data.character || data.player?.character || {};
  const en = state.lang === "en";
  const name = (en ? (c.nameEn || c.name) : c.name) || (en ? "Unnamed" : "无名");
  const gender = c.gender === "female" ? (en ? "female" : "女") : (en ? "male" : "男");
  const birth = c.birth_year_label || c.birth_year || (en ? "Year —" : "——");
  const place = c.birthplace || c.home || (en ? "Zongzhou" : "宗周");
  const family = c.family_desc || c.family || (en ? "a registered household" : "编户之家");
  const grace = c.is_first_life ? (en ? " First-life grace: no early death from hunger or illness before twelve." : "首世之护：十二岁前不因饥病早夭。") : "";
  return en
    ? `Fate Card　${name} | ${gender} | ${birth} | ${place} | ${family}.${grace} This fate cannot be rerolled.`
    : `天命卡　${name}｜${gender}｜${birth}｜${place}｜${family}。${grace}此命不可重掷。`;
}

function renderBootstrap(data) {
  applyEraTheme(
    data.eraTag
    || (data.season && data.season.eraTag)
    || (data.era && data.era.eraTag)
    || (data.world && data.world.eraTag)
    || (data.character && data.character.eraTag)
    || ""
  );
  ensurePresenceHeartbeat();
  ensureWorldBadge();
  state.economy = data.economy || state.economy || null;
  const w = data.world || {};
  const wc = data.worldClock || {};
  const en = state.lang === "en";
  // 顶栏必须用服务端世界钟，不得硬编码“成王三年”（否则会与场景/史册的孝王六年矛盾）
  const yearText = en ? (wc.yearLabelEn || wc.yearLabel || w.year_label_en) : (wc.yearLabel || w.year_label);
  const month = Number(wc.month || 0);
  const monthText = month ? (en ? "Month " + month : month + "月") : "";
  const clockText = [yearText, monthText].filter(Boolean).join(" · ")
    || (en ? "—" : "——");
  $("#clockLabel").textContent = clockText;
  if (wc && typeof updateClockFrom === "function") updateClockFrom(wc);
  const locName = w.location?.name || data.location?.name || w.place_label || data.character?.locationName
    || (data.character?.locationId === "li_feng" ? (en ? "Feng Hamlet, Haojing" : "宗周·丰邑") : "");
  $("#placeLabel").textContent = locName || (en ? "—" : "——");
  state.currentPlace = $("#placeLabel").textContent;
  if (data.stage) {
    const st = data.stage;
    const seasonBit = data.season && data.season.title ? ` · ${data.season.title}` : "";
    $("#nextLabel").textContent = (en ? "Stage" : "阶段") + " · " + (st.dynasty || "") + "·" + (st.stage || "") + seasonBit;
  }
  renderLocalProfile(data.location?.profile || null);
  renderHeroSummary();
  const c = data.character || {};
  if (c.name) {
    document.title = `${state.lang === "en" ? "Mortal World" : "人间"} · ${state.lang === "en" ? (c.nameEn || c.name) : c.name}`;
  }
  setChips(data.actions || data.quick_actions || []);
  if (data.scene?.blocks) appendBlocks(data.scene.blocks);
  if (c.name) void loadLocalProfile();
}

async function loadHomecoming() {
  try {
    const data = await api("/v1/homecoming");
    if (!data || !data.due) return;
    const scene = $("#scene");
    if (!scene || scene.querySelector(".homecoming-card")) return;
    const en = state.lang === "en";
    const lines = (data.lines || []).map((x) => `<div class="homecoming-line">${escapeHtml(x)}</div>`).join("");
    const card = document.createElement("section");
    card.className = "homecoming-card";
    card.innerHTML = `<div class="homecoming-head"><span class="homecoming-seal">${en ? "H" : "归"}</span><b>${escapeHtml(data.title || "")}</b><small>${escapeHtml(String(data.period || ""))}</small></div>
      <div class="homecoming-lines">${lines}</div>
      <div class="homecoming-hook">${escapeHtml(data.hook || "")}</div>
      <div class="actions homecoming-actions">
        <button class="btn primary" id="homecomingBack">${en ? "I am back" : "我回来了"}</button>
        ${data.hookAction ? `<button class="btn" id="homecomingHook">${en ? "See what awaits" : "看看等你的事"}</button>` : ""}
      </div>`;
    scene.insertBefore(card, scene.firstChild);
    $("#homecomingBack")?.addEventListener("click", () => card.remove());
    $("#homecomingHook")?.addEventListener("click", () => {
      if (data.hookAction === "letters") state.marketTab = "letters";
      if (data.hookAction === "market") state.marketTab = "proposals";
      openDrawer("market");
    });
  } catch { /* ignore */ }
}

async function loadSceneFallback() {
  try {
    const data = await api("/v1/scene/recent?limit=3");
    if (!data || !data.count) return;
    // 刷新后先把“当前这一场”正文接回来，而不是只显示前情摘要。
    const last = data.lastScene;
    if (last && Array.isArray(last.blocks) && last.blocks.length) {
      appendBlocks(last.blocks);
      const previous = {
        ...data,
        count: Math.max(0, Number(data.count || 0) - 1),
        scenes: (data.scenes || []).filter((s) => s.sceneId !== last.sceneId),
      };
      if (previous.scenes.length) renderPastSummary(previous);
      return;
    }
    renderPastSummary(data);
  } catch { /* ignore */ }
}

function formatCost(sec, en) {
  const s = Number(sec || 0);
  if (!s) return en ? "instant" : "片刻";
  if (s < 3600) return `${Math.max(1, Math.round(s / 60))}${en ? " min" : " 分"}`;
  if (s < 7200) return en ? "1 hour" : "一时辰";
  return `${Math.round(s / 3600)}${en ? " hours" : " 个时辰"}`;
}

function renderExhaustedNotice(a) {
  const notice = $("#exhaustedNotice");
  if (!notice) return;
  const en = state.lang === "en";
  const exhausted = !!a && (a.exhausted === true || Number(a.fatigue || 0) >= 99);
  notice.hidden = !exhausted;
  if (!exhausted) {
    state.exhaustedNotified = false;
    return;
  }
  notice.innerHTML = `<b>${en ? "Exhausted" : "力竭"}</b><span>${en ? "Your body can only rest now. Rest or sleep to recover." : "此身已到极限，动作盘只剩歇息。先歇一歇或睡一觉，别硬撑。"}</span><button class="btn primary" id="exhaustedRest">${en ? "Rest" : "歇息"}</button>`;
  const btn = $("#exhaustedRest");
  if (btn) btn.onclick = () => send(en ? "rest" : "歇息", "rest");
  if (!state.exhaustedNotified) {
    state.exhaustedNotified = true;
    appendBlocks([{ body: [{ text: en ? "（You are exhausted. Only rest or sleep is possible now.）" : "（你已力竭。此刻动作盘只剩歇息；先歇息或睡一觉。）", style: "system" }], continue_hint: false }]);
  }
}

function renderActivity(a) {
  const el = $("#activityStrip");
  if (!el || !a) return;
  el.hidden = false;
  const en = state.lang === "en";
  const fatigue = Number(a.fatigue || 0);
  const tired = fatigue >= 80 ? (en ? "weary" : "困倦") : fatigue >= 45 ? (en ? "tired" : "有些乏") : (en ? "clear-headed" : "精神尚可");
  el.textContent = `${en ? "This body" : "此身"} · ${a.label || ""} · ${tired}`;
  renderExhaustedNotice(a);
  renderGameHud();
}

async function refreshActivity() {
  if (!state.token) return;
  try { state.activity = await api("/v1/activity"); renderActivity(state.activity); } catch { /* ignore */ }
}

async function loadActions() {
  if (!state.token) return;
  try {
    state.actions = await api("/v1/actions");
    if (state.actions?.time) { state.activity = state.actions.time; renderActivity(state.activity); }
    const t = state.actions?.time || {};
    if (t.exhausted === true || Number(t.fatigue || 0) >= 99) {
      const restActions = (state.actions.groups || [])
        .flatMap((g) => g.actions || [])
        .filter((a) => a.available && ["rest", "sleep", "wait_dawn"].includes(a.id))
        .map((a) => ({ label: a.label, command: a.command }));
      if (restActions.length) setChips(restActions);
    }
  } catch { /* ignore */ }
}

async function refreshSocialFeed() {
  if (!state.token) return;
  try {
    const feed = await api("/v1/social/feed?limit=1");
    state.feedUnread = Number(feed.unread || 0);
    const tab = document.querySelector('#tabs .tab[data-book="market"]');
    if (tab) tab.classList.toggle("has-unread", state.feedUnread > 0);
  } catch { /* ignore */ }
}

async function openActionSheet() {
  const en = state.lang === "en";
  try { state.actions = await api("/v1/actions"); } catch { appendText(t().networkError); return; }
  const data = state.actions || {};
  const groups = data.groups || [];
  const sheet = document.createElement("div");
  sheet.className = "action-sheet-backdrop";
  const recommended = new Set(data.recommended || []);
  const html = groups.map((g) => `
    <div class="action-group">
      <div class="action-group-title">${escapeHtml(g.label)}</div>
      <div class="action-grid">
        ${(g.actions || []).map((a) => `<button class="action-btn ${recommended.has(a.id) ? "recommended" : ""}" data-action-id="${escapeHtml(a.id)}" data-command="${escapeHtml(a.command)}" ${a.available ? "" : "disabled"} title="${escapeHtml(a.reason || "")}">
          <b>${escapeHtml(a.label)}</b><small>${escapeHtml(formatCost(a.timeCost, en))}</small>${a.available ? "" : `<i>${escapeHtml(a.reason || "")}</i>`}
        </button>`).join("")}
      </div>
    </div>`).join("");
  sheet.innerHTML = `<div class="action-sheet" role="dialog" aria-label="${en ? "Actions" : "动作"}">
    <div class="action-sheet-head"><b>${en ? "What do you do?" : "此刻可做"}</b><span>${escapeHtml(data.time?.label || "")}</span><button class="close" id="actionSheetClose" aria-label="关闭动作面板">×</button></div>
    <div class="action-sheet-note">${escapeHtml(data.note || "")}</div>
    <div class="action-sheet-body">${html}</div>
  </div>`;
  document.body.appendChild(sheet);
  const close = () => sheet.remove();
  sheet.addEventListener("click", (e) => { if (e.target === sheet) close(); });
  $("#actionSheetClose")?.addEventListener("click", close);
  $$("[data-action-id]").forEach((b) => b.addEventListener("click", () => {
    if (b.disabled) return;
    close();
    send(b.dataset.command, b.dataset.actionId);
  }));
}

function renderPastSummary(data) {
  const scene = $("#scene");
  if (!scene) return;
  const en = state.lang === "en";
  const items = Array.isArray(data.scenes) ? data.scenes : [];
  const card = document.createElement("section");
  card.className = "past-summary";
  const total = Number(data.total || items.length);
  const title = en ? `Previously · ${total} scenes walked` : `前情 · 共 ${total} 场`;
  const rows = items.map((s) => `
    <div class="past-item">
      <div class="past-time">${en ? "Earlier" : "此前"} · ${escapeHtml(s.place || "")}</div>
      <div class="past-act">${escapeHtml(en ? "You: " : "你：")}${escapeHtml(s.command || "")}</div>
      <div class="past-excerpt">${escapeHtml(s.excerpt || "")}</div>
    </div>`).join("");
  card.innerHTML = `<div class="past-title"><span class="past-seal">${en ? "P" : "昔"}</span>${title}</div>${rows}
    <div class="past-resume">${en ? "Continue from where you stopped." : "从上次停下的地方，继续。"}</div>
    <div class="actions" style="margin-top:8px"><button class="btn past-open">${en ? "Open the full chronicle" : "查看完整史册"}</button></div>`;
  scene.appendChild(card);
  card.querySelector(".past-open")?.addEventListener("click", () => openDrawer("chronicle"));
}

// ---------------------------------------------------------------------------
// 渲染
// ---------------------------------------------------------------------------

function inferSpeakerPortrait(name) {
  const n = String(name || "");
  const female = /妫|母|妇|女|姑|姐|妹|娘|妃|后|氏|婆|嫂|婢|姊|媪|姬/.test(n);
  const elder = /老|翁|丈|父|祖|叟|妪|母|婆|太/.test(n);
  const young = /童|孩|儿|少年|少女|小/.test(n);
  const stage = young ? "young" : elder ? "elder" : "adult";
  return { stage, gender: female ? "female" : "male" };
}

function setDialogueSpeaker(name) {
  const plate = $("#dialogueSpeaker");
  const nm = $("#dialogueSpeakerName");
  const meta = $("#dialogueSpeakerMeta");
  const avatar = $("#dialogueSpeakerAvatar");
  if (!plate || !nm || !avatar) return;
  const speaker = String(name || "").trim();
  if (!speaker) {
    plate.hidden = true;
    avatar.hidden = true;
    return;
  }
  const c = state.character || {};
  const isSelf = speaker === c.name || speaker === c.nameEn || speaker === "你" || speaker === "我";
  let stage = "adult", gender = "male";
  if (isSelf) {
    const age = Number(c.ageGy || 0);
    stage = age < 16 ? "young" : age >= 55 ? "elder" : "adult";
    gender = c.gender === "female" ? "female" : "male";
  } else {
    const inferred = inferSpeakerPortrait(speaker);
    stage = inferred.stage; gender = inferred.gender;
  }
  avatar.src = `assets/portraits/${stage}_${gender}.svg`;
  avatar.hidden = false;
  plate.hidden = false;
  nm.textContent = isSelf ? (state.lang === "en" ? "You" : "你") : speaker;
  meta.textContent = isSelf ? (state.lang === "en" ? "self" : "此身") : (state.lang === "en" ? "speaking" : "对话");
}

function appendBlocks(blocks) {
  if (stageHudVisible() && state.lastStageSnippetScene !== String((blocks || []).find((b) => b && b.scene_id)?.scene_id || "")) {
    const firstBlock = (blocks || []).find((b) => b && b.scene_id && (b.body || []).length);
    if (firstBlock) {
      const txt = firstBlock.body.map((p) => (typeof p === "string" ? p : (p && p.text) || "")).find(Boolean) || "";
      if (txt) { state.lastStageSnippetScene = String(firstBlock.scene_id || ""); stageFeedPush(String(txt).replace(/\s+/g, " ").slice(0, 48), "scene"); }
    }
  }
  if (!state.busy && stageHudVisible()) {
    for (const b of blocks || []) {
      for (const p of b.body || []) {
        const txt = typeof p === "string" ? p : (p && p.text);
        if (txt && /^[〔\[](行囊|市集|命途|家谱|世相|天下|对话|关系)/.test(String(txt))) {
          stageFeedPush(String(txt), "interact");
          break;
        }
      }
    }
  }
  const scene = $("#scene");
  const frag = document.createDocumentFragment();
  for (const b of blocks) {
    const incomingSceneId = String(b.scene_id || "");
    if (incomingSceneId && incomingSceneId !== state.lastSceneId) {
      state.lastSceneId = incomingSceneId;
      state.lastSceneText = "";
      state.lastSceneNodes = [];
    }
    if (incomingSceneId) {
      const lines = [];
      for (const p of b.body || []) {
        const text = typeof p === "string" ? p : (p && p.text);
        const style = typeof p === "object" && p ? p.style : "body";
        if (text && style !== "action-echo") lines.push(String(text));
      }
      for (const d of b.dialogue || []) {
        if (d && (d.text || d.speaker)) lines.push(`${d.speaker || "某人"}：「${d.text || ""}」`);
      }
      if (b.inner) lines.push(String(b.inner));
      if (lines.length) {
        state.lastSceneText = (state.lastSceneText + "\n" + lines.join("\n")).trim().slice(-5000);
      }
    }
    const chunkSeq = Number(b.chunk_seq || 1);
    const isFirstChunk = chunkSeq <= 1;
    const meta = (b && b.meta) || {};
    const isLastChunk = meta.is_last !== false;
    if (isFirstChunk && (b.time_label || b.place_label)) {
      const head = document.createElement("p");
      head.className = "sys";
      head.textContent = [b.time_label, b.place_label].filter(Boolean).join(" · ");
      frag.appendChild(head);
    }
    const narrativeNodes = [];
    for (const p of b.body || []) {
      const el = renderParagraph(p);
      frag.appendChild(el);
      const style = typeof p === "object" && p ? (p.style || "body") : "body";
      if (incomingSceneId && style !== "action-echo") narrativeNodes.push(el);
    }
    for (const d of b.dialogue || []) {
      const el = renderDialogue(d);
      frag.appendChild(el);
      if (incomingSceneId) narrativeNodes.push(el);
      if (d && (d.speaker || d.text)) {
        state.lastDialogue = { speaker: d.speaker || "", text: d.text || "" };
        setDialogueSpeaker(d.speaker);
      }
    }
    if (b.inner) {
      const p = document.createElement("p");
      p.className = "inner";
      p.textContent = b.inner;
      frag.appendChild(p);
      if (incomingSceneId) narrativeNodes.push(p);
    }
    for (const el of narrativeNodes) el.dataset.ttsScene = incomingSceneId;
    if (incomingSceneId && narrativeNodes.length) state.lastSceneNodes.push(...narrativeNodes);
    for (const s of b.system || []) {
      const p = document.createElement("p");
      p.className = "sys";
      p.textContent = s;
      frag.appendChild(p);
    }
    // 天气不再单独占一行（避免多屏重复；在「当下」中查看）
    if (b.continue_hint !== false && isLastChunk) {
      const hint = document.createElement("button");
      hint.type = "button";
      hint.className = "continue-hint";
      hint.textContent = t().continueHint;
      hint.setAttribute("aria-label", state.lang === "en" ? "Continue the scene" : "继续这一场");
      hint.addEventListener("click", () => continueStory());
      frag.appendChild(hint);
    }
  }
  scene.appendChild(frag);
  if (isNearBottom()) scrollToBottom(false);
  else showNewTextHint();
  if (Array.isArray(blocks) && blocks.length && blocks[0].actions) setChips(blocks[0].actions);
}

const MECHANICAL_ECHO = /有一件未了的事仍压在心头：[^。！？…\n]*(?:[。！？…]|$)/g;
function cleanEchoInScene() {
  const scene = $("#scene");
  if (!scene) return;
  for (const el of Array.from(scene.querySelectorAll("p"))) {
    const before = el.textContent || "";
    const after = cleanEchoText(before);
    if (after !== before) {
      if (after) el.textContent = after;
      else el.remove();
    }
  }
}

function startEchoCleaner() {
  const scene = $("#scene");
  if (!scene || window.__echoCleaner) return;
  window.__echoCleaner = new MutationObserver(() => {
    for (const el of Array.from(scene.querySelectorAll("p"))) {
      const before = el.textContent || "";
      if (!before.includes("有一件未了的事仍压在心头")) continue;
      const after = cleanEchoText(before);
      if (after) el.textContent = after; else el.remove();
    }
  });
  window.__echoCleaner.observe(scene, { childList: true, subtree: true, characterData: true });
}

function cleanEchoText(text) {
  return String(text || "")
    .replace(MECHANICAL_ECHO, "")
    .replace(/(?:^|\s)(?:上)?：?秋·收：天下有事，你也被卷进了一点。?/g, "")
    .replace(/\s+/g, " ").trim();
}

function renderParagraph(p) {
  if (typeof p === "string") p = { text: p };
  const el = document.createElement("p");
  const style = p.style || "body";
  if (style === "inner") el.className = "inner";
  else if (style === "chronicle") el.className = "chronicle";
  else if (style === "letter") el.className = "letter";
  else if (style === "edict") el.className = "chronicle";
  else if (style === "dream") el.className = "inner";
  else if (style === "prologue") el.className = "prologue";
  else if (style === "action-echo") el.className = "action-echo";
  else el.className = "body";
  const raw = cleanEchoText(p.text || "");
  // 模型有时把说话人写成正文里的〔甲〕「“话”」动作；拆成真正的对白排版。
  const inline = raw.match(/^〔([^〕]{1,24})〕\s*[「“](.*?)[」”]\s*(.*)$/s);
  if (style === "body" && inline) {
    el.classList.add("dialogue", "inline-dialogue");
    const speaker = document.createElement("span");
    speaker.className = "speaker";
    speaker.textContent = `〔${inline[1]}〕`;
    el.appendChild(speaker);
    let spoken = cleanEchoText(inline[2]).replace(/^[“"]/, "").replace(/[”"]$/, "");
    el.appendChild(document.createTextNode(`「${spoken}」`));
    if (inline[3]) el.appendChild(document.createTextNode(` ${inline[3]}`));
    return el;
  }
  el.textContent = raw;
  if (style === "body" && raw.startsWith("「")) el.classList.add("dialogue");
  return el;
}

function renderDialogue(d) {
  const el = document.createElement("p");
  el.className = "dialogue";
  const name = document.createElement("span");
  name.className = "speaker";
  name.textContent = `〔${d.speaker || "某人"}〕`;
  name.dataset.name = d.speaker || "某人";
  el.appendChild(name);
  const spoken = cleanEchoText(d.text || "");
  if (spoken) {
    // 模型有时已自带引号/动作，避免再包一层变成「「“话”」动作」。
    const alreadyQuoted = /^[「“"]/.test(spoken);
    el.appendChild(document.createTextNode(alreadyQuoted ? spoken : `「${spoken}」`));
  }
  bindLongPress(name);
  return el;
}

function setChips(actions) {
  state.lastActions = Array.isArray(actions) ? actions.slice() : [];
  const box = $("#chips");
  box.innerHTML = "";
  const en = state.lang === "en";
  const labels = { "看": "Look", "问": "Ask", "走": "Go", "等": "Wait", "说": "Speak", "做": "Do", "歇": "Rest" };
  const caps = (state.social && state.social.capabilities) || {};
  const list = (actions || []).filter((a) => {
    const raw = String(a.command || a.label || "");
    if (!caps.canSpeak && /问|说|搭话|喊|叫|提亲|媒|议婚/.test(raw)) return false;
    if (!caps.canWalkAlone && /走|去|行|跑/.test(raw)) return false;
    if (!caps.canMeetStrangers && /搭话/.test(raw)) return false;
    if (!caps.canMarry && /提亲|议婚|嫁|娶|媒/.test(raw)) return false;
    return true;
  }).slice(0, 8);
  if (!list.length) list.push({ label: "看", command: "看" }, { label: "等", command: "等" });
  for (const a of list) {
    const b = document.createElement("button");
    b.className = "chip";
    b.type = "button";
    const raw = String(a.label || a.command || "……");
    b.textContent = en ? (labels[raw] || raw) : raw;
    b.addEventListener("click", () => send(a.command || a.label || ""));
    box.appendChild(b);
  }
  const more = document.createElement("button");
  more.className = "chip chip-more";
  more.type = "button";
  more.textContent = "⋯";
  more.setAttribute("aria-label", en ? "More actions" : "更多动作");
  more.addEventListener("click", openActionSheet);
  box.appendChild(more);
  state.lastActions = list;
}

function appendText(text, style = "sys") {
  appendBlocks([{ body: [{ text, style }], continue_hint: false }]);
}

function scrollToBottom(smooth) {
  if (document.body.classList.contains("game-mode")) {
    const panel = $("#scene");
    if (panel) panel.scrollTo({ top: panel.scrollHeight, behavior: smooth ? "smooth" : "auto" });
    hideNewTextHint();
    return;
  }
  const el = $("#scroller");
  el.scrollTo({ top: el.scrollHeight, behavior: smooth ? "smooth" : "auto" });
  hideNewTextHint();
}

function isNearBottom() {
  const el = document.body.classList.contains("game-mode") ? $("#scene") : $("#scroller");
  return !el || el.scrollHeight - el.scrollTop - el.clientHeight < 120;
}

function showNewTextHint() { $("#newTextHint").hidden = false; }
function hideNewTextHint() { $("#newTextHint").hidden = true; }

// ---------------------------------------------------------------------------
// 命令
// ---------------------------------------------------------------------------

function continueStory() {
  if (state.busy) return;
  // 继续不是动作：不扣时辰、不结算动作后果，只让叙事接着上一场往下走。
  send(state.lang === "en" ? "continue" : "继续");
}

function uiDialog({ title = "", message = "", input = false, defaultValue = "", confirmText = "", cancelText = "", danger = false } = {}) {
  const en = state.lang === "en";
  return new Promise((resolve) => {
    const back = document.createElement("div");
    back.className = "ui-modal-backdrop";
    back.innerHTML = `<div class="ui-modal" role="dialog" aria-modal="true">
      <div class="ui-modal-title">${escapeHtml(title || (en ? "Confirm" : "请确认"))}</div>
      <div class="ui-modal-message">${escapeHtml(message || "")}</div>
      ${input ? `<input class="ui-modal-input" id="uiModalInput" value="${escapeHtml(defaultValue)}" />` : ""}
      <div class="ui-modal-actions">
        <button class="btn" data-modal-cancel>${escapeHtml(cancelText || (en ? "Cancel" : "取消"))}</button>
        <button class="btn ${danger ? "" : "primary"}" data-modal-ok>${escapeHtml(confirmText || (en ? "Confirm" : "确定"))}</button>
      </div>
    </div>`;
    const finish = (value) => { back.remove(); document.removeEventListener("keydown", onKey); resolve(value); };
    const ok = () => finish(input ? (back.querySelector("#uiModalInput")?.value ?? "") : true);
    const cancel = () => finish(input ? null : false);
    const onKey = (e) => {
      if (e.key === "Escape") { e.preventDefault(); cancel(); }
      if (e.key === "Enter" && document.activeElement?.id === "uiModalInput") { e.preventDefault(); ok(); }
    };
    back.querySelector("[data-modal-cancel]")?.addEventListener("click", cancel);
    back.querySelector("[data-modal-ok]")?.addEventListener("click", ok);
    back.addEventListener("click", (e) => { if (e.target === back) cancel(); });
    document.addEventListener("keydown", onKey);
    document.body.appendChild(back);
    setTimeout(() => (back.querySelector("#uiModalInput") || back.querySelector("[data-modal-ok]"))?.focus(), 30);
  });
}

function uiConfirm(message, options = {}) {
  return uiDialog({ ...options, message, input: false });
}

function uiPrompt(message, defaultValue = "", options = {}) {
  return uiDialog({ ...options, message, defaultValue, input: true });
}

function showSessionExpired() {
  if (state.sessionExpiredShown) return;
  state.sessionExpiredShown = true;
  state.character = null;
  state.social = null;
  showOverlay(state.lang === "en"
    ? "This session has ended. Use a recovery code to return, or begin a new life."
    : "此身与世间断了线。可用恢复码回到原账号，或重新降生。");
  renderAuthEntry();
  maybeShowArrival();
  loadStageVerse();
}

async function maybeUpgradeAuth() {
  // 过渡：把可猜测的 dev-<playerId> 换成服务端随机 session；旧 token 仍由服务端过渡期兼容。
  if (!state.token || !state.token.startsWith("dev-")) return;
  try {
    const r = await api("/v1/auth/upgrade", { method: "POST" });
    if (r && r.token) {
      state.token = r.token;
      localStorage.setItem(STORAGE.token, r.token);
    }
  } catch { /* 保留旧 token，避免升级失败导致进不了游戏 */ }
}

function track(name, props = {}) {
  if (!state.token) return;
  api("/v1/analytics/event", { method: "POST", body: JSON.stringify({ name, props }) }).catch(() => {});
}

async function recoverLatestScene() {
  // 网络断在 done 之前时，服务端往往已经落库；从存档接上，不把失败甩给玩家。
  try {
    const recent = await api("/v1/scene/recent?limit=1");
    const last = recent && recent.lastScene;
    if (last && last.sceneId && last.sceneId !== state.lastSceneId && Array.isArray(last.blocks) && last.blocks.length) {
      state.lastSceneId = last.sceneId;
      appendBlocks(last.blocks);
      return true;
    }
  } catch { /* ignore */ }
  return false;
}

function sanitizeStreamDraft(raw) {
  let out = String(raw || "");
  out = out.replace(/\[SPEAK:([^\]]{1,24})\]/g, "〔$1〕");
  const cut = out.lastIndexOf("[SPEAK:");
  if (cut >= 0) out = out.slice(0, cut);
  return out;
}

async function send(text, actionId = null) {
  if (state.traveling) return;
  text = (text || "").trim();
  if (text === "__rebirth__") { rebirthLife(); return; }
  if (text === "__lives__") { openDrawer("lives"); return; }
  if (!text) return;
  if (state.busy) {
    // 若上一次落笔已明显超时，允许玩家再按一次发送强制恢复；不在 30 秒内重复发同一动作。
    if (!state.busySince || Date.now() - state.busySince < 30000) return;
    state.busy = false;
    state.busySince = 0;
    document.querySelectorAll(".provisional").forEach((el) => el.remove());
  }
  state.busy = true;
  state.busySince = Date.now();
  $("#input").value = "";
  const echoMap = { "看": "Look", "问": "Ask", "走": "Go", "等": "Wait", "说": "Speak", "继续": "Continue", "continue": "Continue" };
  const echo = state.lang === "en" ? (echoMap[text] || text) : text;
  appendBlocks([{ body: [{ text: `› ${echo}`, style: "action-echo" }], continue_hint: false }]);
  scrollToBottom(false);
  // 先占位「落笔中」，首段增量到达即替换；最终 message 块到达时移除草稿
  const scene = $("#scene");
  const live = document.createElement("p");
  live.className = "body provisional";
  live.textContent = "（落笔…）";
  scene.appendChild(live);
  let gotDelta = false;
  let draftRaw = "";
  let lastStageDraftFeed = 0;
  const reuse = state.pendingCommand && state.pendingCommand.text === text && (state.pendingCommand.actionId || null) === (actionId || null);
  const cid = (reuse && state.pendingCommand.cid) || (crypto.randomUUID ? crypto.randomUUID() : `cmd-${Date.now()}-${Math.random()}`);
  state.pendingCommand = { text, actionId, cid };
  const body = { text, actionId: actionId || undefined, locale: state.lang, viewport_width: window.innerWidth, clientCommandId: cid };
  let completed = false;
  for (let attempt = 0; attempt < 3 && !completed; attempt++) {
    try {
      await streamCommand(
        "/v1/command",
        body,
        (block) => {
          if (live.isConnected) live.remove();
          appendBlocks([normalizeBlock(block)]);
        },
        (meta) => {
          if (live.isConnected) live.remove();
          completed = true;
          state.busy = false;
          state.busySince = 0;
          state.pendingCommand = null;
          if (meta && meta.sceneId) state.lastSceneId = meta.sceneId;
          renderActionEffects(meta && meta.effects, meta && meta.natural);
          track("scene_done", { actionId: meta && meta.actionId, continue: !!(meta && meta.continue) });
          if (meta && meta.activity) { state.activity = meta.activity; renderActivity(meta.activity); }
          if (meta && meta.pendingThreads !== undefined) { state.pendingThreads = meta.pendingThreads; renderTracker(); }
          if (meta && meta.timelineLabel) $("#clockLabel").textContent = meta.timelineLabel;
          if (meta && meta.worldClock) updateClockFrom(meta.worldClock);
          if (meta && meta.drama) appendDramaHook(meta.drama);
          if (meta && meta.stage) {
            state.stage = meta.stage; refreshWorldStage(); pulseStage();
            if (state.lastDialogue && state.lastDialogue.text) {
              try { state.worldStage?.speak?.(state.lastDialogue.speaker, state.lastDialogue.text); } catch { /* ignore */ }
              state.lastDialogue = null;
            } else {
              setDialogueSpeaker(null);
            }
          }
          if (meta && meta.story && meta.story.title) {
            const st = meta.story;
            if (state.lastMainlineStep == null) state.lastMainlineStep = Number(st.step || 0);
            else if (Number(st.step || 0) > state.lastMainlineStep) {
              state.lastMainlineStep = Number(st.step || 0);
              appendBlocks([{ body: [
                { text: `〔主线·${st.stage && st.stage.zh ? st.stage.zh : ""}〕${st.title}${st.nextHint ? "　" + st.nextHint : ""}`, style: "chronicle" },
              ], continue_hint: false }]);
            }
          }
        },
        (delta) => {
          if (state.lang === "en" && /[\u4e00-\u9fff]/.test(delta)) return;
          draftRaw += delta;
          if (!gotDelta) { gotDelta = true; live.textContent = ""; }
          live.textContent = sanitizeStreamDraft(draftRaw);
          const nowFeed = Date.now();
          if (nowFeed - lastStageDraftFeed > 1200) {
            lastStageDraftFeed = nowFeed;
            stageFeedPush(sanitizeStreamDraft(draftRaw).slice(-56).replace(/\s+/g, " "), "scene");
          }
          if (isNearBottom()) scrollToBottom(false); else showNewTextHint();
        }
      );
    } catch {
      // 同一 clientCommandId 重试：若服务端已写完，会直接回放同一场，不会重复动作。
      if (live.isConnected) live.remove();
      if (await recoverLatestScene()) { completed = true; state.pendingCommand = null; break; }
      await new Promise((r) => setTimeout(r, 500 * (attempt + 1)));
    }
  }
  if (!completed) {
    // 不把“连接断了”说成世界失败；解锁输入并允许重新落笔。
    state.pendingCommand = null;
    if (live.isConnected) live.remove();
    appendBlocks([{ body: [{ text: "（这一笔没有写完。停一停，再落笔即可。）", style: "system" }], continue_hint: false }]);
    track("command_unfinished", {});
  }
  if (live.isConnected) live.remove();
  state.busy = false;
  state.busySince = 0;
  await refreshActivity();
  await loadActions();
}

function renderActionEffects(effects, natural) {
  const en = state.lang === "en";
  const hasEffects = !!(effects && effects.length);
  const nat = natural || {};
  try { if (state.worldStage?.showEffects) state.worldStage.showEffects(effects || [], nat); } catch { /* ignore */ }
  if (stageHudVisible()) {
    const lines = [];
    if (nat.actionId || nat.matchedActionId) lines.push(`${en ? "Heard as" : "听懂为"} ${nat.actionLabel || nat.matchedAlias || ""}`);
    for (const e of effects || []) lines.push(String(e.label || ""));
    for (const line of lines.slice(0, 3)) stageFeedPush(line, "result");
    if (lines.length) return;
  }
  const interpreted = !!(nat.actionId || nat.matchedActionId);
  if (!hasEffects && !interpreted) return;
  const row = document.createElement("div");
  row.className = "action-effect-row";
  const lead = interpreted
    ? (nat.actionId ? (en ? "Heard as" : "听懂为") : (en ? "Not possible now" : "此刻不可"))
    : (en ? "Result" : "结果");
  const head = interpreted
    ? `<em class="heard">${escapeHtml(nat.actionLabel || nat.matchedAlias || "")}</em>`
    : "";
  row.innerHTML = `<span>${lead}</span>${head}` + (effects || []).map((e) => `<em>${escapeHtml(e.label || "")}</em>`).join("");
  const feed = $("#scene");
  if (feed) { feed.appendChild(row); scrollToBottom(false); }
}

function normalizeBlock(b) {
  if (!b || typeof b !== "object") return { body: [{ text: String(b) }] };
  if (!b.body && !b.dialogue && b.text) return { body: [{ text: b.text }] };
  if (b.actions && !Array.isArray(b.actions)) b.actions = [];
  return b;
}

// ---------------------------------------------------------------------------
// 六本册子 / 市井 / 设定
// ---------------------------------------------------------------------------

function openDrawer(book) {
  if (state.worldStage && state.worldStage.stop) { try { state.worldStage.stop(); } catch { /* ignore */ } }
  state.drawer = book;
  $("#drawerTitle").textContent = (t().books[book] || book);
  $("#backdrop").hidden = false;
  $("#drawer").hidden = false;
  $("#drawerBody").innerHTML = "";
  $$("#tabs .tab").forEach((b) => b.classList.toggle("active", b.dataset.book === book));
  renderDrawer(book).catch(() => {
    const en = state.lang === "en";
    $("#drawerBody").innerHTML = `<p class="empty">${en ? "This page could not be read. Please try again." : "这一页读取失败，请稍后再看。"}</p>`;
  });
}

function closeDrawer() {
  if (state.worldStage && state.worldStage.start) { try { state.worldStage.start(); } catch { /* ignore */ } }
  if (state.chronicle3d) { try { state.chronicle3d.dispose(); } catch { /* ignore */ } state.chronicle3d = null; }
  if (state.house3d) { try { state.house3d.dispose(); } catch { /* ignore */ } state.house3d = null; }
  state.drawer = null;
  state.syncFrame = null;
  state.syncSince = 0;
  if (state.syncTimer) { clearInterval(state.syncTimer); state.syncTimer = null; }
  if (state.syncSocket) { try { state.syncSocket.close(); } catch { /* ignore */ } state.syncSocket = null; state.syncSocketFrame = null; }
  if (state.worldTimer) { clearInterval(state.worldTimer); state.worldTimer = null; }
  if (state.worldPingTimer) { clearInterval(state.worldPingTimer); state.worldPingTimer = null; }
  if (state.worldReconnectTimer) { clearTimeout(state.worldReconnectTimer); state.worldReconnectTimer = null; }
  state.worldSocketRegion = null;
  if (state.worldSocket) { try { state.worldSocket.close(); } catch { /* ignore */ } state.worldSocket = null; }
  $("#backdrop").hidden = true;
  $("#drawer").hidden = true;
  $$("#tabs .tab").forEach((b) => b.classList.remove("active"));
}

async function renderDrawer(book) {
  if (state.chronicle3d) { try { state.chronicle3d.dispose(); } catch { /* ignore */ } state.chronicle3d = null; }
  if (book === "settings") return renderSettings();
  if (book === "market") return renderMarket();
  if (book === "lives") return renderLives();
  if (book === "now") return renderNow();
  if (book === "society") return renderSociety();
  if (book === "world") return renderWorld();
  const map = { family: "family", relations: "relations", chronicle: "chronicle", bag: "bag", memory: "memory" };
  try {
    const data = await api(`/v1/books/${map[book] || book}`);
    renderBookData(book, data);
  } catch {
    renderBookData(book, demoBook(book));
  }
}

function personaHtml(p, en) {
  if (!p) return "";
  const traits = p.traits || {};
  const tags = Object.entries(traits).map(([k, v]) => `<span class="p-tag"><b>${escapeHtml(p.traitLabels?.[k] || k)}</b><i>${v}</i></span>`).join("");
  const line = (label, value) => value ? `<div class="p-line"><span>${label}</span><em>${escapeHtml(value)}</em></div>` : "";
  const growth = (p.growth || []).slice(-2).map((g) => {
    const changes = Object.entries(g.changes || {}).map(([k, v]) => `${k}${v > 0 ? "+" : ""}${v}`).join(" ");
    return `<div class="p-growth"><span>${en ? "Reflection" : "省身"}</span>${escapeHtml(g.text || "")}${changes ? `<i>${escapeHtml(changes)}</i>` : ""}</div>`;
  }).join("");
  const bodyLines = p.masked
    ? `<div class="p-note">${escapeHtml(p.note || (en ? "Only innate temperament is visible." : "天性未显，尚不能自省。"))}</div>`
    : line(en ? "Speech" : "声口", p.speech) +
      line(en ? "Values" : "所重", p.value) +
      line(en ? "Habit" : "习惯", p.habit) +
      line(en ? "Fear" : "所惧", p.fear) +
      line(en ? "Desire" : "所愿", p.desire) +
      line(en ? "Taboo" : "禁忌", p.taboo);
  const reflect = p.canReflect
    ? `<div class="p-reflect">
        <textarea id="insightInput" maxlength="160" placeholder="${en ? "Leave blank to reflect on your latest experience" : "留空，则由近日经历代你省身"}"></textarea>
        <button class="btn primary" id="reflectBtn">${en ? "Reflect · record this" : "省身 · 记下此念"}</button>
      </div>`
    : `<div class="p-note">${en ? "Too young to reflect in words." : "尚不能自省；等能说清心里的话，再记下也不迟。"}</div>`;
  return `<section class="persona-card">
    <div class="persona-head"><span class="persona-seal">${en ? "P" : "性"}</span><b>${en ? "My character" : "我的人设"}</b><small>${escapeHtml(p.stageLabel || "")}</small></div>
    <div class="p-traits">${tags}</div>
    <div class="p-lines">${bodyLines}</div>
    ${growth}
    ${reflect}
  </section>`;
}

function threadsHtml(data, en) {
  if (!data || !Array.isArray(data.threads)) return "";
  const rows = data.threads.map((t) => {
    const pips = Array.from({ length: 5 }, (_, i) => `<i class="${i < t.progress ? "on" : ""}"></i>`).join("");
    return `<div class="thread-row ${t.primary ? "primary" : ""}">
      <div class="thread-top"><b>${escapeHtml(t.title)}</b>${t.primary ? `<span>${en ? "native pull" : "本命"}</span>` : ""}<em>${escapeHtml(t.stageLabel || "")}</em></div>
      <div class="thread-pips">${pips}</div>
      <div class="thread-desc">${escapeHtml(t.description || "")}</div>
      <div class="thread-next">${t.fulfilled ? (en ? "Complete." : "此愿已圆满。") : (en ? "Next: " : "下一程：") + escapeHtml(t.nextLabel || "")}</div>
    </div>`;
  }).join("");
  return `<section class="threads-card">
    <div class="threads-head"><span class="threads-seal">${en ? "W" : "愿"}</span><b>${en ? "What pulls me" : "心之所向"}</b><small>${en ? "finite" : "有尽"}</small></div>
    ${rows}
    <div class="threads-note">${escapeHtml(data.note || "")}</div>
  </section>`;
}

async function renderLives() {
  const body = $("#drawerBody");
  const en = state.lang === "en";
  try {
    const data = await api("/v1/lives?limit=50");
    const lives = data.lives || [];
    body.innerHTML = `<div class="season-card"><div class="season-head"><span class="season-seal">${en ? "E" : "纪"}</span><b>${en ? "Era lives" : "纪元列传"}</b><small>${lives.length} ${en ? "archived" : "篇入史"}</small></div><div class="muted">${en ? "Every ordinary life leaves a line. Death is not the end of the record." : "每一个普通人，都会在史册里留下一行。死亡不是记录的终点。"}</div></div>` + (lives.map((x) => `<div class="card archive-item"><div class="name">${escapeHtml(x.title || x.name || "")}</div><div class="muted">${escapeHtml((x.name || "") + " · " + (x.birthGy ?? "") + "—" + (x.deathGy ?? ""))}</div><div class="item-story">${escapeHtml(x.epitaph || "")}</div><div class="actions"><button class="btn" data-archive-detail="${escapeHtml(x.archiveId)}">${en ? "Read" : "读列传"}</button></div></div>`).join("") || `<p class="empty">${en ? "No lives have entered the archive yet." : "还没有人入史。等第一场死亡发生。"}</p>`);
    $$("[data-archive-detail]").forEach((b) => b.addEventListener("click", () => openLifeArchive(b.dataset.archiveDetail)));
  } catch {
    body.innerHTML = `<p class="empty">${en ? "This page could not be read. Please try again." : "这一页读取失败，请稍后再看。"}</p>`;
  }
}

async function openLifeArchive(archiveId) {
  if (!archiveId) return;
  const body = $("#drawerBody");
  const en = state.lang === "en";
  try {
    const x = await api(`/v1/lives/${encodeURIComponent(archiveId)}`);
    body.innerHTML = `<div class="archive-detail"><div class="section-title">${escapeHtml(x.title || x.name || "")}</div>
      <div class="muted">${escapeHtml(x.name || "")} · ${x.birthGy ?? ""}—${x.deathGy ?? ""} · ${escapeHtml(x.deathCause || "")}</div>
      <p class="item-story">${escapeHtml(x.epitaph || "")}</p>
      <div class="item-story" style="white-space:pre-wrap">${escapeHtml((en ? x.biographyEn : x.biography) || "")}</div>
      <div class="section-title">${en ? "Events" : "一生大事"}</div>
      ${(x.keyEvents || []).slice(-16).map((e) => `<div class="timeline-row"><span class="muted">${escapeHtml(String(e.gameYear ?? ""))}</span> <b>${escapeHtml(e.kind || "")}</b> <span class="muted">${escapeHtml(e.text || "")}</span></div>`).join("")}
      <div class="actions"><button class="btn" id="archiveBack">${en ? "Back" : "回到列传"}</button></div></div>`;
    $("#archiveBack")?.addEventListener("click", renderLives);
  } catch {
    body.innerHTML = `<p class="empty">${en ? "This page could not be read." : "这一页读取失败。"}</p>`;
  }
}

function legacyCardHtml(legacy, honors, en) {
  const lg = legacy || {};
  const titles = (lg.titles || []).filter(Boolean);
  const skills = lg.skills || {};
  const top = Object.entries(skills).sort((a, b) => b[1] - a[1]).slice(0, 4);
  const hs = (honors && honors.honors) || [];
  const rankBits = [];
  const st = lg.standing || {};
  if (st.tier) rankBits.push((en ? "Standing: " : "门楣：") + st.tier);
  if (lg.zongName || lg.familyName) rankBits.push([lg.zongName, lg.familyName].filter(Boolean).join("·"));
  if (lg.zongRank || lg.branchRank) rankBits.push([lg.zongRank, lg.branchRank].filter(Boolean).join("·"));
  if (!titles.length && !top.length && !hs.length && !rankBits.length) return "";
  const rankLine = rankBits.length ? `<div class="name">${escapeHtml(rankBits.join("　"))}</div>` : "";
  const titleLine = titles.length ? `<div class="muted">${en ? "Titles: " : "称号："}${escapeHtml(titles.join("、"))}</div>` : "";
  const skillLine = top.length ? `<div class="muted">${en ? "Skills: " : "所长："}${escapeHtml(top.map(([k, v]) => `${k} ${Math.round(v)}`).join(" · "))}</div>` : "";
  const honorLine = hs.length
    ? `<div class="item-story">${en ? "Inscribed: " : "功业录："}${hs.slice(-3).map((x) => `<a href="/share/honor/${encodeURIComponent(x.honorId)}" target="_blank" rel="noopener">${escapeHtml(x.title)}</a>`).join("、")}</div>`
    : `<div class="muted">${en ? "No inscriptions yet — go do something worth remembering." : "尚无刻辞——去做一件让人记得的事。"}</div>`;
  return `<section class="card legacy-card"><div class="section-title">${en ? "Inscriptions · Standing" : "功业 · 身世"}</div>` + rankLine + titleLine + skillLine + honorLine + `</section>`;
}

async function renderNow() {
  const en = state.lang === "en";
  const life0 = await api("/v1/life").catch(() => null);
  const family0 = await api("/v1/books/family").catch(() => null);
  const persona0 = await api("/v1/persona").catch(() => null);
  const threads0 = await api("/v1/threads").catch(() => null);
  const daily0 = await api("/v1/daily").catch(() => null);
  const fate0 = await api("/v1/fate").catch(() => null);
  const retention0 = await api("/v1/retention").catch(() => null);
  const prologue0 = await api("/v1/prologue").catch(() => null);
  const drama0 = await api("/v1/drama").catch(() => null);
  const heirlooms0 = await api("/v1/heirlooms").catch(() => null);
  const omens0 = await api("/v1/omens").catch(() => null);
  const religion0 = await api("/v1/religion").catch(() => null);
  const community0 = await api("/v1/community").catch(() => null);
  const legacy0 = await api("/v1/legacy").catch(() => null);
  const honors0 = await api("/v1/honor").catch(() => null);
  const lin0 = (family0 && family0.lineage) || {};
  const c = { ...(state.character || {}), ...((life0 && life0.character) || {}) };
  const L = en
    ? { name: "Name", gender: "Gender", age: "Age", family: "Household", home: "Home", grace: "First-life grace", on: "active (before 12)", off: "past", soul: "Soul", lives: "Lives", wisdom: "Innate wisdom", yes: "yes (memories of many lives)", no: "no", past: "Past-life memories", entries: "entries", life: "This life", alive: "alive", dead: "ended", death: "Recorded death", about: "about", worldState: "World", volume: "Volume", market: "Market year", unborn: "—" }
    : { name: "姓名", gender: "性别", age: "年岁", family: "家世", home: "居处", grace: "首世之护", on: "在（十二岁前）", off: "已过", soul: "世数", lives: "世数", wisdom: "宿慧", yes: "有（多世记忆）", no: "无", past: "宿世之忆", entries: "条", life: "此生", alive: "在世", dead: "已终", death: "史载卒年", about: "约", worldState: "年景", volume: "卷", market: "市集年景", unborn: "——" };
  const rows = [
    [L.name, (en ? (c.nameEn || c.name) : c.name) || "——"],
    [L.gender, c.gender === "female" ? (en ? "female" : "女") : (c.gender === "male" ? (en ? "male" : "男") : "——")],
    [L.age, c.age !== undefined ? `${c.age} ${en ? "yrs" : "岁"}` : (c.ageGy !== undefined ? `${Math.floor(c.ageGy)} ${en ? "yrs" : "岁"}` : "——")],
    [L.family, c.family_desc || c.family || (lin0.zongName ? (en ? `${lin0.zongNameEn || lin0.zongName} · ${lin0.familyNameEn || lin0.familyName || ""}` : `${lin0.zongName} · ${lin0.familyName || ""}`) : "——")],
    [L.home, c.home || c.birthplace || lin0.householdLocationName || "——"],
    [L.grace, c.isFirstLife ? L.on : L.off],
  ];
  if (c.birthPremise) rows.splice(3, 0, [en ? "Birth wish" : "降生前的念", c.birthPremise]);
  if (state.social) {
    const soc = state.social;
    rows.splice(3, 0, [en ? "Station" : "礼法位置", `${soc.stageLabel || soc.stage} · ${soc.rankLabel || soc.rank} · ${soc.roleLabel || soc.role}`]);
    rows.splice(4, 0, [en ? "Origin" : "出身", `${soc.identityTierLabel || ""}${soc.occupation && soc.occupation !== "未载" && soc.occupation !== "unrecorded" ? " · " + soc.occupation : ""}`]);
  }
  const body = $("#drawerBody");
  const selfName = (en ? (c.nameEn || c.name) : c.name) || (en ? "I" : "我");
  const selfGender = c.gender === "female" ? (en ? "female" : "女") : (c.gender === "male" ? (en ? "male" : "男") : "");
  const ageValue = c.age !== undefined ? c.age : c.ageGy;
  const ageText = ageValue === undefined ? (en ? "—" : "——") : `${Math.floor(ageValue)} ${en ? "yrs" : "岁"}`;
  const selfPlace = (en ? (lin0.householdLocationName || lin0.householdLocation) : (lin0.householdLocationName || lin0.householdLocation)) || (en ? "this world" : "此间");
  const selfLine = en
    ? `I am ${selfName}${selfGender ? ", " + selfGender : ""}, ${ageText}. I am at ${selfPlace}.`
    : `我是${selfName}，${selfGender ? selfGender + "，" : ""}${ageText}。此刻在${selfPlace}。`;
  const dailyCard = daily0 ? `<section class="daily-card">
    <div class="daily-head"><span class="daily-seal">${en ? "D" : "今"}</span><b>${en ? "Three things today" : "今日三事"}</b><small>${en ? "streak " : "连做 "}${daily0.streak || 0}${en ? "" : " 日"}</small></div>
    ${(daily0.tasks || []).map((x) => `<div class="daily-row ${x.done ? "done" : ""}"><span class="daily-mark">${x.done ? "✓" : "○"}</span><span>${escapeHtml(x.label)}</span><em>${Math.min(x.progress, x.goal)}/${x.goal}</em></div>`).join("")}
    <div class="daily-note">${escapeHtml(daily0.completed ? (en ? "Done. Something of today stays with you." : "今日已了；有些东西留在了身上。") : (en ? "Small acts, not chores. Finish them for standing and memory." : "不是签到：做完了，留下名望与一段记忆。"))}</div>
  </section>` : "";
  const fateCard = (fate0 && fate0.pending) ? `<section class="fate-card">
    <div class="fate-head"><span class="fate-seal">${en ? "F" : "命"}</span><b>${escapeHtml(fate0.pending.title)}</b></div>
    <p>${escapeHtml(fate0.pending.text)}</p>
    <div class="actions">${(fate0.pending.options || []).map((o) => `<button class="btn" data-fate-option="${escapeHtml(o.id)}">${escapeHtml(o.label)}</button>`).join("")}</div>
  </section>` : "";
  const letter = retention0 && retention0.letter;
  const letterCard = letter ? `<section class="letter-card"><div class="letter-head"><span class="letter-seal">${en ? "L" : "书"}</span><b>${en ? "A letter from home" : "今日家书"}</b><small>${escapeHtml(letter.sender || "")}</small></div>
    <p>${escapeHtml(letter.body || "")}</p>${letter.read ? "" : `<div class="actions"><button class="btn" id="letterReadBtn">${en ? "Read" : "拆读"}</button></div>`}</section>` : "";
  const weekly = retention0 && retention0.weekly && retention0.weekly.pending;
  const weeklyCard = weekly ? `<section class="weekly-card"><div class="weekly-head"><span class="weekly-seal">${en ? "W" : "族"}</span><b>${escapeHtml(weekly.title)}</b><small>${en ? "this week" : "本周"}</small></div>
    <p>${escapeHtml(weekly.text)}</p><div class="actions">${(weekly.options || []).map((o) => `<button class="btn" data-weekly-option="${escapeHtml(o.id)}">${escapeHtml(o.label)}</button>`).join("")}</div></section>` : "";
  const myAge = Number((state.social && state.social.ageGy) || (state.character && state.character.ageGy) || 0);
  const isAdult = myAge >= 15;
  const isPrivate = !!(state.character && state.character.privateTimeline && state.character.privateTimeline.mode);
  const unreadOmen = ((omens0 && omens0.omens) || []).find((x) => x.status === "unread");
  const omenCard = unreadOmen ? `<section class="drama-card omen-card"><div class="drama-head"><span class="drama-seal">${en ? "O" : "兆"}</span><b>${en ? "An omen" : "异兆"}</b><small>${escapeHtml(unreadOmen.source || "")}</small></div><div class="drama-question">${escapeHtml(unreadOmen.text || "")}</div>${isAdult ? `<div class="actions">${(unreadOmen.choices || []).map((c) => `<button class="btn" data-omen-choice="${escapeHtml(c.id)}" data-omen-id="${escapeHtml(unreadOmen.id)}" title="${escapeHtml(c.hint || "")}">${escapeHtml(c.label || "")}</button>`).join("")}</div>` : `<div class="muted">${en ? "Too young to interpret it; an elder does." : "尚在年少，由长辈解释。"}</div>`}</section>` : "";
  const ce = community0 && community0.event;
  const communityCard = ce ? `<section class="drama-card"><div class="drama-head"><span class="drama-seal">${en ? "C" : "公"}</span><b>${escapeHtml(ce.title || "")}</b><small>${ce.status === "open" ? (en ? "open" : "进行中") : (en ? "settled" : "已了")}</small></div><div class="drama-question">${escapeHtml(ce.body || "")}</div>${ce.status === "open" ? (isAdult ? `<div class="actions">${(ce.choices || []).map((c) => `<button class="btn" data-community-choice="${escapeHtml(c.id)}">${escapeHtml(c.label)}</button>`).join("")}</div>` : `<div class="muted">${en ? "Too young; the elders will decide." : "尚在年少，由长辈出面。"}</div>`) : `<div class="item-story">${escapeHtml(ce.result || "")}</div>`}</section>` : "";
  const cults = (religion0 && religion0.cults) || [];
  const cultCard = cults.length ? `<section class="drama-card"><div class="drama-head"><span class="drama-seal">${en ? "R" : "祀"}</span><b>${en ? "Local cults" : "里中信仰"}</b></div>${cults.slice(0,3).map((c) => `<div class="drama-thread"><span class="drama-domain">${c.joined ? (c.rank === "devotee" ? (en ? "devotee" : "信众") : (en ? "joined" : "已入")) : (en ? "open" : "可入")}</span><b>${escapeHtml(c.name)}</b>${c.joined ? `<small class="muted">${en ? "favor" : "香火"} ${c.favor || 0}</small>${isAdult && !isPrivate ? `<button class="btn" data-cult-taboo="${escapeHtml(c.id)}" data-observe="1">${en ? "Keep taboo" : "守戒"}</button>` : ""}` : (isAdult && !isPrivate ? `<button class="btn" data-cult-join="${escapeHtml(c.id)}">${en ? "Join" : "入社"}</button>` : "")}</div><div class="muted">${escapeHtml(c.doctrine || "")}</div>`).join("")}</section>` : "";
  const dthreads = (drama0 && drama0.threads) || [];
  const dcontract = drama0 && drama0.contract;
  const dramaCard = (dthreads.length || dcontract) ? `<section class="drama-card"><div class="drama-head"><span class="drama-seal">${en ? "F" : "命"}</span><b>${en ? "Fate threads" : "命途"}</b><small>${en ? "private" : "只属于此人"}</small></div>
    ${dthreads.slice(0, 3).map((x) => `<div class="drama-thread ${x.status === "resolved" ? "done" : ""}"><span class="drama-domain">${escapeHtml(x.domainLabel || "")}</span><b>${escapeHtml(x.title || "")}</b><small>${escapeHtml(x.clock || "")}</small></div>`).join("")}
    ${dcontract ? `<div class="drama-question">${escapeHtml(dcontract.question || "")}</div><div class="drama-stakes">${escapeHtml(dcontract.stakes || "")}</div><div class="actions">${(dcontract.choices || []).map((c) => `<button class="btn" data-drama-choice="${escapeHtml(c.id)}" data-contract="${escapeHtml(dcontract.id)}" title="${escapeHtml(c.hint || "")}">${escapeHtml(c.label || "")}</button>`).join("")}</div>` : ""}
    ${drama0.volume ? `<div class="drama-volume">${en ? "Volume" : "卷"} ${drama0.volume.index} · ${en ? "day" : "第"} ${drama0.volume.day}/${drama0.volume.daysTotal}　${escapeHtml(drama0.volume.theme || "")}</div>${drama0.volume.ceremonyDue ? `<div class="drama-question">${en ? "The volume is ending. How will you close it?" : "本卷将尽。你要怎样收束？"}</div><div class="actions"><button class="btn" data-volume-choice="ancestors">${en ? "Ancestral rite" : "祭祖"}</button><button class="btn" data-volume-choice="clan">${en ? "Clan meeting" : "族会"}</button><button class="btn" data-volume-choice="self">${en ? "Sit alone" : "独处"}</button></div>` : ""}` : ""}
    ${(drama0.ledger || []).length ? `<div class="drama-sub">${en ? "Debts" : "人情账"}</div>${drama0.ledger.slice(0,3).map((x) => `<div class="soc-line">${escapeHtml(x.name)} · ${escapeHtml(x.note || x.kind)} <button class="btn" data-ledger-settle="${escapeHtml(x.id)}" data-ledger-action="${x.direction === "owed" ? "repay" : "repay"}">${x.direction === "owed" ? (en ? "Repay" : "还") : (en ? "Collect" : "讨")}</button><button class="btn" data-ledger-settle="${escapeHtml(x.id)}" data-ledger-action="forgive">${en ? "Forgive" : "免"}</button></div>`).join("")}` : ""}
    ${(drama0.promises || []).length ? `<div class="drama-sub">${en ? "Promises" : "命簿"}</div>${drama0.promises.slice(0,3).map((x) => `<div class="soc-line">${escapeHtml(x.text)}</div>`).join("")}` : ""}
    ${(drama0.ripples || []).length ? `<div class="drama-sub">${en ? "Echoes" : "里中回声"}</div>${drama0.ripples.slice(0,2).map((x) => `<div class="soc-line">${escapeHtml(x.action)}</div>`).join("")}` : ""}
    ${(heirlooms0 && heirlooms0.heirlooms || []).length ? `<div class="drama-sub">${en ? "Heirlooms" : "先人遗物"}</div>${heirlooms0.heirlooms.slice(0,2).map((x) => `<div class="soc-line">${escapeHtml(x.item)} · ${escapeHtml(x.from || "")}（${escapeHtml(({waiting: en ? "waiting" : "待领取", claimed: en ? "claimed" : "已领取", sealed: en ? "sealed" : "已封存"})[x.status] || x.status || "")}）</div>`).join("")}` : ""}
  </section>` : "";
  const prologue = prologue0 && !prologue0.completed ? `<section class="prologue-card"><div class="prologue-head"><span class="prologue-seal">${en ? "P" : "序"}</span><b>${escapeHtml(prologue0.title || (en ? "Prologue" : "序卷"))}</b><small>${en ? "first day" : "第一日"}</small></div>
    ${(prologue0.steps || []).map((x) => `<div class="daily-row ${x.done ? "done" : ""}"><span class="daily-mark">${x.done ? "✓" : "○"}</span><span>${escapeHtml(x.label)}</span></div>`).join("")}
    <div class="daily-note">${escapeHtml(prologue0.note || "")}</div></section>` : "";
  const monthly = retention0 && retention0.monthly;
  const monthlyCard = monthly && monthly.text ? `<div class="monthly-line">${en ? "This month: " : "本月："}${escapeHtml(monthly.text)}</div>` : "";
  const seasonInfo = (life0 && life0.season) || state.season || null;
  const causalInfo = (life0 && life0.causality) || state.causality || null;
  const archiveInfo = (life0 && life0.archive) || null;
  const seasonCard = seasonInfo ? `<section class="season-card">
    <div class="season-head"><span class="season-seal">${en ? "E" : "纪"}</span><b>${escapeHtml(seasonInfo.title || "")}</b><small>${escapeHtml(String(seasonInfo.daysLeft ?? ""))} ${en ? "days left" : "日后封卷"}</small></div>
    <div class="muted">${en ? "One life, one archive. Death enters this era's chronicle." : "一命一史。此身死后，入本纪元史册。"}</div>
    <div class="actions"><button class="btn primary" data-open-lives="1">${en ? "Read the era's lives" : "阅读纪元列传"}</button>${archiveInfo ? `<button class="btn" data-open-archive="${escapeHtml(archiveInfo.archiveId || "")}">${en ? "This life's archive" : "查看此身列传"}</button>` : ""}</div>
  </section>` : "";
  const markLabel = (title) => {
    const t0 = String(title || "");
    const map = { "action.look": "看过", "action.listen": "听过", "action.salute": "请安", "action.greet": "寒暄", "action.help": "帮过", "action.farm": "下田", "action.market_go": "入市", "action.read": "读过", "action.practice": "习字", "action.sleep": "睡过", "action.rest": "歇过", "action.cook": "做过饭", "action.walk": "走过" };
    if (map[t0]) return map[t0];
    if (t0.startsWith("action.")) return "行事";
    if (t0.startsWith("world.")) return "世变";
    if (t0.startsWith("religion.")) return "香火";
    if (t0.startsWith("community.")) return "公事";
    if (t0.startsWith("life.born")) return "出生";
    if (t0.startsWith("life.death")) return "入史";
    return t0.replace(/_/g, " ");
  };
  const seenMarks = new Set();
  const causalMarks = ((causalInfo && causalInfo.marks) || []).filter((m) => {
    const key = `${m.title}|${m.text}`;
    if (seenMarks.has(key)) return false;
    seenMarks.add(key);
    return true;
  });
  const causalPending = (causalInfo && causalInfo.pending) || [];
  const causalSkills = (causalInfo && causalInfo.skills) || {};
  const causalCard = (causalMarks.length || causalPending.length) ? `<section class="causal-card">
    <div class="causal-head"><span class="causal-seal">${en ? "C" : "因"}</span><b>${en ? "The ledger of this life" : "此生因果"}</b><small>${en ? "actions have consequences" : "凡行皆留痕"}</small></div>
    ${causalMarks.slice(-4).map((m) => `<div class="causal-line"><b>${escapeHtml(markLabel(m.title))}</b><span>${escapeHtml(m.text || "")}</span></div>`).join("")}
    ${causalPending.slice(0, 4).map((p) => `<div class="causal-line pending"><b>${en ? "Unresolved" : "未了"}</b><span>${escapeHtml(p.summary || "")}${p.daysLeft !== undefined ? ` · ${p.daysLeft}${en ? "d" : "日"}` : ""}</span></div>`).join("")}
    ${Object.keys(causalSkills).length ? `<div class="muted">${en ? "Accumulated" : "此生积累"}：${escapeHtml(Object.entries(causalSkills).slice(0, 6).map(([k, v]) => `${k} ${v}`).join(" · "))}</div>` : ""}
  </section>` : "";
  const archiveCard = archiveInfo ? `<section class="archive-card"><div class="archive-head"><span class="archive-seal">${en ? "L" : "传"}</span><b>${escapeHtml(archiveInfo.title || "")}</b><small>${en ? "entered into history" : "已入史"}</small></div><div class="item-story">${escapeHtml(archiveInfo.epitaph || "")}</div><div class="actions"><button class="btn" data-open-archive="${escapeHtml(archiveInfo.archiveId || "")}">${en ? "Read the full life" : "读完整列传"}</button><a class="btn" href="/share/archive/${encodeURIComponent(archiveInfo.archiveId || "")}" target="_blank" rel="noopener">${en ? "Share" : "分享"}</a></div></section>` : "";
  const legacyCard = legacyCardHtml(legacy0, honors0, en);
  body.innerHTML = `<div class="self-card"><span class="self-mark">${en ? "I" : "我"}</span><p>${escapeHtml(selfLine)}</p></div>`
    + legacyCard + seasonCard + archiveCard + causalCard + prologue + omenCard + cultCard + communityCard + dramaCard + dailyCard + letterCard + weeklyCard + fateCard + monthlyCard
    + personaHtml(persona0, en)
    + threadsHtml(threads0, en)
    + `<div class="section-title">${en ? "My present self" : "我的此身"}</div>`
    + rows
    .map(([k, v]) => `<div class="row"><span class="k">${k}</span><span class="v">${escapeHtml(String(v))}</span></div>`)
    .join("");
  $$("[data-open-lives]").forEach((b) => b.addEventListener("click", () => openDrawer("lives")));
  $$("[data-open-archive]").forEach((b) => b.addEventListener("click", () => b.dataset.openArchive && openLifeArchive(b.dataset.openArchive)));
  $$("[data-fate-option]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api("/v1/fate/choose", { method: "POST", body: JSON.stringify({ optionId: b.dataset.fateOption }) });
      appendBlocks([{ body: [{ text: `〔命途〕${r.message}`, style: "chronicle" }], continue_hint: false }]);
      openDrawer("now");
    } catch (err) { appendText(`（${err.message || "选择失败"}）`); }
  }));
  $("#letterReadBtn")?.addEventListener("click", async () => {
    try { await api("/v1/retention/letter/read", { method: "POST" }); openDrawer("now"); }
    catch (err) { appendText(`（${err.message || "拆读失败"}）`); }
  });
  $$("[data-weekly-option]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api("/v1/retention/weekly/choose", { method: "POST", body: JSON.stringify({ optionId: b.dataset.weeklyOption }) });
      appendBlocks([{ body: [{ text: `〔族议〕${r.message}`, style: "chronicle" }], continue_hint: false }]);
      openDrawer("now");
    } catch (err) { appendText(`（${err.message || "族议失败"}）`); }
  }));
  $$("[data-community-choice]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api("/v1/community/contribute", { method: "POST", body: JSON.stringify({ choice: b.dataset.communityChoice }) });
      appendBlocks([{ body: [{ text: `〔里中公事〕${r.message}`, style: "chronicle" }], continue_hint: false }]);
      openDrawer("now");
    } catch (err) { appendText(`（${err.message || "出力失败"}）`); }
  }));
  $$("[data-ledger-settle]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api(`/v1/drama/ledger/${encodeURIComponent(b.dataset.ledgerSettle)}/settle`, { method: "POST", body: JSON.stringify({ action: b.dataset.ledgerAction }) });
      appendBlocks([{ body: [{ text: `〔人情账〕${r.message}`, style: "chronicle" }], continue_hint: false }]);
      openDrawer("now");
    } catch (err) { appendText(`（${err.message || "了结失败"}）`); }
  }));
  $$("[data-cult-taboo]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api(`/v1/religion/${encodeURIComponent(b.dataset.cultTaboo)}/taboo`, { method: "POST", body: JSON.stringify({ observe: true }) });
      appendBlocks([{ body: [{ text: `〔戒〕${r.message}`, style: "chronicle" }], continue_hint: false }]);
      openDrawer("now");
    } catch (err) { appendText(`（${err.message || "守戒失败"}）`); }
  }));
  $$("[data-cult-join]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api(`/v1/religion/${encodeURIComponent(b.dataset.cultJoin)}/join`, { method: "POST" });
      appendBlocks([{ body: [{ text: `〔信仰〕${r.message}`, style: "chronicle" }], continue_hint: false }]);
      openDrawer("now");
    } catch (err) { appendText(`（${err.message || "入社失败"}）`); }
  }));
  $$("[data-omen-choice]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api(`/v1/omens/${encodeURIComponent(b.dataset.omenId)}/interpret`, { method: "POST", body: JSON.stringify({ choice: b.dataset.omenChoice }) });
      appendBlocks([{ body: [{ text: `〔异兆〕${r.message}`, style: "chronicle" }], continue_hint: false }]);
      openDrawer("now");
    } catch (err) { appendText(`（${err.message || "异兆失败"}）`); }
  }));
  $$("[data-volume-choice]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api("/v1/drama/volume/ceremony", { method: "POST", body: JSON.stringify({ choice: b.dataset.volumeChoice }) });
      appendBlocks([{ body: [{ text: `${en ? "[Volume] " : "〔卷末〕"}${r.message}`, style: "chronicle" }], continue_hint: false }]);
      openDrawer("now");
    } catch (err) { appendText(`（${err.message || "卷末失败"}）`); }
  }));
  $$("[data-drama-choice]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api("/v1/drama/choose", { method: "POST", body: JSON.stringify({ contractId: b.dataset.contract, choiceId: b.dataset.dramaChoice }) });
      appendBlocks([{ body: [
        { text: `〔命途〕${r.message}`, style: "chronicle" },
        ...(r.hook ? [{ text: `${en ? "What follows: " : "余波："}${r.hook}`, style: "inner" }] : []),
      ], continue_hint: false }]);
      closeDrawer();
      continueAfterDramaChoice();
    } catch (err) { appendText(`（${err.message || "命途选择失败"}）`); }
  }));
  const life = life0 || {};
  {
    const soul = life.soul || {};
    body.insertAdjacentHTML("beforeend", `
      <div class="row"><span class="k">${L.lives}</span><span class="v">${en ? "Life " : "第 "}${soul.incarnationCount || 1}${en ? "" : " 世"}</span></div>
      <div class="row"><span class="k">${L.wisdom}</span><span class="v">${soul.innateWisdom ? L.yes : L.no}</span></div>
      <div class="row"><span class="k">${L.past}</span><span class="v">${(life.memories?.pastLife || []).length} ${L.entries}</span></div>
      <div class="row"><span class="k">${en ? "World year" : "天下纪年"}</span><span class="v">${escapeHtml((en ? (state.worldClock?.yearLabelEn || state.worldClock?.yearLabel) : state.worldClock?.yearLabel) || "——")}</span></div>
      <div class="row"><span class="k">${L.life}</span><span class="v">${life.alive ? L.alive : L.dead}</span></div>
      ${life.historicalDeath ? `<div class="row"><span class="k">${L.death}</span><span class="v">${en ? "Year " : "game_year "}${life.historicalDeath.gameYear}${life.historicalDeath.ageGy !== null ? ` (${L.about} ${Math.floor(life.historicalDeath.ageGy)} ${en ? "yrs" : "岁"})` : ""}</span></div>
        <div class="muted" style="padding:4px 0">${escapeHtml(life.historicalDeath.source || "")}</div>` : ""}`);
    const scripted = life.scriptedEvents || [];
    if (scripted.length) {
      body.insertAdjacentHTML("beforeend", scripted.map((e) => `
        <div class="card">
          <div class="name">${en ? "[Record] " : "〔史载〕"}${escapeHtml((en ? (e.titleEn || e.title) : e.title) || "")}</div>
          <div class="muted">${en ? "Year " : "game_year "}${e.gameYear} · ${escapeHtml(e.kind)}${e.source ? " · " + escapeHtml(e.source) : ""}</div>
        </div>`).join(""));
    }
    api("/v1/world").then((w) => {
      body.insertAdjacentHTML("beforeend", `
        <div class="row"><span class="k">${L.worldState}</span><span class="v">${escapeHtml((en ? (w.marketStateEn || w.marketState) : w.marketState) || "")} · ${escapeHtml((en ? (w.seasonEn || w.season) : w.season) || "")} · ${escapeHtml((en ? (w.weatherEn || w.weather) : w.weather) || "")}</span></div>
        <div class="row"><span class="k">${L.volume}</span><span class="v">${escapeHtml(w.volume ? (w.volume.inRange === false ? (en ? "Between volumes · chronicle turning" : "卷外 · 史册翻页中") : (en ? (w.volume.titleEn || w.volume.titleZh || "") : (w.volume.titleZh || ""))) : (en ? "—" : "——"))}</span></div>`);
    }).catch(() => {});
    if (!life.alive) {
      body.insertAdjacentHTML("beforeend",
        `<div class="actions"><button class="btn primary" id="rebirthFromNow">${en ? "Enter the underworld · Rebirth" : "入幽冥 · 转世"}</button></div>`);
      $("#rebirthFromNow").addEventListener("click", rebirthLife);
    }
    const reflectBtn = $("#reflectBtn");
    if (reflectBtn) {
      reflectBtn.addEventListener("click", async () => {
        const input = $("#insightInput");
        const text = (input && input.value || "").trim();
        reflectBtn.disabled = true;
        try {
          const r = await api("/v1/persona/reflect", {
            method: "POST",
            body: JSON.stringify({ text, locale: state.lang }),
          });
          appendBlocks([{ body: [{ text: `${en ? "〔Self-reflection〕" : "〔省身〕"}${r.insight}`, style: "inner" }], continue_hint: false }]);
          closeDrawer(); openDrawer("now");
        } catch (err) {
          appendText(`（${err.message || (en ? "Too young to reflect" : "尚不能自省")}）`);
          reflectBtn.disabled = false;
        }
      });
    }
  }
}
async function exportMemory() {
  try {
    const res = await fetch(apiUrl("/v1/memory/export?format=md"), {
      headers: authHeaders({ "Accept-Language": state.lang }),
    });
    if (!res.ok) throw new Error(`http ${res.status}`);
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "renjian-memory.md";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  } catch (err) {
    appendText(`（${err.message || (state.lang === "en" ? "Export failed" : "导出失败")}）`);
  }
}

async function renderSociety() {
  const en = state.lang === "en";
  if (state.house3d) { try { state.house3d.dispose(); } catch { /* ignore */ } state.house3d = null; }
  let s;
  try { s = await api("/v1/society"); } catch { $("#drawerBody").innerHTML = `<p class="empty">${t().offline}</p>`; return; }
  let great = null;
  try { great = await api("/v1/world/great-event"); } catch { great = null; }
  let familyLife = null;
  try { familyLife = await api("/v1/family/lifecycle"); } catch { familyLife = null; }
  const body = $("#drawerBody");
  const rep = s.reputation || {};
  const bar = (k, v) => `<div class="soc-bar"><span>${escapeHtml(s.reputationLabel?.[k] || k)}</span><i><b style="width:${Math.max(0,Math.min(100,Number(v)))}%"></b></i><em>${v}</em></div>`;
  const goods = (s.commerce?.goods || []).map((g) => `<span class="soc-tag">${escapeHtml(en ? (g.nameEn || g.name) : g.name)} ${g.price}${en ? "" : "贝"}</span>`).join("");
  const customs = (s.customs || []).map((c) => `<div class="soc-line"><b>${escapeHtml(en ? c.en : c.zh)}</b>${escapeHtml(c.note)}</div>`).join("");
  const festivals = (s.festivals || []).map((f) => `<div class="soc-line"><b>${escapeHtml(f.label)}</b>${f.month}${en ? "th month" : "月"} · ${escapeHtml(f.effect)}</div>`).join("");
  const occButtons = (s.allowedOccupations || []).map((o) => `<button class="btn ${o.id === s.occupation ? "primary" : ""}" data-occ="${escapeHtml(o.id)}">${escapeHtml(o.label)}</button>`).join("");
  let worthies = [];
  try {
    worthies = (await api("/v1/locality/" + encodeURIComponent((state.character && state.character.locationId) || "li_feng") + "/worthies")).worthies || [];
  } catch { worthies = []; }
  let eraId = "";
  try { eraId = (await api("/v1/season")).seasonId || ""; } catch { eraId = ""; }
  let standingTier = "";
  try { const _lg = await api("/v1/legacy"); standingTier = (_lg && _lg.standing && _lg.standing.tier) || ""; } catch { standingTier = ""; }
  const worthyHtml = worthies.slice(0, 8).map((w) => `<div class="soc-line"><b>${escapeHtml(w.title || "")}</b><span>${escapeHtml(w.text || "")}</span></div>`).join("");
  body.innerHTML = `
    <div class="self-card"><span class="self-mark">${en ? "S" : "世"}</span><p>${escapeHtml(s.classLabel)} · ${escapeHtml(s.occupationLabel)} · ${escapeHtml(s.workplace || "")}${standingTier ? (en ? " · " : " · 门楣 ") + escapeHtml(standingTier) : ""}</p></div>
    <div class="section-title">${en ? "Standing" : "名望"}</div>
    ${bar("local", rep.local)}${bar("clan", rep.clan)}${bar("fame", rep.fame)}${bar("honor", rep.honor)}
    <div class="section-title">${en ? "Agriculture" : "农桑"}</div>
    <div class="row"><span class="k">${en ? "Land" : "田亩"}</span><span class="v">${s.agriculture.landMu}</span></div>
    <div class="row"><span class="k">${en ? "Grain" : "存粮"}</span><span class="v">${s.agriculture.grainDou} ${en ? "dou" : "斗"}</span></div>
    <div class="muted">${escapeHtml(s.agriculture.note)}</div>
    <div class="actions">
      <button class="btn primary" id="socFarm">${en ? "Go to the field" : "下田"}</button>
      <button class="btn" id="socLease">${en ? "Lease land" : "佃田"}</button>
      <button class="btn" id="socIrrigate">${en ? "Irrigate" : "修水利"}</button>
    </div>
    <div class="row"><span class="k">${en ? "Tenant" : "佃田"}</span><span class="v">${s.agriculture.tenantMu || 0} · ${en ? "irrigated" : "水浇"} ${s.agriculture.irrigatedMu || 0}</span></div>
    <div class="section-title">${en ? "Occupation" : "职业"}</div>
    <div class="actions">${occButtons}</div>
    <div class="section-title">${en ? "Festivals & customs" : "节庆与民风"}</div>
    ${s.festival ? `<div class="world-impact">${escapeHtml(s.festival.label)} · ${escapeHtml(s.festival.effect)}</div>` : `<p class="muted">${en ? "Between festivals." : "近日无大节。"}</p>`}
    ${festivals}${customs}
    <div class="section-title">${en ? "Land & weather" : "地理与气象"}</div>
    <div class="row"><span class="k">${en ? "Place" : "所在"}</span><span class="v">${escapeHtml(s.geography.name)}</span></div>
    <div class="row"><span class="k">${en ? "Terrain" : "地貌"}</span><span class="v">${escapeHtml(s.geography.terrain)} · ${escapeHtml(s.geography.climate)}</span></div>
    <div class="row"><span class="k">${en ? "Weather" : "天气"}</span><span class="v">${escapeHtml(s.weather)}</span></div>
    <div class="section-title">${en ? "Trade" : "商贸"}</div>
    <div class="row"><span class="k">${en ? "Market" : "年景"}</span><span class="v">${escapeHtml(s.commerce.marketState)}</span></div>
    <div class="soc-tags">${goods}</div>
    <div class="section-title">${en ? "Tax & corvee" : "赋役"}</div>
    ${s.fiscal && s.fiscal.known ? `<div class="row"><span class="k">${en ? "System" : "本朝赋役"}</span><span class="v">${escapeHtml(en ? (s.fiscal.system.labelEn || s.fiscal.system.label || "") : (s.fiscal.system.label || ""))}</span></div>
    <div class="row"><span class="k">${en ? "This period" : "本期应纳"}</span><span class="v">${s.fiscal.due} · ${s.fiscal.paid ? (en ? "paid" : "已完") : (en ? "open" : "未纳")}</span></div>
    <div class="row"><span class="k">${en ? "Corvee" : "应役"}</span><span class="v">${s.fiscal.corveeDays}${en ? " days" : "日"} · ${escapeHtml(s.fiscal.system.note || "")}</span></div>
    <div class="actions"><button class="btn primary" id="socTaxPay" ${s.fiscal.paid ? "disabled" : ""}>${en ? "Pay tax" : "纳税"}</button><button class="btn" id="socCorvee" ${s.fiscal.paid ? "disabled" : ""}>${en ? "Do corvee" : "应役"}</button></div>` : `<p class="muted">${en ? "No tax assessment." : "暂无赋役折算。"}</p>`}
    <div class="section-title">${en ? "Army & stipend" : "军制与军饷"}</div>
    ${s.militarySystem && s.militarySystem.known ? `<div class="row"><span class="k">${en ? "System" : "军制"}</span><span class="v">${escapeHtml(en ? (s.militarySystem.system.labelEn || s.militarySystem.system.label || "") : (s.militarySystem.system.label || ""))}</span></div>
    <div class="row"><span class="k">${en ? "Service" : "在役"}</span><span class="v">${s.militarySystem.serving ? (en ? "yes" : "是") : (en ? "no" : "否")} · ${en ? "stipend" : "月饷"} ${s.militarySystem.stipendBei}${en ? "" : " 贝"}</span></div>
    <div class="actions"><button class="btn primary" id="socMilitaryPay" ${s.militarySystem.canCollect ? "" : "disabled"}>${en ? "Collect pay" : "领饷"}</button><button class="btn" id="socPatrol" ${s.militarySystem.serving ? "" : "disabled"}>${en ? "Patrol" : "巡防"}</button></div>
    <div class="muted">${escapeHtml(s.militarySystem.system.note || "")}</div>` : `<p class="muted">${en ? "No army system here." : "此代军制资料未载。"}</p>`}
    <div class="section-title">${en ? "Rites & festivals" : "礼制与节庆"}</div>
    ${s.ritual && s.ritual.known ? `<div class="row"><span class="k">${en ? "Rites" : "礼制"}</span><span class="v">${escapeHtml(s.ritual.system.label || "")}</span></div>
    <div class="row"><span class="k">${en ? "Rites held" : "礼目"}</span><span class="v">${escapeHtml((s.ritual.system.rites || []).join(" · "))}</span></div>
    <div class="row"><span class="k">${en ? "Festivals" : "节庆"}</span><span class="v">${escapeHtml((s.ritual.system.festivals || []).join(" · "))}</span></div>
    <div class="muted">${escapeHtml(s.ritual.system.taboo || "")}${s.ritual.festivalLabel ? ` · ${escapeHtml(s.ritual.festivalLabel)}` : ""}</div>
    <div class="actions"><button class="btn primary" id="socRitual" ${s.ritual.can ? "" : "disabled"}>${en ? "Perform rite" : "行礼"}</button></div>
    <div class="muted">${s.ritual.performed ? (en ? "Already performed this period." : "本期已行礼。") : escapeHtml(s.ritual.reason || "")}</div>` : `<p class="muted">${en ? "No rites recorded here." : "此代礼制资料未载。"}</p>`}
    <div class="section-title">${en ? "Schools & academies" : "学校与书院"}</div>
    ${s.school && s.school.known ? `<div class="row"><span class="k">${en ? "School" : "学制"}</span><span class="v">${escapeHtml(s.school.system.label || "")}</span></div>
    <div class="row"><span class="k">${en ? "Institution" : "所在"}</span><span class="v">${escapeHtml(s.school.system.institution || "")}</span></div>
    <div class="row"><span class="k">${en ? "Curriculum" : "课业"}</span><span class="v">${escapeHtml((s.school.system.curriculum || []).join(" · "))}</span></div>
    <div class="row"><span class="k">${en ? "Study" : "学问"}</span><span class="v">${s.school.points} · ${s.school.costBei} ${en ? "bei" : "贝"}${s.school.can ? "" : ` · ${escapeHtml(s.school.reason || "")}`}</span></div>
    <div class="actions"><button class="btn primary" id="socStudy" ${s.school.can ? "" : "disabled"}>${en ? "Study" : "读书"}</button></div>
    <div class="muted">${escapeHtml(s.school.system.note || "")}</div>` : `<p class="muted">${en ? "No school here." : "此代学制资料未载。"}</p>`}
    <div class="section-title">${en ? "Banquets & temple fairs" : "宴席与庙会"}</div>
    ${s.banquet && s.banquet.known ? `<div class="row"><span class="k">${en ? "Custom" : "宴俗"}</span><span class="v">${escapeHtml(s.banquet.system.label || "")}</span></div>
    <div class="row"><span class="k">${en ? "Occasion" : "场合"}</span><span class="v">${escapeHtml(s.banquet.system.occasion || "")}</span></div>
    <div class="row"><span class="k">${en ? "Forms" : "形式"}</span><span class="v">${escapeHtml((s.banquet.system.customs || []).join(" · "))}</span></div>
    <div class="row"><span class="k">${en ? "Cost" : "花费"}</span><span class="v">${s.banquet.costBei} ${en ? "bei" : "贝"} · ${en ? "local +" : "乡评 +"}${s.banquet.rewardLocal} · ${en ? "clan +" : "族望 +"}${s.banquet.rewardClan}${s.banquet.festivalLabel ? ` · ${escapeHtml(s.banquet.festivalLabel)}` : ""}${s.banquet.can ? "" : ` · ${escapeHtml(s.banquet.reason || "")}`}</span></div>
    <div class="actions"><button class="btn primary" id="socBanquet" ${s.banquet.can ? "" : "disabled"}>${en ? "Hold banquet" : "设宴"}</button></div>
    <div class="muted">${escapeHtml(s.banquet.system.note || "")}</div>` : `<p class="muted">${en ? "No banquet custom here." : "此代宴俗资料未载。"}</p>`}
    <div class="section-title">${en ? "Censorate & remonstrance" : "监察与言路"}</div>
    ${s.censor && s.censor.known ? `<div class="row"><span class="k">${en ? "Office" : "台谏"}</span><span class="v">${escapeHtml(s.censor.system.office || "")}</span></div>
    <div class="row"><span class="k">${en ? "Method" : "言路"}</span><span class="v">${escapeHtml(s.censor.system.method || "")}</span></div>
    <div class="row"><span class="k">${en ? "Risk" : "风险"}</span><span class="v">${escapeHtml(s.censor.system.risk || "")}</span></div>
    <div class="actions"><button class="btn primary" id="socCensor" ${s.censor.can ? "" : "disabled"}>${en ? "Memorialize" : "上疏"}</button></div>
    <div class="muted">${s.censor.can ? escapeHtml(s.censor.system.note || "") : escapeHtml(s.censor.reason || "")}</div>` : `<p class="muted">${en ? "No censorate here." : "此代监察资料未载。"}</p>`}
    <div class="section-title">${en ? "Frontier & passes" : "边塞与关卡"}</div>
    ${s.frontier && s.frontier.known ? `<div class="row"><span class="k">${en ? "Place" : "所在"}</span><span class="v">${escapeHtml(s.frontier.region.name || "")} · ${escapeHtml(s.frontier.terrain || "")}</span></div>
    <div class="row"><span class="k">${en ? "Frontier" : "边地"}</span><span class="v">${s.frontier.frontier ? (en ? "yes" : "是") : (en ? "no" : "否")} · ${escapeHtml(s.frontier.system.label || "")}</span></div>
    <div class="row"><span class="k">${en ? "Threat" : "边患"}</span><span class="v">${escapeHtml(s.frontier.system.threat || "")}</span></div>
    <div class="row"><span class="k">${en ? "Trade" : "边市"}</span><span class="v">${escapeHtml(s.frontier.system.trade || "")}</span></div>
    <div class="actions"><button class="btn primary" id="socFrontierPatrol" ${s.frontier.canPatrol ? "" : "disabled"}>${en ? "Patrol frontier" : "巡边"}</button></div>
    <div class="muted">${escapeHtml(s.frontier.system.note || "")}</div>` : `<p class="muted">${en ? "No frontier data here." : "此代边防资料未载。"}</p>`}
    <div class="section-title">${en ? "Frontier war" : "边塞战事"}</div>
    ${s.battle && s.battle.known ? `<div class="row"><span class="k">${en ? "Enemies" : "敌情"}</span><span class="v">${escapeHtml((s.battle.system.enemies || []).join(" · "))}</span></div>
    <div class="row"><span class="k">${en ? "Defense" : "军防"}</span><span class="v">${escapeHtml(s.battle.system.defense || "")} · ${s.battle.frontier ? (en ? "frontier" : "边地") : (en ? "inland" : "内地")}</span></div>
    <div class="actions"><button class="btn primary" id="socBattle" ${s.battle.canFight ? "" : "disabled"}>${en ? "Join battle" : "随军出战"}</button></div>
    <div class="muted">${s.battle.canFight ? escapeHtml(s.battle.system.note || "") : escapeHtml(s.battle.reason || "")}</div>` : `<p class="muted">${en ? "No war here." : "此代战事资料未载。"}</p>`}
    <div class="section-title">${en ? "Disaster & relief" : "灾情与赈济"}</div>
    ${s.disaster && s.disaster.known ? `<div class="row"><span class="k">${en ? "Region" : "所在"}</span><span class="v">${escapeHtml(s.disaster.region || "")}</span></div>
    <div class="row"><span class="k">${en ? "Severity" : "灾情"}</span><span class="v">${escapeHtml(s.disaster.severityLabel)} · ${escapeHtml(s.disaster.hazard)} · ${en ? "prosperity" : "丰歉"} ${s.disaster.prosperity} · ${en ? "security" : "治安"} ${s.disaster.security}</span></div>
    <div class="row"><span class="k">${en ? "Relief" : "赈济"}</span><span class="v">${s.disaster.canRelief ? `${s.disaster.costBei} ${en ? "bei" : "贝"}` : (en ? "not needed" : "无需赈济")}</span></div>
    <div class="actions"><button class="btn primary" id="socRelief" ${s.disaster.canRelief ? "" : "disabled"}>${en ? "Relieve" : "赈济"}</button></div>
    <div class="muted">${escapeHtml((s.disaster.system.relief || []).join(" · "))}</div>` : `<p class="muted">${en ? "No disaster data here." : "此代荒政资料未载。"}</p>`}
    <div class="section-title">${en ? "Caravans & trade" : "商队与贸易"}</div>
    ${s.caravan && s.caravan.known ? `<div class="row"><span class="k">${en ? "Routes" : "商路"}</span><span class="v">${escapeHtml((s.caravan.system.routes || []).join(" · "))}</span></div>
    <div class="row"><span class="k">${en ? "Goods" : "大宗"}</span><span class="v">${escapeHtml((s.caravan.system.goods || []).join(" · "))} · ${en ? "min" : "起本"} ${s.caravan.minAmount} ${en ? "bei" : "贝"}</span></div>
    ${s.caravan.pending ? `<div class="row"><span class="k">${en ? "Caravan" : "在外商队"}</span><span class="v">${escapeHtml(s.caravan.pending.targetName || "")} · ${s.caravan.pending.amount} ${en ? "bei" : "贝"} · ${s.caravan.canCollect ? (en ? "returned" : "已返") : `${s.caravan.pending.readyInDays}${en ? "d" : "日"}`}</span></div><div class="actions"><button class="btn primary" id="socCaravanCollect" ${s.caravan.canCollect ? "" : "disabled"}>${en ? "Settle caravan" : "结算商队"}</button></div>` : `<div class="actions">${(s.caravan.routes || []).map((r) => `<button class="btn" data-caravan-route="${escapeHtml(r.regionId)}" data-name="${escapeHtml(r.name)}" ${s.caravan.canSend ? "" : "disabled"}>${en ? "Send to " : "往 "}${escapeHtml(r.name)} <small>${en ? "risk" : "险"} ${r.risk}</small></button>`).join("")}</div>`}` : `<p class="muted">${en ? "No caravan routes here." : "此代商路资料未载。"}</p>`}
    <div class="section-title">${en ? "Water transport" : "水运与船帮"}</div>
    ${s.shipping && s.shipping.known ? `<div class="row"><span class="k">${en ? "Vessels" : "船式"}</span><span class="v">${escapeHtml((s.shipping.system.vessels || []).join(" · "))}</span></div>
    <div class="row"><span class="k">${en ? "Waterways" : "水程"}</span><span class="v">${escapeHtml((s.shipping.system.routes || []).join(" · "))} · ${en ? "min" : "起本"} ${s.shipping.minAmount} ${en ? "bei" : "贝"}</span></div>
    ${s.shipping.pending ? `<div class="row"><span class="k">${en ? "At sea" : "在外船"}</span><span class="v">${escapeHtml(s.shipping.pending.targetName || "")} · ${s.shipping.pending.amount} ${en ? "bei" : "贝"} · ${s.shipping.canCollect ? (en ? "returned" : "已返") : `${s.shipping.pending.readyInDays}${en ? "d" : "日"}`}</span></div><div class="actions"><button class="btn primary" id="socShippingCollect" ${s.shipping.canCollect ? "" : "disabled"}>${en ? "Settle ship" : "结算船运"}</button></div>` : (s.shipping.routes && s.shipping.routes.length ? `<div class="actions">${s.shipping.routes.map((r) => `<button class="btn" data-shipping-route="${escapeHtml(r.regionId)}" data-name="${escapeHtml(r.name)}" ${s.shipping.canSend ? "" : "disabled"}>${en ? "Sail to " : "往 "}${escapeHtml(r.name)} <small>${en ? "risk" : "险"} ${r.risk}</small></button>`).join("")}</div>` : `<p class="muted">${en ? "No waterway here." : "此处不通水路。"}</p>`)}` : `<p class="muted">${en ? "No shipping data here." : "此代水运资料未载。"}</p>`}
    <div class="section-title">${en ? "Festivals & fairs" : "岁时节庆"}</div>
    ${s.festivalActivity && s.festivalActivity.festival ? `<div class="row"><span class="k">${en ? "Now" : "今节"}</span><span class="v">${escapeHtml(s.festivalActivity.festival.label || "")} · ${escapeHtml(s.festivalActivity.festival.effect || "")}</span></div>
    <div class="row"><span class="k">${en ? "Market" : "市集"}</span><span class="v">${s.festivalActivity.festival.marketOpen ? (en ? "open" : "开") : (en ? "closed" : "闭")} · ${en ? "price ×" : "物价 ×"}${s.festivalActivity.festival.priceMultiplier}${s.festivalActivity.festival.marriage ? ` · ${en ? "marriage window" : "议婚窗口"}` : ""}</span></div>
    <div class="actions"><button class="btn primary" id="socFestivalJoin" ${s.festivalActivity.canJoin ? "" : "disabled"}>${en ? "Join" : "赴节"}</button></div>
    <div class="muted">${s.festivalActivity.canJoin ? "" : escapeHtml(s.festivalActivity.reason || "")}</div>` : `<p class="muted">${en ? "No festival now." : "近日无节。"}</p>`}
    <div class="section-title">${en ? "Great event of the realm" : "天下大事"}</div>
    ${great && (great.history || []).length ? `<div class="world-great-history"><b>${en ? "Past events" : "已往大事"}</b>${(great.history || []).slice(-4).map((x) => `<button class="btn" data-great-detail="${escapeHtml(x.id || "")}">${escapeHtml(x.label || "")} · ${x.fund}/${x.target}</button>`).join("")}</div>` : ""}
    ${great && (great.events || []).length ? `<div class="world-great-list">${(great.events || []).filter((x) => x.active).map((x) => `<div class="world-great-row"><div><b>${escapeHtml(x.label || "")}</b><span>${escapeHtml(x.phase || "")} · ${x.fund} / ${x.target} · ${escapeHtml(x.effect || "")}${x.contributors ? " · " + (x.topContributors || []).map((t) => t.name).filter(Boolean).slice(0, 3).join("/") + (en ? " +" : "") : ""}${x.myContribution ? " · " + (en ? "you: " + x.myContribution : "你已出 " + x.myContribution) : ""}</span></div><div class="world-great-actions"><button class="btn primary" data-great-event="${escapeHtml(x.id || "")}" data-great-kind="money">${en ? "Give" : "出资"} ${great.costBei} ${en ? "bei" : "贝"}</button><button class="btn" data-great-event="${escapeHtml(x.id || "")}" data-great-kind="grain">${en ? "Give grain" : "出粮"} 2 ${en ? "dou" : "斗"}</button><button class="btn" data-great-event="${escapeHtml(x.id || "")}" data-great-kind="labor">${en ? "Give labor" : "出工"} ${en ? "1h" : "一时辰"}</button><button class="btn" data-great-detail="${escapeHtml(x.id || "")}">${en ? "Details" : "详情"}</button></div><div class="event-progress"><i style="width:${Math.round((Number(x.progress) || 0) * 100)}%"></i></div></div>`).join("")}${(great.events || []).filter((x) => !x.active).map((x) => `<div class="world-great-row done"><div><b>${escapeHtml(x.label || "")}</b><span>${en ? "settled" : "已结算"} · ${x.fund} / ${x.target} · ${escapeHtml(x.effect || "")}</span></div><span class="world-great-done">${en ? "done" : "已了"}</span></div>`).join("")}</div>` : `<p class="muted">${en ? "No great event now." : "天下暂无大事。"}</p>`}
    <div class="section-title">${en ? "Family & children" : "家庭与子嗣"}</div>
    ${familyLife ? `<div class="row"><span class="k">${en ? "Spouse" : "配偶"}</span><span class="v">${familyLife.spouse ? escapeHtml(familyLife.spouse.name) + " · " + familyLife.spouse.ageGy + (en ? "y" : "岁") : (en ? "none" : "未娶/未嫁")}</span></div>
    <div class="row"><span class="k">${en ? "Children" : "子女"}</span><span class="v">${(familyLife.children || []).map((c) => escapeHtml(c.name) + (en ? "" : " " + c.ageGy + "岁") + (c.education ? (en ? " · edu " + c.education : " · 学" + c.education) : "")).join(" · ") || (en ? "none" : "无")}</span></div>
    <div class="row"><span class="k">${en ? "Heir" : "承嗣"}</span><span class="v">${familyLife.heirId ? escapeHtml(((familyLife.children || []).find((c) => c.isHeir) || {}).name || (en ? "named" : "已立")) : ((familyLife.children || []).length ? (en ? "not named" : "未立") : "—")}</span></div>
    ${familyLife.household ? `<div class="row"><span class="k">${en ? "Household" : "户产"}</span><span class="v">${en ? "land " + familyLife.household.landMu + " mu · grain " + familyLife.household.grainDou + " dou · debt " + familyLife.household.debtBei : "田 " + familyLife.household.landMu + " 亩 · 粮 " + familyLife.household.grainDou + " 斗 · 欠 " + familyLife.household.debtBei + " 贝"}</span></div>` : ""}
    <div class="row"><span class="k">${en ? "Pregnancy" : "身孕"}</span><span class="v">${familyLife.pregnancy && familyLife.pregnancy.active ? (en ? "expecting" : "有孕") + (familyLife.pregnancy.pregnancy && familyLife.pregnancy.pregnancy.canBirth ? (en ? " · ready" : " · 可生产") : "") : (en ? "none" : "无")}</span></div>
    <div class="actions">
      ${familyLife.canMarry ? `<button class="btn primary" id="socFamilyMarry">${en ? "Arrange marriage" : "托媒成婚"}</button>` : ""}
      ${familyLife.canTryChild && !(familyLife.pregnancy && familyLife.pregnancy.active) ? `<button class="btn" id="socFamilyChild">${en ? "Try for child" : "求子"}</button>` : ""}
      ${familyLife.pregnancy && familyLife.pregnancy.active && familyLife.pregnancy.pregnancy && familyLife.pregnancy.pregnancy.canBirth ? `<button class="btn primary" id="socFamilyBirth">${en ? "Give birth" : "生产"}</button>` : ""}
      ${familyLife.canAdopt ? `<button class="btn" id="socFamilyAdopt">${en ? "Adopt heir" : "过继/立嗣"}</button>` : ""}
      <button class="btn" id="socFamilyDetail">${en ? "Family" : "家族详情"}</button>
    </div>
    ${familyLife.heirId ? "" : ((familyLife.children || []).length ? `<div class="actions">${(familyLife.children || []).map((c) => `<button class="btn" data-heir-child="${escapeHtml(c.characterId)}">${en ? "Name heir: " : "立嗣："}${escapeHtml(c.name)}</button>`).join("")}</div>` : "")}
    ${(familyLife.children || []).some((c) => c.canTeach) ? `<div class="actions">${(familyLife.children || []).filter((c) => c.canTeach).map((c) => `<button class="btn" data-teach-child="${escapeHtml(c.characterId)}">${en ? "Teach: " : "教子："}${escapeHtml(c.name)}</button>`).join("")}</div>` : ""}
    ${(familyLife.children || []).some((c) => c.canComingOfAge) ? `<div class="actions">${(familyLife.children || []).filter((c) => c.canComingOfAge).map((c) => `<button class="btn" data-come-age="${escapeHtml(c.characterId)}">${en ? "Coming of age: " : "成年礼："}${escapeHtml(c.name)}</button>`).join("")}</div>` : ""}
    ${(familyLife.children || []).some((c) => c.canArrangeMarriage) ? `<div class="actions">${(familyLife.children || []).filter((c) => c.canArrangeMarriage).map((c) => `<button class="btn" data-child-marry="${escapeHtml(c.characterId)}">${en ? "Arrange marriage: " : "为子女议婚："}${escapeHtml(c.name)}</button>`).join("")}</div>` : ""}
    ${(familyLife.children || []).some((c) => c.canIndependence) ? `<div class="actions">${(familyLife.children || []).filter((c) => c.canIndependence).map((c) => `<button class="btn" data-child-independent="${escapeHtml(c.characterId)}">${en ? "Set up household: " : "分家另过："}${escapeHtml(c.name)}</button>`).join("")}</div>` : ""}` : `<p class="muted">${en ? "No family record." : "暂无家庭记录。"}</p>`}
    ${familyLife ? `<div class="section-title">${en ? "Household in three dimensions" : "家宅星图"}</div>
    <div class="world-map-toolbar"><button type="button" class="btn" id="house3dToggle">${en ? "3D household" : "三维家谱"}</button><span>${en ? "The household, drawn as a constellation" : "把这一户人家，绘成一座星图"}</span></div>
    <div class="world3d-host" id="house3dHost" style="height:360px" hidden></div>` : ""}
    <div class="section-title">${en ? "Clan estate" : "宗族义庄"}</div>
    ${s.clanEstate && s.clanEstate.active ? `<div class="row"><span class="k">${escapeHtml(s.clanEstate.zong || "")}</span><span class="v">${escapeHtml(s.clanEstate.name || "义庄")} · ${en ? "land" : "族田"} ${s.clanEstate.landMu} · ${en ? "fund" : "公账"} ${s.clanEstate.fundBei} ${en ? "bei" : "贝"}</span></div>
    <div class="actions"><button class="btn" id="socClanContribute">${en ? "Contribute" : "入义庄"}</button><button class="btn" id="socClanRelief">${en ? "Draw relief" : "支领"}</button><button class="btn" id="socClanLand">${en ? "Buy clan land" : "置族田"}</button><button class="btn" id="socClanSchool">${en ? "Clan scholarship" : "领助学"}</button><button class="btn" id="socClanApply">${en ? "Apply relief" : "申请支领"}</button><button class="btn" id="socClanRules">${en ? "Amend rules" : "修订族规"}</button></div>
    <div class="muted">${escapeHtml((s.clanEstate.ruleTexts || []).join(" · "))}</div>
    ${(s.clanEstate.ledger || []).length ? `<div class="clan-ledger">${(s.clanEstate.ledger || []).slice(0, 5).map((x) => `<div class="clan-ledger-row"><span>${escapeHtml(x.text || "")}</span><em>${x.amount ? (x.amount > 0 ? "+" : "") + x.amount : ""}</em></div>`).join("")}</div>` : ""}
    ${(s.clanEstate.applications || []).length ? `<div class="clan-apps">${(s.clanEstate.applications || []).map((a) => `<div class="clan-app"><b>${escapeHtml(a.applicantName || "")}</b><span>${escapeHtml(a.reason || "")} · ${a.amount} ${en ? "bei" : "贝"} · ${a.supporters}/${a.supportNeeded}</span><button class="btn" data-clan-support="${escapeHtml(a.id)}">${en ? "Support" : "附议"}</button></div>`).join("")}</div>` : ""}` : `<p class="muted">${en ? "No clan estate." : "此身无宗族义庄。"}</p>`}
    <div class="section-title">${en ? "Local public event" : "地方公共事件"}</div>
    ${s.publicEvent && s.publicEvent.active ? `<div class="row"><span class="k">${escapeHtml(s.publicEvent.region || "")}</span><span class="v">${escapeHtml(s.publicEvent.label || "")}</span></div>
    <div class="row"><span class="k">${en ? "Fund" : "份子"}</span><span class="v">${s.publicEvent.fund} / ${s.publicEvent.target} · ${escapeHtml(s.publicEvent.effect || "")}</span></div>
    <div class="actions"><button class="btn primary" id="socPublicContribute">${en ? "Contribute" : "出资"} ${s.publicEvent.costBei} ${en ? "bei" : "贝"}</button></div>` : `<p class="muted">${en ? "No public event here." : "此地暂无公共事件。"}</p>`}
    <div class="section-title">${en ? "Festival calendar" : "岁时日历"}</div>
    ${s.calendar ? `<div class="row"><span class="k">${en ? "Today" : "今月"}</span><span class="v">${s.calendar.month}${en ? "/" : "月"}${s.calendar.day}${en ? "" : "日"}</span></div><div class="soc-tags">${(s.calendar.next || []).map((f) => `<span class="soc-tag">${escapeHtml(f.label)} · ${f.daysUntil}${en ? "d" : "日"}</span>`).join("")}</div>` : `<p class="muted">${en ? "No calendar." : "暂无岁时日历。"}</p>`}
    <div class="section-title">${en ? "Titles & achievements" : "成就与称号"}</div>
    <div class="soc-tags">${(s.achievements && s.achievements.achievements || []).map((a) => `<span class="soc-tag ${a.done ? "done" : ""}" title="${escapeHtml(a.title)} ${a.value}/${a.need}">${escapeHtml(a.title)}${a.claimed ? " ✓" : (a.done ? " ·可领" : ` ${a.value}/${a.need}`)}</span>`).join("")}</div>
    ${(s.achievements && s.achievements.achievements || []).filter((a) => a.done && !a.claimed).length ? `<div class="actions">${(s.achievements.achievements || []).filter((a) => a.done && !a.claimed).map((a) => `<button class="btn primary" data-achievement-claim="${escapeHtml(a.id)}">${en ? "Claim " : "领取 "}${escapeHtml(a.title)}</button>`).join("")}</div>` : ""}
    <div class="section-title">${en ? "Examinations & office" : "选官与科举"}</div>
    ${s.exam && s.exam.known ? `<div class="row"><span class="k">${en ? "Route" : "选官"}</span><span class="v">${escapeHtml(en ? (s.exam.system.labelEn || s.exam.system.label || "") : (s.exam.system.label || ""))}</span></div>
    <div class="row"><span class="k">${en ? "Degrees" : "功名"}</span><span class="v">${escapeHtml((s.exam.degrees || []).join(" · "))}${s.exam.degree ? ` · ${en ? "now" : "现"} ${escapeHtml(s.exam.degree)}` : ""}</span></div>
    <div class="row"><span class="k">${en ? "Attempts" : "应举"}</span><span class="v">${s.exam.attempts} · ${s.exam.costBei} ${en ? "bei" : "贝"}${s.exam.can ? "" : ` · ${escapeHtml(s.exam.reason || "")}`}</span></div>
    <div class="actions"><button class="btn primary" id="socExam" ${s.exam.can ? "" : "disabled"}>${en ? "Sit examination" : "应举"}</button></div>
    <div class="muted">${escapeHtml(s.exam.system.method || "")}</div>` : `<p class="muted">${en ? "No examination route here." : "此代暂无科举/选官。"}</p>`}
    <div class="section-title">${en ? "Law & litigation" : "刑名诉讼"}</div>
    ${s.law && s.law.known ? `<div class="row"><span class="k">${en ? "Court" : "官司"}</span><span class="v">${escapeHtml(s.law.court || "")}</span></div>
    <div class="row"><span class="k">${en ? "Code" : "律法"}</span><span class="v">${escapeHtml(s.law.code || "")}</span></div>
    <div class="muted">${escapeHtml(s.law.trial || "")}</div>
    <div class="actions"><button class="btn" data-law-case="land:file">${en ? "Land suit" : "田土告官"}</button><button class="btn" data-law-case="debt:mediate">${en ? "Debt mediation" : "债务调处"}</button><button class="btn" data-law-case="theft:file">${en ? "Report theft" : "失窃告官"}</button></div>` : `<p class="muted">${en ? "No court here." : "此处暂无官司可打。"}</p>`}
    <div class="section-title">${en ? "Social finance" : "社会化金融"}</div>
    <div class="row"><span class="k">${en ? "Currency" : "通行"}</span><span class="v">${escapeHtml((state.economy && (state.economy.currency || "")) || "贝")}</span></div>
    <div class="row"><span class="k">${en ? "Debt" : "欠款"}</span><span class="v">${s.finance.debtBei}</span></div>
    <div class="row"><span class="k">${en ? "Credit" : "信用"}</span><span class="v">${s.finance.credit} · ${en ? "limit" : "可借"} ${s.finance.loanLimitBei}</span></div>
    <div class="row"><span class="k">${en ? "Loan" : "本期贷款"}</span><span class="v">${s.finance.loan && s.finance.loan.active ? `${en ? "rate" : "月息"} ${(Number(s.finance.loan.rateMonthly || 0) * 100).toFixed(1)}% · ${en ? "due in" : "到期"} ${s.finance.loan.dueInDays}${en ? "d" : "日"}` : (en ? "none" : "无")}${s.finance.loan && s.finance.loan.overdueDays ? ` · ${en ? "overdue" : "逾期"} ${s.finance.loan.overdueDays}${en ? "d" : "日"}` : ""}</span></div>
    <div class="actions"><button class="btn" id="socBorrow">${en ? "Borrow" : "借贷"}</button><button class="btn" id="socRepay">${en ? "Repay" : "还债"}</button></div>
    <div class="section-title">${en ? "Polity & military" : "政体与军事"}</div>
    <div class="row"><span class="k">${en ? "State" : "国"}</span><span class="v">${escapeHtml(s.polity.state)}</span></div>
    <div class="row"><span class="k">${en ? "Office" : "职官"}</span><span class="v">${escapeHtml(s.polity.office)} · ${en ? "merit" : "军功"} ${s.polity.merit || 0}</span></div>
    <div class="row"><span class="k">${en ? "Service" : "军役"}</span><span class="v">${escapeHtml(s.polity.military)}</span></div>
    <div class="row"><span class="k">${en ? "Tax" : "赋税"}</span><span class="v">${escapeHtml(s.polity.tax)}</span></div>
    <div class="actions">
      ${(s.polity.canServe || s.polity.military === "服役") ? `<button class="btn" id="socMilitary">${en ? "Enlist / return" : "应役 / 归田"}</button>` : ""}
      ${s.polity.canDrill ? `<button class="btn" id="socDrill">${en ? "Drill" : "操练"}</button>` : ""}
      <button class="btn" id="socApply">${en ? "Seek office" : "求官"}</button>
    </div>
    <div class="section-title">${en ? "Local worthies" : "本里乡贤"}</div>
    ${worthyHtml || `<p class="muted">${en ? "No inscriptions yet." : "尚无乡贤记述。"}</p>`}
    ${eraId ? `<div class="actions"><a class="btn" href="/share/era/${encodeURIComponent(eraId)}" target="_blank" rel="noopener">${en ? "Era chronicle" : "本纪元志"}</a></div>` : ""}
    <p class="muted">${escapeHtml(s.note)}</p>`;
  $$("[data-occ]").forEach((b) => b.addEventListener("click", async () => {
    try { await api("/v1/society/occupation", { method: "POST", body: JSON.stringify({ occupationId: b.dataset.occ, locale: state.lang }) }); renderSociety(); }
    catch (err) { appendText(`（${err.message || "职业不可改"}）`); }
  }));
  $("#socFarm")?.addEventListener("click", () => { closeDrawer(); send("下田", "farm"); });
  $("#socLease")?.addEventListener("click", async () => {
    const mu = await uiPrompt(en ? "How many mu to lease in? (1 mu = 0.5 bei deposit)" : "佃入几亩田？（每亩押贝0.5）", "5", { title: en ? "Lease land" : "佃田" });
    if (!mu) return;
    try { await api("/v1/agrarian/lease", { method: "POST", body: JSON.stringify({ action: "take", mu: Number(mu), locale: state.lang }) }); renderSociety(); }
    catch (err) { appendText(`（${err.message || "佃田失败"}）`); }
  });
  $("#socIrrigate")?.addEventListener("click", async () => {
    const mu = await uiPrompt(en ? "How many mu to irrigate? (2 bei/mu)" : "修几亩水浇地？（每亩2贝）", "2", { title: en ? "Irrigation" : "水利" });
    if (!mu) return;
    try { await api("/v1/agrarian/irrigate", { method: "POST", body: JSON.stringify({ mu: Number(mu), locale: state.lang }) }); renderSociety(); }
    catch (err) { appendText(`（${err.message || "水利失败"}）`); }
  });
  $("#socDrill")?.addEventListener("click", async () => {
    try { await api("/v1/career/drill", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); renderSociety(); }
    catch (err) { appendText(`（${err.message || "操练失败"}）`); }
  });
  $("#socApply")?.addEventListener("click", async () => {
    try { await api("/v1/career/apply", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); renderSociety(); }
    catch (err) { appendText(`（${err.message || "求官失败"}）`); }
  });
  const money = async (action) => {
    const rate = s.finance.loan && s.finance.loan.active ? (Number(s.finance.loan.rateMonthly || 0) * 100).toFixed(1) + "%" : "";
    const v = await uiPrompt(en ? "Amount in bei" : "贝数", "5", { title: en ? "Social finance" + (rate ? " · monthly " + rate : "") : "钱法" + (rate ? " · 月息 " + rate : "") });
    if (!v) return;
    try { await api("/v1/society/finance", { method: "POST", body: JSON.stringify({ action, amount: Number(v), locale: state.lang }) }); renderSociety(); }
    catch (err) { appendText(`（${err.message || "钱法失败"}）`); }
  };
  $("#socTaxPay")?.addEventListener("click", async () => {
    try { await api("/v1/fiscal/pay", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); renderSociety(); }
    catch (err) { appendText(`（${err.message || "纳税失败，可改应役"}）`); }
  });
  $("#socCorvee")?.addEventListener("click", async () => {
    try { await api("/v1/fiscal/corvee", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); renderSociety(); }
    catch (err) { appendText(`（${err.message || "应役失败"}）`); }
  });
  $("#socFamilyMarry")?.addEventListener("click", openMarriageCandidates);
  $("#socFamilyChild")?.addEventListener("click", async () => {
    try { const r = await api("/v1/family/try_child", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(r.message || (en ? "You try for a child." : "你们议定求子。")); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法求子"}）`); }
  });
  $("#socFamilyAdopt")?.addEventListener("click", async () => {
    if (!(await uiConfirm(en ? "Adopt a clan child as heir?" : "过继一名同宗幼子/幼女为嗣？"))) return;
    try { const r = await api("/v1/family/adopt", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(r.message || (en ? "The child is adopted." : "过继礼成，家中有了承继。")); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法过继"}）`); }
  });
  $("#socFamilyBirth")?.addEventListener("click", async () => {
    try { const r = await api("/v1/family/birth", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(r.message || (en ? "A child is born." : "孩子出生了。")); renderSociety(); }
    catch (err) { appendText(`（${err.message || "尚未足月"}）`); }
  });
  $$("[data-child-independent]").forEach((b) => b.addEventListener("click", async () => {
    if (!(await uiConfirm(en ? "Let this child set up a separate household?" : "让此子女分家另过？"))) return;
    try { const r = await api("/v1/family/child/independent", { method: "POST", body: JSON.stringify({ childId: b.dataset.childIndependent }) }); appendText(r.message || (en ? "The child has a new household." : "子女已另立一户。")); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法分家"}）`); }
  }));
  $$("[data-child-marry]").forEach((b) => b.addEventListener("click", async () => {
    if (!(await uiConfirm(en ? "Arrange a marriage for this child?" : "为子女议定婚事？"))) return;
    try { const r = await api("/v1/family/child/marry", { method: "POST", body: JSON.stringify({ childId: b.dataset.childMarry }) }); appendText(r.message || (en ? "The marriage is arranged." : "婚事议定。")); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法议婚"}）`); }
  }));
  $$("[data-come-age]").forEach((b) => b.addEventListener("click", async () => {
    if (!(await uiConfirm(en ? "Hold the coming-of-age rite?" : "为子女行成年礼？"))) return;
    try { const r = await api("/v1/family/coming-of-age", { method: "POST", body: JSON.stringify({ childId: b.dataset.comeAge }) }); appendText(r.message || (en ? "The rite is held." : "成年礼已成。")); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法行成年礼"}）`); }
  }));
  $$("[data-teach-child]").forEach((b) => b.addEventListener("click", async () => {
    try { const r = await api("/v1/family/teach", { method: "POST", body: JSON.stringify({ childId: b.dataset.teachChild }) }); appendText(r.message || (en ? "You taught the child." : "你教了子女一课。")); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法教子"}）`); }
  }));
  $$("[data-heir-child]").forEach((b) => b.addEventListener("click", async () => {
    if (!(await uiConfirm(en ? "Name this child as heir?" : "立此子为嗣？"))) return;
    try { const r = await api("/v1/family/heir", { method: "POST", body: JSON.stringify({ childId: b.dataset.heirChild }) }); appendText(en ? `${r.heirName} is named heir.` : `已立${r.heirName}为嗣。`); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法立嗣"}）`); }
  }));
  $("#socFamilyDetail")?.addEventListener("click", () => { closeDrawer(); openDrawer("family"); });
  const house3dHost = $("#house3dHost");
  const house3dToggle = $("#house3dToggle");
  const disposeHouse3d = () => {
    if (state.house3d) { try { state.house3d.dispose(); } catch { /* ignore */ } state.house3d = null; }
    if (house3dHost) house3dHost.hidden = true;
    if (house3dToggle) house3dToggle.textContent = en ? "3D household" : "三维家谱";
  };
  house3dToggle?.addEventListener("click", async () => {
    if (state.house3d) { disposeHouse3d(); return; }
    house3dToggle.disabled = true; house3dToggle.textContent = en ? "Loading…" : "加载中…";
    try {
      if (!house3dHost.clientHeight) house3dHost.style.height = window.innerWidth < 620 ? "320px" : "360px";
      const mod = await import(`./household3d.js?v=${APP_VERSION}`);
      house3dHost.hidden = false;
      state.house3d = mod.mountHousehold3D(house3dHost, familyLife || {}, {
        locale: state.lang,
        playerId: (state.character && state.character.characterId) || "",
      });
      if (state.house3d) house3dHost.scrollIntoView({ block: "center", behavior: "smooth" });
      house3dToggle.textContent = state.house3d ? (en ? "Hide 3D household" : "收起三维家谱") : (en ? "3D household" : "三维家谱");
    } catch (err) { disposeHouse3d(); appendText(`（${en ? "3D household unavailable" : "三维家谱不可用"}：${err.message || ""}）`); house3dToggle.textContent = en ? "3D household" : "三维家谱"; }
    finally { house3dToggle.disabled = false; }
  });
  $$("[data-great-event]").forEach((b) => b.addEventListener("click", async () => {
    try { const res = await api("/v1/world/great-event/contribute", { method: "POST", body: JSON.stringify({ locale: state.lang, eventId: b.dataset.greatEvent || "", kind: b.dataset.greatKind || "money" }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法出资"}）`); }
  }));
  $("#socClanContribute")?.addEventListener("click", async () => {
    const v = await uiPrompt(en ? "How much to contribute?" : "入义庄多少贝？", "2", { title: en ? "Clan estate" : "宗族义庄" });
    if (!v) return;
    try { await api("/v1/clan/contribute", { method: "POST", body: JSON.stringify({ amount: Number(v) }) }); appendText(en ? "You contributed to the clan estate." : "你往义庄里添了一笔。"); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法入义庄"}）`); }
  });
  $("#socClanRelief")?.addEventListener("click", async () => {
    try { await api("/v1/clan/relief", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(en ? "You drew relief from the clan estate." : "你从义庄支领了一份。"); renderSociety(); }
    catch (err) { appendText(`（${err.message || "义庄公账不足"}）`); }
  });
  $("#socClanRules")?.addEventListener("click", async () => {
    const rules = (s.clanEstate && s.clanEstate.rules) || {};
    const contribution = await uiPrompt(en ? "Contribution rule" : "捐输族规", rules.contribution || "", { title: en ? "Amend clan rules" : "修订族规" });
    if (contribution == null) return;
    const relief = await uiPrompt(en ? "Relief rule" : "支领族规", rules.relief || "", { title: en ? "Amend clan rules" : "修订族规" });
    if (relief == null) return;
    const school = await uiPrompt(en ? "School rule" : "助学族规", rules.school || "", { title: en ? "Amend clan rules" : "修订族规" });
    if (school == null) return;
    try { await api("/v1/clan/rules", { method: "POST", body: JSON.stringify({ contribution, relief, school }) }); appendText(en ? "The clan rules are amended." : "族规已修订，族中照此执行。"); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法修订"}）`); }
  });
  $("#socClanApply")?.addEventListener("click", async () => {
    const reason = await uiPrompt(en ? "Reason (孤寡/婚丧/急难/读书)" : "事由（孤寡/婚丧/急难/读书）", "急难", { title: en ? "Apply relief" : "申请支领" });
    if (!reason) return;
    const amount = await uiPrompt(en ? "Amount (max 3)" : "数额（最多3贝）", "2", { title: en ? "Apply relief" : "申请支领" });
    if (!amount) return;
    try { await api("/v1/clan/apply", { method: "POST", body: JSON.stringify({ reason, amount: Number(amount) }) }); appendText(en ? "The clan will discuss your request." : "你的申请已递到族中，等族人附议。"); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法申请"}）`); }
  });
  $$("[data-clan-support]").forEach((b) => b.addEventListener("click", async () => {
    try { await api("/v1/clan/support", { method: "POST", body: JSON.stringify({ applicationId: b.dataset.clanSupport }) }); appendText(en ? "You seconded the request." : "你附议了这份申请。"); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法附议"}）`); }
  }));
  $("#socClanLand")?.addEventListener("click", async () => {
    const v = await uiPrompt(en ? "How many mu? (8 bei/mu from the fund)" : "置几亩族田？（每亩8贝，从公账出）", "1", { title: en ? "Clan land" : "族田" });
    if (!v) return;
    try { await api("/v1/clan/buy-land", { method: "POST", body: JSON.stringify({ mu: Number(v) }) }); appendText(en ? "The clan purchased land." : "义庄置了一亩族田。"); renderSociety(); }
    catch (err) { appendText(`（${err.message || "公账不足"}）`); }
  });
  $("#socClanSchool")?.addEventListener("click", async () => {
    try { await api("/v1/clan/scholarship", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(en ? "The clan fund supported your studies." : "义庄公账出了你这一期的束脩。"); renderSociety(); }
    catch (err) { appendText(`（${err.message || "本期已领或公账不足"}）`); }
  });
  $("#socPublicContribute")?.addEventListener("click", async () => {
    try { const res = await api("/v1/world/public-event/contribute", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法出资"}）`); }
  });
  $("#socFestivalJoin")?.addEventListener("click", async () => {
    try { const res = await api("/v1/festival/join", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "近日无节"}）`); }
  });
  $$("[data-achievement-claim]").forEach((b) => b.addEventListener("click", async () => {
    try { const res = await api("/v1/achievements/claim", { method: "POST", body: JSON.stringify({ id: b.dataset.achievementClaim, locale: state.lang }) }); appendText(`（${en ? "Title gained: " : "得称号："}${res.title || ""}）`); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法领取"}）`); }
  }));
  $$("[data-shipping-route]").forEach((b) => b.addEventListener("click", async () => {
    const v = await uiPrompt(en ? "How much cargo? (min 5)" : "本钱几何？（至少 5 贝）", "5", { title: en ? "Ship to " + b.dataset.name : "船往" + b.dataset.name });
    if (!v) return;
    try { const res = await api("/v1/shipping/send", { method: "POST", body: JSON.stringify({ target: b.dataset.shippingRoute, amount: Number(v), locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "船未能出发"}）`); }
  }));
  $("#socShippingCollect")?.addEventListener("click", async () => {
    try { const res = await api("/v1/shipping/collect", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "船未归"}）`); }
  });
  $$("[data-caravan-route]").forEach((b) => b.addEventListener("click", async () => {
    const v = await uiPrompt(en ? "How much silver to send? (min 3)" : "本钱几何？（至少 3 贝）", "3", { title: en ? "Caravan to " + b.dataset.name : "商队往" + b.dataset.name });
    if (!v) return;
    try { const res = await api("/v1/caravan/send", { method: "POST", body: JSON.stringify({ target: b.dataset.caravanRoute, amount: Number(v), locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "商队未能出发"}）`); }
  }));
  $("#socCaravanCollect")?.addEventListener("click", async () => {
    try { const res = await api("/v1/caravan/collect", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "商队未归"}）`); }
  });
  $("#socBattle")?.addEventListener("click", async () => {
    try { const res = await api("/v1/battle/join", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "不能出战"}）`); }
  });
  $("#socRelief")?.addEventListener("click", async () => {
    try { const res = await api("/v1/disaster/relief", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法赈济"}）`); }
  });
  $("#socFrontierPatrol")?.addEventListener("click", async () => {
    try { const res = await api("/v1/frontier/patrol", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法巡边"}）`); }
  });
  $("#socCensor")?.addEventListener("click", async () => {
    try { const res = await api("/v1/censor/remonstrate", { method: "POST", body: JSON.stringify({ kind: "corruption", locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "上疏不成"}）`); }
  });
  $("#socBanquet")?.addEventListener("click", async () => {
    try { const res = await api("/v1/banquet/hold", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "无法设宴"}）`); }
  });
  $("#socStudy")?.addEventListener("click", async () => {
    try { const res = await api("/v1/school/study", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "读书不成"}）`); }
  });
  $("#socRitual")?.addEventListener("click", async () => {
    try { const res = await api("/v1/ritual/perform", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "行礼不成"}）`); }
  });
  $("#socMilitaryPay")?.addEventListener("click", async () => {
    try { await api("/v1/military/pay", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); renderSociety(); }
    catch (err) { appendText(`（${err.message || "未能领饷"}）`); }
  });
  $("#socPatrol")?.addEventListener("click", async () => {
    try { const res = await api("/v1/military/patrol", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(res.text || ""); renderSociety(); }
    catch (err) { appendText(`（${err.message || "未能巡防"}）`); }
  });
  $("#socExam")?.addEventListener("click", async () => {
    try {
      const res = await api("/v1/exam/attempt", { method: "POST", body: JSON.stringify({ locale: state.lang }) });
      appendText(res.text || "");
      renderSociety();
    } catch (err) { appendText(`（${err.message || "应举失败"}）`); }
  });
  $$("[data-law-case]").forEach((b) => b.addEventListener("click", async () => {
    const [kind, strategy] = String(b.dataset.lawCase || "").split(":");
    try {
      const res = await api("/v1/law/case", { method: "POST", body: JSON.stringify({ kind, strategy, locale: state.lang }) });
      appendText(res.text || "");
      renderSociety();
    } catch (err) { appendText(`（${err.message || "此案不可告"}）`); }
  }));
  $("#socBorrow")?.addEventListener("click", () => money("borrow"));
  $("#socRepay")?.addEventListener("click", () => money("repay"));
  $("#socMilitary")?.addEventListener("click", async () => {
    const action = s.polity.military === "服役" ? "leave" : "join";
    try { await api("/v1/society/military", { method: "POST", body: JSON.stringify({ action, locale: state.lang }) }); renderSociety(); }
    catch (err) { appendText(`（${err.message || "不可应役"}）`); }
  });
}

async function loadPregnancy(box, en, refresh) {
  if (!box) return;
  try {
    const data = await api("/v1/family/pregnancy");
    if (!data.active || !data.pregnancy) { box.innerHTML = ""; return; }
    const p = data.pregnancy;
    if (p.state === "pending") {
      if (p.needsConsent) {
        box.innerHTML = `<div class="card"><div class="name">${en ? "A child is proposed" : "有人与你议求生子"}</div><div class="muted">${en ? "Your spouse asks whether to try for a child." : "配偶与你议定求子；应允后即可怀孕。"}</div><div class="actions"><button class="btn primary" id="pregAccept">${en ? "Accept" : "应允"}</button><button class="btn" id="pregDecline">${en ? "Decline" : "谢绝"}</button></div></div>`;
        $("#pregAccept")?.addEventListener("click", async () => {
          try { await api("/v1/family/pregnancy/respond", { method: "POST", body: JSON.stringify({ pregnancyId: p.pregnancyId, accept: true, locale: state.lang }) }); await loadPregnancy(box, en, refresh); } catch (err) { appendText(`（${err.message || "无法应允"}）`); }
        });
        $("#pregDecline")?.addEventListener("click", async () => {
          try { await api("/v1/family/pregnancy/respond", { method: "POST", body: JSON.stringify({ pregnancyId: p.pregnancyId, accept: false, locale: state.lang }) }); await loadPregnancy(box, en, refresh); } catch (err) { appendText(`（${err.message || "无法谢绝"}）`); }
        });
      } else {
        box.innerHTML = `<div class="card"><div class="name">${en ? "Awaiting your spouse" : "等配偶应允"}</div><div class="muted">${en ? "Your spouse has been asked to consent to trying for a child." : "你已向配偶提起求子，待其应允。"}</div></div>`;
      }
      return;
    }
    if (p.state === "pregnant" && p.canBirth) {
      box.innerHTML = `<div class="card"><div class="name">${en ? "With child" : "有孕在身"}</div><div class="muted">${en ? "Birth can follow at once. Thirty days pass in the household afterward." : "此身有孕，可随时生产；生产后家中自动过去三十日。"}</div><div class="actions"><button class="btn primary" id="birthNow">${en ? "Give birth" : "生产"}</button></div></div>`;
      $("#birthNow")?.addEventListener("click", async () => {
        if (!(await uiConfirm(en ? "Give birth now? Thirty days will pass." : "现在生产？生产后家中会自动过去三十日。"))) return;
        try {
          const r = await api("/v1/family/birth", { method: "POST", body: JSON.stringify({ locale: state.lang }) });
          appendBlocks([{ body: [{ text: `${en ? "[Birth] " : "〔添丁〕"}${r.message || ""}${r.child ? (en ? ` (${r.child.nameEn || r.child.name})` : `（${r.child.name}）`) : ""}${r.timeSkipDays ? (en ? ` · ${r.timeSkipDays} days pass` : ` · 家中过去 ${r.timeSkipDays} 日`) : ""}`, style: "chronicle" }] }]);
          if (r.worldClock && state.bootstrap) state.bootstrap.worldClock = r.worldClock;
          closeDrawer(); openDrawer("family");
        } catch (err) { appendText(`（${err.message || "生产失败"}）`); }
      });
    }
  } catch { box.innerHTML = ""; }
}

async function loadRituals(box, en) {
  if (!box) return;
  try {
    const data = await api("/v1/rituals");
    const rows = data.rituals || [];
    const incoming = data.incoming || [];
    if (!rows.length && !incoming.length) { box.innerHTML = ""; return; }
    const stateText = { available: en ? "ready" : "可行礼", late: en ? "late · will be simplified" : "已迟 · 仅能简礼", preparing: en ? "waiting for participants" : "待各方应允", in_progress: en ? "in progress" : "行礼中", completed: en ? "completed" : "礼成", degraded: en ? "completed (simplified)" : "礼成（简礼）" };
    const roleLine = (inst) => (inst.participants || []).map((p) => `${p.roleLabel || p.role}：${p.name}${p.state === "invited" ? (en ? "（待应）" : "（待应）") : p.state === "accepted" ? "" : p.state === "auto" ? (en ? "（代行）" : "（代行）") : ""}`).join(" · ");
    let html = "";
    if (incoming.length) html += `<div class="section-title">${en ? "Rites awaiting your answer" : "请你答复的礼仪"}</div>` + incoming.map((inst) => `
      <div class="card ritual-card"><div class="name">${escapeHtml(inst.title)} <span class="muted">${escapeHtml(inst.myRoleLabel || "")}</span></div>
      <div class="muted">${escapeHtml(inst.waitingFor?.join("、") || "")}</div>
      ${inst.needsAnswer ? `<div class="actions"><button class="btn primary" data-rrespond="yes" data-rid="${escapeHtml(inst.ritualId)}">${en ? "Accept" : "应允"}</button><button class="btn" data-rrespond="no" data-rid="${escapeHtml(inst.ritualId)}">${en ? "Decline" : "谢绝"}</button></div>` : inst.canAct ? `<div class="item-story">${escapeHtml(inst.nextStep?.text || "")}</div><div class="actions"><button class="btn primary" data-rstep="${escapeHtml(inst.ritualId)}" data-step="${escapeHtml(inst.nextStep?.id || "")}">${en ? "Perform this step" : "行此一步"}</button></div>` : `<div class="muted">${en ? "Waiting for the host or another participant." : "等待主持或另一方行礼。"}</div>`}</div>`).join("");
    html += `<div class="section-title">${en ? "Rites" : "礼制"}</div>` + rows.map((r) => {
      const inst = r.instance;
      const subj = r.subject ? ` · ${r.subject.name}${r.kind !== "marriage" ? `（${Math.floor(r.subject.age)}${en ? "yrs" : "岁"}）` : ""}` : "";
      if (inst && (inst.state === "preparing" || inst.state === "in_progress")) {
        const next = inst.nextStep;
        const waiting = (inst.waitingFor || []).length > 0;
        return `<div class="card ritual-card"><div class="name">${escapeHtml(r.title)}${subj}</div>
          <div class="muted">${en ? `step ${inst.stepIndex + 1}/${inst.stepCount}` : `第 ${inst.stepIndex + 1}/${inst.stepCount} 步`} · ${escapeHtml(stateText[waiting ? "preparing" : "in_progress"] || "")}${inst.missingItems?.length ? ` · 缺：${escapeHtml(inst.missingItems.join("、"))}（可简礼）` : ""}</div>
          <div class="muted">${escapeHtml(roleLine(inst))}</div>
          ${waiting ? `<div class="muted">${en ? "Waiting for: " : "待应邀："}${escapeHtml((inst.waitingFor || []).join("、"))}</div>` : (next ? `<div class="item-story">${escapeHtml(next.text)}</div><div class="actions"><button class="btn primary" data-rstep="${escapeHtml(inst.ritualId)}" data-step="${escapeHtml(next.id)}">${en ? `Perform: ${next.actorLabel || ""}` : `行此一步（${next.actorLabel || ""}）`}</button></div>` : "")}
        </div>`;
      }
      return `<div class="card ritual-card"><div class="name">${escapeHtml(r.title)}${subj}</div>
        <div class="muted">${escapeHtml(stateText[r.status] || r.status)}</div>
        <div class="actions"><button class="btn" data-rstart="${escapeHtml(r.key)}" data-subject="${escapeHtml(r.subject ? r.subject.characterId : "")}">${en ? "Begin" : "开始行礼"}</button></div>
      </div>`;
    }).join("");
    box.innerHTML = html;
    box.querySelectorAll("[data-rstart]").forEach((b) => b.addEventListener("click", async () => {
      b.disabled = true;
      try {
        const r = await api("/v1/rituals/start", { method: "POST", body: JSON.stringify({ key: b.dataset.rstart, subjectId: b.dataset.subject || undefined, locale: state.lang }) });
        if (r.ritual) {
          appendBlocks([{ body: [{ text: `〔${en ? "Rite" : "礼"}〕${r.ritual.title}`, style: "chronicle" }], continue_hint: false }]);
          await loadRituals(box, en);
        }
      } catch (err) { appendText(`（${err.message || (en ? "Cannot begin" : "无法开始此礼")}）`); b.disabled = false; }
    }));
    box.querySelectorAll("[data-rrespond]").forEach((b) => b.addEventListener("click", async () => {
      b.disabled = true;
      try {
        const r = await api(`/v1/rituals/${encodeURIComponent(b.dataset.rid)}/respond`, { method: "POST", body: JSON.stringify({ accept: b.dataset.rrespond === "yes", locale: state.lang }) });
        appendBlocks([{ body: [{ text: r.accepted ? (en ? "〔Rite〕You accepted; the rite can proceed." : "〔礼〕你应允了；礼仪可继续。") : (en ? "〔Rite〕You declined." : "〔礼〕你谢绝了。"), style: "chronicle" }], continue_hint: false }]);
        await loadRituals(box, en);
      } catch (err) { appendText(`（${err.message || (en ? "Cannot answer" : "无法答复")}）`); b.disabled = false; }
    }));
    box.querySelectorAll("[data-rstep]").forEach((b) => b.addEventListener("click", async () => {
      b.disabled = true;
      try {
        const r = await api(`/v1/rituals/${encodeURIComponent(b.dataset.rstep)}/step`, { method: "POST", body: JSON.stringify({ stepId: b.dataset.step, locale: state.lang }) });
        if (r.narrative) appendBlocks([{ body: [{ text: r.narrative, style: "story" }], continue_hint: false }]);
        await loadRituals(box, en);
      } catch (err) { appendText(`（${err.message || (en ? "Cannot perform" : "无法行礼")}）`); b.disabled = false; }
    }));
  } catch { box.innerHTML = ""; }
}

async function loadMotto(box, en, refresh) {
  if (!box) return;
  let motto = "";
  try { motto = (await api("/v1/family/motto")).motto || ""; } catch { motto = ""; }
  box.innerHTML = `<div class="ba-section-head"><span>${en ? "FAMILY MOTTO" : "家训"}</span><i></i></div>`
    + `<div class="item-story" id="mottoText">${escapeHtml(motto || (en ? "No motto yet." : "尚无家训。"))}</div>`
    + `<div class="actions"><input id="mottoInput" class="premise-input" maxlength="60" placeholder="${en ? "Write your family motto" : "写一句家训"}" /><button class="btn" id="mottoSave">${en ? "Set" : "立训"}</button></div>`;
  $("#mottoSave")?.addEventListener("click", async () => {
    const text = ($("#mottoInput")?.value || "").trim();
    if (!text) return;
    try { await api("/v1/family/motto", { method: "POST", body: JSON.stringify({ text }) }); refresh(); }
    catch (e) { appendText(`（${e.message || "失败"}）`); }
  });
}

async function loadChildOffers(box, en, refresh) {
  if (!box) return;
  let data = null;
  try { data = await api("/v1/family/child/offers/mine"); } catch { data = null; }
  const offers = ((data && data.offers) || []).filter((o) => o.status === "open");
  let html = `<div class="ba-section-head"><span>${en ? "UNBORN CHILD OFFERS" : "待产 · 招引新魂"}</span><i></i></div>`;
  html += `<div class="actions"><button class="btn" id="offerOpenBtn">${en ? "Post open newborn" : "挂出待产（开放池）"}</button><button class="btn" id="offerDirectedBtn">${en ? "Generate invite code" : "生成定向邀请码"}</button></div>`;
  if (offers.length) {
    html += offers.map((o) => `<div class="card ritual-card"><div class="name">${escapeHtml(o.familyName || "")} · ${o.visibility === "directed" ? (en ? "directed" : "定向") : (en ? "open" : "开放")}</div>
      ${o.inviteCode ? `<div class="item-story">${en ? "Code: " : "邀请码："}${escapeHtml(o.inviteCode)} · <a href="${escapeHtml(location.origin)}/?invite=${encodeURIComponent(o.inviteCode)}" target="_blank" rel="noopener">${en ? "invite link" : "分享链接"}</a></div>` : ""}
      <div class="muted">${en ? "expires " : "到期 "}${escapeHtml(o.expiresAt || "")}</div>
      <div class="actions"><button class="btn" data-offer-cancel="${escapeHtml(o.offerId)}">${en ? "Cancel" : "取消"}</button></div></div>`).join("");
  } else {
    html += `<p class="tiny">${en ? "No active offer." : "当前没有挂出的待产。"}</p>`;
  }
  box.innerHTML = html;
  $("#offerOpenBtn")?.addEventListener("click", async () => {
    try { await api("/v1/family/child/offers", { method: "POST", body: JSON.stringify({ visibility: "open" }) }); refresh(); }
    catch (e) { appendText(`（${e.message || "失败"}）`); }
  });
  $("#offerDirectedBtn")?.addEventListener("click", async () => {
    try {
      const o = await api("/v1/family/child/offers", { method: "POST", body: JSON.stringify({ visibility: "directed" }) });
      if (o.inviteCode) appendText(en ? "Invite code: " + o.inviteCode : "邀请码：" + o.inviteCode);
      refresh();
    } catch (e) { appendText(`（${e.message || "失败"}）`); }
  });
  box.querySelectorAll("[data-offer-cancel]").forEach((b) => b.addEventListener("click", async () => {
    try { await api(`/v1/family/child/offers/${encodeURIComponent(b.dataset.offerCancel)}/cancel`, { method: "POST", body: JSON.stringify({}) }); refresh(); }
    catch (e) { appendText(`（${e.message || "失败"}）`); }
  }));
}

function renderBookData(book, data) {
  const en = state.lang === "en";
  const body = $("#drawerBody");
  if (!data) { body.innerHTML = `<p class="empty">${t().empty}</p>`; return; }
  if (book === "family") {
    const lin = data.lineage || data;
    const members = lin.members || data.members || [];
    const head = lin.zongName
      ? `<div class="card"><div class="name">${escapeHtml((en ? (lin.zongNameEn || lin.zongName) : lin.zongName))} · ${escapeHtml(en ? (lin.familyNameEn || "") : (lin.familyName || ""))}</div>
         <div class="muted">${en ? "Household" : "户"}：${escapeHtml(lin.householdLocationName || lin.householdLocation || "——")} · ${en ? "members" : "成员"} ${members.length}</div></div>`
      : "";
    const tree = data.tree || {};
    const treeRow = (n) => `<div class="tree-node gen-${Number(n.generation)}"><span class="tree-rel">${escapeHtml(n.relation || "")}</span><b>${escapeHtml(en ? (n.nameEn || n.name) : n.name)}</b><span class="tree-meta">${n.ageUnknown ? (en ? "age unknown" : "年岁不详") : Math.floor(n.ageGy || 0) + (en ? " yrs" : " 岁")}${n.lifeState === "dead" ? (en ? " · dead" : " · 已故") : ""}</span></div>`;
    const treeBlock = (tree.ancestors?.length || tree.descendants?.length || tree.siblings?.length)
      ? `<details class="tree-card"><summary>${en ? "Lineage tree" : "世系图"} <span class="muted">${en ? "up to four generations" : "上溯四世·下延四世"}</span></summary>
        ${(tree.ancestors?.length) ? `<div class="tree-section"><h4>${en ? "Ancestors" : "先人"}</h4>${tree.ancestors.map(treeRow).join("")}</div>` : ""}
        ${(tree.siblings?.length) ? `<div class="tree-section"><h4>${en ? "Siblings" : "同辈"}</h4>${tree.siblings.map(treeRow).join("")}</div>` : ""}
        ${(tree.descendants?.length) ? `<div class="tree-section"><h4>${en ? "Descendants" : "后人"}</h4>${tree.descendants.map(treeRow).join("")}</div>` : ""}
        <p class="muted">${escapeHtml(tree.note || "")}</p></details>`
      : "";
    body.innerHTML = head + treeBlock + `<div id="familyExtra"></div>` + members.map((m) => `
      <div class="card">
        <div class="name">${escapeHtml((en ? (m.nameEn || m.name) : m.name) || "——")} <span class="muted">${escapeHtml(m.relation || "")}</span></div>
        <div class="muted">${m.ageUnknown ? (en ? "age unknown" : "年岁不详") : (m.ageGy !== null && m.ageGy !== undefined ? Math.floor(m.ageGy) + (en ? " yrs" : " 岁") : "")}${m.lifeState === "dead" ? (en ? " · deceased" : " · 已故") : ""}${m.isNpc ? (en ? " · kin" : " · 家人") : ""}</div>
      </div>`).join("");
    Promise.all([
      api("/v1/heirlooms").catch(() => ({ heirlooms: [] })),
      api("/v1/chronicle/entries?scope=character").catch(() => ({ entries: [] })),
      api("/v1/family/timeline").catch(() => ({ entries: [] })),
      api("/v1/chronicle/entries?scope=realm").catch(() => ({ entries: [] })),
    ]).then(([hl, ch, tl, rl]) => {
      const box = $("#familyExtra");
      if (!box) return;
      const hs = (hl && hl.heirlooms) || [];
      const hstatus = { waiting: en ? "waiting" : "待领取", claimed: en ? "claimed" : "已领取", sealed: en ? "sealed" : "已封存" };
      const ls = (ch && ch.entries) || [];
      const ts = (tl && tl.entries) || [];
      const rs = (rl && rl.entries) || [];
      box.innerHTML = (hs.length ? `<div class="section-title">${en ? "Heirlooms" : "先人遗物"}</div>` + hs.map((x) => `<div class="card"><div class="name">${escapeHtml(x.item || "")} <span class="muted">${escapeHtml(hstatus[x.status] || x.status || "")}</span></div><div class="muted">${en ? "From" : "来自"}：${escapeHtml(x.from || "")}</div><div class="item-story">${escapeHtml(x.story || "")}</div></div>`).join("") : "")
        + (ls.length ? `<div class="section-title">${en ? "Family chronicle" : "家史"}</div>` + ls.slice(0, 6).map((x) => `<div class="card lore-card"><div class="name">${escapeHtml(x.title || "")}</div><div class="item-story">${escapeHtml(x.body || "")}</div></div>`).join("") : "")
        + (ts.length ? `<div class="section-title">${en ? "Family timeline" : "家史时间轴"}</div>` + ts.slice(0, 10).map((x) => `<div class="timeline-row"><span class="muted">${escapeHtml(String(x.gameYear || ""))}</span> <b>${escapeHtml(x.title || "")}</b> <span class="muted">${escapeHtml(x.body || "")}</span></div>`).join("") : "")
        + (rs.length ? `<div class="section-title">${en ? "Realm chronicle" : "天下史册"}</div>` + rs.slice(0, 8).map((x) => `<div class="card lore-card"><div class="name">${escapeHtml(x.title || "")}</div><div class="item-story">${escapeHtml(x.body || "")}</div></div>`).join("") : "");
    });
    const hasSpouse = !!lin.spouseCharacterId;
    const myAge = Number(lin.ageGy ?? state.character?.ageGy ?? 0);
    const canMarry = myAge >= 15 && !hasSpouse;
    const canBear = myAge >= 16 && hasSpouse;
    const canGovern = myAge >= 18;
    const canAdopt = myAge >= 20;
    const ageNote = myAge < 15
      ? `<p class="muted">${en ? `Still a child (${Math.floor(myAge)} yrs): marriage is possible only after fifteen; elders look after you.` : `尚在幼年（${Math.floor(myAge)} 岁）：十五岁后方可议婚，此前由长辈照看。`}</p>`
      : (hasSpouse ? `<p class="muted">${en ? "Already married." : "已有婚配。"}</p>` : `<p class="muted">${en ? "Not yet married; a matchmaker may be called." : "尚无婚配，可托媒。"}</p>`);
    const marriageActions = myAge < 15 ? "" : `
      <div class="actions">
        <button class="btn" id="marryBtn" ${canMarry ? "" : "disabled"}>${en ? "Arrange marriage" : "议婚（托媒）"}</button>
        <button class="btn" id="candBtn" ${canMarry ? "" : "disabled"}>${en ? "Ask elders to choose" : "请长辈择配"}</button>
        <button class="btn primary" id="childBtn" ${canBear ? "" : "disabled"}>${en ? "Have a child" : "生子"}</button>
      </div>`;
    const governanceActions = canGovern ? `
      <div class="actions">
        <button class="btn" id="estateBtn">${en ? "View estate" : "看家产"}</button>
        <button class="btn" id="meetingBtn">${en ? "Clan meeting (estate)" : "族会（族产）"}</button>
        <button class="btn" id="zongMeetingBtn">${en ? "Clan meeting (players)" : "族会（跨玩家）"}</button>
        <button class="btn" id="zongSplitBtn">${en ? "Clan meeting · split" : "族会·分家"}</button>
        <button class="btn" id="splitBtn">${en ? "Split household" : "分家"}</button>
        ${canAdopt ? `<button class="btn" id="adoptBtn">${en ? "Adopt" : "过继"}</button>` : ""}
        <button class="btn" id="trustBtn">${en ? "Household trust" : "家族托管"}</button>
      </div>` : "";
    body.insertAdjacentHTML("beforeend", marriageActions + ageNote + governanceActions + `<div id="pregnancyBox"></div><div id="ritualBox"></div><div id="childOfferBox"></div><div id="mottoBox"></div>`);
    const refresh = () => { closeDrawer(); openDrawer("family"); };
    loadPregnancy($("#pregnancyBox"), en, refresh);
    loadRituals($("#ritualBox"), en);
    loadChildOffers($("#childOfferBox"), en, refresh);
    loadMotto($("#mottoBox"), en, refresh);
    $("#trustBtn")?.addEventListener("click", async () => {
      try {
        const t = await api("/v1/family/trust");
        const candidates = (t.candidates || []).filter((c) => c.characterId !== t.headCharacterId || true);
        body.innerHTML = `<div class="card"><div class="name">${en ? "Household trust" : "家族托管"}</div>
          <div class="muted">${escapeHtml(t.note || "")}</div>
          <div class="muted">${en ? "Steward" : "托管人"}：${escapeHtml(t.steward ? t.steward.name : (en ? "none" : "暂未托付"))}</div>
          <div class="actions">${candidates.map((c) => `<button class="btn" data-trust="${escapeHtml(c.characterId)}">${en ? "Entrust to " : "托付给 "}${escapeHtml(c.name)}</button>`).join("")}</div></div>`;
        $$("[data-trust]").forEach((b) => b.addEventListener("click", async () => {
          try {
            await api("/v1/family/trust", { method: "POST", body: JSON.stringify({ stewardCharacterId: b.dataset.trust, locale: state.lang }) });
            appendBlocks([{ body: [{ text: en ? "〔Household trust〕The household is entrusted." : "〔家族托管〕门户已托付；托管人只守户，不冒充玩家。", style: "chronicle" }], continue_hint: false }]);
            closeDrawer(); openDrawer("family");
          } catch (err) { appendText(`（${err.message || "托管失败"}）`); }
        }));
      } catch (err) { appendText(`（${err.message || "读取托管失败"}）`); }
    });
    $("#candBtn")?.addEventListener("click", async () => {
      try {
        const r = await api("/v1/family/marriage_candidates");
        const box = document.createElement("div");
        box.innerHTML = (r.echoNote ? `<p class="muted">${escapeHtml(r.echoNote)}</p>` : "") + (r.candidates || []).map((c) => `
          <div class="card">
            <div class="name">${escapeHtml(c.name)} <span class="muted">${en ? (c.gender === "female" ? "female" : "male") : (c.gender === "female" ? "女" : "男")} · ${Math.floor(c.ageGy)} ${en ? "yrs" : "岁"}</span></div>
            <div class="muted">${escapeHtml(c.hint || "")}</div>
            <div class="actions"><button class="btn primary" data-cand="${escapeHtml(c.candidateId)}">${en ? "Ask a matchmaker" : "请媒说合"}</button><button class="btn" data-six="${escapeHtml(c.candidateId)}">${en ? "Six rites" : "行六礼"}</button></div>
          </div>`).join("");
        body.appendChild(box);
        $$("[data-six]").forEach((b) => b.addEventListener("click", async () => {
          if (!(await uiConfirm(en ? "Begin the six rites with this family? Both sides must accept and take their steps." : "与此家行六礼？须双方应允、各自行礼。"))) return;
          try {
            const r = await api("/v1/rituals/start", { method: "POST", body: JSON.stringify({ key: "marriage.six_rites", partnerId: b.dataset.six, locale: state.lang }) });
            appendBlocks([{ body: [{ text: `〔六礼〕${r.ritual?.title || "六礼"} · ${r.ritual?.state === "preparing" ? (en ? "waiting for the other side" : "等待对方应允") : (en ? "begun" : "已开始")}`, style: "chronicle" }], continue_hint: false }]);
            closeDrawer(); openDrawer("family");
          } catch (err) { appendText(`（${err.message || "无法行六礼"}）`); }
        }));
        $$("[data-cand]").forEach((b) => b.addEventListener("click", async () => {
          if (!(await uiConfirm(en ? "Ask the elders and a matchmaker to negotiate this match?" : "请长辈与媒人向此家说合？须对方应允。"))) return;
          try {
            const res = await api("/v1/family/marry", { method: "POST", body: JSON.stringify({ locale: state.lang, candidate_id: b.dataset.cand }) });
            appendBlocks([{ body: [{ text: en ? `[Marriage] ${res.message}` : `〔成婚〕${res.message}（${res.spouse.name}）`, style: "chronicle" }] }]);
            refresh();
          } catch (err) { appendText(`（${err.message || "成婚失败"}）`); }
        }));
      } catch (err) { appendText(`（${err.message || "读取候选失败"}）`); }
    });
    $("#marryBtn")?.addEventListener("click", async () => {
      if (!(await uiConfirm(en ? "Call a matchmaker and marry?" : "托媒成婚？"))) return;
      try {
        const r = await api("/v1/family/marry", { method: "POST", body: JSON.stringify({ locale: state.lang }) });
        appendBlocks([{ body: [{ text: en ? `[Marriage] ${r.message}` : `〔成婚〕${r.message}（${r.spouse.name}）`, style: "chronicle" }] }]);
        refresh();
      } catch (err) { appendText(`（${err.message || "议婚失败"}）`); }
    });
    $("#estateBtn")?.addEventListener("click", async () => {
      try {
        const e = (await api("/v1/family/estate")).estate;
        appendBlocks([{ body: [{ text: `〔家产〕${e.zong.name} · ${e.family.name} · 户中 ${e.household.memberCount} 人，家产 ${e.household.wealthBei} 贝。`, style: "chronicle" }] }]);
      } catch (err) { appendText(`（${err.message || "读取失败"}）`); }
    });
    $("#meetingBtn")?.addEventListener("click", async () => {
      try {
        const r = await api("/v1/family/meeting", { method: "POST", body: JSON.stringify({ topic: "族产", locale: state.lang }) });
        appendBlocks([{ body: [{ text: `〔族会〕${r.verdict}`, style: "chronicle" }] }]);
      } catch (err) { appendText(`（${err.message || "族会失败"}）`); }
    });
    $("#adoptBtn")?.addEventListener("click", async () => {
      if (!(await uiConfirm(en ? "Have a child of the clan adopted into your line?" : "族中议定，过继一名子女到你名下？"))) return;
      try {
        const r = await api("/v1/family/adopt", { method: "POST", body: JSON.stringify({ locale: state.lang }) });
        appendBlocks([{ body: [{ text: `${en ? "[Adoption] " : "〔过继〕"}${r.message}`, style: "chronicle" }] }]);
        closeDrawer(); openDrawer("family");
      } catch (err) { appendText(`（${err.message || "过继失败"}）`); }
    });
    $("#zongMeetingBtn")?.addEventListener("click", async () => {
      try {
        const r = await api("/v1/family/zong/meeting", { method: "POST", body: JSON.stringify({ topic: "族产", locale: state.lang }) });
        appendBlocks([{ body: [{ text: `${en ? "[Clan]" : "〔族会〕"}${r.verdict}${en ? "" : `（${(r.participants || []).map((p) => p.name).join("、")}）`}`, style: "chronicle" }] }]);
      } catch (err) { appendText(`（${err.message || "族会失败"}）`); }
    });
    $("#zongSplitBtn")?.addEventListener("click", async () => {
      if (!(await uiConfirm(en ? "Propose dividing the household at the clan meeting and carry it out now?" : "在族会上提出分家，并立即执行？"))) return;
      try {
        const r = await api("/v1/family/zong/meeting", { method: "POST", body: JSON.stringify({ topic: "分家", decision: "split", locale: state.lang }) });
        appendBlocks([{ body: [{ text: `${en ? "[Clan · split]" : "〔族会·分家〕"}${r.verdict}`, style: "chronicle" }] }]);
        closeDrawer(); openDrawer("family");
      } catch (err) { appendText(`（${err.message || "族会分家失败"}）`); }
    });
    $("#splitBtn")?.addEventListener("click", async () => {
      if (!(await uiConfirm(en ? "Take your spouse and children and divide the estate?" : "携妻儿另立一户，分得一半家产？"))) return;
      try {
        const r = await api("/v1/family/split", { method: "POST", body: JSON.stringify({ locale: state.lang }) });
        appendBlocks([{ body: [{ text: `${en ? "[Split]" : "〔分家〕"}${r.message}`, style: "chronicle" }] }]);
        refresh();
      } catch (err) { appendText(`（${err.message || "分家失败"}）`); }
    });
    api("/v1/family/alliances").then((r) => {
      const rows = r.alliances || [];
      if (!rows.length) return;
      body.insertAdjacentHTML("beforeend", rows.map((a) => `
        <div class="card">
          <div class="name">${en ? "[Alliance] " : "〔族盟〕"}${escapeHtml(a.withZongName || a.withZongId)}</div>
          <div class="muted">${en ? "Pact sworn · " : "击掌为誓 · "}${a.state === "active" ? (en ? "active · mutual aid 2 bei" : "盟约有效 · 互助 2 贝") : a.state}</div>
          <div class="actions"><button class="btn" data-breakalliance="${escapeHtml(a.allianceId)}">${en ? "Break" : "解盟"}</button></div>
        </div>`).join(""));
      $$("[data-breakalliance]").forEach((btn) => btn.addEventListener("click", async () => {
        if (!(await uiConfirm(en ? "Break the alliance?" : "解盟？"))) return;
        try {
          const r = await api(`/v1/family/alliances/${encodeURIComponent(btn.dataset.breakalliance)}/break`, { method: "POST" });
          appendBlocks([{ body: [{ text: `${en ? "[Alliance broken] " : "〔解盟〕"}${r.message}`, style: "chronicle" }] }]);
          closeDrawer(); openDrawer("family");
        } catch (err) { appendText(`（${err.message || "解盟失败"}）`); }
      }));
    }).catch(() => {});
    $("#childBtn")?.addEventListener("click", async () => {
      if (!(await uiConfirm(en ? "Try for a child with your spouse? Once pregnant, birth can follow at once." : "与配偶求子？只要有孕，便可随时生产。"))) return;
      try {
        const r = await api("/v1/family/try_child", { method: "POST", body: JSON.stringify({ locale: state.lang }) });
        appendBlocks([{ body: [{ text: `${en ? "[Try for a child] " : "〔求子〕"}${r.message || ""}`, style: "chronicle" }] }]);
        await loadPregnancy($("#pregnancyBox"), en, refresh);
      } catch (err) { appendText(`（${err.message || "求子失败"}）`); }
    });
    return;
  }
  if (book === "relations") {
    const groups = data.groups || {};
    const catLabel = { kin: en ? "Kin" : "亲缘", close: en ? "Close" : "亲近", debt: en ? "Obligations" : "人情", enemy: en ? "Enmities" : "恩怨", acquaintance: en ? "Acquaintances" : "相识" };
    const relCard = (r) => `
      <div class="card rel-card">
        <div class="name">${escapeHtml(r.name || "——")} <span class="muted">${escapeHtml(r.relation || r.categoryLabel || r.stage || "")}${r.direction === "in" ? (en ? " · remembers you" : " · 记得你") : ""}</span></div>
        ${r.strength === undefined && r.trust === undefined ? "" : `<div class="muted">${escapeHtml(en ? "closeness" : "亲近")} ${Math.round(Number(r.strength || 0) * 100)} · ${escapeHtml(en ? "trust" : "信任")} ${Math.round(Number(r.trust || 0) * 100)} · ${escapeHtml(en ? "enmity" : "怨")} ${Math.round(Number(r.enmity || 0) * 100)}${r.obligation ? ` · ${escapeHtml(en ? "debt" : "人情")} ${Math.round(Number(r.obligation) * 100)}` : ""}</div>`}
        ${r.karmaHint ? `<div class="karma-hint">${escapeHtml(en ? "Faintly familiar: " : "似曾相识：")}${escapeHtml(r.karmaHint)}</div>` : ""}
        <div class="actions">
          ${r.characterId ? `<button class="btn" data-rel-detail="${escapeHtml(r.characterId)}">${en ? "Details" : "细看"}</button>` : ""}
          ${r.toCharacterId && r.isRealPlayer ? `<button class="btn" data-interact-rel="${escapeHtml(r.toCharacterId)}" data-name="${escapeHtml(r.name || "")}">${en ? "Interact" : "互动"}</button>` : ""}
        </div>
      </div>`;
    const ordered = ["kin", "close", "debt", "enemy", "acquaintance"];
    let html = "";
    for (const key of ordered) {
      const rows = groups[key] || [];
      if (!rows.length) continue;
      html += `<div class="section-title">${escapeHtml(catLabel[key] || key)}</div>` + rows.map(relCard).join("");
    }
    body.innerHTML = html || `<p class="empty">${t().empty}</p>`;
    $$("[data-interact-rel]").forEach((b) => b.addEventListener("click", () => openSocialSheet(b.dataset.interactRel, b.dataset.name)));
    $$("[data-rel-detail]").forEach((b) => b.addEventListener("click", async () => {
      try {
        const d = await api(`/v1/relations/${encodeURIComponent(b.dataset.relDetail)}`);
        body.insertAdjacentHTML("afterbegin", `<div class="card"><div class="name">${escapeHtml(d.target.name)} <span class="muted">${en ? "two-way memory" : "双向记忆"}</span></div>
          ${(d.relations || []).map((x) => `<div class="soc-line"><b>${x.direction === "out" ? (en ? "you→them" : "你→对方") : (en ? "them→you" : "对方→你")}</b>${en ? "closeness" : "亲近"} ${Math.round(x.strength * 100)} · ${en ? "trust" : "信任"} ${Math.round(x.trust * 100)} · ${en ? "enmity" : "怨"} ${Math.round(x.enmity * 100)}</div>`).join("") || `<p class="muted">${data.note || ""}</p>`}
          <div class="muted">${escapeHtml(d.note || "")}</div></div>`);
      } catch (err) { appendText(`（${err.message || "读取失败"}）`); }
    }));
    return;
  }
  if (book === "chronicle") {
    body.innerHTML = renderChronicle(data);
    const chr3dHost = $("#chronicle3dHost");
    const chr3dBtn = $("#chronicle3dBtn");
    chr3dBtn?.addEventListener("click", async () => {
      if (state.chronicle3d) { try { state.chronicle3d.dispose(); } catch { /* ignore */ } state.chronicle3d = null; if (chr3dHost) chr3dHost.hidden = true; chr3dBtn.textContent = en ? "3D chronicle" : "三维史册"; return; }
      const events = ((data.digest || {}).chapters || []).flatMap((ch) => (ch.events || []).map((e) => ({ ...e, chapter: ch.zh || ch.en }))).filter((e) => e.title || e.text);
      chr3dBtn.disabled = true; chr3dBtn.textContent = en ? "Loading…" : "加载中…";
      try {
        const mod = await import(`./timeline3d.js?v=${APP_VERSION}`);
        if (chr3dHost) chr3dHost.hidden = false;
        state.chronicle3d = mod.mountTimeline3D(chr3dHost, { events }, { locale: state.lang });
        if (state.chronicle3d) chr3dHost.scrollIntoView({ block: "center", behavior: "smooth" });
        chr3dBtn.textContent = state.chronicle3d ? (en ? "Hide 3D chronicle" : "收起三维史册") : (en ? "3D chronicle" : "三维史册");
      } catch { if (chr3dHost) chr3dHost.hidden = true; chr3dBtn.textContent = en ? "3D chronicle" : "三维史册"; }
      finally { chr3dBtn.disabled = false; }
    });
    $$("[data-year-detail]").forEach((b) => b.addEventListener("click", () => openYearDetail(Number(b.dataset.yearDetail))));
    return;
  }
  if (book === "bag") {
    renderBagPage(data, en);
    return;
  }
  if (book === "memory") {
    const lives = data.lives || [];
    const lifeHtml = lives.length ? `<div class="section-title">${en ? "Lives" : "历世"}</div><div class="life-strip">` + lives.map((l) => `<div class="life-node ${l.current ? "current" : ""}"><b>${en ? "Life " : "第"}${l.incarnation}${en ? "" : "世"}</b><span>${escapeHtml(l.name)}</span><i>${l.birthYear}—${l.deathYear || (en ? "now" : "今")} · ${l.memoryCount} ${en ? "memories" : "忆"}</i></div>`).join("") + `</div>` : "";
    const filter = data.filter || "";
    const filterBar = `<div class="actions mem-filters">
      ${[["", en ? "All" : "全部"], ["this_life", en ? "This life" : "这一世"], ["past_life", en ? "Past lives" : "前世"], ["innate", en ? "Innate" : "先天"], ["sealed", en ? "Sealed" : "封忆"]].map(([k, label]) => `<button class="btn ${filter === k ? "primary" : ""}" data-mem-filter="${k}">${label}</button>`).join("")}
    </div>`;
    const groups = [["this_life", en ? "This life" : "这一世"], ["past_life", en ? "Past lives" : "前世"], ["innate", en ? "Innate" : "先天"]];
    let memHtml = "";
    for (const [key, label] of groups) {
      const rows = data[key === "this_life" ? "thisLife" : key === "past_life" ? "pastLife" : "innate"] || [];
      if (!rows.length) continue;
      memHtml += `<div class="section-title">${label}</div>` + rows.map((m) => `
        <div class="card mem-card">
          <div class="name">${escapeHtml(m.year ? (en ? "Year " + m.year : m.year + " 年") : "")} <span class="muted">${escapeHtml(m.clarityLabel || "")}${m.sealState === "sealed" ? (en ? " · sealed" : " · 已封") : ""}</span></div>
          <div class="muted">${escapeHtml(m.summary || "")}</div>
          ${m.canSeal ? `<div class="actions"><button class="btn" data-seal="${escapeHtml(m.memoryId)}" data-sealed="${m.sealState === "sealed" ? "1" : "0"}">${m.sealState === "sealed" ? (en ? "Unseal" : "解封") : (en ? "Seal" : "封忆")}</button></div>` : ""}
        </div>`).join("");
    }
    body.innerHTML = lifeHtml + filterBar + (memHtml || `<p class="empty">${t().empty}</p>`);
    $$("[data-mem-filter]").forEach((b) => b.addEventListener("click", async () => {
      const k = b.dataset.memFilter;
      try { renderBookData("memory", await api(`/v1/books/memory?limit=80${k ? "&kind=" + encodeURIComponent(k) : ""}`)); } catch (err) { appendText(`（${err.message || "读取失败"}）`); }
    }));
    $$("[data-seal]").forEach((b) => b.addEventListener("click", async () => {
      try {
        await api(`/v1/memory/${encodeURIComponent(b.dataset.seal)}/seal`, { method: "POST", body: JSON.stringify({ sealed: b.dataset.sealed !== "1", locale: state.lang }) });
        renderBookData("memory", await api("/v1/books/memory?limit=80" + (data.filter ? "&kind=" + encodeURIComponent(data.filter) : "")));
      } catch (err) { appendText(`（${err.message || "封忆失败"}）`); }
    }));
    if (data.karma) {
      const k = data.karma;
      const nodes = (k.nodes || []).map((n) => `<div class="karma-node ${n.current ? "current" : ""}"><b>${en ? "Life " : "第 "}${n.incarnation}${en ? "" : " 世"}</b> ${escapeHtml(n.name)} <span>${escapeHtml(n.lifeState)}</span></div>`).join("");
      const edges = (k.edges || []).map((e) => `<div class="karma-edge"><span>${escapeHtml(e.kindLabel || e.kind)}</span>${escapeHtml(e.summary || "")}<i>${escapeHtml(e.state)}</i></div>`).join("");
      body.insertAdjacentHTML("beforeend", `<div class="section-title">${en ? "Karma map" : "宿忆图鉴"}</div><div class="karma-card">${nodes}${edges || `<p class="muted">${en ? "No open ties yet." : "尚未留下未了之缘。"}</p>`}<p class="muted">${escapeHtml(k.note || "")}</p></div>`);
    }
    body.insertAdjacentHTML("beforeend", `<div class="actions"><button class="btn primary" id="exportMemory">${en ? "Export all memories" : "导出宿忆全录"}</button></div>`);
    $("#exportMemory")?.addEventListener("click", exportMemory);
    return;
  }
  body.innerHTML = `<pre class="sys" style="white-space:pre-wrap">${escapeHtml(JSON.stringify(data, null, 2))}</pre>`;
}

async function openSocialSheet(targetId, targetName) {
  const en = state.lang === "en";
  let data;
  try { data = await api(`/v1/social/options?targetId=${encodeURIComponent(targetId)}`); }
  catch (err) { appendText(`（${err.message || (en ? "Cannot interact" : "此时不能互动")}）`); return; }
  const options = data.options || [];
  const sheet = document.createElement("div");
  sheet.className = "action-sheet-backdrop";
  sheet.innerHTML = `<div class="action-sheet social-sheet" role="dialog" aria-label="${en ? "Interact" : "互动"}">
    <div class="action-sheet-head"><b>${escapeHtml(targetName || data.targetName || "")}</b><span>${en ? "real player" : "真实玩家"}</span><button class="close" id="socialClose" aria-label="关闭互动面板">×</button></div>
    <div class="action-sheet-note">${en ? "Every gesture leaves a trace; the other player will see it." : "每一次往来都会留下痕迹；对方会在「往来」里看到。"}</div>
    <div class="action-sheet-body">
      <div class="action-grid social-grid">
        ${options.map((o) => `<button class="action-btn ${o.recommended ? "recommended" : ""}" data-social-action="${escapeHtml(o.id)}" ${o.available ? "" : "disabled"} title="${escapeHtml(o.reason || "")}"><b>${escapeHtml(o.label)}</b>${o.available ? "" : `<i>${escapeHtml(o.reason || "")}</i>`}</button>`).join("")}
      </div>
      <textarea id="socialText" maxlength="160" placeholder="${en ? "A word to carry it (optional)" : "带一句话（可留空）"}"></textarea>
      <div class="actions"><button class="btn" id="socialCancel">${en ? "Cancel" : "算了"}</button></div>
    </div>
  </div>`;
  document.body.appendChild(sheet);
  const close = () => sheet.remove();
  $("#socialClose")?.addEventListener("click", close);
  $("#socialCancel")?.addEventListener("click", close);
  sheet.addEventListener("click", (e) => { if (e.target === sheet) close(); });
  $$("[data-social-action]").forEach((b) => b.addEventListener("click", async () => {
    if (b.disabled) return;
    const actionId = b.dataset.socialAction;
    if ((actionId === "quarrel" || actionId === "break") && !(await uiConfirm(en ? "This will wound the tie. Continue?" : "此举会伤及情分，仍要如此？"))) return;
    const text = ($("#socialText")?.value || "").trim();
    try {
      const r = await api("/v1/social/interact", {
        method: "POST",
        body: JSON.stringify({ targetId, actionId, text, locale: state.lang }),
      });
      appendBlocks([{ body: [{ text: `${en ? "〔Ties〕" : "〔往来〕"}${r.message || ""}${r.text ? " " + r.text : ""}`, style: "inner" }], continue_hint: false }]);
      close();
      if (state.drawer) closeDrawer();
    } catch (err) { appendText(`（${err.message || (en ? "Failed" : "互动失败")}）`); }
  }));
}

async function openYearDetail(year) {
  const en = state.lang === "en";
  let d = null;
  try { d = await api(`/v1/timeline?game_year=${encodeURIComponent(year)}`); } catch { return; }
  const ev = (d.events || []).map((e) => `<div class="year-event"><b>${escapeHtml(en ? (e.titleEn || e.titleZh) : (e.titleZh || e.titleEn))}</b><span>${escapeHtml(en ? (e.summaryEn || "") : (e.summaryZh || ""))}</span></div>`).join("");
  const pr = (d.parallelReigns || []).map((x) => `<span class="year-reign">${escapeHtml(x.regime)}·${escapeHtml(x.reign)}</span>`).join("");
  const back = document.createElement("div");
  back.className = "year-detail-backdrop";
  back.innerHTML = `<div class="year-detail" role="dialog" aria-modal="true">
    <div class="year-detail-top"><div><small>${en ? "YEAR DETAIL" : "年份详情"}</small><h2>${escapeHtml(d.date || String(d.year))}</h2></div><button class="close" id="yearClose" aria-label="关闭年份详情">×</button></div>
    <div class="year-detail-grid">
      <div><span>${en ? "Era" : "纪元"}</span><b>${escapeHtml(d.era || "")}</b></div>
      <div><span>${en ? "Dynasty" : "朝代"}</span><b>${escapeHtml(d.dynasty || "")}</b></div>
      <div><span>${en ? "Stage" : "阶段"}</span><b>${escapeHtml(d.stage || "待考")}</b></div>
      <div><span>${en ? "Main reign" : "主年号"}</span><b>${escapeHtml(d.reign || "")}</b></div>
    </div>
    <div class="year-detail-section"><h3>${en ? "Reigns under heaven" : "同一年，天下有几个年号"}</h3><div class="chr-year-reigns">${pr || `<span class="muted">${en ? "None recorded." : "无并立年号记录。"}</span>`}</div></div>
    <div class="year-detail-section"><h3>${en ? "Events of the year" : "本年事件"}</h3>${ev || `<p class="muted">${en ? "No annual events." : "本年暂无年度事件。"}</p>`}</div>
    <div class="year-detail-foot"><button class="btn primary" id="yearDone">${en ? "Close" : "合上"}</button></div>
  </div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.querySelector("#yearClose").addEventListener("click", close);
  back.querySelector("#yearDone").addEventListener("click", close);
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
}

function bagIcon(kind) {
  const safe = ["tool", "cloth", "food", "keepsake", "misc"].includes(kind) ? kind : "misc";
  return `<span class="bag-slot-icon" aria-hidden="true"><img src="assets/items/${safe}.svg" alt="" loading="lazy" /></span>`;
}

function renderBagPage(data, en) {
  const body = $("#drawerBody");
  const rows = (data.itemRows || []).filter((x) => x && x.itemId && x.kind !== "money");
  const glyphs = { tool: "器", cloth: "衣", money: "贝", food: "食", keepsake: "信", misc: "杂" };
  const labels = { tool: en ? "tool" : "器物", cloth: en ? "cloth" : "衣物", money: en ? "money" : "钱财", food: en ? "food" : "食物", keepsake: en ? "keepsake" : "信物", misc: en ? "misc" : "杂物" };
  const filters = [["all", en ? "All" : "全部"], ["tool", labels.tool], ["cloth", labels.cloth], ["food", labels.food], ["keepsake", labels.keepsake], ["misc", labels.misc]];
  if (!state.bagFilter) state.bagFilter = "all";
  if (!state.bagQuery) state.bagQuery = "";
  if (!state.bagSort) { try { state.bagSort = localStorage.getItem("renjian.bagSort") || "default"; } catch { state.bagSort = "default"; } }
  if (!state.bagOrder) { try { state.bagOrder = JSON.parse(localStorage.getItem("renjian.bagOrder") || "[]"); } catch { state.bagOrder = []; } }
  const capacity = Math.max(12, Number(data.capacity || 12));
  const equipment = data.equipment || {};
  const equipmentStats = data.equipmentStats || {};
  const equipLabels = { hand: en ? "in hand" : "手中", body: en ? "worn" : "身上", charm: en ? "keepsake" : "所佩", other: en ? "carried" : "随身" };
  body.innerHTML = `<div class="bag-top">
    <div><div class="bag-kicker">${en ? "WHAT THIS LIFE CARRIES" : "此身所携"}</div><h2>${en ? "Bag" : "行囊"}</h2><p class="muted">${escapeHtml(data.location?.name || "——")} · ${en ? "estate " : "家产 "}${data.household?.wealthBei ?? 0} ${en ? "bei" : "贝"} · ${escapeHtml(en ? ({ pre_qin: "Pre-Qin", han_wei: "Han–Wei", tang_song: "Tang–Song", ming_qing: "Ming–Qing", modern: "Modern" }[data.eraTag] || data.eraTag || "") : (data.eraTag || ""))}</p></div>
    <div class="bag-head-actions"><span class="bag-count">${rows.length} / ${capacity}</span>${capacity < 24 ? `<button class="btn" id="bagExpandBtn">${en ? "Expand" : "扩容"}</button>` : ""}</div>
  </div>
  <div class="bag-equipment">${["hand", "body", "charm", "other"].map((slot) => { const itemId = equipment[slot]; const it = rows.find((x) => x.itemId === itemId); return `<button type="button" class="bag-equip-slot ${it ? "filled" : "empty"}" data-equip-slot="${slot}" ${it ? `data-equip-item="${escapeHtml(it.itemId)}"` : ""}><span>${equipLabels[slot]}</span><b>${it ? escapeHtml(it.name) : (en ? "empty" : "空")}</b></button>`; }).join("")}</div>
  ${(() => { const parts = []; if (Number(equipmentStats.labor) > 0) parts.push((en ? "labour +" : "劳作 +") + Number(equipmentStats.labor).toFixed(1)); if (Number(equipmentStats.defense) > 0) parts.push((en ? "travel guard +" : "行路护身 +") + Number(equipmentStats.defense).toFixed(1)); if (Number(equipmentStats.resolve) > 0) parts.push((en ? "resolve +" : "心志 +") + Number(equipmentStats.resolve).toFixed(1)); return parts.length ? `<p class="bag-equip-effects">${en ? "Carried effects" : "随身效果"}：${parts.join(" · ")}</p>` : ""; })()}
  <div class="bag-tools">
    <input class="bag-search" id="bagSearch" value="${escapeHtml(state.bagQuery)}" placeholder="${en ? "Search this bag…" : "翻检行囊…"}" />
    <div class="bag-filters">${filters.map(([k, l]) => `<button class="btn ${state.bagFilter === k ? "primary" : ""}" data-bag-filter="${k}">${l}</button>`).join("")}</div>
    <div class="bag-sort"><span>${en ? "Sort" : "排序"}</span>${[["default", en ? "default" : "默认"], ["kind", en ? "kind" : "类别"], ["name", en ? "name" : "名称"], ["condition", en ? "condition" : "品相"]].map(([k, l]) => `<button class="btn ${state.bagSort === k ? "primary" : ""}" data-bag-sort="${k}">${l}</button>`).join("")}</div>
  </div>
  <div class="bag-grid" id="bagGrid" aria-label="${en ? "Bag slots" : "行囊格"}"></div>
  <div class="bag-detail" id="bagDetail" hidden></div>
  <p class="muted bag-note">${escapeHtml(data.note || (en ? "Items kept from this life; open one to read its story." : "此世随身之物；点开一件，看它的来历。"))}</p>`;
  const grid = $("#bagGrid");
  const detail = $("#bagDetail");
  const sortRows = (list) => {
    const out = [...list];
    const kindOrder = ["tool", "cloth", "food", "keepsake", "misc", "money"];
    const condOrder = { "完好": 0, "有损": 1, "破损": 2 };
    if (state.bagSort === "kind") out.sort((a, b) => (kindOrder.indexOf(a.kind) - kindOrder.indexOf(b.kind)) || String(a.name || "").localeCompare(String(b.name || "")));
    else if (state.bagSort === "name") out.sort((a, b) => String(a.name || "").localeCompare(String(b.name || "")));
    else if (state.bagSort === "condition") out.sort((a, b) => (condOrder[a.conditionLabel] ?? 9) - (condOrder[b.conditionLabel] ?? 9));
    if (state.bagSort === "default" && Array.isArray(state.bagOrder) && state.bagOrder.length) {
      const pos = new Map(state.bagOrder.map((id, i) => [id, i]));
      out.sort((a, b) => (pos.has(a.itemId) ? pos.get(a.itemId) : 999) - (pos.has(b.itemId) ? pos.get(b.itemId) : 999));
    }
    return out;
  };
  const filtered = () => sortRows(rows.filter((it) => {
    if (state.bagFilter !== "all" && it.kind !== state.bagFilter) return false;
    const q = state.bagQuery.trim();
    return !q || [it.name, it.kind, it.provenance, it.story].join(" ").includes(q);
  }));
  const showDetail = (it) => {
    if (!it) { detail.hidden = true; return; }
    detail.hidden = false;
    detail.innerHTML = `<div class="bag-detail-head"><div><div class="bag-detail-kicker">${escapeHtml(labels[it.kind] || it.kind || "")}${it.qty > 1 ? " ×" + it.qty : ""}</div><h3>${escapeHtml(it.name || "")}</h3></div><button class="btn" id="bagDetailClose">${en ? "Close" : "合上"}</button></div>
      <p class="muted">${en ? "Condition" : "品相"}：${escapeHtml(it.conditionLabel || "——")} · ${en ? "From" : "来历"}：${escapeHtml(it.provenance === "starter" ? (en ? "household at birth" : "降生时家中置办") : (it.provenance || "——"))}</p>
      <p class="item-story">${escapeHtml(it.story || (en ? "No story recorded yet." : "尚无旧事记载。"))}</p>
      <div class="actions"><button class="btn primary" data-bag-use="${escapeHtml(it.itemId)}">${en ? "Use" : "用"}</button><button class="btn" data-bag-sell="${escapeHtml(it.itemId)}">${en ? "Sell" : "卖"}</button><button class="btn" data-bag-list="${escapeHtml(it.itemId)}">${en ? "List for sale" : "挂市"}</button>${(() => { const slot = Object.keys(equipment).find((k) => equipment[k] === it.itemId); return slot ? `<button class="btn" data-bag-unequip="${slot}">${en ? "Unequip" : "卸下"}</button>` : `<button class="btn" data-bag-equip="${escapeHtml(it.itemId)}">${en ? "Carry" : "随身"}</button>`; })()}<button class="btn" data-bag-gift="${escapeHtml(it.itemId)}">${en ? "Give" : "赠予"}</button><button class="btn" data-bag-discard="${escapeHtml(it.itemId)}">${en ? "Drop" : "丢弃"}</button><button class="btn" data-bag-story="${escapeHtml(it.itemId)}">${en ? "Full story" : "细看旧事"}</button></div>`;
    detail.querySelector("#bagDetailClose")?.addEventListener("click", () => { detail.hidden = true; });
    detail.querySelector("[data-bag-use]")?.addEventListener("click", async () => {
      try {
        const r = await api("/v1/items/use", { method: "POST", body: JSON.stringify({ itemId: it.itemId, locale: state.lang }) });
        appendBlocks([{ body: [{ text: `${en ? "[Bag] " : "〔行囊〕"}${r.message}`, style: "chronicle" }] }]);
        closeDrawer(); openDrawer("bag");
      } catch (err) { appendText(`（${err.message || (en ? "Use failed" : "使用失败")}）`); }
    });
    detail.querySelector("[data-bag-sell]")?.addEventListener("click", async () => {
      try {
        const r = await api("/v1/market/sell", { method: "POST", body: JSON.stringify({ itemId: it.itemId, locale: state.lang }) });
        appendBlocks([{ body: [{ text: `${en ? "[Market] " : "〔市集〕"}${r.message}`, style: "chronicle" }] }]);
        closeDrawer(); openDrawer("bag");
      } catch (err) { appendText(`（${err.message || (en ? "Sale failed" : "卖物失败")}）`); }
    });
    detail.querySelector("[data-bag-list]")?.addEventListener("click", async () => {
      const price = await uiPrompt(en ? "Set a price for the market" : "挂市价钱", "1", { title: en ? "List item" : "挂市" });
      if (price == null) return;
      try {
        const r = await api("/v1/world/market/listings", { method: "POST", body: JSON.stringify({ itemId: it.itemId, price: Number(price) || 1 }) });
        appendBlocks([{ body: [{ text: `${en ? "[Market] " : "〔市集〕"}${r.message || (en ? "Listed." : "已挂市。")}`, style: "chronicle" }], continue_hint: false }]);
        closeDrawer(); openDrawer("bag");
      } catch (err) { appendText(`（${err.message || (en ? "Listing failed" : "挂市失败")}）`); }
    });
    detail.querySelector("[data-bag-equip]")?.addEventListener("click", async () => {
      try {
        await api("/v1/items/equip", { method: "POST", body: JSON.stringify({ itemId: it.itemId, locale: state.lang }) });
        closeDrawer(); openDrawer("bag");
      } catch (err) { appendText(`（${err.message || (en ? "Cannot carry" : "不能随身")}）`); }
    });
    detail.querySelector("[data-bag-unequip]")?.addEventListener("click", async () => {
      try {
        await api("/v1/items/unequip", { method: "POST", body: JSON.stringify({ slot: detail.querySelector("[data-bag-unequip]").dataset.bagUnequip, locale: state.lang }) });
        closeDrawer(); openDrawer("bag");
      } catch (err) { appendText(`（${err.message || "卸下失败"}）`); }
    });
    detail.querySelector("[data-bag-gift]")?.addEventListener("click", async () => {
      const targetName = await uiPrompt(en ? "Whom do you give it to? (must be present)" : "赠予谁？（须在同地）", "", { title: en ? "Give item" : "赠物" });
      if (!targetName) return;
      try {
        const map = await api("/v1/world/map");
        const target = (map.presence || []).find((p) => (p.name || "") === targetName.trim());
        if (!target) { appendText(`（${en ? "That person is not here." : "此人不在此地。"}）`); return; }
        const r = await api("/v1/items/gift", { method: "POST", body: JSON.stringify({ itemId: it.itemId, targetCharacterId: target.characterId, locale: state.lang }) });
        appendBlocks([{ body: [{ text: `${en ? "[Bag] " : "〔行囊〕"}${r.message || ""}`, style: "chronicle" }], continue_hint: false }]);
        closeDrawer(); openDrawer("bag");
      } catch (err) { appendText(`（${err.message || (en ? "Gift failed" : "赠予失败")}）`); }
    });
    detail.querySelector("[data-bag-discard]")?.addEventListener("click", async () => {
      if (!(await uiConfirm(en ? "Drop this item?" : "真的丢下这件东西？"))) return;
      try {
        const r = await api("/v1/items/discard", { method: "POST", body: JSON.stringify({ itemId: it.itemId, locale: state.lang }) });
        appendBlocks([{ body: [{ text: `${en ? "[Bag] " : "〔行囊〕"}${r.message || ""}`, style: "chronicle" }], continue_hint: false }]);
        closeDrawer(); openDrawer("bag");
      } catch (err) { appendText(`（${err.message || (en ? "Drop failed" : "丢弃失败")}）`); }
    });
    detail.querySelector("[data-bag-story]")?.addEventListener("click", async () => {
      try {
        const d = await api(`/v1/items/${encodeURIComponent(it.itemId)}`);
        const ev = (d.events || []).map((e) => `<div class="soc-line">${escapeHtml(e.text || e.type)}</div>`).join("");
        const sheet = document.createElement("div"); sheet.className = "item-detail-backdrop";
        sheet.innerHTML = `<div class="item-detail" role="dialog" aria-modal="true"><div class="item-detail-head"><b>${escapeHtml(d.item.name)}</b><button class="close" aria-label="关闭">×</button></div><div class="muted">${en ? "From" : "来历"}：${escapeHtml(d.item.provenance || "——")} · ${en ? "condition" : "品相"} ${escapeHtml(d.item.conditionLabel || "")}</div><div class="item-story">${escapeHtml(d.item.story || (en ? "No story recorded." : "尚无旧事记载。"))}</div>${ev || `<p class="muted">${en ? "No recorded history." : "尚无相关旧事。"}</p>`}<div class="actions"><button class="btn primary" data-detail-close>${en ? "Close" : "合上"}</button></div></div>`;
        document.body.appendChild(sheet);
        const close = () => sheet.remove();
        sheet.querySelector(".close")?.addEventListener("click", close);
        sheet.querySelector("[data-detail-close]")?.addEventListener("click", close);
        sheet.addEventListener("click", (e) => { if (e.target === sheet) close(); });
      } catch (err) { appendText(`（${err.message || "读取失败"}）`); }
    });
  };
  const paint = () => {
    const list = filtered();
    const slots = Math.max(capacity, list.length);
    grid.innerHTML = Array.from({ length: slots }, (_, i) => {
      const it = list[i];
      if (!it) return `<div class="bag-slot empty" aria-hidden="true"><span></span></div>`;
      return `<button type="button" class="bag-slot" draggable="true" data-bag-item="${escapeHtml(it.itemId)}" data-kind="${escapeHtml(it.kind || "misc")}" title="${escapeHtml(it.name)}">
        ${bagIcon(it.kind)}
        <b class="bag-slot-name">${escapeHtml(String(it.name || "").slice(0, 8))}</b>
        ${it.qty > 1 ? `<i class="bag-slot-qty">×${it.qty}</i>` : ""}
        <span class="bag-slot-kind">${escapeHtml(labels[it.kind] || it.kind || "")}</span>
        ${it.conditionLabel ? `<span class="bag-slot-cond">${escapeHtml(it.conditionLabel)}</span>` : ""}
      </button>`;
    }).join("");
    grid.querySelectorAll("[data-bag-item]").forEach((b) => b.addEventListener("click", () => showDetail(list.find((x) => x.itemId === b.dataset.bagItem) || null)));
    let dragId = "";
    grid.querySelectorAll("[data-bag-item]").forEach((b) => {
      b.addEventListener("dragstart", (e) => { dragId = b.dataset.bagItem || ""; e.dataTransfer?.setData("text/plain", dragId); });
      b.addEventListener("dragover", (e) => { e.preventDefault(); b.classList.add("drag-over"); });
      b.addEventListener("dragleave", () => b.classList.remove("drag-over"));
      b.addEventListener("drop", (e) => {
        e.preventDefault(); b.classList.remove("drag-over");
        const targetId = b.dataset.bagItem || "";
        if (!dragId || !targetId || dragId === targetId) return;
        const order = Array.isArray(state.bagOrder) && state.bagOrder.length ? [...state.bagOrder] : list.map((x) => x.itemId);
        const from = order.indexOf(dragId), to = order.indexOf(targetId);
        if (from < 0 || to < 0) return;
        order.splice(from, 1); order.splice(to, 0, dragId);
        state.bagOrder = order; state.bagSort = "default";
        try { localStorage.setItem("renjian.bagOrder", JSON.stringify(order)); localStorage.setItem("renjian.bagSort", "default"); } catch { /* ignore */ }
        body.querySelectorAll("[data-bag-sort]").forEach((x) => x.classList.toggle("primary", x.dataset.bagSort === "default"));
        paint();
      });
    });
  };
  body.querySelectorAll("[data-equip-item]").forEach((b) => b.addEventListener("click", async () => {
    const it = rows.find((x) => x.itemId === b.dataset.equipItem);
    if (it) showDetail(it);
  }));
  body.querySelectorAll("[data-equip-slot]").forEach((b) => b.addEventListener("click", async () => {
    if (!b.dataset.equipItem) return;
    try { await api("/v1/items/unequip", { method: "POST", body: JSON.stringify({ slot: b.dataset.equipSlot, locale: state.lang }) }); closeDrawer(); openDrawer("bag"); }
    catch { /* ignore */ }
  }));
  $("#bagExpandBtn")?.addEventListener("click", async () => {
    if (!(await uiConfirm(en ? "Spend 10 bei to add six slots?" : "花十贝，把行囊扩六格？"))) return;
    try { await api("/v1/items/expand", { method: "POST" }); closeDrawer(); openDrawer("bag"); }
    catch (err) { appendText(`（${err.message || (en ? "Cannot expand" : "不能扩容")}）`); }
  });
  $("#bagSearch")?.addEventListener("input", (e) => { state.bagQuery = e.target.value || ""; paint(); });
  body.querySelectorAll("[data-bag-sort]").forEach((b) => b.addEventListener("click", () => {
    state.bagSort = b.dataset.bagSort || "default";
    try { localStorage.setItem("renjian.bagSort", state.bagSort); } catch { /* ignore */ }
    body.querySelectorAll("[data-bag-sort]").forEach((x) => x.classList.toggle("primary", x === b));
    paint();
  }));
  body.querySelectorAll("[data-bag-filter]").forEach((b) => b.addEventListener("click", () => { state.bagFilter = b.dataset.bagFilter || "all"; body.querySelectorAll("[data-bag-filter]").forEach((x) => x.classList.toggle("primary", x === b)); paint(); }));
  paint();
}

function renderChronicle(data) {
  const en = state.lang === "en";
  const d = data.digest || {};
  const domainTag = (x) => `<span class="digest-domain">${escapeHtml(x.label || x.domain || "")} <i>${Number(x.count || 0)}</i></span>`;
  const chapterHtml = (d.chapters || []).map((ch) => `
    <section class="life-chapter">
      <h3>${escapeHtml(en ? (ch.en || ch.zh) : ch.zh)}</h3>
      ${(ch.events || []).map((e) => `<div class="life-event">
        <div class="life-event-top"><span>${e.age != null ? escapeHtml(String(e.age)) + (en ? " yrs" : "岁") : ""}${e.gameYear != null ? ` · ${en ? "Year" : "game_year"} ${e.gameYear}` : ""}</span><em>${escapeHtml(e.domainLabel || "")}</em></div>
        <b>${escapeHtml(e.title || "")}</b>
        <p>${escapeHtml(e.text || "")}</p>
      </div>`).join("")}
    </section>`).join("");
  const digest = d.summary ? `
    <section class="life-digest">
      <div class="life-digest-kicker">${en ? "LIFE DIGEST" : "此生提要"}</div>
      <h2>${escapeHtml(d.headline || "")}</h2>
      <p class="life-digest-summary">${escapeHtml(d.summary || "")}</p>
      <div class="digest-domains">${(d.domains || []).map(domainTag).join("")}</div>
      ${(d.habits || []).length ? `<div class="digest-habits">${en ? "Most often: " : "此生常做："}${(d.habits || []).map((h) => `${escapeHtml(h.label || "")} ${h.count || 0}`).join(" · ")}</div>` : ""}
      <div class="digest-family">${d.family?.spouse ? `<span>${en ? "Spouse" : "配偶"}：${escapeHtml(d.family.spouse)}</span>` : ""}${(d.family?.children || []).length ? `<span>${en ? "Children" : "子女"}：${(d.family.children || []).map((c) => escapeHtml(c.name)).join("、")}</span>` : ""}${(d.titles || []).length ? `<span>${en ? "Marks" : "称号"}：${(d.titles || []).map((x) => escapeHtml(x)).join("、")}</span>` : ""}${d.estate && (d.estate.wealthBei || d.estate.landMu) ? `<span>${en ? "Estate" : "家产"}：${escapeHtml(String(d.estate.wealthBei ?? 0))} ${en ? "bei" : "贝"} · ${escapeHtml(String(d.estate.landMu ?? 0))} ${en ? "mu" : "亩"}</span>` : ""}</div>
    </section>
    <div class="digest-title">${en ? "Turning points" : "人生节点"} <span>${(d.chapters || []).reduce((n, c) => n + (c.events || []).length, 0)}</span></div>
    ${chapterHtml || `<p class="muted">${en ? "No turning point has hardened yet." : "尚未有足以称为节点的事。"}</p>`}
    ${(d.unresolved || []).length ? `<section class="digest-unresolved"><div class="digest-title">${en ? "Still unsettled" : "未了之事"}</div>${d.unresolved.map((u) => `<div class="unresolved-line"><b>${escapeHtml(u.domainLabel || "")}</b><span>${escapeHtml(u.summary || "")}</span><em>${u.daysLeft != null ? `${u.daysLeft}${en ? "d" : "日"}` : ""}</em></div>`).join("")}</section>` : ""}
    ${(d.pastLives || []).length ? `<section class="digest-past"><div class="digest-title">${en ? "Past-life residue" : "前世残忆"}</div>${d.pastLives.map((m) => `<div class="past-life-line">${escapeHtml(m.summary || "")}<i>${Math.round(Number(m.clarity || 0) * 100)}%</i></div>`).join("")}</section>` : ""}
    ${d.rebirth ? `<section class="digest-rebirth"><div class="digest-title">${en ? "What the next life will remember" : "来世会记得"}</div><p>${escapeHtml(d.rebirth)}</p></section>` : ""}
  ` : "";
  const parallel = (data.parallelReigns || []).map((x) => `<span class="year-reign">${escapeHtml(x.regime)}·${escapeHtml(x.reign)}</span>`).join("");
  const yearCard = `<section class="chronicle-year-card">
    <div class="chr-year-kicker">${en ? "THIS YEAR IN THE WORLD" : "本年·天下"}</div>
    <div class="chr-year-main"><b>${escapeHtml(data.dateLabel || String(data.year || ""))}</b><span>${escapeHtml(data.era || "")} · ${escapeHtml(data.dynasty || "")}</span></div>
    <div class="chr-year-reign">${en ? "Main reign" : "主年号"}：${escapeHtml(data.reign || "——")}</div>
    <div class="chr-year-title">${en ? "Reigns under heaven" : "同一年，天下有几个年号"} <em>${(data.parallelReigns || []).length}</em></div>
    <div class="chr-year-reigns">${parallel || `<span class="muted">${en ? "No parallel reign recorded." : "本年无并立年号记录。"}</span>`}</div>
    <div class="chr-year-title">${en ? "This year's omens" : "本年·年景"} <em>${(data.annualEvents || []).length}</em></div>
    <div class="chr-annual">${(data.annualEvents || []).slice(0, 6).map((e) => `<div class="chr-annual-item"><b>${escapeHtml(en ? (e.titleEn || e.title) : e.title)}</b><span>${escapeHtml(en ? (e.summaryEn || "") : (e.summary || ""))}</span></div>`).join("") || `<span class="muted">${en ? "No annual signs." : "本年暂无年景记录。"}</span>`}</div>
    <button class="btn" data-year-detail="${escapeHtml(String(data.year || 0))}">${en ? "Year details" : "查看年份详情"}</button>
  </section>`;
  const scripted = (data.scriptedEvents || []).map((e) => `
    <div class="card">
      <div class="name">${en ? "[Record] " : "〔史载〕"}${escapeHtml(en ? (e.titleEn || e.title) : e.title || "")}</div>
      <div class="muted">${en ? "Year" : "game_year"} ${e.gameYear} · ${e.occurred ? (en ? "occurred" : "已发生") : (en ? "upcoming" : "将至")}${e.source ? " · " + escapeHtml(e.source) : ""}</div>
    </div>`).join("");
  const world = (data.worldEvents || []).map((e) => `
    <div class="card">
      <div class="name">${en ? "[World]" : "〔天下事〕"}${escapeHtml(en ? (e.titleEn || e.title) : e.title || "")}</div>
      <div class="muted">${en ? "Year" : "game_year"} ${e.gameYear}${e.source ? " · " + escapeHtml(e.source) : ""}</div>
      ${e.impact ? `<div class="world-impact">${escapeHtml(e.impact)}</div>` : ""}
      ${e.deltaWealth ? `<div class="muted">${en ? "estate" : "家产"} ${Number(e.deltaWealth) > 0 ? "+" : ""}${Math.round(Number(e.deltaWealth) * 100)}%</div>` : ""}
      ${e.deltaHealth ? `<div class="muted">${en ? "health" : "身体"} ${Number(e.deltaHealth) > 0 ? "+" : ""}${e.deltaHealth}</div>` : ""}
    </div>`).join("");
  const lore = (data.loreEntries || []).map((e) => `
    <div class="card lore-card">
      <div class="name">${en ? "[Chronicle] " : "〔里志〕"}${escapeHtml(e.title || "")}</div>
      <div class="item-story">${escapeHtml(e.body || "")}</div>
    </div>`).join("");
  const entries = (data.entries || []).map((e) => {
    const payload = e.payload || {};
    const label = e.label || e.year_label || "";
    const text = e.text || e.summary || payload.text || (e.type ? `〔${e.type}〕` : "");
    return `<div class="row"><span class="k">${escapeHtml(String(label))}</span><span class="v">${escapeHtml(String(text))}</span></div>`;
  }).join("");
  const detail = (entries || world || scripted || lore) ? `<details class="chronicle-detail"><summary>${en ? "Year-by-year ledger" : "逐年细账"}</summary>${world}${scripted}${lore}${entries}</details>` : "";
  const timelineEvents = (d.chapters || []).flatMap((ch) => (ch.events || []).map((e) => ({ ...e, chapter: ch.zh || ch.en }))).filter((e) => e.title || e.text);
  const timeline3d = timelineEvents.length ? `<div class="world-map-toolbar"><button type="button" class="btn" id="chronicle3dBtn">${en ? "3D chronicle" : "三维史册"}</button><span>${en ? "a life as a river of events" : "把一生的事件，铺成一条长河"}</span></div><div class="world3d-host" id="chronicle3dHost" style="height:330px" hidden></div>` : "";
  return digest + yearCard + timeline3d + detail;
}

async function renderMarket() {
  const body = $("#drawerBody");
  const en = state.lang === "en";
  const caps = (state.social && state.social.capabilities) || {};
  const canSocial = !!(caps.canSocialize || caps.canMeetNeighbors || caps.canMeetStrangers);
  if (!canSocial) {
    const reason = (state.social && state.social.reasons && state.social.reasons.social) || (en ? "Too young for social life." : "年幼，尚不可与外人来往。");
    body.innerHTML = `<p class="empty">${escapeHtml(reason)}</p>`;
    return;
  }
  const allTabs = [
    ["encounters", t().market.encounters, !!(caps.canMeetStrangers || caps.canMeetNeighbors)],
    ["board", t().market.board, true],
    ["letters", t().market.letters, true],
    ["feed", t().market.feed, true],
    ["contracts", en ? "Contracts" : "契约", !!caps.canMeetStrangers],
    ["proposals", t().market.proposals, !!caps.canMarry],
    ["sync", t().market.sync, !!caps.canMeetStrangers],
    ["travel", t().market.travel, !!caps.canTravel],
    ["market", t().market.market, !!caps.canMarket],
    ["caravan", t().market.caravan, !!caps.canMarket],
  ];
  const tabs = allTabs.filter((x) => x[2]);
  if (!tabs.some((x) => x[0] === state.marketTab)) state.marketTab = tabs[0] ? tabs[0][0] : "market";
  body.innerHTML = `
    <div class="actions" role="tablist">
      ${tabs.map(([key, label]) => `<button class="btn ${state.marketTab === key ? "primary" : ""}" data-mtab="${key}">${label}</button>`).join("")}
    </div>
    <div id="marketBody"></div>`;
  $$("#marketBody").forEach(() => {});
  $$("[data-mtab]").forEach((b) =>
    b.addEventListener("click", () => { state.marketTab = b.dataset.mtab; renderMarket(); })
  );
  const box = document.getElementById("marketBody");
  try {
    if (state.marketTab === "encounters") {
      const data = await api("/v1/encounters");
      if (data.locked) {
        box.innerHTML = `<p class="empty">${escapeHtml(data.reason || (en ? "Not yet able to speak with strangers." : "尚不可与外人搭话。"))}</p>`;
        return;
      }
      const list = data.encounters || data.strangers || [];
      box.innerHTML = list.map((s) => `
        <div class="card">
          <div class="name">${escapeHtml((en ? (s.displayNameEn || s.displayName) : (s.displayName || s.display_name)) || s.label || s.hint || (en ? "A stranger" : "一位陌生人"))}</div>
          <div class="muted">${escapeHtml(s.hint || "")}${s.kind ? ` · ${s.kind === "player" ? (en ? "real player" : "真实玩家") : (en ? "NPC" : "NPC（非玩家）")}` : ""}</div>
          ${s.karmaHint ? `<div class="karma-hint">${en ? "Faintly familiar: " : "似曾相识："}${escapeHtml(s.karmaHint)}</div>` : ""}
          <div class="actions">
            <button class="btn primary" data-approach="${escapeHtml(s.strangerId || s.stranger_id || s.id || "")}">${escapeHtml((state.social && state.social.greeting) || t().approach)}</button>
            ${s.kind === "player" ? `<button class="btn" data-interact="${escapeHtml(s.strangerId || s.stranger_id || s.id || "")}" data-name="${escapeHtml(s.displayName || s.display_name || "")}">${en ? "Interact" : "互动"}</button>
            ${caps.canMeetStrangers ? `<button class="btn" data-contract-target="${escapeHtml(s.strangerId || s.stranger_id || s.id || "")}" data-name="${escapeHtml(s.displayName || s.display_name || "")}">${en ? "Contract" : "立约"}</button>` : ""}
            <button class="btn" data-block="${escapeHtml(s.strangerId || s.stranger_id || s.id || "")}">${en ? "Block" : "屏蔽"}</button>` : ""}
          </div>
        </div>`).join("") || `<p class="empty">${en ? "No one suitable here." : "此处暂无可搭话之人。"}</p>`;
      $$("[data-approach]").forEach((b) =>
        b.addEventListener("click", () => approach(b.dataset.approach))
      );
      $$("[data-interact]").forEach((b) =>
        b.addEventListener("click", () => openSocialSheet(b.dataset.interact, b.dataset.name))
      );
      $$("[data-block]").forEach((b) => b.addEventListener("click", async () => {
        if (!(await uiConfirm(en ? "Block this player?" : "屏蔽此人？"))) return;
        try { await api("/v1/moderation/block", { method: "POST", body: JSON.stringify({ characterId: b.dataset.block, block: true }) }); renderMarket(); }
        catch (err) { appendText(`（${err.message || "屏蔽失败"}）`); }
      }));
      $$("[data-contract-target]").forEach((b) => b.addEventListener("click", async () => {
        const name = b.dataset.name || (en ? "this player" : "此人");
        const terms = await uiPrompt(
          en ? `Draft the terms of the contract with ${name}` : `与${name}立约，写下一句话：`,
          en ? "A favor owed and returned within the year." : "今借一斗粟，秋后还两斗。",
          { title: en ? "Make a contract" : "立约" },
        );
        if (!terms) return;
        try {
          const r = await api("/v1/contracts", {
            method: "POST",
            body: JSON.stringify({ targetId: b.dataset.contractTarget, kind: "favor", terms, locale: state.lang }),
          });
          appendBlocks([{ body: [{ text: en ? `〔Contract〕${r.already ? "Already pending with " : "Proposed to "}${r.to || name}.` : `〔契约〕${r.already ? "与" : "已向"}${r.to || name}${r.already ? "的契约仍在等待回应。" : "提出契约，等待回应。"}`, style: "chronicle" }], continue_hint: false }]);
          renderMarket();
        } catch (err) { appendText(`（${err.message || (en ? "Contract failed" : "立约失败")}）`); }
      }));
      // 市井不是议婚场所：婚配只能由长辈/媒人经家谱「议婚（托媒）」处理。
      if (list.length) {
        box.insertAdjacentHTML("beforeend", `<p class="muted" style="margin:10px 2px 0">${en ? "Marriage is not discussed in the market; elders and a matchmaker handle it from the family book." : "市井不议婚；婚配须由长辈请媒，于家谱中托媒说合。"}</p>`);
      }
    } else if (state.marketTab === "contracts") {
      const data = await api("/v1/contracts");
      const incoming = (data.incoming || []).map((x) => `<div class="card"><div class="name">${escapeHtml(x.from)} <span class="muted">${escapeHtml(x.kind)}</span></div><div class="item-story">${escapeHtml(x.terms)}</div><div class="actions">${x.status === "pending" ? `<button class="btn primary" data-contract-accept="${escapeHtml(x.id)}">${en ? "Accept" : "应下"}</button><button class="btn" data-contract-decline="${escapeHtml(x.id)}">${en ? "Decline" : "回绝"}</button>` : `<span class="muted">${escapeHtml(x.status)}</span>`}</div></div>`).join("");
      const outgoing = (data.outgoing || []).map((x) => `<div class="card"><div class="muted">${en ? "To" : "致"} ${escapeHtml(x.to)} · ${escapeHtml(x.status)}</div><div class="item-story">${escapeHtml(x.terms)}</div></div>`).join("");
      box.innerHTML = `<p class="muted">${en ? "Contracts are asynchronous: the other player may be offline." : "契约是异步的：对方不必此刻在线。"}</p>` + (incoming || outgoing ? incoming + outgoing : `<p class="empty">${en ? "No contracts yet." : "尚无契约。"}</p>`);
      $$("[data-contract-accept]").forEach((b) => b.addEventListener("click", async () => {
        try { await api(`/v1/contracts/${encodeURIComponent(b.dataset.contractAccept)}/respond`, { method: "POST", body: JSON.stringify({ accept: true }) }); renderMarket(); }
        catch (err) { appendText(`（${err.message || "应约失败"}）`); }
      }));
      $$("[data-contract-decline]").forEach((b) => b.addEventListener("click", async () => {
        try { await api(`/v1/contracts/${encodeURIComponent(b.dataset.contractDecline)}/respond`, { method: "POST", body: JSON.stringify({ accept: false }) }); renderMarket(); }
        catch (err) { appendText(`（${err.message || "回绝失败"}）`); }
      }));
    } else if (state.marketTab === "feed") {
      const feed = await api("/v1/social/feed");
      api("/v1/social/feed/read", { method: "POST" }).then(() => {
        state.feedUnread = 0;
        document.querySelector('#tabs .tab[data-book="market"]')?.classList.remove("has-unread");
      }).catch(() => {});
      box.innerHTML = (feed.items || []).map((x) => `
        <div class="card">
          <div class="name">${escapeHtml(x.fromName || (en ? "Someone" : "某人"))} ${x.read ? "" : `<span class="muted">· ${en ? "new" : "未读"}</span>`}</div>
          <div>${escapeHtml(x.body || "")}</div>
          <div class="muted">${en ? "A real player's gesture" : "真实玩家的往来"}</div>
        </div>`).join("") || `<p class="empty">${en ? "No ties yet. Speak to someone in the market." : "尚无往来。去市井中与人说话吧。"}</p>`;
    } else if (state.marketTab === "board") {
      const data = await api("/v1/board");
      box.innerHTML = (data.posts || []).map((p) => `
        <div class="card">
          <div class="muted">${escapeHtml(p.author_label || p.author || "无名")}</div>
          <div>${escapeHtml(p.text || "")}</div>
        </div>`).join("") || `<p class="empty">${t().empty}</p>`;
      box.insertAdjacentHTML("beforeend", `
        <div class="card">
          <input id="boardInput" type="text" placeholder="${t().post}" />
          <div class="actions"><button class="btn primary" id="boardPost">${t().post}</button></div>
        </div>`);
      $("#boardPost")?.addEventListener("click", async () => {
        const text = $("#boardInput").value.trim();
        if (!text) return;
        try { await api("/v1/board", { method: "POST", body: JSON.stringify({ text }) }); renderMarket(); }
        catch { appendText(t().networkError); }
      });
    } else if (state.marketTab === "market") {
      const m = await api("/v1/market");
      const en = state.lang === "en";
      box.innerHTML = `<p class="muted">${en ? "Estate" : "家产"} ${m.wealthBei} ${en ? "bei" : "贝"}${m.festival ? ` · ${escapeHtml(m.festival.label)}${m.festival.priceMultiplier !== 1 ? ` ×${m.festival.priceMultiplier}` : ""}` : ""}</p><p class="muted">${escapeHtml((m.region && m.region.regionName) || "")} · ${en ? "local market" : "本地市价"} ×${m.localFactor || 1} · ${en ? "prosperity" : "丰歉"} ${Math.round(((m.region && m.region.prosperity) || 0) * 100)} · ${en ? "security" : "治安"} ${Math.round(((m.region && m.region.security) || 0) * 100)}</p>` + (m.goods || []).map((g) => `
        <div class="card"><div class="name">${escapeHtml(en ? (g.nameEn || g.name) : g.name)}</div>
        <div class="muted">${g.price} ${en ? "bei" : "贝"}</div>
        <div class="actions"><button class="btn primary" data-buy="${escapeHtml(g.goodsId)}">${en ? "Buy" : "买"}</button></div></div>`).join("");
      $$("[data-buy]").forEach((btn) => btn.addEventListener("click", async () => {
        try {
          const r = await api("/v1/market/buy", { method: "POST", body: JSON.stringify({ goodsId: btn.dataset.buy, locale: state.lang }) });
          appendBlocks([{ body: [{ text: `${en ? "[Market] " : "〔市集〕"}${r.message}`, style: "chronicle" }] }]);
          renderMarket();
        } catch (err) { appendText(`（${err.message || (state.lang === "en" ? "Trade failed" : "买卖失败")}）`); }
      }));
    } else if (state.marketTab === "caravan") {
      const tr = await api("/v1/trade");
      box.innerHTML = `<div class="card"><div class="name">${escapeHtml(tr.location)}</div>
        <div class="muted">${en ? "Capital" : "本钱"} ${tr.capitalBei} ${en ? "bei" : "贝"} · ${en ? "load" : "货担"} ${tr.carried}/${tr.capacity}${tr.festival ? ` · ${escapeHtml(tr.festival.label)}` : ""}</div></div>` +
        (tr.goods || []).map((g) => `<div class="card"><div class="name">${escapeHtml(en ? (g.nameEn || g.name) : g.name)}</div>
          <div class="muted">${en ? "buy" : "进价"} ${g.buy} · ${en ? "sell" : "售价"} ${g.sell}</div>
          <div class="actions"><button class="btn primary" data-tbuy="${escapeHtml(g.goodsId)}">${en ? "Buy 1" : "进 1"}</button></div></div>`).join("") +
        `<div class="section-title">${en ? "Load" : "货担"}</div>` +
        ((tr.items || []).map((it) => `<div class="card"><div class="name">${escapeHtml(it.name)} ×${it.qty}</div>
          <div class="actions"><button class="btn" data-tsell="${escapeHtml(it.itemId)}">${en ? "Sell 1" : "卖 1"}</button></div></div>`).join("") || `<p class="muted">${en ? "No caravan goods." : "货担里还没有行商货物。"}</p>`) +
        `<div class="section-title">${en ? "Roads" : "商路"}</div>` +
        (tr.neighbors || []).map((n) => `<div class="card"><div class="name">${escapeHtml(n.name)}</div>
          <div class="muted">${en ? "one day" : "一日可达"} · ${en ? "risk" : "风险"} ${Math.round(Number(n.risk) * 100)}%</div>
          <div class="actions"><button class="btn" data-ttravel="${escapeHtml(n.locationId)}">${en ? "Travel" : "押货前往"}</button></div></div>`).join("");
      $$("[data-tbuy]").forEach((b) => b.addEventListener("click", async () => {
        try { await api("/v1/trade/buy", { method: "POST", body: JSON.stringify({ goodsId: b.dataset.tbuy, qty: 1, locale: state.lang }) }); renderMarket(); }
        catch (err) { appendText(`（${err.message || "进货失败"}）`); }
      }));
      $$("[data-tsell]").forEach((b) => b.addEventListener("click", async () => {
        try { await api("/v1/trade/sell", { method: "POST", body: JSON.stringify({ itemId: b.dataset.tsell, qty: 1, locale: state.lang }) }); renderMarket(); }
        catch (err) { appendText(`（${err.message || "卖货失败"}）`); }
      }));
      $$("[data-ttravel]").forEach((b) => b.addEventListener("click", async () => {
        try {
          const r = await api("/v1/trade/travel", { method: "POST", body: JSON.stringify({ locationId: b.dataset.ttravel, locale: state.lang }) });
          appendBlocks([{ body: [{ text: `〔商队〕${r.message}`, style: "chronicle" }] }]);
          $("#placeLabel").textContent = r.location; state.currentPlace = r.location; renderHeroSummary(); renderMarket();
        } catch (err) { appendText(`（${err.message || "行商失败"}）`); }
      }));
    } else if (state.marketTab === "travel") {
      const loc = await api("/v1/locations");
      box.innerHTML = `<div class="card"><div class="name">${escapeHtml(loc.name)}</div><div class="muted">${t().market.travel}</div></div>` +
        (loc.neighbors || []).map((n) => `<div class="card"><div class="name">${escapeHtml(n.name)}</div>
          <div class="actions"><button class="btn primary" data-goto="${escapeHtml(n.locationId)}">${state.lang === "en" ? "Go" : "前往"}</button></div></div>`).join("");
      $$("[data-goto]").forEach((btn) => btn.addEventListener("click", async () => {
        try {
          const r = await api("/v1/move", { method: "POST", body: JSON.stringify({ locationId: btn.dataset.goto, locale: state.lang }) });
          appendBlocks([{ body: [{ text: r.message + (r.travelEvent ? " " + r.travelEvent.text : ""), style: "chronicle" }] }]);
          $("#placeLabel").textContent = r.location.name;
          state.currentPlace = r.location.name;
          renderHeroSummary();
          renderMarket();
        } catch (err) { appendText(`（${err.message || (state.lang === "en" ? "Travel failed" : "行路失败")}）`); }
      }));
    } else if (state.marketTab === "sync") {
      await renderSyncTab(box);
    } else if (state.marketTab === "proposals") {
      const data = await api("/v1/family/proposals");
      box.innerHTML = (data.proposals || []).map((p) => `
        <div class="card">
          <div class="name">${escapeHtml(p.fromName || "某人")}</div>
          <div class="muted">${state.lang === "en" ? "A matchmaker has spoken with your household; an answer is awaited." : "媒人已来家中说合，等你一句回话。"}</div>
          <div class="actions">
            <button class="btn primary" data-resp="yes" data-pid="${escapeHtml(p.proposalId)}">${state.lang === "en" ? "Accept" : "应允"}</button>
            <button class="btn" data-resp="no" data-pid="${escapeHtml(p.proposalId)}">${state.lang === "en" ? "Decline" : "回绝"}</button>
          </div>
        </div>`).join("") || `<p class="empty">${t().empty}</p>`;
      $$("[data-resp]").forEach((b) =>
        b.addEventListener("click", async () => {
          try {
            const r = await api(`/v1/family/proposals/${encodeURIComponent(b.dataset.pid)}/respond`, {
              method: "POST",
              body: JSON.stringify({ accept: b.dataset.resp === "yes", locale: state.lang }),
            });
            appendBlocks([{ body: [{ text: `${state.lang === "en" ? "[Answer] " : "〔答复〕"}${r.message}`, style: "chronicle" }] }]);
            renderMarket();
          } catch (err) { appendText(`（${err.message || (state.lang === "en" ? "Reply failed" : "答复失败")}）`); }
        })
      );
    } else {
      const data = await api("/v1/letters");
      const en = state.lang === "en";
      const filter = state.letterFilter || "all";
      const allLetters = data.letters || [];
      const shown = allLetters.filter((l) => filter === "all" ? true : filter === "unread" ? !l.read : String(l.senderLabel || l.sender_label || "") === filter);
      box.innerHTML = `<div class="letter-filters">${[["all", en ? "All" : "全部"], ["unread", en ? "Unread" : "未读"], ["官府", en ? "Officials" : "官府"], ["里正", en ? "Headman" : "里正"]].map(([k, label]) => `<button class="btn ${filter === k ? "primary" : ""}" data-letter-filter="${k}">${label}</button>`).join("")}</div>` + (shown.map((l) => `
        <div class="card">
          <div class="muted">${escapeHtml(l.senderLabel || l.sender_label || l.fromCharacterId || (en ? "Someone" : "某人"))}${l.fromLocationName ? ` · ${escapeHtml(l.fromLocationName)}` : ""}${l.fromTransit ? (en ? " · in transit" : " · 途中") : ""}${l.read ? "" : ` · ${en ? "unread" : "未读"}`}</div>
          <div>${escapeHtml(l.body || "")}</div>
          <div class="muted">${escapeHtml(l.label || "")}${l.sameLocation ? (en ? " · nearby" : " · 同地") : ""}</div>
        </div>`).join("") || `<p class="empty">${en ? "No letters yet." : "信匣暂空。"}</p>`);
      $$("[data-letter-filter]").forEach((b) => b.addEventListener("click", () => { state.letterFilter = b.dataset.letterFilter; renderMarket(); }));
      box.insertAdjacentHTML("beforeend", `
        <div class="card">
          <div class="muted">${en ? "Same realm + same place: chat directly. Same realm + another place: leave a letter; it arrives at once." : "同世同地可直接交谈；同世异地可留书，留言即时入信匣。异世不可通信。"}</div>
          <input id="letterTo" type="text" placeholder="${en ? "Recipient name (blank = public letter)" : "收信人姓名（留空 = 公开信）"}" />
          <textarea id="letterBody" rows="3" placeholder="${t().writeLetter}"></textarea>
          <div class="actions"><button class="btn primary" id="letterSend">${t().sendLetter}</button></div>
        </div>`);
      $("#letterSend")?.addEventListener("click", async () => {
        const to = $("#letterTo").value.trim();
        const body2 = $("#letterBody").value.trim();
        if (!body2) return;
        try {
          const r = await api("/v1/letters", { method: "POST", body: JSON.stringify({ to, body: body2, locale: state.lang }) });
          appendBlocks([{ body: [{ text: `〔${en ? "Letter" : "书信"}〕${r.note || (en ? "Sent." : "已寄出。")}`, style: "chronicle" }], continue_hint: false }]);
          renderMarket();
        } catch (err) { appendText(`（${err.message || t().networkError}）`); }
      });
    }
  } catch {
    box.innerHTML = `<p class="empty">${t().offline}</p>`;
  }
}

async function approach(id) {
  if (!id) return;
  closeDrawer();
  state.busy = true;
  appendBlocks([{ body: [{ text: `› ${t().approach}`, style: "chronicle" }] }]);
  try {
    const data = await api(`/v1/encounters/${encodeURIComponent(id)}/approach`, {
      method: "POST",
      body: JSON.stringify({ locale: state.lang, viewport_width: window.innerWidth }),
    });
    const blocks = data.blocks || (data.scene && data.scene.blocks) || [];
    if (blocks.length) appendBlocks(blocks.map(normalizeBlock));
    else appendText(data.text || data.detail || t().empty);
    if (data.relationCreated) appendText("你们算是相识了。");
  } catch {
    appendText(t().networkError);
  } finally { state.busy = false; }
}

async function switchAccountFlow() {
  const en = state.lang === "en";
  if (!(await uiConfirm(en ? "Switch to another account? Your current session on this device will be replaced." : "切换到另一个账号？此设备当前的会话将被替换。"))) return;
  const code = await uiPrompt(en ? "Recovery code of the account to recover" : "输入要恢复的账号恢复码", "", { title: en ? "Switch account" : "切换账号" });
  if (!code) return;
  try {
    const r = await api("/v1/auth/recovery/use", { method: "POST", body: JSON.stringify({ code }) });
    state.token = r.token;
    state.playerId = r.playerId || "";
    localStorage.setItem(STORAGE.token, state.token);
    if (state.playerId) localStorage.setItem(STORAGE.player, state.playerId);
    location.reload();
  } catch (err) { appendText(`（${err.message || (en ? "Recovery failed" : "恢复失败")}）`); }
}

async function logoutAccountFlow() {
  const en = state.lang === "en";
  if (!(await uiConfirm(en ? "Log out of this device?" : "退出此设备上的账号？"))) return;
  try { await api("/v1/auth/logout", { method: "POST" }); } catch { /* local logout anyway */ }
  localStorage.removeItem(STORAGE.token);
  localStorage.removeItem(STORAGE.player);
  location.reload();
}

async function generateRecoveryFlow() {
  const en = state.lang === "en";
  try {
    const r = await api("/v1/auth/recovery/generate", { method: "POST" });
    appendBlocks([{ body: [{ text: en ? `[Account] Recovery code: ${r.code} — shown once, write it down.` : `〔账号〕恢复码：${r.code}　只显示一次，请抄下。`, style: "chronicle" }], continue_hint: false }]);
    return r.code;
  } catch (err) {
    if (err && err.message === "unauthorized") return "";
    appendText(`（${err.message || (en ? "Generate failed" : "生成失败")}）`);
  }
  return "";
}

function updatePasswordStrength() {
  const v = $("#regPassword")?.value || "";
  let score = 0;
  if (v.length >= 8) score++;
  if (/[A-Za-z]/.test(v) && /[0-9]/.test(v)) score++;
  if (/[^A-Za-z0-9]/.test(v) || v.length >= 12) score++;
  const bars = $$("#pwdStrength i");
  bars.forEach((b, i) => { b.className = i < score ? "on" : ""; if (i < score && score >= 3) b.classList.add("strong"); });
  const label = $("#pwdStrengthText");
  if (label) label.textContent = !v ? "未填写" : (score <= 1 ? "偏弱" : score === 2 ? "可用" : "稳固");
}

function showRecoveryCode(code) {
  const en = state.lang === "en";
  const back = document.createElement("div");
  back.className = "recovery-backdrop";
  back.innerHTML = `<div class="recovery-card"><div class="recovery-seal">归</div><h2>${en ? "Your recovery code" : "你的恢复码"}</h2><p>${en ? "It is shown only once. Write it down; it is the only way back if you lose the password." : "只显示一次。请抄下；忘记密码时，它是回到此账号的唯一凭据。"}</p><code class="recovery-code" id="recoveryCodeText">${escapeHtml(code)}</code><div class="recovery-actions"><button class="btn" id="recoveryCopy">${en ? "Copy" : "抄下"}</button><button class="btn primary" id="recoveryDone">${en ? "I have written it down" : "我已抄下"}</button></div></div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.querySelector("#recoveryDone").addEventListener("click", close);
  back.querySelector("#recoveryCopy").addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(code); back.querySelector("#recoveryCopy").textContent = en ? "Copied" : "已抄下"; } catch { /* ignore */ }
  });
}

function togglePasswordEye(btn) {
  const input = document.getElementById(btn.dataset.eye);
  if (!input) return;
  const visible = input.type === "password";
  input.type = visible ? "text" : "password";
  btn.classList.toggle("is-visible", visible);
  btn.setAttribute("aria-pressed", visible ? "true" : "false");
  const label = visible ? "隐藏密码" : "显示密码";
  btn.setAttribute("aria-label", label);
  btn.setAttribute("title", label);
}


// ---------------------------------------------------------------------------
// 攻略
// ---------------------------------------------------------------------------
function _guideInline(text) {
  return escapeHtml(text).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
}

function _guideBlocks(lines) {
  let html = "";
  let inList = false;
  for (const line of lines || []) {
    const t = String(line);
    if (t.startsWith("- ")) {
      if (!inList) { html += "<ul>"; inList = true; }
      html += `<li>${_guideInline(t.slice(2))}</li>`;
    } else {
      if (inList) { html += "</ul>"; inList = false; }
      if (t.startsWith("! ")) html += `<p class="guide-note">${_guideInline(t.slice(2))}</p>`;
      else if (t) html += `<p>${_guideInline(t)}</p>`;
    }
  }
  if (inList) html += "</ul>";
  return html;
}

function _guideSearchText(a) {
  const parts = [a.title, a.tag || "", a.lead || ""];
  for (const sec of a.sections || []) {
    if (sec.h) parts.push(sec.h);
    for (const x of (sec.p || [])) parts.push(x);
    for (const x of (sec.list || [])) parts.push(x);
  }
  return parts.join(" ").toLowerCase();
}

function _guideArticleHtml(a, open) {
  const blocks = (a.sections || []).map((sec) => `
    <section class="guide-section">
      ${sec.h ? `<h4>${escapeHtml(sec.h)}</h4>` : ""}
      ${_guideBlocks(sec.p)}
      ${_guideBlocks(sec.list)}
    </section>`).join("");
  return `<details class="guide-article" ${open ? "open" : ""} data-guide-search="${escapeHtml(_guideSearchText(a))}">
    <summary><span>${escapeHtml(a.title)}</span>${a.tag ? `<em>${escapeHtml(a.tag)}</em>` : ""}<i aria-hidden="true"></i></summary>
    <div class="guide-body">
      ${a.lead ? `<p class="guide-lead">${_guideInline(a.lead)}</p>` : ""}
      ${blocks}
    </div>
  </details>`;
}

function openGuidePanel(categoryId = "start") {
  const old = document.querySelector(".guide-backdrop");
  if (old) old.remove();
  const back = document.createElement("div");
  back.className = "guide-backdrop";
  back.innerHTML = `<div class="guide-shell" role="dialog" aria-modal="true" aria-label="人间攻略">
    <button class="close guide-close" id="guideClose" type="button" aria-label="关闭攻略">×</button>
    <aside class="guide-side">
      <div class="guide-brand"><span class="guide-brand-seal">略</span><div><b>人间攻略</b><small>从第一世到轮回</small></div></div>
      <label class="guide-search"><span>寻</span><input id="guideSearch" type="search" placeholder="搜索：婚配、农桑、穿越、恢复码……" /></label>
      <nav class="guide-nav" id="guideNav">${GUIDE_CATEGORIES.map((c) => `<button type="button" class="guide-cat" data-guide-cat="${c.id}"><i>${c.seal}</i><span>${c.title}</span></button>`).join("")}</nav>
      <p class="guide-side-foot">攻略随版本更新。<br>先看「必读」，再按需要查。</p>
    </aside>
    <main class="guide-main">
      <div class="guide-main-head">
        <div><div class="guide-kicker" id="guideKicker">攻略 · 启</div><h2 id="guideTitle">初入人间</h2></div>
      </div>
      <div class="guide-content" id="guideContent"></div>
    </main>
  </div>`;
  document.body.appendChild(back);
  const close = () => { back.remove(); document.body.classList.remove("guide-open"); };
  const content = back.querySelector("#guideContent");
  const title = back.querySelector("#guideTitle");
  const kicker = back.querySelector("#guideKicker");
  const search = back.querySelector("#guideSearch");

  const render = () => {
    const q = (search.value || "").trim().toLowerCase();
    back.querySelectorAll("[data-guide-cat]").forEach((b) => b.classList.toggle("active", b.dataset.guideCat === categoryId));
    let cat = GUIDE_CATEGORIES.find((c) => c.id === categoryId) || GUIDE_CATEGORIES[0];
    if (q) {
      const hits = [];
      for (const c of GUIDE_CATEGORIES) {
        for (const a of c.articles) {
          if (_guideSearchText(a).includes(q)) hits.push({ c, a });
        }
      }
      kicker.textContent = "搜索 · 攻略";
      title.textContent = `“${search.value.trim()}”`;
      content.innerHTML = `<div class="guide-cat-intro"><span class="guide-cat-seal">寻</span><div><b>${hits.length} 条相关攻略</b><p>没有找到？换一个词，或从左侧分类进入。</p></div></div>`
        + (hits.length ? hits.map(({ c, a }, i) => `<div class="guide-hit-cat">${escapeHtml(c.title)}</div>${_guideArticleHtml(a, i < 3)}`).join("") : `<p class="guide-empty">没有找到这一条。试试「婚配」「农事」「转世」「账号」。</p>`);
      return;
    }
    kicker.textContent = `攻略 · ${cat.seal}`;
    title.textContent = cat.title;
    content.innerHTML = `<div class="guide-cat-intro"><span class="guide-cat-seal">${escapeHtml(cat.seal)}</span><div><b>${escapeHtml(cat.title)}</b><p>${escapeHtml(cat.summary)}</p></div></div>`
      + cat.articles.map((a, i) => _guideArticleHtml(a, i === 0)).join("");
  };

  back.querySelector("#guideClose").addEventListener("click", close);
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
  search.addEventListener("input", render);
  back.querySelectorAll("[data-guide-cat]").forEach((b) => b.addEventListener("click", () => {
    categoryId = b.dataset.guideCat;
    search.value = "";
    render();
    content.scrollTop = 0;
  }));
  document.body.classList.add("guide-open");
  render();
  setTimeout(() => back.querySelector("#guideClose")?.focus(), 50);
}

function openLoginPanel() {
  const en = state.lang === "en";
  const back = document.createElement("div");
  back.className = "auth-backdrop";
  back.innerHTML = `<div class="auth-card-shell" role="dialog" aria-modal="true">
    <div class="auth-card-top"><span class="auth-side-seal">归</span><div><div class="auth-card-kicker">${en ? "RETURN TO THE MORTAL WORLD" : "归 来 · 入 世"}</div><h2>${en ? "Sign in" : "登录"}</h2><small>${en ? "Your life waits where you left it." : "此身仍在原处，等你回来。"}</small></div><button class="close" id="loginClose" aria-label="关闭登录">×</button></div>
    <div class="auth-divider"><i></i><span>${en ? "MORTAL WORLD" : "人 间"}</span><i></i></div>
    <form class="auth-form" id="loginForm">
      <label class="ba-field"><span>${en ? "Username / email / phone" : "账号 / 邮箱 / 手机号"}</span><input id="loginIdentifier" maxlength="160" autocomplete="username" required /></label>
      <label class="ba-field"><span>${en ? "Password" : "密码"}</span><span class="pwd-wrap"><input id="loginPassword" type="password" maxlength="128" autocomplete="current-password" required /><button type="button" class="field-eye" data-eye="loginPassword" aria-label="显示密码" aria-pressed="false" title="显示密码"><svg class="eye-off" viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 12s3.4-6.5 9.5-6.5S21.5 12 21.5 12s-3.4 6.5-9.5 6.5S2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="3"/><path d="M4 4l16 16"/></svg><svg class="eye-on" viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 12s3.4-6.5 9.5-6.5S21.5 12 21.5 12s-3.4 6.5-9.5 6.5S2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="3"/></svg></button></span></label>
      <div class="auth-hint" id="loginHint"></div>
      <div class="auth-error" id="loginError"></div>
      <button class="btn primary auth-submit" type="submit" id="loginSubmit">${en ? "Enter the world" : "入 世"}</button>
      <div class="auth-links"><button type="button" class="auth-forgot" id="loginRecover">${en ? "Use recovery code" : "用恢复码"}</button><span>·</span><button type="button" class="auth-forgot" id="loginRegister">${en ? "No account? Register" : "没有账号？注册"}</button></div>
      <div class="auth-card-foot">${en ? "A memory code appears after you enter your account." : "输入账号后，会显示你注册时留下的记忆码。"}</div>
    </form>
  </div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.querySelector("#loginClose").addEventListener("click", close);
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.querySelector("[data-eye]")?.addEventListener("click", (ev) => togglePasswordEye(ev.currentTarget));
  const ident = back.querySelector("#loginIdentifier");
  ident.addEventListener("blur", async () => {
    const v = ident.value.trim(); if (!v) return;
    try {
      const h = await api("/v1/auth/hint?identifier=" + encodeURIComponent(v));
      if (h.found && h.memoryCode) back.querySelector("#loginHint").textContent = (en ? "Memory code: " : "记忆码：") + h.memoryCode;
    } catch { /* ignore */ }
  });
  back.querySelector("#loginRecover").addEventListener("click", () => { close(); switchAccountFlow(); });
  back.querySelector("#loginRegister")?.addEventListener("click", () => { close(); beginRegistration(); });
  back.querySelector("#loginForm").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const err = back.querySelector("#loginError"); err.textContent = "";
    const submit = back.querySelector("#loginSubmit"); submit.disabled = true; submit.textContent = "……";
    try {
      const data = await api("/v1/auth/login", { method: "POST", body: JSON.stringify({ identifier: ident.value.trim(), password: back.querySelector("#loginPassword").value }) });
      state.token = data.token; state.playerId = data.playerId;
      localStorage.setItem(STORAGE.token, state.token); localStorage.setItem(STORAGE.player, state.playerId || "");
      if (data.hasCharacter) { location.reload(); return; }
      close(); $("#arrivalCard").hidden = true; revealBirthFlow(); renderAuthEntry();
    } catch (e) { err.textContent = e.message || (en ? "Sign in failed" : "登录失败"); submit.disabled = false; submit.textContent = en ? "Enter" : "入世"; }
  });
}

function openPasswordModal() {
  const en = state.lang === "en";
  const back = document.createElement("div");
  back.className = "ui-modal-backdrop";
  back.innerHTML = `<div class="ui-modal" role="dialog" aria-modal="true">
    <div class="ui-modal-title">${en ? "Change password" : "修改密码"}</div>
    <form class="auth-form" id="pwdForm">
      <label>${en ? "Current password" : "旧密码"}<input id="pwdOld" type="password" autocomplete="current-password" required /></label>
      <label>${en ? "New password (8+)" : "新密码（至少 8 位）"}<input id="pwdNew" type="password" minlength="8" autocomplete="new-password" required /></label>
      <label>${en ? "Confirm new password" : "确认新密码"}<input id="pwdConfirm" type="password" minlength="8" autocomplete="new-password" required /></label>
      <div class="auth-error" id="pwdError"></div>
      <div class="ui-modal-actions"><button type="button" class="btn" id="pwdCancel">${en ? "Cancel" : "取消"}</button><button type="submit" class="btn primary">${en ? "Save" : "保存"}</button></div>
    </form>
  </div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.querySelector("#pwdCancel").addEventListener("click", close);
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.querySelector("#pwdForm").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const err = back.querySelector("#pwdError");
    const oldP = back.querySelector("#pwdOld").value, newP = back.querySelector("#pwdNew").value;
    if (newP !== back.querySelector("#pwdConfirm").value) { err.textContent = en ? "Passwords do not match." : "两次新密码不一致。"; return; }
    if (!/[A-Za-z]/.test(newP) || !/[0-9]/.test(newP)) { err.textContent = en ? "Password must contain both letters and numbers." : "密码不能是纯数字或纯字母，需同时包含字母和数字。"; return; }
    try {
      await api("/v1/auth/password", { method: "POST", body: JSON.stringify({ old_password: oldP, new_password: newP }) });
      close();
      await uiDialog({ title: en ? "Password changed" : "密码已修改", message: en ? "Other device sessions have been signed out." : "其他设备的会话已退出。", confirmText: en ? "OK" : "知道了", cancelText: en ? "Close" : "关闭" });
    } catch (e) { err.textContent = e.message || (en ? "Failed" : "修改失败"); }
  });
}

function openAccountEntry() {
  if (state.token) openAccountModal();
  else openLoginPanel();
}

function beginRegistration() {
  const card = $("#arrivalCard");
  if (card) card.hidden = true;
  revealBirthFlow();
  renderAuthEntry();
  const el = $("#birthAccountFields");
  if (el) { el.hidden = false; el.scrollIntoView({ block: "center", behavior: "smooth" }); }
  setTimeout(() => $("#regUsername")?.focus(), 250);
}

function openAccountModal() {
  if (!state.token) { openLoginPanel(); return; }
  const en = state.lang === "en";
  const back = document.createElement("div");
  back.className = "auth-backdrop";
  const name = state.character?.name || state.player?.name || state.playerId || "";
  back.innerHTML = `<div class="auth-card-shell" role="dialog" aria-modal="true">
    <div class="auth-card-top"><div><div class="auth-card-kicker">${en ? "YOUR ACCOUNT" : "此 身 · 户 籍"}</div><h2>${en ? "Account" : "账号"}</h2><small>${en ? "This account carries your life across devices." : "此账号承载此身，跨设备归来。"}</small></div><button class="close" id="acctClose" aria-label="关闭账号">×</button></div>
    <div class="acct-identity"><span>${en ? "Name" : "姓名"}</span><b>${escapeHtml(name)}</b><small>${escapeHtml(state.playerId || "")}</small></div>
    <div class="acct-actions">
      <button class="btn" id="acctGenerate">${en ? "Generate recovery code" : "生成恢复码"}</button>
      <button class="btn" id="acctPassword">${en ? "Change password" : "修改密码"}</button>
      <button class="btn" id="acctRecover">${en ? "Recover another account" : "恢复另一个账号"}</button>
      <button class="btn" id="acctLogout">${en ? "Log out" : "退出当前账号"}</button>
      <button class="btn primary" id="acctDone">${en ? "Close" : "合上"}</button>
    </div>
  </div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.querySelector("#acctClose").addEventListener("click", close);
  back.querySelector("#acctDone").addEventListener("click", close);
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.querySelector("#acctRecover").addEventListener("click", async () => { close(); await switchAccountFlow(); });
  back.querySelector("#acctPassword").addEventListener("click", async () => { close(); await openPasswordModal(); });
  back.querySelector("#acctGenerate").addEventListener("click", async () => { const code = await generateRecoveryFlow(); if (code) { close(); showRecoveryCode(code); } });
  back.querySelector("#acctLogout").addEventListener("click", async () => { close(); await logoutAccountFlow(); });
}

function renderSettings() {
  const en = state.lang === "en";
  const body = $("#drawerBody");
  const pref = readPrefs();
  body.innerHTML = `
    <div class="section-title">${t().settings.font}</div>
    <div class="actions">
      ${["small", "normal", "large"].map((k) => `<button class="btn ${pref.fontScale === k ? "primary" : ""}" data-font="${k}">${t().settings[k]}</button>`).join("")}
    </div>
    <div class="section-title">${t().settings.theme}</div>
    <div class="actions">
      <button class="btn ${pref.theme === "auto" ? "primary" : ""}" data-theme-btn="auto">${t().settings.auto}</button>
      <button class="btn ${pref.theme === "paper" ? "primary" : ""}" data-theme-btn="paper">${t().settings.paper}</button>
      <button class="btn ${pref.theme === "night" ? "primary" : ""}" data-theme-btn="night">${t().settings.night}</button>
    </div>
    <div class="section-title">${en ? "Auto-translate" : "自动翻译"}</div>
    <div class="actions">
      <button class="btn ${readPrefs().autoTranslate !== "0" ? "primary" : ""}" data-auto-translate="1">${en ? "On" : "开"}</button>
      <button class="btn ${readPrefs().autoTranslate === "0" ? "primary" : ""}" data-auto-translate="0">${en ? "Off" : "关"}</button>
    </div>
    <div class="section-title">${t().settings.lang}</div>
    <div class="actions">
      <button class="btn ${state.lang === "zh" ? "primary" : ""}" data-lang-btn="zh">${en ? "Chinese" : "中文"}</button>
      <button class="btn ${state.lang === "en" ? "primary" : ""}" data-lang-btn="en">English</button>
    </div>
    <div class="section-title">${en ? "Voice narration" : "朗读"}</div>
    <div class="card tts-toggle-card">
      <div class="tts-toggle-head"><b>${ttsEnabledPref() ? (en ? "Narration on" : "朗读已开启") : (en ? "Narration off" : "朗读未开启")}</b><button class="btn ${ttsEnabledPref() ? "primary" : ""}" id="ttsToggleBtn">${ttsEnabledPref() ? (en ? "Turn off" : "关闭朗读") : (en ? "Turn on" : "开启朗读")}</button></div>
      <p class="muted">${en ? "When on, you can choose a male or female narrator and read the current scene." : "开启后，才可选择男女声并朗读当前剧情。"}</p>
    </div>
    ${ttsEnabledPref() ? `
    <div class="section-title">${en ? "Narrator voice" : "朗读音色"}</div>
    <div class="actions">
      ${[["male", en ? "Male · deep" : "男声·沉雅"], ["male_clear", en ? "Male · bright" : "男声·清朗"], ["female", en ? "Female · warm" : "女声·温婉"], ["female_clear", en ? "Female · clear" : "女声·清越"]].map(([k, label]) => `<button class="btn ${ttsVoicePref() === k ? "primary" : ""}" data-tts-voice="${k}">${label}</button>`).join("")}
    </div>
    <div class="muted" style="margin-top:5px">${en ? "A storyteller's pace, a little slower; switch between male and female voices." : "说书人语速，略慢；男女声可随时切换。"}</div>
    <div class="actions">
      <button class="btn primary" id="ttsReadBtn">${en ? "Read this scene aloud" : "朗读本场"}</button>
      <button class="btn" id="ttsStopBtn">${en ? "Stop reading" : "停止朗读"}</button>
    </div>
    <p class="muted tts-status" id="ttsStatus" aria-live="polite"></p>
` : ""}
    <div class="section-title">${en ? "Ambient sound" : "环境声"}</div>
    <div class="card tts-toggle-card">
      <div class="tts-toggle-head"><b>${ambientSoundOn() ? (en ? "Ambient sound on" : "环境声已开启") : (en ? "Ambient sound off" : "环境声未开启")}</b><button class="btn ${ambientSoundOn() ? "primary" : ""}" id="ambientToggleBtn">${ambientSoundOn() ? (en ? "Turn off" : "关闭环境声") : (en ? "Turn on" : "开启环境声")}</button></div>
      <p class="muted">${en ? "Low wind and room tone; no music copyright. Stops when you close the page." : "低音量风声与室内底噪，无版权音乐；关闭页面即停。"}</p>
    </div>
    <div class="section-title">${en ? "3D world stage" : "三维世界舞台"}</div>
    <div class="card tts-toggle-card">
      <div class="tts-toggle-head"><b>${state.worldStage ? (en ? "World stage on" : "世界舞台已开启") : (en ? "World stage off" : "世界舞台未开启")}</b><button class="btn ${state.worldStage ? "primary" : ""}" id="worldStageToggleBtn">${state.worldStage ? (en ? "Turn off" : "关闭舞台") : (en ? "Turn on" : "开启舞台")}</button></div>
      <p class="muted">${en ? "A procedural Three.js landscape behind the text: sky, ridges, ward silhouettes. Low-end devices fall back automatically." : "正文上方的程序化 Three.js 舞台：天穹、远山、城郭剪影；低端设备自动回退。"}${state.worldStageBackend ? ` · ${state.worldStageBackend === "webgpu" ? "WebGPU" : "WebGL"}` : ""}</p>
      <div class="tts-toggle-head" style="margin-top:8px"><b>${navigator.gpu ? (localStorage.getItem("renjian.webgpu") === "1" ? (en ? "WebGPU experimental on" : "WebGPU 实验已开启") : (en ? "WebGPU experimental off" : "WebGPU 实验未开启")) : (en ? "WebGPU unsupported" : "此浏览器不支持 WebGPU")}</b><button class="btn ${localStorage.getItem("renjian.webgpu") === "1" ? "primary" : ""}" id="webgpuToggleBtn" ${navigator.gpu ? "" : "disabled"}>${localStorage.getItem("renjian.webgpu") === "1" ? (en ? "Turn off" : "关闭") : (en ? "Turn on" : "开启")}</button></div>
      <p class="muted">${en ? "Experimental: the world stage uses WebGPURenderer when available; falls back to WebGL automatically." : "实验性：世界舞台在支持时使用 WebGPURenderer；失败自动回退 WebGL。"}</p>
      <div class="tts-toggle-head" style="margin-top:8px"><b>${localStorage.getItem("renjian.realtimeStage") !== "0" ? (en ? "Live interaction stage on" : "实时舞台已开启") : (en ? "Live interaction stage off" : "实时舞台已关闭")}</b><button class="btn ${localStorage.getItem("renjian.realtimeStage") !== "0" ? "primary" : ""}" id="realtimeStageToggleBtn">${localStorage.getItem("renjian.realtimeStage") !== "0" ? (en ? "Turn off" : "关闭") : (en ? "Turn on" : "开启")}</button></div>
      <p class="muted">${en ? "When on, every action and dialogue reshapes the stage in real time (props, focus, people). Turn off for a calmer, ambient-only stage." : "开启后，每次动作/对话都会实时改变舞台（道具、焦点、人物）；关闭则只保留氛围背景。"}</p>
    </div>
    <div class="section-title">${en ? "3D quality" : "三维画质"}</div>
    <div class="actions">
      ${[["auto", en ? "Auto" : "自动"], ["high", en ? "High" : "高"], ["mid", en ? "Medium" : "中"], ["low", en ? "Low" : "低"]].map(([k, label]) => `<button class="btn ${(localStorage.getItem("renjian.quality") || "auto") === k ? "primary" : ""}" data-quality="${k}">${label}</button>`).join("")}
    </div>
    <p class="muted" style="margin-top:5px">${en ? "Low keeps paper maps and the 2D scene; changes apply when a 3D view opens next." : "低画质保留纸面舆图与 2D 场景；下一次打开 3D 时生效。"}</p>
    <div class="section-title">${en ? "Interface mode" : "界面模式"}</div>
    <div class="actions">
      <button class="btn ${gameModeOn() ? "primary" : ""}" data-game-mode="game">${en ? "Mobile game" : "手游模式"}</button>
      <button class="btn ${!gameModeOn() ? "primary" : ""}" data-game-mode="read">${en ? "Reader" : "阅读模式"}</button>
    </div>
    <div class="muted" style="margin-top:5px">${en ? "Mobile game: full-screen scene, portrait HUD and dialogue panel. Reader: the original text page." : "手游模式：全屏场景、立绘 HUD、对话面板；阅读模式：原来的文字页面。"}</div>
    <div class="section-title">${en ? "Reading & accessibility" : "阅读与无障碍"}</div>
    <div class="actions">
      <button class="btn ${pref.contrast === "high" ? "primary" : ""}" data-contrast-btn="${pref.contrast === "high" ? "normal" : "high"}">${en ? "High contrast" : "高对比度"}</button>
    </div>
    <div class="section-title">${en ? "Art" : "美术"}</div>
    <div class="card">
      <div class="row"><span class="k">${en ? "Artist assets" : "画师资产"}</span><span class="v">${state.artistAssets ? (en ? "loaded" : "已接入") : (en ? "not connected; procedural fallback" : "未接入，使用程序化资产")}</span></div>
      <p class="muted" style="margin:5px 0 0">${en ? "Drop files into web/assets/artist and update manifest.json; missing files fall back automatically." : "把画师文件放进 web/assets/artist 并更新 manifest.json；缺失时自动回退。"}</p>
    </div>
    <div class="section-title">${en ? "Server" : "服务器"}</div>
    <div class="card">
      <div class="row"><span class="k">${en ? "Mode" : "模式"}</span><span class="v">${state.cluster ? (en ? "Single realm" : "单大区") : "—"}</span></div>
      <div class="row"><span class="k">${en ? "Lines" : "分线"}</span><span class="v">${state.cluster ? state.cluster.lineMax : "3"}</span></div>
      <div class="row"><span class="k">${en ? "Cross-server" : "跨服"}</span><span class="v">${state.cluster && state.cluster.crossServer ? (en ? "enabled" : "已启用") : (en ? "not enabled" : "未启用")}</span></div>
      <p class="muted" style="margin:5px 0 0">${en ? "Single shard with 1-3 lines; cross-server and merge are not enabled." : "当前为单大区 + 1–3 分线；跨服/合服尚未启用。"}</p>
    </div>
    <div class="section-title">${en ? "Historical review" : "史学审校"}</div>
    <div class="card">
      <div class="tts-toggle-head"><b>${state.historyReview && state.historyReview.externalSigned ? (en ? "Externally signed" : "外部已签字") : (en ? "External sign-off pending" : "外部签字未完成")}</b><span class="muted">${state.historyReview ? `${state.historyReview.reviewed}/${state.historyReview.total}` : "—"}</span></div>
      <p class="muted" style="margin:5px 0 8px">${en ? "Internal review is complete; an independent historian's signature is still required. The CSV is available for review." : "内部逐条复核已完成；仍需外部独立史学编辑签字。可下载 CSV 审校。"}</p>
      <p class="muted" style="margin:0 0 8px">${state.historyReview && state.historyReview.signoffEnabled ? (en ? "Sign-off is enabled." : "签字功能已启用。") : (en ? "Sign-off is not enabled (HISTORY_REVIEW_TOKEN not configured)." : "签字功能未启用（尚未配置 HISTORY_REVIEW_TOKEN）。")}</p>
      ${state.historyReview && state.historyReview.externalSigned ? `<p class="muted" style="margin:0 0 8px">${escapeHtml(state.historyReview.signedBy || "")}${state.historyReview.signedOrg ? " · " + escapeHtml(state.historyReview.signedOrg) : ""}${state.historyReview.signedAt ? " · " + escapeHtml(state.historyReview.signedAt) : ""}</p>` : ""}
      <div class="actions"><a class="btn" href="/v1/world/history-review.csv" target="_blank" rel="noopener">${en ? "Download CSV" : "下载审校 CSV"}</a><a class="btn" href="/v1/world/history-review/packet" target="_blank" rel="noopener">${en ? "Review packet" : "审校包"}</a></div>
    </div>
    <div class="section-title">${en ? "Demo (P0)" : "演示（P0）"}</div>
    <div class="card">
      <p class="muted" style="margin:0 0 8px">${en ? "Advance the remaining years to death; then be reborn carrying your past-life memories." : "把余下的岁月推演完，直到死亡；随后可带着宿世之忆转世。"}</p>
      <div class="actions">
        <button class="btn" id="skipLifeBtn">${en ? "Advance this life (to death)" : "推演此生（至死亡）"}</button>
        <button class="btn primary" id="rebirthBtn" hidden>${en ? "Enter the underworld · Rebirth" : "入幽冥 · 转世"}</button>
      </div>
      <p class="muted" id="bubbleQuota" style="margin:10px 0 0">${en ? "Scene-time quota: loading…" : "时泡额度：读取中…"}</p>
      <div class="actions">
        <button class="btn" id="bubbleStartBtn">${en ? "Enter a scene (time bubble)" : "入戏（时泡）"}</button>
        <button class="btn" id="bubbleEndBtn">${en ? "Leave the scene (settle time debt)" : "出戏（结算时间债）"}</button>
      </div>
    </div>
    <div class="section-title">${en ? "Account" : "账号"}</div>
    <div class="card"><div class="muted">${en ? "A recovery code lets you return on another device. It is shown once; a new one invalidates the old." : "恢复码可让你在别的设备回到此账号；只显示一次，新码会使旧码失效。"}</div>
      <div class="actions"><button class="btn" id="genRecoveryBtn">${en ? "Generate recovery code" : "生成账号恢复码"}</button>
      <button class="btn" id="switchAccountBtn">${en ? "Recover another account" : "恢复另一个账号"}</button>
      <button class="btn" id="logoutBtn">${en ? "Log out" : "退出当前账号"}</button></div></div>
    <div class="section-title">${en ? "Archive" : "宿忆存档"}</div>
    <div class="actions"><button class="btn" id="exportMemorySettings">${en ? "Export all memories" : "导出宿忆全录"}</button></div>
    <div class="section-title">${en ? "About" : "关于"}</div>
    <div class="actions"><a class="btn" href="/privacy.html" target="_blank">${en ? "Privacy" : "隐私"}</a><a class="btn" href="/terms.html" target="_blank">${en ? "Terms" : "协议"}</a><a class="btn" href="/refund.html" target="_blank">${en ? "Refunds" : "退款"}</a></div>
    <p class="muted" style="margin-top:18px">${en ? "Mortal World v" + APP_VERSION + " · P0 beta" : "人间 v" + APP_VERSION + " · P0 内测版"}</p>`;
  $$("[data-font]").forEach((b) => b.addEventListener("click", () => { setFont(b.dataset.font); renderSettings(); }));
  $("#ambientToggleBtn")?.addEventListener("click", () => { setAmbientSound(!ambientSoundOn()); renderSettings(); });
  $("#webgpuToggleBtn")?.addEventListener("click", () => {
    const next = localStorage.getItem("renjian.webgpu") === "1" ? "0" : "1";
    localStorage.setItem("renjian.webgpu", next);
    stopWorldStage();
    ensureWorldStage();
    renderSettings();
  });
  $("#worldStageToggleBtn")?.addEventListener("click", () => {
    if (state.worldStage) { localStorage.setItem("renjian.worldStage", "0"); stopWorldStage(); }
    else { localStorage.setItem("renjian.worldStage", "1"); ensureWorldStage(); }
    renderSettings();
  });
  $("#realtimeStageToggleBtn")?.addEventListener("click", () => {
    const on = localStorage.getItem("renjian.realtimeStage") !== "0";
    localStorage.setItem("renjian.realtimeStage", on ? "0" : "1");
    try { refreshWorldStage(); } catch { /* ignore */ }
    renderSettings();
  });
  $$("[data-theme-btn]").forEach((b) => b.addEventListener("click", () => { setTheme(b.dataset.themeBtn); renderSettings(); }));
  $$("[data-quality]").forEach((b) => b.addEventListener("click", () => { localStorage.setItem("renjian.quality", b.dataset.quality); stopWorldStage(); ensureWorldStage(); renderSettings(); }));
  $$("[data-game-mode]").forEach((b) => b.addEventListener("click", () => { setGameMode(b.dataset.gameMode === "game"); renderSettings(); }));
  $$("[data-auto-translate]").forEach((b) => b.addEventListener("click", () => { localStorage.setItem(STORAGE.autoTranslate, b.dataset.autoTranslate); resetAutoTranslate(); renderSettings(); }));
  $$("[data-contrast-btn]").forEach((b) => b.addEventListener("click", () => { setContrast(b.dataset.contrastBtn); renderSettings(); }));
  $$("[data-tts-voice]").forEach((b) => b.addEventListener("click", () => { localStorage.setItem(STORAGE.ttsVoice, b.dataset.ttsVoice); renderSettings(); }));
  $("#ttsToggleBtn")?.addEventListener("click", () => {
    const next = !ttsEnabledPref();
    localStorage.setItem(STORAGE.ttsEnabled, next ? "1" : "0");
    if (!next) stopTts("");
    renderSettings();
  });
  $("#ttsReadBtn")?.addEventListener("click", readSceneAloud);
  $("#ttsStopBtn")?.addEventListener("click", () => stopTts(state.lang === "en" ? "Stopped." : "已停止。"));
  $("#ttsFollowStop")?.addEventListener("click", () => stopTts(state.lang === "en" ? "Stopped." : "已停止。"));
  $("#ttsFollowPlay")?.addEventListener("click", () => { try { if (ttsAudio && ttsAudio.paused) ttsAudio.play(); } catch { /* ignore */ } });
  $$("[data-lang-btn]").forEach((b) => b.addEventListener("click", () => { setLang(b.dataset.langBtn); renderSettings(); }));
  $("#skipLifeBtn")?.addEventListener("click", skipLife);
  $("#rebirthBtn")?.addEventListener("click", rebirthLife);
  $("#bubbleStartBtn")?.addEventListener("click", bubbleStart);
  $("#bubbleEndBtn")?.addEventListener("click", bubbleEnd);
  $("#exportMemorySettings")?.addEventListener("click", exportMemory);
  $("#genRecoveryBtn")?.addEventListener("click", () => generateRecoveryFlow());
  $("#switchAccountBtn")?.addEventListener("click", () => switchAccountFlow());
  $("#logoutBtn")?.addEventListener("click", () => logoutAccountFlow());
  // 初期暂不展示支付/商品入口；可玩性与留存优先。
  api("/v1/bubble/quota")
    .then((q) => {
      const el = $("#bubbleQuota");
      if (el) el.textContent = en
        ? `Scene-time quota: ${q.remainingRealHours} / ${q.quotaRealHoursPerDay} real hours left${q.openBubble ? " (in a scene)" : ""}`
        : `时泡额度：剩余 ${q.remainingRealHours} / ${q.quotaRealHoursPerDay} 现实小时${q.openBubble ? "（正在入戏）" : ""}`;
    })
    .catch(() => {});
}

// ---------------------------------------------------------------------------
// 生命闭环（P0.2）：推演一生 → 死亡 → 转世
// ---------------------------------------------------------------------------

async function skipLife() {
  if (state.busy) return;
  if (!(await uiConfirm(state.lang === "en" ? "Advance the remaining years to death? Death is irreversible." : "推演余下岁月，直到死亡？死亡不可逆。"))) return;
  closeDrawer();
  state.busy = true;
  appendBlocks([{ body: [{ text: state.lang === "en" ? "(Years flow by)" : "（岁月如流）", style: "chronicle" }] }]);
  try {
    const data = await api("/v1/life/skip", {
      method: "POST",
      body: JSON.stringify({ years: 60, locale: state.lang }),
    });
    if (data.worldClock) updateClockFrom(data.worldClock);
    if (data.alive) {
      renderMontage(data.montage || []);
      appendText(state.lang === "en"
        ? `${Math.round(data.yearsPassed)} years pass; you are still alive (${Math.floor(data.character.ageGy)} yrs).`
        : `又过去了 ${Math.round(data.yearsPassed)} 年，你还活着（${Math.floor(data.character.ageGy)} 岁）。`);
      return;
    }
    const st = data.settlement || {};
    appendBlocks([{
      body: [
        { text: `〔寿终〕享年 ${Math.floor(st.deathAgeGy || 0)} 岁。`, style: "chronicle" },
        ...(st.montage || []).map((line) => ({ text: line, style: "chronicle" })),
        { text: st.biography || "", style: "chronicle" },
        ...(st.keptMemories || []).slice(0, 4).map((m) => ({ text: `宿忆：${m.summary}`, style: "inner" })),
      ],
    }]);
    if (st.archive) {
      appendBlocks([{ body: [{ text: `〔入史〕${st.archive.title || "列传"}`, style: "chronicle" }, { text: st.archive.epitaph || "", style: "chronicle" }] }]);
    }
    state.character = data.character || state.character;
    offerRebirthChips();
  } catch (err) {
    appendText(`（${err.message || "推演失败"}）`);
  } finally {
    state.busy = false;
  }
}

async function rebirthLife() {
  if (state.busy) return;
  closeDrawer();
  showOverlay(t().rebirthHint, "rebirth");
}

function showRebirthDynastyModal(gender) {
  const en = state.lang === "en";
  const sel = $("#dynastySelect");
  const opts = sel ? Array.from(sel.options).filter((o) => o.value !== "current").map((o) => `<option value="${escapeHtml(o.value)}">${escapeHtml(o.textContent)}</option>`).join("") : "";
  const back = document.createElement("div");
  back.className = "ui-modal-backdrop";
  back.innerHTML = `<div class="ui-modal" role="dialog" aria-modal="true"><div class="ui-modal-title">${en ? "Choose the next dynasty" : "选择下一轮回朝代"}</div><div class="ui-modal-message">${en ? "The exclusive world has reached the end of the Republic. Choose a dynasty to begin a new exclusive cycle." : "穿越已到民国末年。请指定下一轮回朝代，开启新的穿越时间线。"}</div><select class="ui-modal-input" id="rebirthDynastySelect">${opts}</select><div class="ui-modal-actions"><button class="btn" id="rebirthDynastyCancel">${en ? "Cancel" : "取消"}</button><button class="btn primary" id="rebirthDynastyGo">${en ? "Begin" : "开始"}</button></div></div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.querySelector("#rebirthDynastyCancel").addEventListener("click", close);
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
  back.querySelector("#rebirthDynastyGo").addEventListener("click", () => { const v = back.querySelector("#rebirthDynastySelect").value; close(); doRebirth(gender, v); });
}

async function doRebirth(gender, dynasty) {
  if (state.busy) return;
  hideOverlay();
  state.busy = true;
  try {
    const data = await api("/v1/life/rebirth", {
      method: "POST",
      body: JSON.stringify({ locale: state.lang, gender: gender || undefined, dynasty: dynasty || undefined }),
    });
    const c = data.character || {};
    appendBlocks([{
      body: [
        { text: `〔第 ${data.incarnation} 世〕天意如此，你又睁开了眼。`, style: "chronicle" },
        ...(data.mode === "lineage"
          ? [{ text: `你投生在自己的后代家中（父 ${data.lineage.parents.father}、母 ${data.lineage.parents.mother}）。香火未断。`, style: "chronicle" }]
          : []),
        { text: `你降生在${c.homeTown || c.locationId || "另一个地方"}，这一世名叫${c.name || "无名"}。首世之护已过。`, style: "body" },
        ...(data.inheritedMemories || []).slice(0, 3).map((m) => ({ text: `宿世残影：${m.summary}`, style: "inner" })),
      ],
    }]);
    track("incarnate", { characterId: c.characterId, gender: c.gender });
    if (data.worldClock) updateClockFrom(data.worldClock);
    state.character = c;
    state.mode = "incarnate";
    state.gender = "";
    if (data.worldClock) state.worldClock = data.worldClock;
    renderHeroSummary();
    setChips([]);
    try {
      const boot = await api("/v1/bootstrap");
      renderBootstrap(boot);
    } catch { /* ignore */ }
  } catch (err) {
    const msg = String(err.message || "");
    if (msg.includes("指定下一轮回朝代") || msg.includes("dynasty")) {
      state.busy = false;
      showRebirthDynastyModal(gender);
      return;
    }
    if (msg.includes("此身已入史") || msg.includes("next era")) {
      state.busy = false;
      showRebirthBlockedModal(msg);
      return;
    }
    appendText(`（${msg || "转世失败"}）`);
  } finally {
    state.busy = false;
  }
}

function showRebirthBlockedModal(msg) {
  const en = state.lang === "en";
  let reason = en
    ? "This life has entered the archive; rebirth waits for the next era."
    : "此身已入史，本纪元内不能重生；请等纪元结束，或在史册中查看这一生。";
  try {
    const parsed = JSON.parse(msg);
    if (parsed && typeof parsed === "object") reason = en ? (parsed.reasonEn || reason) : (parsed.reason || reason);
  } catch { /* keep default */ }
  const back = document.createElement("div");
  back.className = "ui-modal-backdrop";
  back.innerHTML = `<div class="ui-modal" role="dialog" aria-modal="true">
    <div class="ui-modal-title">${en ? "This life is sealed" : "此身已入史"}</div>
    <div class="ui-modal-message">${escapeHtml(reason)}</div>
    <div class="ui-modal-actions"><button class="btn primary" id="rebirthBlockedArchive">${en ? "Read the chronicle" : "阅读纪元列传"}</button></div>
  </div>`;
  document.body.appendChild(back);
  const close = () => back.remove();
  back.querySelector("#rebirthBlockedArchive").addEventListener("click", () => { close(); openDrawer("lives"); });
  back.addEventListener("click", (e) => { if (e.target === back) close(); });
}

function characterIsDead() {
  const c = state.character || {};
  return c.lifeState === "dead" || c.lifeState === "sealed" || c.alive === false;
}

// 死亡后收敛 HUD 并给出「入幽冥 · 转世」入口；bootstrap/skip 死亡都走这里。
function offerRebirthChips() {
  const en = state.lang === "en";
  ["#gameHud", "#gameModeBg", "#gameSprite", "#heroStrip"].forEach((sel) => {
    const el = document.querySelector(sel);
    if (el) el.hidden = true;
  });
  setChips([
    { label: en ? "Enter the underworld · Rebirth" : "入幽冥 · 转世", command: "__rebirth__" },
    { label: en ? "Read the chronicle" : "阅读纪元列传", command: "__lives__" },
  ]);
}

function maybeOfferRebirth() {
  if (!characterIsDead()) return;
  const en = state.lang === "en";
  offerRebirthChips();
  appendBlocks([{ body: [{ text: `〔此生已终〕${en ? "This life has entered the archive. You may enter the underworld to be reborn." : "此身已入史，可入幽冥转世。"}`, style: "chronicle" }], continue_hint: false }]);
}

async function bubbleStart() {
  try {
    const data = await api("/v1/bubble/start", { method: "POST", body: JSON.stringify({ kind: "scene" }) });
    localStorage.setItem("renjian.bubble", data.bubbleId);
    appendBlocks([{ body: [{ text: "〔此刻凝住〕你入戏了。此身只在这一景里。", style: "chronicle" }] }]);
  } catch (err) {
    appendText(`（${err.message || "入戏失败"}）`);
  }
}

async function bubbleEnd() {
  const id = localStorage.getItem("renjian.bubble");
  if (!id) { appendText("（未在戏中）"); return; }
  try {
    const data = await api("/v1/bubble/end", { method: "POST", body: JSON.stringify({ bubbleId: id }) });
    localStorage.removeItem("renjian.bubble");
    appendBlocks([{ body: [
      { text: "〔出戏〕" + (data.montage || ""), style: "chronicle" },
      { text: `时间债：${data.debtGameDays} 游戏日。`, style: "sys" },
    ] }]);
  } catch (err) {
    appendText(`（${err.message || "出戏失败"}）`);
  }
}

function renderMontage(lines) {
  if (!lines || !lines.length) return;
  appendBlocks([{ body: lines.map((line) => ({ text: line, style: "chronicle" })) }]);
}

function updateClockFrom(worldClock) {
  if (!worldClock) return;
  state.worldClock = worldClock;
  const en = state.lang === "en";
  const label = (en ? (worldClock.displayEn || worldClock.display_en) : (worldClock.display || worldClock.yearLabel)) || worldClock.display || worldClock.yearLabel;
  if (label) $("#clockLabel").textContent = label;
  renderHeroSummary();
}


// ---------------------------------------------------------------------------
// 天下：开放世界地图 / 在线存在 / 本地谈话 / 同行
// ---------------------------------------------------------------------------

function worldRegionCard(r, en, currentId) {
  const neighbor = (r.neighbors || []).length > 0;
  const state = r.state || {};
  const online = Number(r.onlineCount || 0);
  return `<button type="button" class="world-node ${r.regionId === currentId ? "current" : ""}" data-world-region="${escapeHtml(r.regionId)}" ${r.regionId === currentId ? "aria-current=location" : ""}>
    <span class="world-node-name">${escapeHtml(r.name || r.nameZh || "")}</span>
    <span class="world-node-meta">${online ? (en ? online + " online" : online + " 人在此") : (en ? "quiet" : "无人")} · ${escapeHtml(r.kindLabel || r.kind || "")}</span>
    <span class="world-node-state">丰 ${Math.round((state.prosperity || 0) * 100)} · 安 ${Math.round((state.security || 0) * 100)}</span>
  </button>`;
}


function ensureWorldSocket(regionId) {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const host = apiBase() ? new URL(apiBase()).host : location.host;
  const url = `${proto}://${host}/ws/world/${encodeURIComponent(regionId)}?token=${encodeURIComponent(state.token || "")}`;
  if (state.worldSocket && state.worldSocketRegion === regionId && state.worldSocket.readyState <= 1) return;
  if (state.worldReconnectTimer) { clearTimeout(state.worldReconnectTimer); state.worldReconnectTimer = null; }
  if (state.worldSocket) { try { state.worldSocket.close(); } catch { /* ignore */ } state.worldSocket = null; }
  if (state.worldPingTimer) { clearInterval(state.worldPingTimer); state.worldPingTimer = null; }
  try {
    const ws = new WebSocket(url);
    state.worldSocket = ws;
    state.worldSocketRegion = regionId;
    ws.onopen = () => {
      state.worldPingTimer = setInterval(() => { try { if (ws.readyState === 1) ws.send(JSON.stringify({ type: "heartbeat", activity: "天下" })); } catch { /* ignore */ } }, 25000);
    };
    ws.onmessage = (ev) => {
      let data;
      try { data = JSON.parse(ev.data); } catch { return; }
      if (data.type === "hello") {
        const log = document.getElementById("worldChatLog");
        if (log && Array.isArray(data.chat)) {
          log.innerHTML = data.chat.length ? data.chat.map((m) => `<div class="world-chat-line"><b>${escapeHtml(m.name || "某人")}</b><span>${escapeHtml(m.text || "")}</span></div>`).join("") : `<p class="muted">${state.lang === "en" ? "No local talk yet." : "本地尚无人说话。"}</p>`;
        }
        return;
      }
      if (data.type === "chat") {
        const log = document.getElementById("worldChatLog");
        if (!log) return;
        log.insertAdjacentHTML("beforeend", `<div class="world-chat-line"><b>${escapeHtml(data.name || "某人")}</b><span>${escapeHtml(data.text || "")}</span></div>`);
        log.scrollTop = log.scrollHeight;
        return;
      }
      if (data.type === "announcement") {
        showWorldToast(String(data.text || ""));
        if (state.drawer === "world") renderWorld();
        return;
      }
      if (data.type === "arrived" || data.type === "departed") {
        // 同地进出：下一次轮询会刷新列表；不打断正在看的正文。
        return;
      }
    };
    ws.onerror = () => { try { ws.close(); } catch { /* ignore */ } };
    ws.onclose = () => {
      if (state.worldPingTimer) { clearInterval(state.worldPingTimer); state.worldPingTimer = null; }
      // 非主动关闭：短暂退避后重连；抽屉还开着、令牌还在、仍是同地。
      if (state.drawer === "world" && state.token && state.worldSocketRegion === regionId && !state.worldReconnectTimer) {
        state.worldReconnectTimer = setTimeout(() => {
          state.worldReconnectTimer = null;
          if (state.drawer === "world" && state.token && state.worldSocketRegion === regionId) ensureWorldSocket(regionId);
        }, 2500);
      }
    };
  } catch { /* WebSocket 不可用（微信老内核）时轮询兜底 */ }
}


const DISTRICT_ICONS = {
  market: '<path d="M4 9h16l-2-5H6L4 9Z"/><path d="M5 9v10h14V9M9 19v-6h6v6"/>',
  office: '<path d="M4 20h16M6 20V8h12v12M9 8V5h6v3M9 12h6M9 16h6"/>',
  school: '<path d="M4 5h7v15H4zM13 5h7v15h-7zM7 9h1M16 9h1"/>',
  temple: '<path d="M12 3l7 5H5l7-5ZM6 8h12M7 8v11M17 8v11M4 20h16"/>',
  granary: '<path d="M5 10h14v10H5zM4 10l8-6 8 6M9 14h6"/>',
  post: '<path d="M3 7h18v12H3zM3 7l9 7 9-7"/>',
  gate: '<path d="M4 20V9l8-5 8 5v11M8 20v-7h8v7M4 20h16"/>',
  garden: '<path d="M12 21v-7M12 14c-5 0-7-4-7-7 4 0 7 2 7 7ZM12 14c5 0 7-4 7-7-4 0-7 2-7 7Z"/>',
  residential: '<path d="M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6"/>',
  palace: '<path d="M3 20h18M5 20V9M9 20V9M15 20V9M19 20V9M3 9h18L12 3 3 9Z"/>',
  military: '<path d="M6 21V4M6 4h11l-2 4 2 4H6"/>',
  port: '<path d="M4 16c2 2 4 2 6 0s4-2 6 0 4 2 6 0M12 3v11M8 18l4 3 4-3M7 7h10"/>',
  field: '<path d="M12 21V9M12 13c-4 0-6-3-6-6 4 0 6 2 6 6ZM12 13c4 0 6-3 6-6-4 0-6 2-6 6ZM7 21h10"/>',
  water: '<path d="M3 9c2 0 2-2 4-2s2 2 4 2 2-2 4-2 2 2 4 2M3 14c2 0 2-2 4-2s2 2 4 2 2-2 4-2 2 2 4 2M3 19c2 0 2-2 4-2s2 2 4 2 2-2 4-2 2 2 4 2"/>',
  road: '<path d="M8 21l2-18M16 21l-2-18M12 6v3M12 13v3"/>',
  workshop: '<path d="M5 19l6-6M8 4l7 7M4 8l3-3 4 4-3 3zM14 15l4-4 2 2-4 4z"/>',
  shrine: '<path d="M4 5h16M6 5v4M18 5v4M4 9h16M8 9v11M16 9v11M4 20h16"/>',
};
function districtIcon(kind) {
  const body = DISTRICT_ICONS[kind] || DISTRICT_ICONS.residential;
  return `<svg class="district-ico" viewBox="0 0 24 24" aria-hidden="true">${body}</svg>`;
}
const DISTRICT_ACTIONS = {
  market: [["赶集问价", "去市集问问价钱"], ["看摊上货", "去市集看看摊上的货"]],
  office: [["到官署递话", "去官署递个话"], ["打听差事", "去官署打听差事"]],
  school: [["去学宫听讲", "去学宫听人讲学"], ["拜访士子", "去学宫拜访士子"]],
  temple: [["上香", "去寺观上香"], ["问庙会", "去寺观问庙会"]],
  granary: [["看粮价", "去仓场问问粮价"]],
  post: [["等信", "去驿亭等信"], ["问远客", "去驿亭问问远客"]],
  gate: [["看城门", "到城门看看来往"]],
  garden: [["游园", "去园中走走"]],
  palace: [["望宫城", "在宫城外望一望"]],
  military: [["打听军情", "去军营外打听消息"]],
  port: [["问船", "去码头问船期"], ["看海货", "去码头看海货"]],
  ferry: [["问渡", "去津渡问渡船"]],
  field: [["看田", "到田埂看看庄稼"], ["问收成", "问田边的人今年收成"]],
  water: [["打水", "去井台打水"], ["听闲话", "在井台边听人闲话"]],
  residential: [["坐坐", "在里门坐一会儿"], ["串门", "去邻家串门"]],
  shrine: [["拜社", "去社庙拜一拜"]],
  workshop: [["看船匠", "去船坞看船匠干活"]],
  road: [["看车马", "去官道看往来的车马"], ["问关津", "去官道问前面的关津"]],
};

async function startCityTravel(regionId, opts = {}) {
  if (!regionId || state.traveling) return;
  const en = state.lang === "en";
  state.traveling = true;
  const overlay = document.createElement("div");
  overlay.className = "travel-backdrop";
  overlay.id = "travelOverlay";
  overlay.innerHTML = `<div class="travel-card" role="dialog" aria-modal="true" aria-live="polite">
    <div class="travel-kicker">${en ? "ON THE ROAD" : "行 路"}</div>
    <h3 id="travelTitle">${en ? "Preparing the road…" : "正在确认道路…"}</h3>
    <p id="travelStatus" class="travel-status">${en ? "Checking the nearest road." : "正在确认最近的道路。"}</p>
    <div class="travel-route"><i id="travelDot"></i></div>
    <div class="travel-track"><i id="travelProgress"></i></div>
    <div class="travel-steps" id="travelSteps"></div>
    <div class="travel-log" id="travelLog"></div>
  </div>`;
  document.body.appendChild(overlay);
  const title = overlay.querySelector("#travelTitle");
  const status = overlay.querySelector("#travelStatus");
  const progress = overlay.querySelector("#travelProgress");
  const dot = overlay.querySelector("#travelDot");
  const stepsBox = overlay.querySelector("#travelSteps");
  const log = overlay.querySelector("#travelLog");
  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, Math.max(0, ms)));
  let finished = false;
  const cleanup = () => {
    if (finished) return;
    finished = true;
    state.traveling = false;
    overlay.remove();
  };
  try {
    status.textContent = en ? "The road is being confirmed." : "道路正在确认。";
    const r = await api("/v1/world/travel", { method: "POST", body: JSON.stringify({ regionId, withParty: true, locale: state.lang }) });
    if (r && r.stage) { state.stage = r.stage; try { refreshWorldStage(); pulseStage(); } catch { /* ignore */ } }
    const j = r.journey || {};
    try { state.world3d?.playTravel?.(r.from || j.from?.regionId, regionId, j.durationMs); } catch { /* ignore */ }
    const from = (j.from && j.from.name) || (state.currentPlace || "");
    const to = (j.to && j.to.name) || (r.region && r.region.name) || regionId;
    title.textContent = `${from} → ${to}`;
    const steps = Array.isArray(j.steps) && j.steps.length ? j.steps : [
      { label: en ? "Leave the gate." : "出城。", atMs: 0 },
      { label: en ? "Take the road." : "上了官道。", atMs: 700 },
      { label: en ? "The city comes into view." : "望见城郭。", atMs: 1500 },
      { label: en ? "Arrive." : "入城。", atMs: 2400 },
    ];
    stepsBox.innerHTML = steps.map((x) => `<span>${escapeHtml(x.label || "")}</span>`).join("");
    const duration = Math.max(1600, Number(j.durationMs) || 2400);
    const t0 = performance.now();
    let stepIdx = -1;
    while (performance.now() - t0 < duration) {
      const elapsed = performance.now() - t0;
      const idx = steps.reduce((acc, x, i) => (elapsed >= Number(x.atMs || 0) ? i : acc), 0);
      if (idx !== stepIdx) {
        stepIdx = idx;
        status.textContent = steps[idx].label || "";
        [...stepsBox.children].forEach((el, i) => el.classList.toggle("active", i <= idx));
      }
      const pct = Math.min(100, (elapsed / duration) * 100);
      progress.style.width = `${pct.toFixed(1)}%`;
      if (dot) dot.style.left = `${pct.toFixed(1)}%`;
      log.textContent = (j.encounter && Number(j.encounter.atMs) <= elapsed && elapsed < Number(j.encounter.atMs) + 900
        ? String(j.encounter.text || "")
        : (elapsed > duration * .55 ? (en ? "The next gate is close." : "下一座城门近了。") : (en ? "You keep walking." : "你沿着路走。")));
      await wait(80);
    }
    progress.style.width = "100%";
    status.textContent = r.arrivalText || (en ? "You have arrived." : "你已到达。");
    if (r.worldClock) updateClockFrom(r.worldClock);
    if (r.region && r.region.name) {
      state.currentPlace = r.region.name;
      const pl = $("#placeLabel"); if (pl) pl.textContent = r.region.name;
      const hp = $("#gameHudPlace"); if (hp) { hp.textContent = r.region.name; hp.hidden = false; }
    }
    appendBlocks([{ body: [{ text: `${en ? "[Travel] " : "〔行路〕"}${r.arrivalText || r.message || ""}`, style: "chronicle" }], continue_hint: false }]);
    try { await refreshHero(); } catch { /* ignore */ }
    try { await opts.refresh?.(); } catch { /* ignore */ }
    await wait(900);
  } catch (err) {
    status.textContent = err.message || (en ? "The road could not be taken." : "这条路走不通。");
    progress.style.width = "100%";
    overlay.classList.add("travel-error");
    await wait(1200);
  } finally { cleanup(); }
}

async function renderWorld() {
  const box = $("#drawerBody");
  if (state.world3d) { try { state.world3d.dispose(); } catch { /* ignore */ } state.world3d = null; }
  const en = state.lang === "en";
  if (!state.token) { box.innerHTML = `<p class="empty">${en ? "Sign in first." : "请先入世。"}</p>`; return; }
  if (state.worldTimer) { clearInterval(state.worldTimer); state.worldTimer = null; }
  let data;
  try { data = await api("/v1/world/map"); } catch (err) { box.innerHTML = `<p class="empty">${escapeHtml(err.message || (en ? "The realm could not be read." : "天下读取失败。"))}</p>`; return; }
  try {
    const scars = await api("/v1/world/scars");
    data.scars = (scars && scars.items) || [];
  } catch { data.scars = []; }
  const era = data.era || {};
  const current = data.current || {};
  const regions = data.regions || [];
  const presence = data.presence || [];
  const chat = data.chat || [];
  const party = data.party;
  const partyInvites = data.partyInvites || [];
  const nearbyParties = data.parties || [];
  const assoc = data.association;
  const nearbyAssoc = data.associations || [];
  const assocProjects = (assoc && assoc.projects) || [];
  const contacts = data.contacts || [];
  const feed = data.feed || [];
  const marketListings = data.marketListings || [];
  const tasks = data.tasks || [];
  const livelihood = data.livelihood || {};
  const seasonEvent = data.seasonEvent;
  const myListings = data.myListings || [];
  let bagItems = [];
  try { bagItems = ((await api("/v1/items")).items || []).filter((x) => x.kind !== "money"); } catch { bagItems = []; }
  const notices = data.notices || [];
  const community = data.community;
  const neighbors = new Set(current.neighbors || []);
  const online = Number(data.onlineCount || 0);
  // 舆图：按真实节点坐标画一张可点的 SVG 图，卡片继续作为详细列表。
  const mapSvg = (() => {
    const pts = regions.filter((r) => Number.isFinite(Number(r.x)) && Number.isFinite(Number(r.y)));
    if (!pts.length) return "";
    const xs = pts.map((r) => Number(r.x)); const ys = pts.map((r) => Number(r.y));
    const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
    const W = 340, H = 210, P = 24;
    const px = (x) => P + (maxX === minX ? W / 2 - P : (Number(x) - minX) / (maxX - minX) * (W - 2 * P));
    const py = (y) => P + (maxY === minY ? H / 2 - P : (Number(y) - minY) / (maxY - minY) * (H - 2 * P));
    const seen = new Set();
    const lines = [];
    for (const r of pts) {
      for (const nid of r.neighbors || []) {
        const key = [r.regionId, nid].sort().join("|");
        if (seen.has(key)) continue;
        seen.add(key);
        const n = pts.find((x) => x.regionId === nid);
        if (!n) continue;
        lines.push(`<line x1="${px(r.x).toFixed(1)}" y1="${py(r.y).toFixed(1)}" x2="${px(n.x).toFixed(1)}" y2="${py(n.y).toFixed(1)}" />`);
      }
    }
    const nodes = pts.map((r) => {
      const label = String(r.name || r.nameZh || "").split("·").pop().slice(0, 5);
      const cls = [r.regionId === current.regionId ? "current" : "", r.discovered ? "discovered" : ""].filter(Boolean).join(" ");
      const cx = px(r.x).toFixed(1), cy = py(r.y).toFixed(1);
      const isCurrent = r.regionId === current.regionId;
      return `<g class="world-map-node ${cls}" data-world-map-node="${escapeHtml(r.regionId)}" role="button" tabindex="0" aria-label="${escapeHtml(r.name || r.nameZh || "")}"><title>${escapeHtml(r.name || r.nameZh || "")}</title>${isCurrent ? `<circle class="world-map-halo" cx="${cx}" cy="${cy}" r="16" />` : ""}<circle cx="${cx}" cy="${cy}" r="${isCurrent ? 8 : 5.4}" /><text x="${cx}" y="${(Number(cy) + 18).toFixed(1)}" text-anchor="middle">${escapeHtml(label)}</text></g>`;
    }).join("");
    return `<svg class="world-map-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${en ? "Realm map" : "天下舆图"}">
      <defs>
        <linearGradient id="worldMapPaper" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#191510"/><stop offset=".55" stop-color="#0f0d0a"/><stop offset="1" stop-color="#1b1510"/>
        </linearGradient>
        <radialGradient id="worldMapGlow" cx="50%" cy="42%" r="62%">
          <stop offset="0" stop-color="#b18b50" stop-opacity=".2"/><stop offset="1" stop-color="#b18b50" stop-opacity="0"/>
        </radialGradient>
        <filter id="worldMapSoft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="2.2"/></filter>
      </defs>
      <rect width="${W}" height="${H}" fill="url(#worldMapPaper)" />
      <rect width="${W}" height="${H}" fill="url(#worldMapGlow)" />
      <path class="world-map-contour" d="M0 ${H * .34} C ${W * .16} ${H * .23}, ${W * .29} ${H * .47}, ${W * .47} ${H * .34} S ${W * .78} ${H * .19}, ${W} ${H * .32}" />
      <path class="world-map-contour" d="M0 ${H * .62} C ${W * .18} ${H * .51}, ${W * .35} ${H * .75}, ${W * .55} ${H * .62} S ${W * .82} ${H * .46}, ${W} ${H * .58}" />
      <path class="world-map-contour" d="M0 ${H * .84} C ${W * .22} ${H * .74}, ${W * .39} ${H * .93}, ${W * .62} ${H * .83} S ${W * .83} ${H * .67}, ${W} ${H * .78}" />
      <g class="world-map-edges">${lines.join("")}</g>${nodes}
      <g class="world-map-compass" transform="translate(${W - 30}, ${H - 32})">
        <circle r="15" /><circle r="10.5" /><path d="M0 -14V14M-14 0H14" /><path d="M0 -14L4 -6H-4Z" class="north" /><text y="4.5" text-anchor="middle">北</text>
      </g>
      <text class="world-map-caption" x="15" y="22">${en ? "REALM MAP" : "天下舆图"}</text>
      <g class="world-map-legend" transform="translate(15, ${H - 16})">
        <circle cx="0" cy="0" r="3.4" class="lg-current" /><text x="8" y="3.5">${en ? "you" : "此处"}</text>
        <circle cx="52" cy="0" r="2.6" /><text x="60" y="3.5">${en ? "capital" : "都邑"}</text>
        <path d="M108 -6V6M116 -6V6" /><text x="122" y="3.5">${en ? "road" : "道路"}</text>
      </g></svg>`;
  })();
  state.worldData = data;
  state.district = data.district || null;
  refreshAmbientForDistrict();
  ensureWorldStage();
  refreshWorldStage();
  document.body.dataset.districtKind = (data.district && data.district.kind) || "";
  if (data.district && data.district.zh) {
    const _dchip = document.querySelector("#localDistrict");
    if (_dchip) { _dchip.hidden = false; _dchip.textContent = data.district.zh; }
  }
  const districtMapSvg = (() => {
    const ds = (data.districts || []).filter((d) => d.scope !== "outer");
    if (!ds.length) return "";
    const cx0 = 160, cy0 = 92;
    const nodes = ds.map((d, i) => {
      const a = (-90 + i * (360 / ds.length)) * Math.PI / 180;
      const r = i % 2 ? 86 : 62;
      const x = (cx0 + Math.cos(a) * r).toFixed(1);
      const y = (cy0 + Math.sin(a) * r * .62).toFixed(1);
      const cur = data.district && d.districtId === data.district.districtId;
      return `<g class="district-node ${cur ? "current" : ""}" data-world-district="${escapeHtml(d.districtId)}" role="button" tabindex="0"><circle cx="${x}" cy="${y}" r="${cur ? 7 : 4.6}" /><text x="${x}" y="${(Number(y) + 15).toFixed(1)}" text-anchor="middle">${escapeHtml(en ? (d.en || d.zh) : d.zh)}</text></g>`;
    }).join("");
    return `<svg class="world-district-map" viewBox="0 0 320 184" role="img" aria-label="${en ? "City district map" : "城中区划图"}"><defs><radialGradient id="districtGlow" cx="50%" cy="45%" r="60%"><stop offset="0" stop-color="#b18b50" stop-opacity=".2"/><stop offset="1" stop-color="#b18b50" stop-opacity="0"/></radialGradient></defs><rect width="320" height="184" fill="url(#districtGlow)"/><circle cx="160" cy="92" r="88" class="district-ring"/><circle cx="160" cy="92" r="54" class="district-ring inner"/><g class="district-roads">${ds.map((d) => `<line x1="160" y1="92" x2="${(160 + Math.cos((-90 + ds.indexOf(d) * (360 / ds.length)) * Math.PI / 180) * (ds.indexOf(d) % 2 ? 86 : 62)).toFixed(1)}" y2="${(92 + Math.sin((-90 + ds.indexOf(d) * (360 / ds.length)) * Math.PI / 180) * (ds.indexOf(d) % 2 ? 86 : 62) * .62).toFixed(1)}" />`).join("")}</g><circle cx="160" cy="92" r="6" class="district-center" />${nodes}</svg>`;
  })();
  const currentProfile = current.profile || current;
  let announcements = [];
  try { announcements = (await api("/v1/world/announcements?limit=6")).announcements || []; } catch { announcements = []; }
  let greatBoard = [];
  try { greatBoard = (await api("/v1/world/great-event/leaderboard")).rows || []; } catch { greatBoard = []; }
  const localHtml = currentProfile.terrainZh || currentProfile.terrain ? `<div class="world-profile"><span class="world-profile-terrain">${escapeHtml(en ? (currentProfile.terrainEn || currentProfile.terrain || "") : (currentProfile.terrainZh || currentProfile.terrain || ""))}</span>${(currentProfile.customs || []).map((c) => `<i>${escapeHtml(c)}</i>`).join("")}</div>` : "";
  const nodeHtml = regions.map((r) => worldRegionCard(r, en, current.regionId)).join("");
  const travelHtml = regions.filter((r) => neighbors.has(r.regionId)).map((r) => `
    <button class="btn world-travel" data-world-travel="${escapeHtml(r.regionId)}">${en ? "Travel to " : "往 "}${escapeHtml(r.name || r.nameZh)}</button>`).join("");
  const presenceHtml = presence.length ? presence.map((p) => {
    const self = p.characterId === (state.character || {}).characterId;
    return `<div class="world-person ${self ? "self" : ""}">
      <b>${escapeHtml(p.name)}</b><span>${escapeHtml(p.gender === "female" ? (en ? "F" : "女") : (en ? "M" : "男"))} · ${Math.floor(Number(p.ageGy || 0))}${en ? "yrs" : "岁"} · ${escapeHtml(p.activity || "")}</span>
      ${self ? "" : `<span class="world-person-actions"><button class="btn" data-world-greet="${escapeHtml(p.characterId)}">${en ? "Greet" : "招呼"}</button>${party && party.leaderCharacterId === (state.character || {}).characterId ? `<button class="btn" data-world-invite="${escapeHtml(p.characterId)}">${en ? "Invite" : "邀同行"}</button>` : ""}<button class="btn" data-world-contact="${escapeHtml(p.characterId)}">${en ? "Old friend" : "结故交"}</button><button class="btn" data-world-contract="${escapeHtml(p.characterId)}" data-name="${escapeHtml(p.name)}">${en ? "Contract" : "立约"}</button></span>`}
    </div>`;
  }).join("") : `<p class="muted">${en ? "No one else is in sight." : "此地暂不见他人。"}</p>`;
  const chatHtml = chat.length ? chat.map((m) => `<div class="world-chat-line"><b>${escapeHtml(m.name || "某人")}</b><span>${escapeHtml(m.text || "")}</span></div>`).join("") : `<p class="muted">${en ? "No local talk yet." : "本地尚无人说话。"}</p>`;
  const nearbyPartyHtml = nearbyParties.map((p) => `
    <div class="world-party-row"><div><b>${escapeHtml(p.name)}</b><span>${p.members.length}/${p.maxMembers} · ${escapeHtml(p.purpose || "")}</span></div><button class="btn" data-world-join="${escapeHtml(p.partyId)}">${en ? "Join" : "入队"}</button></div>`).join("");
  const nearbyAssocHtml = nearbyAssoc.map((a) => `
    <div class="world-party-row"><div><b>${escapeHtml(a.kindLabel)} · ${escapeHtml(a.name)}</b><span>${a.members.length}/${a.maxMembers} · ${escapeHtml(a.purpose || "")}</span></div><button class="btn" data-world-assoc-join="${escapeHtml(a.associationId)}">${en ? "Join" : "入社"}</button></div>`).join("");
  const assocHtml = assoc
    ? `<div class="world-party-head"><b>${escapeHtml(assoc.kindLabel)} · ${escapeHtml(assoc.name)}</b><span>${assoc.members.length}/${assoc.maxMembers} · ${en ? "fund" : "公账"} ${assoc.treasuryBei}</span></div>
       <div class="muted">${escapeHtml(assoc.kindNote || "")}</div>
       <div class="world-party-members">${assoc.members.map((m) => `<span>${escapeHtml(m.name)}${m.role === "leader" ? (en ? " · head" : " · 社长") : m.role === "elder" ? (en ? " · elder" : " · 社老") : ""}${(state.character || {}).characterId === assoc.leaderCharacterId && m.role !== "leader" ? `<button class="btn world-role-btn" data-world-role="${escapeHtml(assoc.associationId)}:${escapeHtml(m.characterId)}:${m.role === "elder" ? "member" : "elder"}">${m.role === "elder" ? (en ? "demote" : "降员") : (en ? "elder" : "任老")}</button>` : ""}</span>`).join("")}</div>
       <div class="actions"><button class="btn" id="worldAssocContribute">${en ? "Contribute" : "入公账"}</button><button class="btn" id="worldAssocProject">${en ? "Public work" : "社中公事"}</button><button class="btn" id="worldAssocPost">${en ? "Post notice" : "贴社文"}</button><button class="btn" id="worldAssocLeave">${en ? "Leave" : "退社"}</button></div>
       ${assocProjects.length ? `<div class="world-projects">${assocProjects.map((x) => `<div class="world-project"><div><b>${escapeHtml(x.title)}</b><span>${x.contributedBei}/${x.targetBei} 贝 · ${escapeHtml(x.status)}</span></div>${x.status === "open" ? `<button class="btn" data-world-project="${escapeHtml(x.projectId)}">${en ? "Fund" : "出资"}</button>` : ""}</div>`).join("")}</div>` : ""}
       ${assoc.posts?.length ? `<div class="world-notices">${assoc.posts.slice(-3).map((p) => `<div class="world-notice"><b>${escapeHtml(p.author || "")}</b><span>${escapeHtml(p.text || "")}</span></div>`).join("")}</div>` : ""}`
    : `<button class="btn primary" id="worldAssocCreate">${en ? "Found an association" : "立社"}</button>${nearbyAssocHtml}`;
  const taskHtml = tasks.length ? tasks.map((t) => `<div class="world-task"><div><b>${escapeHtml(t.title)}</b><span>${escapeHtml(t.kindLabel || "")} · ${en ? "reward" : "酬"} ${t.rewardBei} 贝${t.targetRegionId ? ` · ${en ? "to" : "往"} ${escapeHtml(t.targetRegionId)}` : ""}</span><p>${escapeHtml(t.body || "")}</p></div>${t.status === "open" ? `<button class="btn" data-world-task-accept="${escapeHtml(t.taskId)}">${en ? "Accept" : "领受"}</button>` : (t.claimedByCharacterId === (state.character || {}).characterId ? `<button class="btn primary" data-world-task-complete="${escapeHtml(t.taskId)}">${en ? "Complete" : "交差"}</button>` : `<span class="muted">${en ? "taken" : "已被领"}</span>`)}</div>`).join("") : `<p class="muted">${en ? "No commissions now." : "此处暂无委托。"}</p>`;
  const marketHtml = `
    <div class="world-listings">${marketListings.length ? marketListings.map((x) => `<div class="world-listing"><div><b>${escapeHtml(x.itemName)}</b><span>${escapeHtml(x.sellerName || "")} · ${escapeHtml(String(x.kind || ""))}</span></div><span class="world-price">${x.priceBei} 贝</span><button class="btn" data-world-buy="${escapeHtml(x.listingId)}">${en ? "Buy" : "买下"}</button></div>`).join("") : `<p class="muted">${en ? "No goods listed here." : "此市暂无挂物。"}</p>`}</div>
    ${myListings.length ? `<div class="world-my-listings">${myListings.map((x) => `<div class="world-listing"><span>${escapeHtml(x.itemName)} · ${x.priceBei} 贝 · ${escapeHtml(x.state)}</span>${x.state === "open" ? `<button class="btn" data-world-cancel="${escapeHtml(x.listingId)}">${en ? "Withdraw" : "撤帖"}</button>` : ""}</div>`).join("")}</div>` : ""}
    ${bagItems.length ? `<div class="world-sale-form"><select id="worldSaleItem" aria-label="${en ? "Item" : "随身物"}">${bagItems.map((x) => `<option value="${escapeHtml(x.itemId)}">${escapeHtml(x.name)}</option>`).join("")}</select><input id="worldSalePrice" type="number" min="0.1" step="0.1" value="1" aria-label="${en ? "Price" : "价钱"}" /><select id="worldSaleTarget" aria-label="${en ? "Target" : "定向"}"><option value="">${en ? "Public" : "公开"}</option>${presence.filter((p) => p.characterId !== (state.character || {}).characterId).map((p) => `<option value="${escapeHtml(p.characterId)}">${en ? "To " : "定向 "}${escapeHtml(p.name)}</option>`).join("")}</select><button class="btn primary" id="worldListBtn">${en ? "List for sale" : "挂市"}</button></div>` : ""}`;
  const partyHtml = party
    ? `<div class="world-party-head"><b>${escapeHtml(party.name)}</b><span>${party.members.length}/${party.maxMembers}</span></div>
       <div class="world-party-members">${party.members.map((m) => `<span>${escapeHtml(m.name)}${m.role === "leader" ? (en ? " · lead" : " · 队长") : ""}</span>`).join("")}</div>
       <button class="btn" id="worldLeaveParty">${en ? "Leave party" : "离队"}</button>`
    : `<button class="btn primary" id="worldCreateParty">${en ? "Form a party" : "结伴同行"}</button>${nearbyPartyHtml}`;
  box.innerHTML = `
    <section class="world-head">
      <div class="world-kicker">${escapeHtml(era.dynasty || "")} · ${escapeHtml(era.stage || "")}</div>
      <div class="world-question">${en ? "The open realm is shared; every road is walked in real time." : "天下共此一世；路上所见，皆是活人。"}</div>
      <div class="world-current-name">${escapeHtml(current.name || "")}</div>
      <div class="world-current-meta">${en ? "online here" : "此地在线"} ${presence.length} · ${en ? "realm" : "本境"} ${online} ${en ? "online" : "人"} · ${en ? "explored" : "已探"} ${data.exploredCount || 0}/${data.regionCount || 0} · ${escapeHtml(current.sourceNote || "")}</div>
    </section>
    <nav class="world-jump" aria-label="${en ? "Sections" : "天下分区"}">
      <button type="button" class="btn" data-world-jump="worldMapSection">${en ? "Map" : "舆图"}</button>
      <button type="button" class="btn" data-world-jump="worldPeopleSection">${en ? "People" : "同地"}</button>
      <button type="button" class="btn" data-world-jump="worldSeasonSection">${en ? "Season" : "时令"}</button>
      <button type="button" class="btn" data-world-jump="worldTaskSection">${en ? "Tasks" : "委托"}</button>
      <button type="button" class="btn" data-world-jump="worldChatLog">${en ? "Talk" : "谈话"}</button>
      <button type="button" class="btn" data-world-jump="worldMarketSection">${en ? "Market" : "市帖"}</button>
      <button type="button" class="btn" data-world-jump="worldAssocSection">${en ? "Society" : "结社"}</button>
      <button type="button" class="btn" data-world-jump="worldFeedSection">${en ? "Chronicle" : "动态"}</button>
    </nav>
    <div class="section-title">${en ? "Map" : "舆图"}</div>
    <div class="world-map-figure" id="worldMapSection">
      <div class="world-map-toolbar"><button type="button" class="btn" id="world3dToggle">${en ? "3D map" : "三维舆图"}</button><span>${en ? "Drag · wheel · click a node" : "拖拽旋转 · 滚轮缩放 · 点击节点"}</span></div>
      <div class="world3d-host" id="world3dHost" hidden></div>
      ${mapSvg}
    </div>
    <div class="world-districts" id="worldDistrictSection">
      <div class="world-districts-head"><b>${en ? "City districts" : "城中区划"}</b><span>${escapeHtml((data.district && data.district.zh) || "")}${data.visitedCount ? ` · ${en ? "explored" : "已探"} ${data.visitedCount}/${(data.districts || []).length}` : ""}</span></div>
      ${districtMapSvg}
      ${data.district && data.district.ambient ? `<p class="world-district-ambient">「${escapeHtml(data.district.ambient)}」</p>` : ""}
      ${data.district && data.district.affair ? `<div class="world-district-affair"><div><b>${escapeHtml(data.district.affair.title)}</b><span>${escapeHtml(data.district.affair.body)}</span></div><button class="btn primary" data-district-do="${escapeHtml(data.district.affair.command)}">${escapeHtml(data.district.affair.label)}</button></div>` : ""}
      <p class="world-district-note">${escapeHtml(data.district && data.district.sourceNote ? data.district.sourceNote : (en ? "Generated from generic ancient urban/village space types; not a reconstruction of a specific site." : "据古代城市/乡里空间类型概括生成，非具体遗址复原。"))}</p>
      <div class="world-district-list">${(data.districts || []).filter((d) => d.scope !== "outer").map((d) => `<button class="world-district-chip ${data.district && d.districtId === data.district.districtId ? "current" : ""} ${d.visited ? "visited" : ""}" data-world-district="${escapeHtml(d.districtId)}">${districtIcon(d.kind)}<b>${escapeHtml(en ? (d.en || d.zh) : d.zh)}</b><span>${escapeHtml(d.note || "")}</span></button>`).join("")}</div>
      ${(data.districts || []).some((d) => d.scope === "outer") ? `<div class="world-district-subhead">${en ? "Beyond the walls" : "城外"}</div><div class="world-district-list outer">${(data.districts || []).filter((d) => d.scope === "outer").map((d) => `<button class="world-district-chip outer ${data.district && d.districtId === data.district.districtId ? "current" : ""} ${d.visited ? "visited" : ""}" data-world-district="${escapeHtml(d.districtId)}">${districtIcon(d.kind)}<b>${escapeHtml(en ? (d.en || d.zh) : d.zh)}</b><span>${escapeHtml(d.note || "")}</span></button>`).join("")}</div>` : ""}
      ${(data.district ? (DISTRICT_ACTIONS[data.district.kind] || []).map(([label, command]) => `<button class="btn world-district-action" data-district-do="${escapeHtml(command)}">${escapeHtml(label)}</button>`).join("") : "")}
    </div>
    ${localHtml}
    ${data.publicEvent && (data.publicEvent.history || []).length ? `<div class="world-public-history"><b>${en ? "Past local events" : "已了地方事"}</b>${(data.publicEvent.history || []).slice(-3).map((x, i) => `<button class="btn" data-public-history="${i}">${escapeHtml(x.label || "")} · ${x.fund}/${x.contributors || 0}人</button>`).join("")}</div>` : ""}
    ${data.publicEvent && data.publicEvent.active ? `<div class="world-public-event"><div><b>${escapeHtml(data.publicEvent.label || "")}</b><span>${escapeHtml(data.publicEvent.region || "")} · ${escapeHtml(data.publicEvent.phase || "")} · ${data.publicEvent.fund} / ${data.publicEvent.target} · ${escapeHtml(data.publicEvent.effect || "")}${data.publicEvent.contributors ? " · " + (data.publicEvent.topContributors || []).map((t) => t.name).filter(Boolean).slice(0, 3).join("/") : ""}${data.publicEvent.myContribution ? " · " + (en ? "you: " + data.publicEvent.myContribution : "你已出 " + data.publicEvent.myContribution) : ""}</span></div><div class="world-public-actions"><button class="btn primary" id="worldPublicContribute">${en ? "Give" : "出资"} ${data.publicEvent.costBei} ${en ? "bei" : "贝"}</button><button class="btn" id="worldPublicGrain">${en ? "Give grain" : "出粮"} 2 ${en ? "dou" : "斗"}</button><button class="btn" id="worldPublicLabor">${en ? "Give labor" : "出工"} ${en ? "1h" : "一时辰"}</button><button class="btn" data-public-detail="1">${en ? "Details" : "详情"}</button></div><div class="event-progress"><i style="width:${Math.round((Number(data.publicEvent.progress) || 0) * 100)}%"></i></div></div>` : ""}
    <div class="world-line">${en ? "Line" : "分线"} ${[1,2,3].map((n) => `<button class="btn ${Number(data.line || 1) === n ? "primary" : ""}" data-world-line="${n}" title="${en ? "players" : "在线"} ${(data.lineCounts || {})[n] || 0}">${n}${data.lineCounts ? ` · ${(data.lineCounts || {})[n] || 0}` : ""}</button>`).join("")}<button class="btn" data-world-line="0">${en ? "Auto" : "自动"}</button></div>
    ${greatBoard.length ? `<div class="world-great-board"><b>${en ? "Great-event contributors" : "大事出力榜"}</b>${greatBoard.slice(0, 5).map((r, i) => `<span><em>${i + 1}</em>${escapeHtml(r.name || "")} · ${r.amount}</span>`).join("")}</div>` : ""}
    ${announcements.length ? `<div class="world-announcements">${announcements.map((a) => `<div class="world-announce"><span>告</span><p>${escapeHtml(a.text || "")}</p></div>`).join("")}</div>` : ""}
    <div id="worldNodeDetail" class="world-node-detail" hidden></div>
    <div class="world-map">${nodeHtml}</div>
    <div class="actions world-travel-actions">${travelHtml || `<p class="muted">${en ? "No adjacent roads." : "此地暂无邻路。"}</p>`}</div>
    <div class="section-title">${en ? "People here" : "同地之人"}</div>
    <div class="world-people" id="worldPeopleSection">${presenceHtml}</div>
    <div class="section-title">${en ? "Seasonal affair" : "时令公事"}</div>
    <div class="world-community" id="worldSeasonSection">${seasonEvent ? `<div class="world-community-title">${escapeHtml(seasonEvent.title || "")} <span class="muted">${en ? "window" : "第"} ${seasonEvent.windowIndex}${en ? "" : " 窗口"}</span></div><p class="muted">${escapeHtml(seasonEvent.body || "")}</p><div class="actions">${(seasonEvent.choices || []).map((c) => `<button class="btn" data-world-season="${escapeHtml(seasonEvent.eventId)}:${escapeHtml(c.id)}">${escapeHtml(c.label)}</button>`).join("")}</div>${seasonEvent.result ? `<p class="world-community-result">${escapeHtml(seasonEvent.result)}</p>` : `<div class="muted">${en ? "Contributors" : "已出力"} ${seasonEvent.contributionCount || 0}/3</div>`}` : `<p class="muted">${en ? "No seasonal affair in this window." : "此窗口暂无时令公事。"}</p>`}</div>
    <div class="section-title">${en ? "Livelihood" : "营生"}</div>
    <div class="world-livelihood">${livelihood.action ? `<div><b>${escapeHtml(livelihood.label || "")}</b><span>${en ? "One honest day's work" : "今日一件实事"}</span></div><button class="btn primary" id="worldWorkBtn">${escapeHtml(livelihood.actionLabel || (en ? "Work" : "做一日"))}</button>` : `<p class="muted">${en ? "Choose an occupation in Society." : "先在「世相」选定职分。"}</p>`}</div>
    <div class="section-title">${en ? "Commissions" : "地方委托"}</div>
    <div class="world-tasks" id="worldTaskSection">${taskHtml}</div>
    <div class="section-title">${en ? "Local affair" : "里中公事"}</div>
    <div class="world-community">${community ? `<div class="world-community-title">${escapeHtml(community.title || "")}</div><p class="muted">${escapeHtml(community.body || "")}</p><div class="actions">${(community.choices || []).map((c) => `<button class="btn" data-world-community="${escapeHtml(c.id)}">${escapeHtml(c.label)}</button>`).join("")}</div>${community.result ? `<p class="world-community-result">${escapeHtml(community.result)}</p>` : ""}` : `<p class="muted">${en ? "No local affair is open." : "此处暂无公事。"}</p>`}</div>
    <div class="section-title">${en ? "Local talk" : "本地谈话"}</div>
    <div class="world-chat" id="worldChatLog">${chatHtml}</div>
    <div class="world-chat-form"><input id="worldChatInput" maxlength="240" placeholder="${en ? "Say something to those nearby" : "对同地之人说些什么"}" /><button class="btn primary" id="worldChatSend">${en ? "Say" : "说"}</button></div>
    <div class="section-title">${en ? "Notice board" : "里门榜文"}</div>
    <div class="world-notices">${notices.length ? notices.map((n) => `<div class="world-notice"><b>${escapeHtml(n.author || "无名氏")}</b><span>${escapeHtml(n.text || "")}</span></div>`).join("") : `<p class="muted">${en ? "No notices here." : "此处暂无榜文。"}</p>`}</div>
    <div class="section-title">${en ? "Recent realm" : "近日天下"}</div>
    <div class="world-feed" id="worldFeedSection">${feed.length ? feed.map((x) => `<div class="world-feed-line"><b>${escapeHtml(x.title || "")}</b><span>${escapeHtml(x.body || "")}</span></div>`).join("") : `<p class="muted">${en ? "Nothing has been recorded here yet." : "此地尚无记事。"}</p>`}</div>
    <div class="section-title">${en ? "Old friends" : "故交"}</div>
    <div class="world-contacts">${contacts.length ? contacts.map((c) => `<div class="world-contact"><b>${escapeHtml(c.name)}</b><span>${escapeHtml(c.locationName || "")} · ${c.online ? (en ? "online" : "在线") : (en ? "away" : "离线")}${c.canLetter ? "" : (en ? " · other realm" : " · 异世")}</span><span class="world-person-actions">${c.canLetter ? `<button class="btn" data-world-letter="${escapeHtml(c.characterId)}" data-name="${escapeHtml(c.name)}">${en ? "Letter" : "去信"}</button>` : ""}<button class="btn" data-world-uncontact="${escapeHtml(c.characterId)}">${en ? "Forget" : "除名"}</button></span></div>`).join("") : `<p class="muted">${en ? "No old friends yet." : "故交簿还空着。"}</p>`}</div>
    <div class="section-title">${en ? "Party" : "同行"}</div>
    ${partyInvites.length ? `<div class="world-invites">${partyInvites.map((x) => `<div class="world-invite"><div><b>${escapeHtml(x.partyName || "同行")}</b><span>${escapeHtml(x.inviterName || "")} ${en ? "invites you" : "邀你同行"}</span></div><div class="actions"><button class="btn primary" data-world-invite-accept="${escapeHtml(x.inviteId)}">${en ? "Accept" : "应允"}</button><button class="btn" data-world-invite-decline="${escapeHtml(x.inviteId)}">${en ? "Decline" : "谢绝"}</button></div></div>`).join("")}</div>` : ""}
    <div class="world-party">${partyHtml}</div>
    <div class="section-title">${en ? "Market listings" : "市帖"}</div>
    <div class="world-market" id="worldMarketSection">${marketHtml}</div>
    <div class="section-title">${en ? "Association" : "结社"}</div>
    <div class="world-party" id="worldAssocSection">${assocHtml}</div>
    <div class="muted world-rule">${en ? "Local talk is only visible in this place. Use letters for distant friends." : "本地谈话只在此地可见；远地故人仍用信匣。"}</div>`;

  ensureWorldSocket(current.regionId);
  const refresh = () => renderWorld();
  $("#worldChatSend")?.addEventListener("click", async () => {
    const input = $("#worldChatInput");
    const text = (input?.value || "").trim();
    if (!text) return;
    try {
      await api("/v1/world/chat", { method: "POST", body: JSON.stringify({ text, channel: "local", locale: state.lang }) });
      if (input) input.value = "";
      await refresh();
    } catch (err) { appendText(`（${err.message || "说不了"}）`); }
  });
  $("#worldChatInput")?.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); $("#worldChatSend")?.click(); } });
  $$("[data-world-community]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api("/v1/community/contribute", { method: "POST", body: JSON.stringify({ choice: b.dataset.worldCommunity }) });
      appendBlocks([{ body: [{ text: `${en ? "[Local affair] " : "〔里中公事〕"}${r.message || ""}`, style: "chronicle" }], continue_hint: false }]);
      await refresh();
    } catch (err) { appendText(`（${err.message || "此事此刻做不得"}）`); }
  }));
  $("#worldCreateParty")?.addEventListener("click", async () => {
    const name = await uiPrompt(en ? "Name this party" : "给同行起个名字", en ? "The road together" : "同路", { title: en ? "Form a party" : "结伴同行" });
    if (!name) return;
    try { await api("/v1/world/parties", { method: "POST", body: JSON.stringify({ name: name.slice(0, 24), purpose: "结伴行路", locale: state.lang }) }); await refresh(); }
    catch (err) { appendText(`（${err.message || "结伴失败"}）`); }
  });
  $("#worldLeaveParty")?.addEventListener("click", async () => {
    if (!party) return;
    try { await api(`/v1/world/parties/${encodeURIComponent(party.partyId)}/leave`, { method: "POST" }); await refresh(); }
    catch (err) { appendText(`（${err.message || "离队失败"}）`); }
  });
  $$("[data-world-join]").forEach((b) => b.addEventListener("click", async () => {
    try { await api(`/v1/world/parties/${encodeURIComponent(b.dataset.worldJoin)}/join`, { method: "POST" }); await refresh(); }
    catch (err) { appendText(`（${err.message || "入队失败"}）`); }
  }));
  $("#worldAssocCreate")?.addEventListener("click", async () => {
    const name = await uiPrompt(en ? "Name this association" : "给此社起名", en ? "The well-side society" : "井边社", { title: en ? "Found an association" : "立社" });
    if (!name) return;
    try { await api("/v1/world/associations", { method: "POST", body: JSON.stringify({ name: name.slice(0, 24), purpose: "互助与公事", locale: state.lang }) }); await refresh(); }
    catch (err) { appendText(`（${err.message || "立社失败"}）`); }
  });
  $$("[data-world-assoc-join]").forEach((b) => b.addEventListener("click", async () => {
    try { await api(`/v1/world/associations/${encodeURIComponent(b.dataset.worldAssocJoin)}/join`, { method: "POST" }); await refresh(); }
    catch (err) { appendText(`（${err.message || "入社失败"}）`); }
  }));
  $("#worldAssocContribute")?.addEventListener("click", async () => {
    const raw = await uiPrompt(en ? "How much to the common fund?" : "入公账多少贝？", "0.5", { title: en ? "Contribute" : "入公账" });
    if (!raw) return;
    try { await api(`/v1/world/associations/${encodeURIComponent(assoc.associationId)}/contribute`, { method: "POST", body: JSON.stringify({ amount: Number(raw) || 0.5 }) }); await refresh(); }
    catch (err) { appendText(`（${err.message || "入账失败"}）`); }
  });
  $$("[data-world-role]").forEach((b) => b.addEventListener("click", async () => {
    const [aid, cid, role] = String(b.dataset.worldRole || "").split(":");
    if (!aid || !cid || !role) return;
    try { await api(`/v1/world/associations/${encodeURIComponent(aid)}/members/${encodeURIComponent(cid)}/role`, { method: "POST", body: JSON.stringify({ role }) }); await refresh(); }
    catch (err) { appendText(`（${err.message || "任免失败"}）`); }
  }));
  $$("[data-world-project]").forEach((b) => b.addEventListener("click", async () => {
    const raw = await uiPrompt(en ? "How much to this public work?" : "为这桩公事出多少贝？", "1", { title: en ? "Fund public work" : "社中公事" });
    if (!raw) return;
    try { await api(`/v1/world/associations/${encodeURIComponent(assoc.associationId)}/projects/${encodeURIComponent(b.dataset.worldProject)}/contribute`, { method: "POST", body: JSON.stringify({ amount: Number(raw) || 1 }) }); await refresh(); }
    catch (err) { appendText(`（${err.message || "出资失败"}）`); }
  }));
  $("#worldAssocProject")?.addEventListener("click", async () => {
    const kind = await uiPrompt(en ? "Public work: road / bridge / well / dyke / granary / rite / school" : "社中公事：road/bridge/well/dyke/granary/rite/school", "bridge", { title: en ? "Start public work" : "发起社中公事" });
    if (!kind) return;
    try { await api(`/v1/world/associations/${encodeURIComponent(assoc.associationId)}/projects`, { method: "POST", body: JSON.stringify({ kind: kind.trim(), targetBei: 10 }) }); await refresh(); }
    catch (err) { appendText(`（${err.message || "发起失败"}）`); }
  });
  $("#worldAssocPost")?.addEventListener("click", async () => {
    const text = await uiPrompt(en ? "Write a notice for the association" : "贴一纸社文", "", { title: en ? "Post" : "贴社文" });
    if (!text) return;
    try { await api(`/v1/world/associations/${encodeURIComponent(assoc.associationId)}/posts`, { method: "POST", body: JSON.stringify({ text: text.slice(0, 500) }) }); await refresh(); }
    catch (err) { appendText(`（${err.message || "贴文失败"}）`); }
  });
  $("#worldAssocLeave")?.addEventListener("click", async () => {
    try { await api(`/v1/world/associations/${encodeURIComponent(assoc.associationId)}/leave`, { method: "POST" }); await refresh(); }
    catch (err) { appendText(`（${err.message || "退社失败"}）`); }
  });
  $$("[data-world-travel]").forEach((b) => b.addEventListener("click", () => {
    void startCityTravel(b.dataset.worldTravel, { refresh });
  }));
  $$("[data-world-season]").forEach((b) => b.addEventListener("click", async () => {
    const [eventId, choice] = String(b.dataset.worldSeason || "").split(":");
    if (!eventId || !choice) return;
    try {
      const r = await api(`/v1/world/season-event/${encodeURIComponent(eventId)}/contribute`, { method: "POST", body: JSON.stringify({ choice }) });
      appendBlocks([{ body: [{ text: `${en ? "[Season] " : "〔时令〕"}${r.message || ""}`, style: "chronicle" }], continue_hint: false }]);
      await refresh();
    } catch (err) { appendText(`（${err.message || "此刻做不得"}）`); }
  }));
  $("#worldWorkBtn")?.addEventListener("click", async () => {
    if (!livelihood.action) return;
    try {
      const r = await api("/v1/world/work", { method: "POST", body: JSON.stringify({ activity: livelihood.action }) });
      appendBlocks([{ body: [{ text: `${en ? "[Work] " : "〔营生〕"}${r.message || ""}`, style: "chronicle" }], continue_hint: false }]);
      await refresh();
    } catch (err) { appendText(`（${err.message || "今日做不得"}）`); }
  });
  $$("[data-world-task-accept]").forEach((b) => b.addEventListener("click", async () => {
    try { const r = await api(`/v1/world/tasks/${encodeURIComponent(b.dataset.worldTaskAccept)}/accept`, { method: "POST" }); appendBlocks([{ body: [{ text: `${en ? "[Commission] " : "〔委托〕"}${r.message || ""}`, style: "chronicle" }], continue_hint: false }]); await refresh(); }
    catch (err) { appendText(`（${err.message || "领不了"}）`); }
  }));
  $$("[data-world-task-complete]").forEach((b) => b.addEventListener("click", async () => {
    try { const r = await api(`/v1/world/tasks/${encodeURIComponent(b.dataset.worldTaskComplete)}/complete`, { method: "POST" }); appendBlocks([{ body: [{ text: `${en ? "[Commission] " : "〔委托〕"}${r.message || ""}`, style: "chronicle" }], continue_hint: false }]); await refresh(); }
    catch (err) { appendText(`（${err.message || "交不了差"}）`); }
  }));
  $$("[data-world-buy]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api(`/v1/world/market/listings/${encodeURIComponent(b.dataset.worldBuy)}/buy`, { method: "POST" });
      appendBlocks([{ body: [{ text: `${en ? "[Market] " : "〔市〕"}${r.message || ""}`, style: "chronicle" }], continue_hint: false }]);
      await refresh();
    } catch (err) { appendText(`（${err.message || "买不成"}）`); }
  }));
  $$("[data-world-cancel]").forEach((b) => b.addEventListener("click", async () => {
    try { await api(`/v1/world/market/listings/${encodeURIComponent(b.dataset.worldCancel)}/cancel`, { method: "POST" }); await refresh(); }
    catch (err) { appendText(`（${err.message || "撤帖失败"}）`); }
  }));
  $("#worldListBtn")?.addEventListener("click", async () => {
    const itemId = $("#worldSaleItem")?.value;
    const price = Number($("#worldSalePrice")?.value || 1);
    if (!itemId) return;
    try {
      const targetCharacterId = $("#worldSaleTarget")?.value || null;
      const r = await api("/v1/world/market/listings", { method: "POST", body: JSON.stringify({ itemId, price, targetCharacterId }) });
      appendBlocks([{ body: [{ text: `${en ? "[Market] " : "〔市〕"}${r.message || ""}`, style: "chronicle" }], continue_hint: false }]);
      await refresh();
    } catch (err) { appendText(`（${err.message || "挂市失败"}）`); }
  });
  $$("[data-world-invite]").forEach((b) => b.addEventListener("click", async () => {
    if (!party) return;
    try { const r = await api(`/v1/world/parties/${encodeURIComponent(party.partyId)}/invite`, { method: "POST", body: JSON.stringify({ targetCharacterId: b.dataset.worldInvite }) }); appendText(`（${r.message || "已邀"}）`); await refresh(); }
    catch (err) { appendText(`（${err.message || "邀请失败"}）`); }
  }));
  $$("[data-world-invite-accept]").forEach((b) => b.addEventListener("click", async () => {
    try { await api(`/v1/world/parties/invites/${encodeURIComponent(b.dataset.worldInviteAccept)}/respond`, { method: "POST", body: JSON.stringify({ accept: true }) }); await refresh(); }
    catch (err) { appendText(`（${err.message || "应不了"}）`); }
  }));
  $$("[data-world-invite-decline]").forEach((b) => b.addEventListener("click", async () => {
    try { await api(`/v1/world/parties/invites/${encodeURIComponent(b.dataset.worldInviteDecline)}/respond`, { method: "POST", body: JSON.stringify({ accept: false }) }); await refresh(); }
    catch (err) { appendText(`（${err.message || "谢绝不了"}）`); }
  }));
  $$("[data-world-jump]").forEach((b) => b.addEventListener("click", () => {
    const target = document.getElementById(b.dataset.worldJump);
    if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
  }));
  $$("[data-world-greet]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api("/v1/social/interact", { method: "POST", body: JSON.stringify({ targetId: b.dataset.worldGreet, actionId: "greet", text: "", locale: state.lang }) });
      appendBlocks([{ body: [{ text: `${en ? "[Greeting] " : "〔招呼〕"}${r.message || ""}`, style: "chronicle" }], continue_hint: false }]);
      await refresh();
    } catch (err) { appendText(`（${err.message || "招呼不得"}）`); }
  }));
  $$("[data-world-contact]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api("/v1/world/contacts", { method: "POST", body: JSON.stringify({ targetCharacterId: b.dataset.worldContact }) });
      appendBlocks([{ body: [{ text: `${en ? "[Old friend] " : "〔故交〕"}${r.message || ""}`, style: "chronicle" }], continue_hint: false }]);
      await refresh();
    } catch (err) { appendText(`（${err.message || "结不了故交"}）`); }
  }));
  $$("[data-world-letter]").forEach((b) => b.addEventListener("click", async () => {
    const name = b.dataset.name || (en ? "this friend" : "故人");
    const body = await uiPrompt(en ? `Letter to ${name}` : `给${name}去信`, "", { title: en ? "Letter" : "去信" });
    if (!body) return;
    try {
      await api("/v1/letters", { method: "POST", body: JSON.stringify({ toCharacterId: b.dataset.worldLetter, body: body.slice(0, 1000), locale: state.lang }) });
      appendBlocks([{ body: [{ text: `${en ? "[Letter] " : "〔信〕"}${en ? "Sent to " : "已寄往"}${name}${en ? "." : "。"}`, style: "chronicle" }], continue_hint: false }]);
      await refresh();
    } catch (err) { appendText(`（${err.message || "寄不出去"}）`); }
  }));
  $$("[data-world-uncontact]").forEach((b) => b.addEventListener("click", async () => {
    try { await api(`/v1/world/contacts/${encodeURIComponent(b.dataset.worldUncontact)}`, { method: "DELETE" }); await refresh(); }
    catch (err) { appendText(`（${err.message || "除名失败"}）`); }
  }));
  $$("[data-world-contract]").forEach((b) => b.addEventListener("click", async () => {
    const name = b.dataset.name || (en ? "this person" : "此人");
    const terms = await uiPrompt(en ? `Contract with ${name}: write one sentence` : `与${name}立约：写下一句话`, en ? "A favor owed and returned within the year." : "今借一斗粟，秋后还两斗。", { title: en ? "Make a contract" : "立约" });
    if (!terms) return;
    try {
      await api("/v1/contracts", { method: "POST", body: JSON.stringify({ targetId: b.dataset.worldContract, kind: "favor", terms, locale: state.lang }) });
      appendBlocks([{ body: [{ text: `${en ? "[Contract] " : "〔契约〕"}${en ? "Proposed to " : "已向"}${name}${en ? "." : "提出契约。"}`, style: "chronicle" }], continue_hint: false }]);
      await refresh();
    } catch (err) { appendText(`（${err.message || "立约失败"}）`); }
  }));
  const detail = $("#worldNodeDetail");
  const showNodeDetail = (rid) => {
    const r = regions.find((x) => x.regionId === rid);
    if (!r || !detail) return;
    const st = r.state || {};
    const canGo = (current.neighbors || []).includes(rid) && rid !== current.regionId;
    detail.hidden = false;
    detail.innerHTML = `<div class="world-node-detail-head"><b>${escapeHtml(r.name || r.nameZh || "")}</b><button class="btn" id="worldNodeDetailClose">${en ? "Close" : "收起"}</button></div>
      <p class="world-node-detail-note">${escapeHtml(r.note || "")}</p>
      <p class="world-node-detail-note">${en ? "Terrain" : "地形"}：${escapeHtml(en ? (r.terrainEn || r.terrain || "") : (r.terrainZh || r.terrain || ""))}${r.customs ? ` · ${escapeHtml((r.customs || []).join(" · "))}` : ""}</p>
      <p class="world-node-detail-source">${en ? "Source" : "史源"}：${escapeHtml(r.sourceNote || "")}</p>
      ${r.districtCount ? `<div class="world-node-districts" id="worldNodeDistricts"><span class="world-node-detail-note">${en ? "Districts" : "城中区划"}：${r.districtCount}</span></div>` : ""}
      <p class="world-node-detail-state">${escapeHtml(r.kindLabel || "")} · 丰 ${Math.round((st.prosperity || 0) * 100)} · 安 ${Math.round((st.security || 0) * 100)}</p>
      ${canGo ? `<button class="btn primary" data-world-detail-travel="${escapeHtml(rid)}">${en ? "Travel there" : "往此地行路"}</button>` : ""}`;
    if (r.districtCount) {
      api(`/v1/world/districts?regionId=${encodeURIComponent(rid)}`).then((d) => {
        const box = document.getElementById("worldNodeDistricts");
        if (!box) return;
        box.innerHTML = `<span class="world-node-detail-note">${en ? "Districts" : "城中区划"}：</span>` + (d.districts || []).map((x) => `<span class="world-node-district-chip">${districtIcon(x.kind)}${escapeHtml(en ? (x.en || x.zh) : x.zh)}</span>`).join("");
      }).catch(() => {});
    }
    $("#worldNodeDetailClose")?.addEventListener("click", () => { detail.hidden = true; });
    detail.querySelector("[data-world-detail-travel]")?.addEventListener("click", () => {
      document.querySelector(`[data-world-travel="${rid}"]`)?.click();
    });
  };
  $("#worldPublicContribute")?.addEventListener("click", async () => {
    try { const r = await api("/v1/world/public-event/contribute", { method: "POST", body: JSON.stringify({ locale: state.lang }) }); appendText(r.text || ""); renderWorld(); }
    catch (err) { appendText(`（${err.message || "无法出资"}）`); }
  });
  $("#worldPublicGrain")?.addEventListener("click", async () => {
    try { const r = await api("/v1/world/public-event/contribute", { method: "POST", body: JSON.stringify({ locale: state.lang, kind: "grain" }) }); appendText(r.text || ""); renderWorld(); }
    catch (err) { appendText(`（${err.message || "无法出粮"}）`); }
  });
  $("#worldPublicLabor")?.addEventListener("click", async () => {
    if (!(await uiConfirm(en ? "Give one hour of labor?" : "出一时辰的工？"))) return;
    try { const r = await api("/v1/world/public-event/contribute", { method: "POST", body: JSON.stringify({ locale: state.lang, kind: "labor" }) }); appendText(r.text || ""); renderWorld(); }
    catch (err) { appendText(`（${err.message || "无法出工"}）`); }
  });
  $$("[data-great-detail]").forEach((b) => b.addEventListener("click", () => openGreatDetail(b.dataset.greatDetail)));
  $$("[data-public-history]").forEach((b) => b.addEventListener("click", () => openLocalHistoryDetail(Number(b.dataset.publicHistory))));
  $$("[data-public-detail]").forEach((b) => b.addEventListener("click", () => openLocalEventDetail()));
  $$("[data-district-do]").forEach((b) => b.addEventListener("click", () => { closeDrawer(); send(b.dataset.districtDo); }));
  $$("[data-world-district]").forEach((b) => b.addEventListener("click", async () => {
    try { await api("/v1/world/districts", { method: "POST", body: JSON.stringify({ districtId: b.dataset.worldDistrict, locale: state.lang }) }); renderWorld(); }
    catch (err) { appendText(`（${err.message || "无法换区"}）`); }
  }));
  $$("[data-world-line]").forEach((b) => b.addEventListener("click", async () => {
    try { await api("/v1/world/line", { method: "POST", body: JSON.stringify({ line: Number(b.dataset.worldLine) }) }); renderWorld(); }
    catch (err) { appendText(`（${err.message || "无法换线"}）`); }
  }));
  $$("[data-world-map-node]").forEach((g) => {
    const go = () => showNodeDetail(g.dataset.worldMapNode);
    g.addEventListener("click", go);
    g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
  });
  const w3dHost = $("#world3dHost");
  const w3dToggle = $("#world3dToggle");
  const w3dFrame = $("#worldMapSection");
  const w3dDispose = () => {
    if (state.world3d) { try { state.world3d.dispose(); } catch { /* ignore */ } state.world3d = null; }
    if (w3dHost) w3dHost.hidden = true;
    if (w3dFrame) w3dFrame.classList.remove("three-d");
    if (w3dToggle) w3dToggle.textContent = en ? "3D map" : "三维舆图";
  };
  w3dToggle?.addEventListener("click", async () => {
    if (state.world3d) { w3dDispose(); return; }
    if (!w3dHost || !w3dFrame) return;
    w3dToggle.disabled = true;
    w3dToggle.textContent = en ? "Loading…" : "加载中…";
    try {
      if (!w3dHost.clientHeight) w3dHost.style.height = window.innerWidth < 620 ? "360px" : "460px";
      const mod = await import(`./world3d.js?v=${APP_VERSION}`);
      w3dHost.hidden = false;
      w3dFrame.classList.add("three-d");
      state.world3d = mod.mountWorld3D(w3dHost, data, {
        locale: state.lang,
        onPlane: () => w3dDispose(),
        onNode: (rid) => {
          const el = document.querySelector(`#worldMapSection [data-world-map-node="${rid}"]`);
          el?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
        },
        onDistrict: (id) => {
          const el = document.querySelector(`[data-world-district="${id}"]`);
          el?.click();
        },
      });
      w3dToggle.textContent = en ? "Paper map" : "平面舆图";
    } catch (err) {
      w3dDispose();
      appendText(`（${en ? "3D map unavailable" : "三维舆图不可用"}：${err.message || ""}）`);
      w3dToggle.textContent = en ? "3D map" : "三维舆图";
    } finally { w3dToggle.disabled = false; }
  });
  // 本地谈话轮询；抽屉关闭时由 closeDrawer 清理。
  state.worldTimer = setInterval(async () => {
    if (state.drawer !== "world") return;
    try {
      const more = await api("/v1/world/chat");
      const log = $("#worldChatLog");
      if (!log) return;
      const msgs = more.messages || [];
      if (msgs.length) log.innerHTML = msgs.map((m) => `<div class="world-chat-line"><b>${escapeHtml(m.name || "某人")}</b><span>${escapeHtml(m.text || "")}</span></div>`).join("");
    } catch { /* 静默，下一次再试 */ }
    try {
      const p = await api("/v1/world/presence");
      if (state.drawer !== "world") return;
      const people = $("#drawerBody .world-people");
      if (people) people.innerHTML = (p.online || []).map((x) => `<div class="world-person"><b>${escapeHtml(x.name)}</b><span>${escapeHtml(x.activity || "")}</span></div>`).join("") || `<p class="muted">${en ? "No one else is in sight." : "此地暂不见他人。"}</p>`;
    } catch { /* ignore */ }
  }, 5000);
}

async function renderSyncTab(box) {
  if (state.syncFrame) return renderSyncRoom(box, state.syncFrame);
  let frames = [];
  try { frames = (await api("/v1/scene/sync")).frames || []; } catch { frames = []; }
  box.innerHTML = (frames.map((f) => `
    <div class="card">
      <div class="name">${escapeHtml(f.title)} <span class="muted">${f.participants.length} 人在席</span></div>
      <div class="muted">剩 ${Math.max(0, Math.round((f.remainingGameSeconds || 0) / 3600))} 游戏时辰</div>
      <div class="actions"><button class="btn primary" data-join="${escapeHtml(f.frameId)}">入席</button></div>
    </div>`).join("") || `<p class="empty">${t().empty}</p>`)
    + `<div class="actions"><button class="btn" id="makeSync">设席</button></div>`;
  $("#makeSync")?.addEventListener("click", async () => {
    const title = await uiPrompt(state.lang === "en" ? "Name this table" : "给这一席起个名字", state.lang === "en" ? "A table by night" : "同席夜话", { title: state.lang === "en" ? "Set a table" : "设席" });
    if (!title) return;
    try {
      const r = await api("/v1/scene/sync", { method: "POST", body: JSON.stringify({ title: title.slice(0, 16), kind: "meet", locale: state.lang }) });
      state.syncFrame = r.frame.frameId;
      state.syncSince = 0;
      renderSyncTab(box);
    } catch (err) { appendText(`（${err.message || "设席失败"}）`); }
  });
  $$("[data-join]").forEach((b) => b.addEventListener("click", async () => {
    try {
      await api(`/v1/scene/sync/${encodeURIComponent(b.dataset.join)}/join`, { method: "POST" });
      state.syncFrame = b.dataset.join;
      state.syncSince = 0;
      renderSyncTab(box);
    } catch (err) { appendText(`（${err.message || "入席失败"}）`); }
  }));
}

function ensureSyncSocket(frameId) {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const host = apiBase() ? new URL(apiBase()).host : location.host;
  const url = `${proto}://${host}/ws/scene/sync/${encodeURIComponent(frameId)}?token=${encodeURIComponent(state.token)}`;
  if (state.syncSocket && state.syncSocketFrame === frameId && state.syncSocket.readyState <= 1) return;
  if (state.syncSocket) { try { state.syncSocket.close(); } catch { /* ignore */ } }
  try {
    const ws = new WebSocket(url);
    state.syncSocket = ws;
    state.syncSocketFrame = frameId;
    ws.onmessage = (ev) => {
      let data;
      try { data = JSON.parse(ev.data); } catch { return; }
      if (data.type === "action") {
        const log = document.getElementById("syncLog");
        if (!log) return;
        const row = document.createElement("div");
        row.className = "row";
        row.innerHTML = `<span class="k">〔动作〕</span><span class="v">${escapeHtml(data.narration || "")}${data.sceneText ? " " + escapeHtml(data.sceneText) : ""}</span>`;
        log.appendChild(row);
        log.scrollTop = log.scrollHeight;
        return;
      }
      if (data.type === "message" && data.message) {
        const log = document.getElementById("syncLog");
        if (!log) return;
        const row = document.createElement("div");
        row.className = "row";
        row.innerHTML = `<span class="k">${escapeHtml(data.message.name || "〔旁白〕")}</span><span class="v">${escapeHtml(data.message.text)}</span>`;
        log.appendChild(row);
        log.scrollTop = log.scrollHeight;
      }
    };
    ws.onclose = () => { /* 轮询兜底 */ };
  } catch { /* WebSocket 不可用（微信老内核等）时静默回退轮询 */ }
}

async function renderSyncRoom(box, frameId) {
  let sceneText = "";
  try {
    const detail = await api(`/v1/scene/sync/${encodeURIComponent(frameId)}`);
    sceneText = (detail.frame && detail.frame.sceneText) || "";
  } catch { /* ignore */ }
  const info = await api(`/v1/scene/sync/${encodeURIComponent(frameId)}/messages?since=${state.syncSince || 0}`);
  const msgs = info.messages || [];
  const last = msgs.length ? msgs[msgs.length - 1].gameSeconds : state.syncSince;
  state.syncSince = Math.max(state.syncSince || 0, last || 0);
  box.innerHTML = `
    <div class="card">
      ${sceneText ? `<div style="margin-bottom:8px">${escapeHtml(sceneText)}</div>` : ""}
      <div id="syncLog">${(msgs || []).map((m) => `<div class="row"><span class="k">${escapeHtml(m.name || "〔旁白〕")}</span><span class="v">${escapeHtml(m.text)}</span></div>`).join("") || `<p class="empty">${t().empty}</p>`}</div>
    </div>
    <div class="actions">
      <input id="syncSay" type="text" placeholder="在席上说一句…" />
      <button class="btn primary" id="syncSend">说</button>
      <button class="btn" id="syncLeave">退席</button>
      <button class="btn" id="syncClose">散席</button>
    </div>
    <div class="actions">
      <button class="btn" data-syncact="toast">敬酒</button>
      <button class="btn" data-syncact="quarrel">争执</button>
      <button class="btn" data-syncact="ally">结盟</button>
    </div>`;
  $("#syncSend")?.addEventListener("click", async () => {
    const text = $("#syncSay").value.trim();
    if (!text) return;
    try {
      await api(`/v1/scene/sync/${encodeURIComponent(frameId)}/say`, { method: "POST", body: JSON.stringify({ text, locale: state.lang }) });
      $("#syncSay").value = "";
      renderSyncRoom(box, frameId);
    } catch (err) { appendText(`（${err.message || "说话失败"}）`); }
  });
  $$("[data-syncact]").forEach((b) => b.addEventListener("click", async () => {
    try {
      const r = await api(`/v1/scene/sync/${encodeURIComponent(frameId)}/say`, {
        method: "POST",
        body: JSON.stringify({ text: b.dataset.syncact, action: b.dataset.syncact, locale: state.lang }),
      });
      appendBlocks([{ body: [{ text: `〔${b.textContent}〕${r.narration}${r.sceneText ? " " + r.sceneText : ""}`, style: "chronicle" }] }]);
      renderSyncRoom(box, frameId);
    } catch (err) { appendText(`（${err.message || "动作失败"}）`); }
  }));
  $("#syncLeave")?.addEventListener("click", () => {
    state.syncFrame = null;
    state.syncSince = 0;
    renderSyncTab(box);
  });
  $("#syncClose")?.addEventListener("click", async () => {
    if (!(await uiConfirm(state.lang === "en" ? "Close this table for everyone?" : "散席？所有人都将离席。"))) return;
    try {
      await api(`/v1/scene/sync/${encodeURIComponent(frameId)}/close`, { method: "POST" });
      state.syncFrame = null;
      state.syncSince = 0;
      renderSyncTab(box);
    } catch (err) { appendText(`（${err.message || "散席失败"}）`); }
  });
  ensureSyncSocket(frameId);
  if (!state.syncTimer) {
    state.syncTimer = setInterval(() => {
      if (!state.drawer || !state.syncFrame) { clearInterval(state.syncTimer); state.syncTimer = null; return; }
      if (state.syncSocket && state.syncSocket.readyState === 1) return; // WS 在线时不用轮询
      const body = $("#marketBody");
      const room = $("#syncSay");
      if (body && room) renderSyncRoom(body, state.syncFrame).catch(() => {});
    }, 3000);
  }
}

// ---------------------------------------------------------------------------
// 偏好 / 语言
// ---------------------------------------------------------------------------

async function loadClusterStatus() {
  try { state.cluster = await api("/v1/world/cluster"); } catch { state.cluster = null; }
  if (state.drawer === "settings") renderSettings();
}

async function loadHistoryReviewStatus() {
  try { state.historyReview = await api("/v1/world/history-review/status"); } catch { state.historyReview = null; }
  if (state.drawer === "settings") renderSettings();
}

function ambientSoundOn() { return localStorage.getItem("renjian.ambientSound") === "1"; }

let ambientCtx = null;
let ambientNodes = null;
const AMBIENT_PROFILES = {
  market: { freq: 950, gain: 0.055, type: "lowpass" },
  palace: { freq: 210, gain: 0.03, type: "lowpass" },
  office: { freq: 300, gain: 0.032, type: "lowpass" },
  school: { freq: 520, gain: 0.035, type: "lowpass" },
  temple: { freq: 380, gain: 0.038, type: "lowpass" },
  granary: { freq: 280, gain: 0.035, type: "lowpass" },
  post: { freq: 600, gain: 0.035, type: "lowpass" },
  gate: { freq: 420, gain: 0.04, type: "lowpass" },
  garden: { freq: 700, gain: 0.032, type: "lowpass" },
  residential: { freq: 640, gain: 0.04, type: "lowpass" },
  military: { freq: 240, gain: 0.045, type: "lowpass" },
  port: { freq: 1500, gain: 0.05, type: "lowpass" },
  ferry: { freq: 1300, gain: 0.045, type: "lowpass" },
  field: { freq: 760, gain: 0.038, type: "lowpass" },
  water: { freq: 1200, gain: 0.045, type: "lowpass" },
  workshop: { freq: 480, gain: 0.045, type: "lowpass" },
  road: { freq: 560, gain: 0.042, type: "lowpass" },
  shrine: { freq: 360, gain: 0.036, type: "lowpass" },
};
function ambientProfileForDistrict() {
  const kind = (state.district && state.district.kind) || "";
  return AMBIENT_PROFILES[kind] || { freq: 420, gain: 0.045, type: "lowpass" };
}
function _noiseBuffer(ctx, kind = "brown", seconds = 3) {
  const len = Math.floor(ctx.sampleRate * seconds);
  const buf = ctx.createBuffer(1, len, ctx.sampleRate);
  const data = buf.getChannelData(0);
  if (kind === "white") {
    for (let i = 0; i < len; i += 1) data[i] = Math.random() * 2 - 1;
  } else if (kind === "pink") {
    let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
    for (let i = 0; i < len; i += 1) {
      const w = Math.random() * 2 - 1;
      b0 = 0.99886 * b0 + w * 0.0555179; b1 = 0.99332 * b1 + w * 0.0750759;
      b2 = 0.969 * b2 + w * 0.153852; b3 = 0.8665 * b3 + w * 0.3104856;
      b4 = 0.55 * b4 + w * 0.5329522; b5 = -0.7616 * b5 - w * 0.016898;
      data[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.11; b6 = w * 0.115926;
    }
  } else {
    let last = 0;
    for (let i = 0; i < len; i += 1) { const white = Math.random() * 2 - 1; last = (last + 0.02 * white) / 1.02; data[i] = last * 3.5; }
  }
  return buf;
}
function _loopNoise(ctx, kind) {
  const src = ctx.createBufferSource(); src.buffer = _noiseBuffer(ctx, kind); src.loop = true; src.start(); return src;
}
function ambientWeather() {
  const w = String((state.stage && state.stage.weather) || (state.world && (state.world.weather || state.world.weatherZh)) || "").toLowerCase();
  return { rain: /雨|rain/i.test(w), snow: /雪|snow/i.test(w), water: /水|河|湖|江|海|water|river|lake|sea/i.test(w) };
}
function ambientIsNight() {
  const clock = state.worldClock || state.world || {};
  const gs = Number(clock.gameSeconds ?? clock.game_seconds ?? 0);
  if (gs > 0) { const hour = (gs % 86400) / 3600; return hour < 6 || hour >= 18; }
  return document.documentElement.dataset.theme === "night";
}
function refreshAmbientForDistrict() {
  if (!ambientSoundOn() || !ambientCtx || !ambientNodes) return;
  try {
    const t = ambientCtx.currentTime;
    const n = ambientNodes;
    const profile = ambientProfileForDistrict();
    n.windFilter.frequency.setTargetAtTime(profile.freq, t, 0.3);
    n.windGain.gain.setTargetAtTime(profile.gain, t, 0.3);
    const wx = ambientWeather();
    n.rainGain.gain.setTargetAtTime(wx.rain ? 0.16 : 0, t, 0.4);
    n.rainLfoAmt.gain.setTargetAtTime(wx.rain ? 0.05 : 0, t, 0.4);
    n.snowGain.gain.setTargetAtTime(wx.snow ? 0.09 : 0, t, 0.4);
    const night = ambientIsNight();
    n.cricketGain.gain.setTargetAtTime(night ? 0.015 : 0, t, 0.5);
    n.cricketLfoAmt.gain.setTargetAtTime(night ? 0.014 : 0, t, 0.5);
    n.waterGain.gain.setTargetAtTime(wx.water ? 0.06 : 0, t, 0.6);
  } catch { /* ignore */ }
}
function setAmbientSound(on) {
  try { if (ambientCtx) { ambientCtx.close(); ambientCtx = null; } } catch { ambientCtx = null; }
  ambientNodes = null;
  localStorage.setItem("renjian.ambientSound", on ? "1" : "0");
  if (!on) return;
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    const ctx = new Ctx();
    const master = ctx.createGain(); master.gain.value = 0.9; master.connect(ctx.destination);
    const wind = _loopNoise(ctx, "brown");
    const windFilter = ctx.createBiquadFilter(); windFilter.type = "lowpass"; windFilter.frequency.value = 420; windFilter.Q.value = 0.4;
    const windGain = ctx.createGain(); windGain.gain.value = 0.05;
    wind.connect(windFilter); windFilter.connect(windGain); windGain.connect(master);
    const rain = _loopNoise(ctx, "white");
    const rainFilter = ctx.createBiquadFilter(); rainFilter.type = "bandpass"; rainFilter.frequency.value = 1700; rainFilter.Q.value = 0.6;
    const rainGain = ctx.createGain(); rainGain.gain.value = 0;
    const rainLfo = ctx.createOscillator(); rainLfo.frequency.value = 0.7;
    const rainLfoAmt = ctx.createGain(); rainLfoAmt.gain.value = 0;
    rainLfo.connect(rainLfoAmt); rainLfoAmt.connect(rainGain.gain); rainLfo.start();
    rain.connect(rainFilter); rainFilter.connect(rainGain); rainGain.connect(master);
    const snow = _loopNoise(ctx, "pink");
    const snowFilter = ctx.createBiquadFilter(); snowFilter.type = "lowpass"; snowFilter.frequency.value = 700;
    const snowGain = ctx.createGain(); snowGain.gain.value = 0;
    snow.connect(snowFilter); snowFilter.connect(snowGain); snowGain.connect(master);
    const cricket = ctx.createOscillator(); cricket.type = "sine"; cricket.frequency.value = 4300;
    const cricketGain = ctx.createGain(); cricketGain.gain.value = 0;
    const cricketLfo = ctx.createOscillator(); cricketLfo.type = "square"; cricketLfo.frequency.value = 2.6;
    const cricketLfoAmt = ctx.createGain(); cricketLfoAmt.gain.value = 0;
    cricketLfo.connect(cricketLfoAmt); cricketLfoAmt.connect(cricketGain.gain);
    cricket.connect(cricketGain); cricketGain.connect(master); cricket.start(); cricketLfo.start();
    const waterOsc = ctx.createOscillator(); waterOsc.type = "sine"; waterOsc.frequency.value = 82;
    const waterGain = ctx.createGain(); waterGain.gain.value = 0;
    waterOsc.connect(waterGain); waterGain.connect(master); waterOsc.start();
    ambientCtx = ctx;
    ambientNodes = { master, windFilter, windGain, rainFilter, rainGain, rainLfoAmt, snowGain, cricketGain, cricketLfoAmt, waterGain };
    refreshAmbientForDistrict();
  } catch { ambientCtx = null; ambientNodes = null; }
}

function readPrefs() {
  return {
    fontScale: localStorage.getItem(STORAGE.fontScale) || "normal",
    theme: localStorage.getItem(STORAGE.theme) || "auto",
    contrast: localStorage.getItem(STORAGE.contrast) || "normal",
  };
}

function applyPrefs() {
  const pref = readPrefs();
  const scale = pref.fontScale === "large" ? 1.12 : pref.fontScale === "small" ? 0.92 : 1;
  document.documentElement.style.setProperty("--font-scale", String(scale));
  document.body.style.fontSize = `${17 * scale}px`;
  const night = pref.theme === "night" ||
    (pref.theme === "auto" && window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = night ? "night" : "paper";
  document.documentElement.dataset.contrast = pref.contrast === "high" ? "high" : "normal";
  const themeBtn = $("#overlayThemeBtn");
  if (themeBtn) {
    themeBtn.hidden = false;
    setOpeningThemeLabel(themeBtn);
    themeBtn.title = state.lang === "en" ? (night ? "Switch to paper" : "Switch to night") : (night ? "切换浅色" : "切换夜色");
  }
  $("#langBtn").textContent = state.lang === "zh" ? "中/EN" : "EN/中";
  $("#input").placeholder = t().inputPlaceholder;
  applyStaticI18n();
  resetAutoTranslate();
  if (state.worldStage) refreshWorldStage();
}

function ttsVoicePref() { return localStorage.getItem(STORAGE.ttsVoice) || "male"; }
function ttsEnabledPref() { return localStorage.getItem(STORAGE.ttsEnabled) === "1"; }

function setFont(k) { localStorage.setItem(STORAGE.fontScale, k); applyPrefs(); }
function setTheme(k) { localStorage.setItem(STORAGE.theme, k); applyPrefs(); }
function setContrast(k) { localStorage.setItem(STORAGE.contrast, k); applyPrefs(); }
let ttsAudio = null;
let ttsAudioNode = null;
let ttsQueue = [];
let ttsCursor = 0;
let ttsToken = 0;
let ttsStopped = false;

function ttsStatus(text) {
  const el = $("#ttsStatus");
  if (el) el.textContent = text;
}

function splitForTts(text) {
  const clean = String(text || "").replace(/有新文本.*$/m, "").replace(/\n{3,}/g, "\n\n").trim();
  if (!clean) return [];
  const chunks = [];
  let buf = "";
  for (const ch of clean) {
    buf += ch;
    if (buf.length >= 170 && /[。！？!?；;，,、\n ]/.test(ch)) {
      if (buf.trim()) chunks.push(buf.trim());
      buf = "";
    }
  }
  if (buf.trim()) chunks.push(buf.trim());
  const out = [];
  for (const part of chunks) {
    let rest = part;
    while (rest.length > 180) { out.push(rest.slice(0, 180)); rest = rest.slice(180); }
    if (rest) out.push(rest);
  }
  return out.slice(0, 30);
}

function stopTts(message = "") {
  ttsStopped = true;
  ttsToken += 1;
  ttsQueue = [];
  try {
    if (ttsAudio) { ttsAudio.pause(); ttsAudio.src = ""; ttsAudio = null; }
    ttsAudioNode = null;
    const audio = document.getElementById("ttsPlayer");
    if (audio) audio.pause();
    const follow = document.getElementById("ttsFollow");
    if (follow) follow.hidden = true;
    clearSceneTtsHighlight();
  } catch { /* ignore */ }
  try { if ("speechSynthesis" in window) speechSynthesis.cancel(); } catch { /* ignore */ }
  if (message) ttsStatus(message);
}

let ttsFollowSpans = [];
let ttsFollowPart = "";

function clearSceneTtsHighlight() {
  try {
    for (const node of state.lastSceneNodes || []) node.classList.remove("tts-scene-active");
  } catch { /* ignore */ }
}

function showTtsFollow(part, index, total) {
  const follow = document.getElementById("ttsFollow");
  const text = document.getElementById("ttsFollowText");
  const label = document.getElementById("ttsFollowLabel");
  if (!follow || !text) return;
  follow.hidden = false;
  if (label) label.textContent = state.lang === "en" ? `Reading · ${index + 1}/${total}` : `朗读中 · ${index + 1}/${total}`;
  const chars = Array.from(String(part || ""));
  text.innerHTML = chars.map((ch) => `<span>${escapeHtml(ch)}</span>`).join("");
  ttsFollowSpans = Array.from(text.children);
  ttsFollowPart = String(part || "");
  text.scrollTop = 0;
  highlightSceneForPart(ttsFollowPart);
}

function updateTtsFollow(part, currentTime, duration) {
  const box = document.getElementById("ttsFollowText");
  if (!box || !ttsFollowSpans.length) return;
  const ratio = duration > 0 ? Math.max(0, Math.min(1, Number(currentTime || 0) / Number(duration))) : 0;
  const idx = Math.min(ttsFollowSpans.length - 1, Math.floor(ratio * ttsFollowSpans.length));
  for (let i = 0; i < ttsFollowSpans.length; i++) {
    ttsFollowSpans[i].className = i < idx ? "said" : (i === idx ? "now" : "");
  }
  const active = ttsFollowSpans[idx];
  if (active) {
    const top = active.offsetTop;
    if (top < box.scrollTop || top > box.scrollTop + box.clientHeight - 24) {
      const line = parseFloat(getComputedStyle(box).lineHeight) || 22;
      box.scrollTop = Math.max(0, Math.floor(top / line) * line - line);
    }
  }
  const bar = document.getElementById("ttsFollowBar");
  if (bar) bar.style.width = `${Math.round(ratio * 100)}%`;
}

function highlightSceneForPart(part) {
  clearSceneTtsHighlight();
  const probe = String(part || "").replace(/\s+/g, "").slice(0, 14);
  if (!probe) return;
  let node = (state.lastSceneNodes || []).find((n) => n && n.isConnected && (n.innerText || "").replace(/\s+/g, "").includes(probe));
  if (!node) {
    node = Array.from(document.querySelectorAll("#scene > p.body, #scene > p.dialogue, #scene > p.inner"))
      .slice(-30)
      .reverse()
      .find((n) => (n.innerText || "").replace(/\s+/g, "").includes(probe));
  }
  if (node) {
    node.classList.add("tts-scene-active");
    try { node.scrollIntoView({ block: "center", behavior: "smooth" }); } catch { /* ignore */ }
  }
}

function speakFallback(text) {
  if (!("speechSynthesis" in window)) {
    ttsStatus(state.lang === "en" ? "Speech is not supported in this browser." : "这个浏览器不支持语音朗读，且服务端语音暂不可用。");
    return;
  }
  const parts = splitForTts(text);
  if (!parts.length) return;
  let idx = 0;
  const voices = (() => { try { return speechSynthesis.getVoices() || []; } catch { return []; } })();
  const langPrefix = state.lang === "en" ? "en" : "zh";
  const wantFemale = ttsVoicePref().startsWith("female");
  const voice = voices.find((v) => {
    const lang = String(v.lang || "").toLowerCase();
    if (!lang.startsWith(langPrefix)) return false;
    const name = String(v.name || "").toLowerCase();
    const isFemale = /xiaoxiao|xiaoyi|xiaochen|xiaohan|xiaomeng|xiaomo|xiaorui|xiaoshuang|xiaoyan|xiaoyou|female|aria|jenny/.test(name);
    return wantFemale ? isFemale : !isFemale;
  }) || voices.find((v) => String(v.lang || "").toLowerCase().startsWith(langPrefix));
  const speakOne = () => {
    if (ttsStopped || idx >= parts.length) {
      if (!ttsStopped) ttsStatus(state.lang === "en" ? "Finished." : "朗读完毕。");
      return;
    }
    const u = new SpeechSynthesisUtterance(parts[idx]);
    u.lang = state.lang === "en" ? "en-US" : "zh-CN";
    if (voice) u.voice = voice;
    u.rate = 0.92;
    u.pitch = 0.95;
    u.onend = () => { idx += 1; speakOne(); };
    u.onerror = () => { idx += 1; speakOne(); };
    try { speechSynthesis.speak(u); } catch { ttsStatus(state.lang === "en" ? "Speech failed." : "语音播放失败。"); }
  };
  try { speechSynthesis.cancel(); } catch { /* ignore */ }
  speakOne();
}

function playNextTts(token) {
  if (ttsStopped || token !== ttsToken) return;
  if (ttsCursor >= ttsQueue.length) {
    ttsStatus(state.lang === "en" ? "Finished." : "朗读完毕。");
    clearSceneTtsHighlight();
    const follow = document.getElementById("ttsFollow");
    if (follow) window.setTimeout(() => { if (ttsCursor >= ttsQueue.length) follow.hidden = true; }, 1400);
    return;
  }
  const part = ttsQueue[ttsCursor];
  const url = apiUrl(`/v1/tts?lang=${encodeURIComponent(state.lang)}&voice=${encodeURIComponent(ttsVoicePref())}&text=${encodeURIComponent(part)}&token=${encodeURIComponent(state.token || "")}`);
  const audio = document.getElementById("ttsPlayer");
  if (!audio) return;
  audio.preload = "auto";
  audio.controls = true;
  audio.setAttribute("playsinline", "true");
  audio.setAttribute("webkit-playsinline", "true");
  audio.src = url;
  ttsAudio = audio;
  ttsAudioNode = audio;
  showTtsFollow(part, ttsCursor, ttsQueue.length);
  ttsStatus(state.lang === "en" ? `Reading… ${ttsCursor + 1}/${ttsQueue.length}` : `朗读中… ${ttsCursor + 1}/${ttsQueue.length}`);
  let done = false;
  audio.ontimeupdate = () => {
    if (!done && !ttsStopped) updateTtsFollow(part, audio.currentTime, audio.duration);
  };
  const next = () => {
    if (done || ttsStopped || token !== ttsToken) return;
    done = true;
    audio.ontimeupdate = null;
    ttsCursor += 1;
    playNextTts(token);
  };
  const fallback = () => {
    if (done || ttsStopped || token !== ttsToken) return;
    done = true;
    audio.ontimeupdate = null;
    const follow = document.getElementById("ttsFollow");
    if (follow) follow.hidden = true;
    clearSceneTtsHighlight();
    // 服务端音频失败时退回系统语音，从头读剩下的部分
    speakFallback(ttsQueue.slice(ttsCursor).join(""));
  };
  audio.onended = next;
  audio.onerror = fallback;
  const p = audio.play();
  if (p && typeof p.catch === "function") p.catch(fallback);
}

function readSceneAloud() {
  if (!ttsEnabledPref()) {
    ttsStatus(state.lang === "en" ? "Turn on narration first." : "请先开启朗读。");
    return;
  }
  stopTts("");
  let text = String(state.lastSceneText || "").trim();
  if (!text) {
    // 旧场景/恢复场景兜底：只取正文段落，不读前情摘要、史册卡或按钮。
    const nodes = Array.from(document.querySelectorAll("#scene > p.body, #scene > p.dialogue, #scene > p.inner")).slice(-24);
    text = nodes.map((n) => n.innerText || "").filter(Boolean).join("\n").trim();
  }
  if (!text) { ttsStatus(state.lang === "en" ? "Nothing to read yet." : "还没有可朗读的场景。"); return; }
  ttsQueue = splitForTts(text);
  ttsCursor = 0;
  ttsStopped = false;
  ttsToken += 1;
  const token = ttsToken;
  if (!ttsQueue.length) return;
  // 阅读跟随条要看见正文，所以从这里收起“设定”抽屉。
  try { closeDrawer(); } catch { /* ignore */ }
  ttsStatus(state.lang === "en" ? "Preparing voice…" : "正在准备语音…");
  playNextTts(token);
}
function setLang(k) {
  state.lang = k;
  localStorage.setItem(STORAGE.lang, k);
  applyPrefs();
  retextUI();
  loadStageVerse();
  renderHeroSummary();
}

function retextUI() {
  $$("#tabs .tab").forEach((b) => {
    const label = t().books[b.dataset.book];
    const span = b.querySelector(".tab-label");
    if (span) { if (label) span.textContent = label; }
    else if (label) b.textContent = label;
  });
  $("#startBtn").textContent = state.mode === "rebirth" ? t().rebirth : (state.token ? t().start : t().incarnate);
  $("#overlayHint").textContent = state.mode === "rebirth" ? t().rebirthHint : t().overlayHint;
  updateGenderUI();
  $("#overlayTiny").textContent = t().overlayTiny;
  $("#newTextHint").textContent = t().newText;
  if (state.drawer) openDrawer(state.drawer);
}

// ---------------------------------------------------------------------------
// 交互绑定
// ---------------------------------------------------------------------------

function bindUI() {
  $("#tabs").addEventListener("click", (e) => {
    const btn = e.target.closest(".tab");
    if (!btn) return;
    const book = btn.dataset.book;
    if (!book) return; // quick-tab（生平/风物/制度/舆图）走 [data-quick]，勿当作册页
    if (state.drawer === book) closeDrawer();
    else openDrawer(book);
  });
  $("#backdrop").addEventListener("click", closeDrawer);
  $("#drawerClose").addEventListener("click", closeDrawer);
  $("#drawerHandle").addEventListener("click", closeDrawer);
  $("#heroPortrait")?.addEventListener("click", openPortraitModal);
  $("#institutionBtn")?.addEventListener("click", openInstitutions);
  $("#codexBtn")?.addEventListener("click", openCodex);
  loadArtistAssets();
  loadHistoryReviewStatus();
  loadClusterStatus();
  $("#lifeStoryBtn")?.addEventListener("click", openLifeStory);
  $("#portraitModalClose")?.addEventListener("click", closePortraitModal);
  $("#portraitModal")?.addEventListener("click", (e) => { if (e.target === e.currentTarget) closePortraitModal(); });
  $("#langBtn").addEventListener("click", () => setLang(state.lang === "zh" ? "en" : "zh"));
  $("#composer").addEventListener("submit", (e) => {
    e.preventDefault();
    send($("#input").value);
  });
  $$(".gender-btn").forEach((b) => b.addEventListener("click", () => chooseGender(b.dataset.gender)));
  $("#premiseBirth")?.addEventListener("click", () => {
    state.premise = ($("#premiseInput")?.value || "").trim();
    if (!state.gender) { $("#genderHint").textContent = t().chooseGender; $("#genderChoice")?.scrollIntoView({ block: "center" }); return; }
    if (state.token && state.character) { hideOverlay(); return; }
    incarnate();
  });
  $("#accountBtn")?.addEventListener("click", openAccountEntry);
  $("#guideBtn")?.addEventListener("click", () => openGuidePanel("start"));
  window.addEventListener("renjian-session-expired", showSessionExpired);
  $$("[data-realm]").forEach((b) => b.addEventListener("click", () => {
    state.realm = b.dataset.realm;
    $$("[data-realm]").forEach((x) => x.classList.toggle("selected", x === b));
    const wrap = $("#privateDynastyWrap");
    if (wrap) wrap.hidden = state.realm !== "private";
    const sel = $("#dynastySelect");
    if (sel) {
      const cur = sel.querySelector('option[value="current"]');
      if (cur) cur.disabled = state.realm === "private";
      if (state.realm === "private" && sel.value === "current") {
        sel.value = "tang";
        const trig = $("#dynastyTriggerText"); if (trig) trig.textContent = "唐";
      }
    }
    updateDynastyWarning();
  }));
  $("#dynastySelect")?.addEventListener("change", updateDynastyWarning);
  $("#loginBtn")?.addEventListener("click", () => openLoginPanel());
  $("#regPassword")?.addEventListener("input", updatePasswordStrength);
  $$("[data-eye]").forEach((b) => b.addEventListener("click", () => togglePasswordEye(b)));
  ["#regUsername", "#regPassword"].forEach((sel) => $(sel)?.addEventListener("input", () => {
    const u = ($("#regUsername")?.value || "").trim();
    const b = $("#startBtn");
    if (b && state.mode === "incarnate" && !state.token) b.textContent = u ? "注册并降生" : "降生";
  }));
  $("#overlayThemeBtn")?.addEventListener("click", () => {
    const pref = readPrefs();
    setTheme(pref.theme === "night" ? "paper" : "night");
  });
  setupDynastyPicker();
  updateDynastyWarning();
  $("#recoverBtn")?.addEventListener("click", async () => {
    const code = await uiPrompt(state.lang === "en" ? "Recovery code" : "输入账号恢复码", "", { title: state.lang === "en" ? "Recovery" : "账号恢复" });
    if (!code) return;
    try {
      const r = await api("/v1/auth/recovery/use", { method: "POST", body: JSON.stringify({ code }) });
      state.token = r.token;
      state.playerId = r.playerId || "";
      localStorage.setItem(STORAGE.token, state.token);
      if (state.playerId) localStorage.setItem(STORAGE.player, state.playerId);
      location.reload();
    } catch (err) { appendText(`（${err.message || "恢复失败"}）`); }
  });
  $("#spectateBtn")?.addEventListener("click", openSpectate);
  $("#spectateClose")?.addEventListener("click", () => { $("#spectatePanel").hidden = true; document.body.classList.remove("spectate-open"); });
  $("#startBtn").addEventListener("click", () => {
    if (state.mode === "rebirth") {
      if (state.gender) doRebirth(state.gender);
      return;
    }
    if (state.token && state.character) { hideOverlay(); }
    else if (state.gender) incarnate();
  });
  $("#newTextHint").addEventListener("click", () => scrollToBottom(true));

  // 上滑回看 → 暂停自动滚动提示
  const scroller = $("#scroller");
  scroller.addEventListener("scroll", () => {
    if (isNearBottom()) hideNewTextHint();
  }, { passive: true });

  // 视觉视口：软键盘弹出时保持输入条可见
  if (window.visualViewport) {
    const vv = window.visualViewport;
    const onVV = () => {
      document.documentElement.style.setProperty("--vvh", `${vv.height}px`);
      document.body.classList.toggle("keyboard-open", vv.height < window.innerHeight - 120);
      if (document.body.classList.contains("keyboard-open")) scrollToBottom(false);
    };
    vv.addEventListener("resize", onVV);
    vv.addEventListener("scroll", onVV);
    onVV();
  }

  window.addEventListener("online", () => { state.online = true; appendText("……"); });
  window.addEventListener("offline", () => { state.online = false; appendText(t().offline); });

  // 长按人物名 → 人物卡
  bindLongPress($("#scene"));

  // 键盘：Enter 发送由 form 处理；手机不自动聚焦，避免键盘遮挡
}

function bindLongPress(el) {
  if (!el) return;
  let timer = null;
  el.addEventListener("pointerdown", (e) => {
    const target = e.target.closest("[data-name]");
    if (!target) return;
    timer = setTimeout(() => showPopover(target.dataset.name, e.clientX, e.clientY), 420);
  });
  ["pointerup", "pointercancel", "pointermove"].forEach((ev) =>
    el.addEventListener(ev, () => { if (timer) { clearTimeout(timer); timer = null; } })
  );
}

function showPopover(name, x, y) {
  const pop = $("#popover");
  pop.textContent = `${name}（人物卡：P0 占位，后续接 /v1/books/relations）`;
  pop.style.left = `${Math.min(x, window.innerWidth - 260)}px`;
  pop.style.top = `${Math.max(60, y - 10)}px`;
  pop.hidden = false;
  setTimeout(() => { pop.hidden = true; }, 2400);
}

// ---------------------------------------------------------------------------
// 离线骨架
// ---------------------------------------------------------------------------

function renderOfflineSkeleton() {
  const en = state.lang === "en";
  appendBlocks([{
    kind: "daily",
    body: [
      { text: en ? "Wind comes across the fields. You hear a distant rooster and someone's footsteps." : "风从原上过来。你听见远处的鸡鸣，和一个人的脚步。", style: "body" },
    ],
    system: [t().offline],
  }]);
  setChips([{ label: en ? "Look" : "看", command: "看" }, { label: en ? "Wait" : "等", command: "等" }]);
}

function offlineBirthText() {
  if (state.lang === "en") return "You are born into an ordinary registered household. Rain falls outside; your mother holds you. The days ahead are yours to walk.";
  return "你出生在一个普通的编户之家。屋外有雨，母亲把你抱在怀里。此后的日子，要你自己走。";
}

function demoBook(book) {
  const en = state.lang === "en";
  if (book === "family") {
    return { members: en ? [
      { name: "Father", relation: "head of household", desc: "Sparse of speech, hands calloused." },
      { name: "Mother", relation: "weaving", desc: "Always by the stove." },
      { name: "You", relation: "eldest child", desc: "Still young." },
    ] : [
      { name: "父", relation: "家中主事", desc: "寡言，手上有茧。" },
      { name: "母", relation: "纺绩", desc: "总在灶边。" },
      { name: "你", relation: "长子/长女", desc: "尚幼。" },
    ]};
  }
  if (book === "relations") return { relations: [] };
  if (book === "chronicle") return { entries: [] };
  if (book === "memory") return { memories: [] };
  return {};
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// ---------------------------------------------------------------------------
// Service Worker
// ---------------------------------------------------------------------------

function showAppUpdateBar(serverVersion) {
  if (document.getElementById("appUpdateBar")) return;
  localStorage.setItem("renjian.updateSeen", String(serverVersion));
  const bar = document.createElement("div");
  bar.id = "appUpdateBar";
  bar.className = "app-update-bar";
  const en = state.lang === "en";
  bar.innerHTML = `<span>${en ? "A new version is ready: v" + escapeHtml(serverVersion) : "新版本已就绪：v" + escapeHtml(serverVersion)}</span><button class="btn primary" id="appUpdateApply">${en ? "Refresh" : "刷新"}</button>`;
  document.body.appendChild(bar);
  $("#appUpdateApply")?.addEventListener("click", async () => {
    try {
      if (navigator.serviceWorker) {
        const regs = await navigator.serviceWorker.getRegistrations();
        await Promise.all(regs.map((r) => r.update().catch(() => null)));
        for (const r of regs) if (r.waiting) r.waiting.postMessage({ type: "SKIP_WAITING" });
      }
    } catch { /* ignore */ }
    location.reload();
  });
}

function compareVersions(a, b) {
  const pa = String(a).split(".").map((n) => parseInt(n, 10) || 0);
  const pb = String(b).split(".").map((n) => parseInt(n, 10) || 0);
  const len = Math.max(pa.length, pb.length);
  for (let i = 0; i < len; i++) {
    const x = pa[i] || 0;
    const y = pb[i] || 0;
    if (x > y) return 1;
    if (x < y) return -1;
  }
  return 0;
}

async function checkAppVersion() {
  try {
    const base = apiBase() || "";
    const resp = await fetch(base + "/healthz", { cache: "no-store" });
    if (!resp.ok) return;
    const data = await resp.json();
    const server = data.version ? String(data.version) : "";
    if (!server) return;
    // 仅当服务端版本「严格更新」时提示；已提示过/已忽略的版本不再重复弹。
    if (compareVersions(server, APP_VERSION) <= 0) return;
    if (localStorage.getItem("renjian.updateSeen") === server) return;
    showAppUpdateBar(server);
  } catch { /* 离线/旧浏览器不纠缠 */ }
}

function registerSW() {
  if (!("serviceWorker" in navigator)) return;
  if (location.protocol === "file:") return;
  // 新壳激活后自动刷新一次，避免玩家继续跑旧 app.js。
  if (!window.__swReloaded) {
    navigator.serviceWorker.addEventListener("controllerchange", () => {
      if (window.__swReloaded) return;
      window.__swReloaded = true;
      location.reload();
    });
  }
  navigator.serviceWorker.register("sw.js", { updateViaCache: "none" })
    .then((reg) => {
      try { reg.update(); } catch { /* ignore */ }
      // 已有等待中的新 worker，立即接管。
      if (reg.waiting) reg.waiting.postMessage({ type: "SKIP_WAITING" });
      reg.addEventListener("updatefound", () => {
        const nw = reg.installing;
        if (nw) nw.addEventListener("statechange", () => {
          if (nw.state === "installed" && navigator.serviceWorker.controller) {
            try { nw.postMessage({ type: "SKIP_WAITING" }); } catch { /* ignore */ }
          }
        });
      });
    })
    .catch(() => { /* 微信 WebView 不支持时静默降级 */ });
}


// ---------------------------------------------------------------------------
// 程序化环境层：金尘/墨雾/微光粒子，Canvas 2D，无外部依赖
// ---------------------------------------------------------------------------
function startAmbientCanvas() {
  const canvas = $("#ambientCanvas");
  if (!canvas || window.__ambientStarted) return;
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  window.__ambientStarted = true;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  let w = 0, h = 0, dpr = 1;
  const particles = [];
  const reset = () => {
    dpr = Math.min(2, window.devicePixelRatio || 1);
    w = window.innerWidth; h = window.innerHeight;
    canvas.width = Math.floor(w * dpr); canvas.height = Math.floor(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  reset();
  for (let i = 0; i < 42; i++) {
    particles.push({
      x: Math.random() * w, y: Math.random() * h,
      r: 0.6 + Math.random() * 1.8,
      vx: (Math.random() - 0.5) * 0.12,
      vy: -0.05 - Math.random() * 0.16,
      a: 0.08 + Math.random() * 0.25,
      phase: Math.random() * Math.PI * 2,
      warm: Math.random() < 0.72,
    });
  }
  let last = 0;
  const frame = (now) => {
    requestAnimationFrame(frame);
    if (document.hidden || now - last < 33) return;
    last = now;
    ctx.clearRect(0, 0, w, h);
    const t = now / 1000;
    for (const p of particles) {
      p.x += p.vx + Math.sin(t * 0.35 + p.phase) * 0.05;
      p.y += p.vy;
      if (p.y < -8) { p.y = h + 8; p.x = Math.random() * w; }
      if (p.x < -8) p.x = w + 8;
      if (p.x > w + 8) p.x = -8;
      const alpha = p.a * (0.65 + 0.35 * Math.sin(t * 0.8 + p.phase));
      ctx.beginPath();
      ctx.fillStyle = p.warm ? `rgba(177,139,80,${alpha})` : `rgba(157,58,44,${alpha * 0.65})`;
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fill();
    }
    // 底部极淡墨雾，增加纵深，不遮挡正文
    const g = ctx.createLinearGradient(0, h * 0.62, 0, h);
    g.addColorStop(0, "rgba(245,241,232,0)");
    g.addColorStop(1, "rgba(245,241,232,.16)");
    ctx.fillStyle = g;
    ctx.fillRect(0, h * 0.62, w, h * 0.38);
  };
  window.addEventListener("resize", reset, { passive: true });
  requestAnimationFrame(frame);
}

document.addEventListener("DOMContentLoaded", () => { bindStageControls(); bindStageHud(); void boot(); });
setTimeout(checkAppVersion, 2000);
setTimeout(startEchoCleaner, 800);
setTimeout(startAmbientCanvas, 300);
// 前端兜底：任何异常导致的 busy 卡死，60 秒后解锁输入，不让玩家永久卡住。
setInterval(() => {
  if (state.busy && state.busySince && Date.now() - state.busySince > 60000) {
    state.busy = false;
    state.busySince = 0;
    const live = document.querySelector(".provisional");
    if (live) live.remove();
    appendBlocks([{ body: [{ text: "（上一笔落笔太久，已解开输入。可以再说一次。）", style: "system" }], continue_hint: false }]);
  }
}, 10000);
// ---------------------------------------------------------------------------
// 自动翻译：当前语言之外的可见文本统一交给 /v1/translate，缓存由服务端负责
// ---------------------------------------------------------------------------
const TRANSLATE = {
  observer: null, timer: null, busy: false, cooldownUntil: 0,
  texts: [], attrs: [], done: new WeakSet(),
};

function autoTranslateEnabled() {
  try { return localStorage.getItem(STORAGE.autoTranslate) !== "0"; } catch { return true; }
}

function _needsTranslate(text) {
  if (!text || !text.trim()) return false;
  if (state.lang === "en") return /[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]/.test(text);
  return /[A-Za-z]{3,}/.test(text);
}

function _skipTranslateNode(node) {
  const el = node.parentElement;
  if (!el) return true;
  return !!el.closest("script,style,noscript,textarea,input,select,code,pre,.no-translate,[contenteditable=true],[data-no-translate]");
}

function _restoreTranslations() {
  for (const x of TRANSLATE.texts) { try { x.node.nodeValue = x.original; } catch {} }
  for (const x of TRANSLATE.attrs) { try { x.el.setAttribute(x.name, x.original); } catch {} }
  TRANSLATE.texts = []; TRANSLATE.attrs = []; TRANSLATE.done = new WeakSet();
}

async function _runAutoTranslate() {
  if (!autoTranslateEnabled() || TRANSLATE.busy || Date.now() < TRANSLATE.cooldownUntil) return;
  const items = [];
  const seen = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = walker.nextNode()) && items.length < 24) {
    if (TRANSLATE.done.has(n) || _skipTranslateNode(n) || !_needsTranslate(n.nodeValue)) continue;
    const t = n.nodeValue.trim();
    if (!t || seen.has(t)) continue;
    seen.add(t); items.push({ kind: "text", node: n, text: t });
  }
  for (const el of document.querySelectorAll("[placeholder],[title],[aria-label]")) {
    if (items.length >= 24) break;
    for (const name of ["placeholder", "title", "aria-label"]) {
      const v = el.getAttribute(name);
      if (v && _needsTranslate(v) && !seen.has(v.trim())) {
        seen.add(v.trim()); items.push({ kind: "attr", el, name, text: v.trim() });
      }
    }
  }
  if (!items.length) return;
  TRANSLATE.busy = true;
  try {
    const r = await api("/v1/translate", { method: "POST", body: JSON.stringify({ texts: items.map((x) => x.text), target: state.lang }) });
    const out = (r && r.texts) || [];
    items.forEach((item, i) => {
      const translated = out[i];
      if (!translated || translated === item.text) return;
      if (item.kind === "text") {
        TRANSLATE.texts.push({ node: item.node, original: item.node.nodeValue });
        item.node.nodeValue = translated;
        TRANSLATE.done.add(item.node);
      } else {
        TRANSLATE.attrs.push({ el: item.el, name: item.name, original: item.text });
        item.el.setAttribute(item.name, translated);
      }
    });
  } catch {
    TRANSLATE.cooldownUntil = Date.now() + 8000;
  } finally {
    TRANSLATE.busy = false;
  }
  if (items.length >= 24) setTimeout(() => _runAutoTranslate(), 100);
}

function _scheduleAutoTranslate() {
  if (!autoTranslateEnabled()) return;
  clearTimeout(TRANSLATE.timer);
  TRANSLATE.timer = setTimeout(() => _runAutoTranslate(), 320);
}

function resetAutoTranslate() {
  if (TRANSLATE.observer) { TRANSLATE.observer.disconnect(); TRANSLATE.observer = null; }
  _restoreTranslations();
  if (!autoTranslateEnabled() || !document.body) return;
  TRANSLATE.observer = new MutationObserver(() => _scheduleAutoTranslate());
  TRANSLATE.observer.observe(document.body, { childList: true, subtree: true, characterData: true });
  _scheduleAutoTranslate();
}
