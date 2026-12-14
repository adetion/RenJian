/* 人间·宝藏 · 网页版电子书 */
(function () {
  "use strict";

  const BOOK = window.RJ_BOOK;
  if (!BOOK) return;

  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));
  const esc = (s) => String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  const pad = (n) => String(n).padStart(3, "0");
  const lsGet = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const lsSet = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };

  const pages = BOOK.pages.slice();
  const pageById = new Map(pages.map((p) => [p.id, p]));
  const pagePos = new Map(pages.map((p, i) => [p.id, i]));
  const maps = BOOK.maps.slice();
  const mapById = new Map(maps.map((m) => [m.id, m]));
  const questionById = new Map(BOOK.questions.map((q) => [q.id, q]));
  const questionByPage = new Map();
  BOOK.questions.forEach((q) => q.points.forEach((pid) => questionByPage.set(pid, q)));

  const pageMap = new Map();
  pages.forEach((p) => {
    const mid = (p.id.match(/^M(\d{2})/) || [])[1];
    if (mid) pageMap.set(p.id, mapById.get("M" + mid));
  });

  const state = {
    view: "cover",
    pageId: null,
    sidebarOpen: false,
    searchOpen: false,
    theme: lsGet("rj_theme") || "paper",
    code: lsGet("rj_code") || "",
  };

  function ensureCode() {
    if (!state.code) {
      const n = Math.floor(100000 + Math.random() * 900000);
      state.code = BOOK.meta.codePrefix + "-" + n;
      lsSet("rj_code", state.code);
    }
    return state.code;
  }

  function setTheme(theme) {
    state.theme = theme;
    document.documentElement.dataset.theme = theme;
    lsSet("rj_theme", theme);
    const btn = $("#themeBtn");
    if (btn) {
      btn.textContent = theme === "ink" ? "日读" : "夜读";
      btn.setAttribute("aria-label", theme === "ink" ? "切换到日读模式" : "切换到夜读模式");
    }
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "ink" ? "#1f1d1a" : "#f4ecd8");
  }

  function navigate(path) {
    const target = "#/" + String(path).replace(/^#?\/?/, "");
    if (location.hash === target) render();
    else location.hash = target;
  }

  function parseRoute() {
    const raw = decodeURIComponent(location.hash.replace(/^#\/?/, "")).trim();
    if (!raw) return { view: "cover" };
    const parts = raw.split("/").filter(Boolean);
    const a = parts[0] || "";
    const b = parts[1] || "";
    if (a === "page" && pageById.has(b)) return { view: "page", id: b };
    if (/^p\d{3}$/i.test(a)) {
      const pid = a.toUpperCase();
      if (pageById.has(pid)) return { view: "page", id: pid };
    }
    if (a === "map" && mapById.has(b)) return { view: "map", id: b };
    if (a === "question" && questionById.has(b)) return { view: "question", id: b };
    if (a === "q" && questionById.has("问" + b.replace(/^q/i, ""))) return { view: "question", id: "问" + b.replace(/^q/i, "") };
    if (a === "toc") return { view: "toc" };
    if (a === "colophon") return { view: "colophon" };
    if (a === "guide") return { view: "guide" };
    if (a === "cover") return { view: "cover" };
    return { view: "cover" };
  }

  function pageNeighbors(pageId) {
    const i = pagePos.get(pageId);
    return {
      prev: i > 0 ? pages[i - 1] : null,
      next: i < pages.length - 1 ? pages[i + 1] : null,
    };
  }

  function pageLabel(pageId) {
    const i = pagePos.get(pageId);
    return "P" + pad(i + 41);
  }

  function updateChrome(route) {
    const isPage = route.view === "page";
    const idx = isPage ? pagePos.get(route.id) : -1;
    const pct = isPage ? Math.round(((idx + 1) / pages.length) * 100) : 0;
    $("#progressBar").style.width = pct + "%";
    $("#meterFill").style.width = pct + "%";
    $("#pageIndicator").textContent = isPage ? pageLabel(route.id) + " / " + pages.length : "—";
    $("#prevBtn").disabled = false;
    $("#nextBtn").disabled = false;
    if (isPage) {
      const nb = pageNeighbors(route.id);
      $("#prevBtn").textContent = nb.prev ? "← 上一页" : "← 目录";
      $("#nextBtn").textContent = nb.next ? "下一页 →" : "回到目录 →";
    } else {
      $("#prevBtn").textContent = "← 封面";
      $("#nextBtn").textContent = "开始阅读 →";
    }
    $$("#toc a").forEach((a) => {
      const href = a.getAttribute("href") || "";
      const active = (route.view === "page" && href === "#/page/" + route.id) ||
        (route.view === "map" && href === "#/map/" + route.id) ||
        (route.view === "question" && href === "#/question/" + route.id) ||
        (route.view === "toc" && href === "#/toc") ||
        (route.view === "guide" && href === "#/guide") ||
        (route.view === "colophon" && href === "#/colophon") ||
        (route.view === "cover" && href === "#/cover");
      a.classList.toggle("active", !!active);
    });
  }

  function render() {
    const route = parseRoute();
    state.view = route.view;
    state.pageId = route.id || null;
    closeSidebar();
    closeSearch(false);
    const view = $("#view");
    view.innerHTML = "";
    const el = document.createElement("div");
    el.className = "page-enter";
    if (route.view === "cover") el.innerHTML = renderCover();
    else if (route.view === "guide") el.innerHTML = renderGuide();
    else if (route.view === "colophon") el.innerHTML = renderColophon();
    else if (route.view === "toc") el.innerHTML = renderToc();
    else if (route.view === "map") el.innerHTML = renderMap(route.id);
    else if (route.view === "question") el.innerHTML = renderQuestion(route.id);
    else if (route.view === "page") el.innerHTML = renderPage(route.id);
    view.appendChild(el);
    updateChrome(route);
    document.title = titleFor(route);
    if (route.view === "page") lsSet("rj_last_page", route.id);
    window.scrollTo({ top: 0, behavior: "auto" });
    const main = $("#main");
    if (main) main.focus({ preventScroll: true });
    bindViewEvents();
  }

  function titleFor(route) {
    if (route.view === "page") {
      const p = pageById.get(route.id);
      return (p ? p.title + " · " : "") + "人间·宝藏";
    }
    if (route.view === "map") {
      const m = mapById.get(route.id);
      return (m ? m.name + " · " : "") + "人间·宝藏";
    }
    if (route.view === "colophon") return "藏书编号 · 人间·宝藏";
    if (route.view === "question") {
      const q = questionById.get(route.id);
      return (q ? q.phase + " · " : "") + "人间·宝藏";
    }
    return "人间·宝藏 · 第一赛季";
  }

  /* ---------------- cover ---------------- */
  function renderCover() {
    const code = ensureCode();
    return `
      <section class="cover">
        <div class="cover-main">
          <div class="cover-seal" aria-hidden="true">藏</div>
          <h1 class="cover-title"><span>人间</span><span>宝藏</span></h1>
          <div class="cover-sub">${esc(BOOK.meta.subtitle)}</div>
          <p class="cover-lede">这不是攻略。它只指给你一些被忘记的名字、一些没被写下来的话、一些还没被认领的旧物。找到它们，或者错过它们。人间都记得。</p>
          <div class="cover-actions">
            <a class="btn btn-red" href="#/page/P041">开始阅读</a>
            <a class="btn" href="#/toc">全书目录</a>
            <button class="btn" type="button" data-open-search>检索</button>
          </div>
          <div class="rule"></div>
          <div class="small muted">第一赛季 · 西周元年 · 100 个藏宝点 · 21 幅图 · 7 问</div>
        </div>
        <aside class="cover-side">
          <div class="cover-vertical">人间·宝藏 · 第一赛季</div>
          <div>
            <div class="code-card">
              <div class="code-label">试读藏书编号</div>
              <div class="code-value" id="coverCode">${esc(code)}</div>
              <div class="code-note">网页版试读编号，保存在本机；不等同实体藏书编号。无付费、无登录墙。<br><a href="#/colophon" style="border-bottom:1px solid var(--line-strong)">查看藏书编号页 →</a></div>
            </div>
            <div class="cover-meta">
              免费 · 非卖品 · 不进入商业发行<br>
              AI 辅助 · 人工校订<br>
              所有地点为虚构里邑；不写真实墓葬/文物/盗掘。
            </div>
          </div>
        </aside>
      </section>`;
  }

  /* ---------------- guide ---------------- */
  function renderGuide() {
    const code = ensureCode();
    return `
      <article class="sheet">
        <div class="kicker">凡例 · 使用说明</div>
        <h1 style="font-size:clamp(30px,5vw,44px);letter-spacing:.12em;margin:10px 0 6px;">这本书不是攻略</h1>
        <p class="muted" style="margin-top:0;">它是一张被写成书的藏宝图；指给你的不是坐标，是一个名字、一段没写下来的话、一个还没被认领的旧物。</p>
        <div class="guide-grid">
          <div class="guide-card"><h3>一 · 只给线索</h3><p>公开版只印藏宝点名、页码和半句话；不印内部触发条件、坐标、答案。触发与验证在游戏服务端。</p></div>
          <div class="guide-card"><h3>二 · 不是钥匙</h3><p>每一个藏宝点在游戏内都至少有一条替代路径；书只是加速器/伴侣，不是唯一入口。</p></div>
          <div class="guide-card"><h3>三 · 免费非卖</h3><p>本书免费、非商业、非卖品；无付费入口、无订阅、无解锁、无抽奖、无藏书编号交易。</p></div>
          <div class="guide-card"><h3>四 · AI 标识</h3><p>部分文本由 AI 辅助生成，经人工史学与文学校订；每页页脚标注“AI 辅助·人工校订”。</p></div>
          <div class="guide-card"><h3>五 · 历史边界</h3><p>真实史料只用公版并标来源；真实人物只作背景；不写真实墓葬、未公开文物、盗掘、真实藏宝坐标。</p></div>
          <div class="guide-card"><h3>六 · 红区</h3><p>清与民国的部分页只写民生与家庭，不做政治评价；以史实骨架和承受者视角为准。</p></div>
        </div>
        <div class="quote">“宝藏不是金银，是一个被忘记的名字。”</div>
        <div class="notice">
          <strong>试读藏书编号：</strong><span id="guideCode" style="font-family:ui-monospace,Menlo,monospace;color:var(--ink)">${esc(code)}</span>
          <button class="text-btn" type="button" data-copy-code>复制编号</button><br>
          网页版编号保存在本机浏览器；不等同实体藏书编号；不关联账号、不收集个人信息。
        </div>
        <p class="small muted">怎么读：从目录进入 <a href="#/toc" style="border-bottom:1px solid var(--line-strong)">全书目录</a>，或从 <a href="#/page/P041" style="border-bottom:1px solid var(--line-strong)">第一页</a> 开始；按 ← → 翻页；按 / 检索；按 Esc 关闭。</p>
      </article>`;
  }

  /* ---------------- toc ---------------- */
  function renderToc() {
    const mapCards = maps.map((m) => `
      <a class="map-card" href="#/map/${m.id}">
        <div class="m-id">${m.id}</div>
        <div class="m-name">${esc(m.name)}</div>
        <div class="m-desc">${esc(m.map)} · ${m.points.length} 藏</div>
      </a>`).join("");

    const qLinks = BOOK.questions.map((q) => `
      <a href="#/question/${q.id}"><span>${esc(q.id)}</span>${esc(q.phase)} · ${esc(q.question)}</a>`).join("");

    const mapSections = maps.map((m) => {
      const rows = m.points.map((pid) => {
        const p = pageById.get(pid);
        return `<a href="#/page/${pid}"><span class="pl-id">${pageLabel(pid)}</span><span class="pl-title">${esc(p ? p.title : pid)}</span></a>`;
      }).join("");
      return `<details><summary><span>${esc(m.name)} · ${esc(m.map)}</span><span>${m.points.length}</span></summary>${rows}</details>`;
    }).join("");

    const qRows = BOOK.questions.map((q) => q.points.map((pid) => {
      const p = pageById.get(pid);
      return `<a href="#/page/${pid}"><span class="pl-id">${pageLabel(pid)}</span><span class="pl-title">${esc(p ? p.title : pid)}</span></a>`;
    }).join("")).join("");

    const crossRows = pages.filter((p) => p.id === "P139" || p.id === "P140").map((p) => `
      <a href="#/page/${p.id}"><span class="pl-id">${pageLabel(p.id)}</span><span class="pl-title">${esc(p.title)}</span></a>`).join("");

    return `
      <section class="toc-page">
        <div class="kicker">全书目录 · 第一赛季</div>
        <h1>人间·宝藏</h1>
        <div class="toc-summary">21 幅分朝图 · 残卷七问 · 100 个藏宝点 · 免费网页试读版</div>

        <div class="toc-block">
          <h2>卷首 <small>FRONT</small></h2>
          <div class="toc-links">
            <a href="#/cover"><span>封面</span><span>—</span></a>
            <a href="#/guide"><span>凡例 · 使用说明</span><span>—</span></a>
            <a href="#/toc"><span>全书目录</span><span>—</span></a>
            <a href="#/page/P041"><span>从第一页开始</span><span>P041</span></a>
          </div>
        </div>

        <div class="toc-block">
          <h2>二十一朝图 <small>21 MAPS</small></h2>
          <div class="map-grid">${mapCards}</div>
        </div>

        <div class="toc-block">
          <h2>残卷七问 <small>7 QUESTIONS</small></h2>
          <div class="q-list">${qLinks}</div>
        </div>

        <div class="toc-block">
          <h2>一百个藏宝点 <small>100 TREASURES</small></h2>
          <div class="page-list">
            ${mapSections}
            <details><summary><span>残卷七问 · 14 点</span><span>14</span></summary>${qRows}</details>
            <details><summary><span>跨赛季 · 2 点</span><span>2</span></summary>${crossRows}</details>
          </div>
        </div>

        <div class="toc-block">
          <h2>版权与说明 <small>COLOPHON</small></h2>
          <div class="toc-links">
            <a href="#/colophon"><span>藏书编号页 / AI 标识 / 页脚规范</span><span>版权</span></a>
            <a href="#/guide"><span>藏书编号说明</span><span>凡例</span></a>
          </div>
        </div>
      </section>`;
  }

  /* ---------------- colophon ---------------- */
  function renderColophon() {
    const code = ensureCode();
    return `
      <article class="sheet colophon">
        <div class="kicker">版权页 · 藏书编号</div>
        <h1 style="font-size:clamp(30px,5vw,44px);letter-spacing:.14em;margin:10px 0 4px;">人间·宝藏</h1>
        <div class="small muted" style="letter-spacing:.16em;margin-bottom:24px;">THE TREASURE OF RENJIAN · 第一赛季 · 西周元年</div>
        <div class="colophon-code">${esc(code)}</div>
        <div class="small muted" style="margin:8px 0 24px;">网页版试读藏书编号；保存在本机；不等同实体藏书编号。</div>
        <div class="quote">“这本书不是攻略。它只指给你一些被忘记的名字、一些没被写下来的话、一些还没被认领的旧物。找到它们，或者错过它们。人间都记得。”</div>
        <div class="colophon-meta">
          <div><span>内容</span>人间史馆编辑部</div>
          <div><span>史学审校</span>人间史学顾问组</div>
          <div><span>AI 标识</span>部分文本由 AI 辅助生成，经人工史学与文学校订；页脚标注“AI 辅助·人工校订”。</div>
          <div><span>版本</span>${esc(BOOK.meta.version)}</div>
          <div><span>性质</span>${esc(BOOK.meta.license)}</div>
          <div><span>页脚</span>《人间·宝藏》·第一赛季·041｜非卖品｜AI 辅助·人工校订</div>
          <div><span>边界</span>虚构里邑；不写真实墓葬/未公开文物/盗掘/真实藏宝坐标；真实史料只用公版并标来源。</div>
        </div>
        <p class="small muted" style="margin-top:24px;">免费 · 无付费入口 · 无登录墙 · 不收集个人信息。返回 <a href="#/toc" style="border-bottom:1px solid var(--line-strong)">全书目录</a> 或 <a href="#/page/P041" style="border-bottom:1px solid var(--line-strong)">从第一页开始</a>。</p>
      </article>`;
  }

  /* ---------------- map ---------------- */
  function renderMap(mapId) {
    const m = mapById.get(mapId);
    if (!m) return renderToc();
    const locs = m.locations.split("、").filter(Boolean);
    const positions = [
      { x: 28, y: 32 }, { x: 70, y: 27 }, { x: 36, y: 70 }, { x: 72, y: 68 }
    ];
    const dots = m.points.map((pid, i) => {
      const p = pageById.get(pid);
      const pos = positions[i % positions.length];
      return `<a class="map-dot" href="#/page/${pid}" style="left:${pos.x}%;top:${pos.y}%" aria-label="${esc(p ? p.title : pid)}"><span>${pageLabel(pid)}</span></a>`;
    }).join("");
    const labels = locs.slice(0, 4).map((loc, i) => {
      const pos = positions[i % positions.length];
      return `<span class="map-label" style="left:${pos.x + 2}%;top:${pos.y + 7}%">${esc(loc)}</span>`;
    }).join("");
    const cards = m.points.map((pid) => {
      const p = pageById.get(pid);
      return `<a class="point-card" href="#/page/${pid}">
        <div class="p-top"><span>${pageLabel(pid)}</span><span>${esc(p ? p.type : "")}</span></div>
        <h3>${esc(p ? p.title : pid)}</h3>
        <p>${esc(p ? p.clue : "")}</p>
        <span class="p-link">翻到这页 →</span>
      </a>`;
    }).join("");
    return `
      <section class="map-view">
        <a class="back-link" href="#/toc">← 全书目录</a>
        <div class="map-head">
          <div>
            <div class="kicker">${m.id} · ${esc(m.name)}</div>
            <h1>${esc(m.map)}</h1>
          </div>
          <div class="map-sub">${esc(m.locations)}</div>
        </div>
        <div class="ink-map" role="img" aria-label="${esc(m.name)}虚构里邑图">
          <div class="map-compass">北 · 虚构里邑</div>
          <div class="map-label" style="left:50%;top:8%;transform:translate(-50%,0);font-family:var(--sans);font-size:9px;letter-spacing:.2em;color:var(--faint)">${esc(m.name)}</div>
          ${dots}${labels}
        </div>
        <div class="map-legend"><span><i class="legend-dot"></i>朱点 = 藏宝点</span><span>图只标方位，不标坐标</span><span>点开朱点读那一页</span></div>
        <div class="point-grid">${cards}</div>
      </section>`;
  }

  /* ---------------- question ---------------- */
  function renderQuestion(qid) {
    const q = questionById.get(qid);
    if (!q) return renderToc();
    const says = q.says.split("/").map((s) => s.trim()).filter(Boolean);
    const cards = q.points.map((pid) => {
      const p = pageById.get(pid);
      return `<a class="point-card" href="#/page/${pid}">
        <div class="p-top"><span>${pageLabel(pid)}</span><span>${esc(p ? p.type : "")}</span></div>
        <h3>${esc(p ? p.title : pid)}</h3>
        <p>${esc(p ? p.clue : "")}</p>
        <span class="p-link">翻到这页 →</span>
      </a>`;
    }).join("");
    return `
      <section class="question-view">
        <a class="back-link" href="#/toc">← 全书目录</a>
        <div class="q-head">
          <div class="q-phase">残卷七问 · ${esc(q.id)} · ${esc(q.phase)}</div>
          <h1>${esc(q.question)}</h1>
          <div class="q-note">书里只给两说，不给答案；两说都可能错，也可能都对。</div>
        </div>
        <div class="q-says">
          ${says.map((s, i) => `<div class="q-say"><span class="say-label">${i === 0 ? "一说" : "另一说"}</span>${esc(s)}</div>`).join("")}
        </div>
        <div class="rule" style="margin-left:auto;margin-right:auto"></div>
        <div class="point-grid">${cards}</div>
      </section>`;
  }

  /* ---------------- page ---------------- */
  function renderPage(pid) {
    const p = pageById.get(pid);
    if (!p) return renderToc();
    const idx = pagePos.get(pid);
    const prev = idx > 0 ? pages[idx - 1] : null;
    const next = idx < pages.length - 1 ? pages[idx + 1] : null;
    const map = pageMap.get(pid);
    const q = questionByPage.get(pid);
    const parent = map ? `<a class="back-link" href="#/map/${map.id}">← ${esc(map.name)} · ${esc(map.map)}</a>` :
      (q ? `<a class="back-link" href="#/question/${q.id}">← 残卷七问 · ${esc(q.phase)}</a>` : `<a class="back-link" href="#/toc">← 全书目录</a>`);
    return `
      <section class="page-view">
        ${parent}
        <article class="sheet">
          <div class="page-head">
            <span class="ph-id">P${pad(idx + 41)}</span>
            <span class="ph-season">第一赛季 · 西周元年</span>
          </div>
          <h1>${esc(p.title)}</h1>
          <div class="page-meta">${esc(p.module)} · ${esc(p.type)} · 第 ${idx + 1} / ${pages.length} 页</div>
          <p class="page-body">${esc(p.body)}</p>
          <div class="clue-box">
            <span class="clue-label">线索</span>
            <div class="clue-text">${esc(p.clue)}</div>
          </div>
          <div class="page-lines">
            <div class="page-line"><span class="k">可查</span><span class="v">${esc(p.alt)}</span></div>
            <div class="page-line"><span class="k">出处</span><span class="v">${esc(p.source)}</span></div>
            <div class="page-line"><span class="k">书页按</span><span class="v">${esc(p.rubric)}</span></div>
          </div>
          <p class="page-note">${esc(p.note)}</p>
          <div class="page-foot">
            <span>《人间·宝藏》· 第一赛季 · ${pad(idx + 41)}｜非卖品｜<span class="ai">AI 辅助·人工校订</span></span>
            <span>免费 · 无付费入口</span>
          </div>
        </article>
        <nav class="page-nav" aria-label="翻页">
          ${prev ? `<a href="#/page/${prev.id}">← ${esc(prev.title)}</a>` : `<a href="#/toc">← 全书目录</a>`}
          ${next ? `<a href="#/page/${next.id}">${esc(next.title)} →</a>` : `<a href="#/toc">回到目录 →</a>`}
        </nav>
      </section>`;
  }

  /* ---------------- sidebar ---------------- */
  function buildToc() {
    const nav = $("#toc");
    const front = `
      <div class="toc-section">
        <div class="toc-section-title">卷首</div>
        <a href="#/cover">封面</a>
        <a href="#/guide">凡例 · 使用说明</a>
        <a href="#/toc">全书目录</a>
        <a href="#/colophon">藏书编号 · 版权页</a>
      </div>`;
    const mapsHtml = maps.map((m) => `<a href="#/map/${m.id}">${m.id} · ${esc(m.name)} · ${esc(m.map)}</a>`).join("");
    const qs = BOOK.questions.map((q) => `<a href="#/question/${q.id}">${esc(q.id)} · ${esc(q.phase)}</a>`).join("");
    const pageGroups = maps.map((m) => {
      const rows = m.points.map((pid) => {
        const p = pageById.get(pid);
        return `<a href="#/page/${pid}">${pageLabel(pid)} · ${esc(p ? p.title : pid)}</a>`;
      }).join("");
      return `<details><summary><span>${esc(m.name)} · ${esc(m.map)}</span><span>${m.points.length}</span></summary>${rows}</details>`;
    }).join("");
    const qRows = BOOK.questions.map((q) => q.points.map((pid) => {
      const p = pageById.get(pid);
      return `<a href="#/page/${pid}">${pageLabel(pid)} · ${esc(p ? p.title : pid)}</a>`;
    }).join("")).join("");
    nav.innerHTML = front + `
      <div class="toc-section"><div class="toc-section-title">二十一朝图</div>${mapsHtml}</div>
      <div class="toc-section"><div class="toc-section-title">残卷七问</div>${qs}</div>
      <div class="toc-section"><div class="toc-section-title">一百个藏宝点</div>${pageGroups}
        <details><summary><span>七问 · 14 点</span><span>14</span></summary>${qRows}</details>
        <a href="#/page/P139">P139 · 千年之约</a>
        <a href="#/page/P140">P140 · 1‰ 残留</a>
      </div>`;
  }

  function openSidebar() {
    state.sidebarOpen = true;
    $("#sidebar").classList.add("open");
    $("#scrim").hidden = false;
    $("#menuBtn").setAttribute("aria-expanded", "true");
    document.body.style.overflow = "hidden";
  }
  function closeSidebar() {
    state.sidebarOpen = false;
    const sb = $("#sidebar");
    if (sb) sb.classList.remove("open");
    const sc = $("#scrim");
    if (sc) sc.hidden = true;
    const mb = $("#menuBtn");
    if (mb) mb.setAttribute("aria-expanded", "false");
    if (!state.searchOpen) document.body.style.overflow = "";
  }

  /* ---------------- search ---------------- */
  function openSearch() {
    state.searchOpen = true;
    $("#searchModal").hidden = false;
    document.body.style.overflow = "hidden";
    const input = $("#searchInput");
    input.value = "";
    $("#searchResults").innerHTML = "";
    setTimeout(() => input.focus(), 30);
  }
  function closeSearch(restore = true) {
    state.searchOpen = false;
    const modal = $("#searchModal");
    if (modal) modal.hidden = true;
    if (!state.sidebarOpen) document.body.style.overflow = "";
    if (restore) {
      const btn = $("#searchBtn");
      if (btn) btn.focus({ preventScroll: true });
    }
  }
  function runSearch(q) {
    const term = q.trim().toLowerCase();
    const results = $("#searchResults");
    if (!term) { results.innerHTML = ""; return; }
    const hits = pages.filter((p) => {
      const hay = [p.title, p.module, p.type, p.body, p.clue, p.source, p.rubric].join(" ").toLowerCase();
      return hay.includes(term);
    }).slice(0, 30);
    const mapHits = maps.filter((m) => (m.name + m.map + m.locations).toLowerCase().includes(term)).slice(0, 5);
    let html = "";
    mapHits.forEach((m) => {
      html += `<a class="search-result" href="#/map/${m.id}" data-search-close><span class="sr-id">${m.id}</span><span class="sr-title">${esc(m.name)} · ${esc(m.map)}</span><span class="sr-meta">图</span></a>`;
    });
    hits.forEach((p) => {
      html += `<a class="search-result" href="#/page/${p.id}" data-search-close><span class="sr-id">${pageLabel(p.id)}</span><span class="sr-title">${esc(p.title)}</span><span class="sr-meta">${esc(p.module)} · ${esc(p.type)}</span></a>`;
    });
    results.innerHTML = html || `<div class="search-empty">没有找到。试试“井台”“田契”“上一赛季”“雪”。</div>`;
  }

  /* ---------------- toast ---------------- */
  let toastTimer = null;
  function toast(msg) {
    const el = $("#toast");
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, 2200);
  }

  function copyCode() {
    const code = ensureCode();
    const done = () => toast("藏书编号已复制：" + code);
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(code).then(done).catch(() => {
        window.prompt("复制藏书编号：", code);
      });
    } else {
      window.prompt("复制藏书编号：", code);
    }
  }

  /* ---------------- events ---------------- */
  function bindViewEvents() {
    // copy buttons / search buttons rendered in views
    $$("[data-copy-code]").forEach((b) => b.addEventListener("click", copyCode));
    $$("[data-open-search]").forEach((b) => b.addEventListener("click", openSearch));
  }

  function bindGlobal() {
    $("#menuBtn").addEventListener("click", () => state.sidebarOpen ? closeSidebar() : openSidebar());
    $("#scrim").addEventListener("click", closeSidebar);
    $("#searchBtn").addEventListener("click", openSearch);
    $("#closeSearchBtn").addEventListener("click", () => closeSearch());
    $("#searchModal").addEventListener("click", (e) => { if (e.target === $("#searchModal")) closeSearch(); });
    $("#searchInput").addEventListener("input", (e) => runSearch(e.target.value));
    $("#searchInput").addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeSearch();
      if (e.key === "Enter") {
        const first = $("#searchResults a");
        if (first) { first.click(); }
      }
    });
    $("#copyCodeBtn").addEventListener("click", copyCode);
    $("#themeBtn").addEventListener("click", () => setTheme(state.theme === "ink" ? "paper" : "ink"));
    $("#prevBtn").addEventListener("click", () => {
      if (state.view === "page") {
        const nb = pageNeighbors(state.pageId);
        navigate(nb.prev ? "page/" + nb.prev.id : "toc");
      } else {
        navigate("cover");
      }
    });
    $("#nextBtn").addEventListener("click", () => {
      if (state.view === "page") {
        const nb = pageNeighbors(state.pageId);
        navigate(nb.next ? "page/" + nb.next.id : "toc");
      } else {
        navigate("page/P041");
      }
    });
    // delegate search result close
    $("#searchResults").addEventListener("click", (e) => {
      const a = e.target.closest("a");
      if (a) closeSearch(false);
    });
    // sidebar links close on mobile
    $("#toc").addEventListener("click", (e) => {
      if (e.target.closest("a") && window.matchMedia("(max-width:900px)").matches) closeSidebar();
    });
    document.addEventListener("keydown", (e) => {
      const tag = (e.target && e.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === "/") { e.preventDefault(); openSearch(); return; }
      if (e.key === "Escape") { closeSearch(); closeSidebar(); return; }
      if (state.view === "page" && (e.key === "ArrowLeft" || e.key === "ArrowRight")) {
        const nb = pageNeighbors(state.pageId);
        if (e.key === "ArrowLeft") navigate(nb.prev ? "page/" + nb.prev.id : "toc");
        else navigate(nb.next ? "page/" + nb.next.id : "toc");
      }
    });
    window.addEventListener("hashchange", render);
  }

  function init() {
    setTheme(state.theme);
    ensureCode();
    buildToc();
    bindGlobal();
    $("#sidebarCode").textContent = "试读编号 · " + state.code;
    render();
    // keyboard hint in console only
    if (window.console) console.info("《人间·宝藏》网页版：← → 翻页，/ 检索，Esc 关闭。");
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
