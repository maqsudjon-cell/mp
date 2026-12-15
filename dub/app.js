/* Dubbing studio for the AIFU speaking project (maqsudjon.com/dub). Four options, each recorded by the group:
   1. Forrest Gump (film), 2. The Wild Robot (multfilm), 3. Kung Fu Panda (multfilm, five people),
   4. Rick and Morty (multserial, five people with Jamshid).
   Data: data.js, data-robot.js, data-panda.js, data-rick.js (window.DUB_PROJECTS), picked by ?p= or the last
   choice; a first visit opens the newest option.
   The chosen name is kept across options; an option without that person shows where they have lines.
   API: _dub/worker (Cloudflare). No build step. */
(() => {
  "use strict";
  const LS = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* private mode */ } },
  };
  const QS = new URLSearchParams(location.search);
  const ALL = window.DUB_PROJECTS || {};
  const ORDER = Object.keys(ALL).sort((a, b) => ALL[a].option - ALL[b].option);
  const PID = ALL[QS.get("p")] ? QS.get("p") : ALL[LS.get("dub.project")] ? LS.get("dub.project") : ORDER[ORDER.length - 1];
  LS.set("dub.project", PID);
  const D = ALL[PID];
  const PFX = D.prefix || ""; // takes of this project are stored as PFX + line id
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const isLocal = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
  const API = (isLocal && QS.get("api")) || D.api;
  const FAKE_MIC = isLocal && QS.has("fakemic");
  const V = D.version;
  const PRE = 3.0, TAIL = 1.2;

  /* ---------------------------------------------------------------- data */
  const LINES = [], BY_ID = {}, OWNER = {}, CAST_BY = {};
  D.cast.forEach((c) => { CAST_BY[c.name] = c; c.roles.forEach((r) => (OWNER[r] = c)); });
  D.scenes.forEach((sc, si) => sc.lines.forEach((l, li) => {
    l.scene = sc; l.si = si; l.li = li; l.s = l.spans[0].s; l.e = l.spans[l.spans.length - 1].e;
    LINES.push(l); BY_ID[l.id] = l;
  }));
  const personOf = (l) => OWNER[l.role];
  const linesOf = (name) => LINES.filter((l) => personOf(l).name === name);
  const nWords = (t) => t.split(/\s+/).filter((w) => /[A-Za-z]/.test(w)).length;
  const wordsOf = (ls) => ls.reduce((a, l) => a + nWords(l.text), 0);
  const modeLabel = (l) => {
    const on = l.spans.some((s) => !s.vo), vo = l.spans.some((s) => s.vo);
    return on && vo ? "ovoz ortda + ekranda" : on ? "ekranda" : "ovoz ortda";
  };
  const short = (t, n) => (t.length > n ? t.slice(0, n - 1).trimEnd() + "…" : t);
  const pad = (n) => String(n).padStart(2, "0");
  const fmtDur = (s) => Math.floor(s / 60) + ":" + pad(Math.round(s % 60));
  const fmtWhen = (ms) => { const d = new Date(ms); return `${d.getDate()}.${pad(d.getMonth() + 1)} ${pad(d.getHours())}:${pad(d.getMinutes())}`; };
  const median = (a) => { if (!a.length) return null; const b = a.slice().sort((x, y) => x - y); return b[b.length >> 1]; };
  const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);

  /* ---------------------------------------------------------------- state */
  const STORED = LS.get("dub.person"); // may be someone with no role in this option (Omina in options 1 and 2)
  const st = {
    person: CAST_BY[STORED] ? STORED : null,
    key: LS.get("dub.key") || "",
    tab: ["mine", "scenes", "script"].includes(LS.get("dub.tab")) ? LS.get("dub.tab") : "mine",
    takes: [], latest: {}, loaded: false,
  };
  const doneCount = (ls) => ls.filter((l) => st.latest[l.id]).length;

  /* ---------------------------------------------------------------- ui helpers */
  let toastT = 0;
  function toast(msg) {
    const t = $("#toast"); t.textContent = msg; t.classList.add("on");
    clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove("on"), 2600);
  }
  let modalClose = null;
  function openModal(html, onClose) {
    $("#sheet").innerHTML = html; $("#modal").hidden = false; modalClose = onClose || null;
  }
  function closeModal() {
    if ($("#modal").hidden) return;
    $("#modal").hidden = true; $("#sheet").innerHTML = "";
    const f = modalClose; modalClose = null; if (f) f();
  }
  $("#modal").addEventListener("click", (e) => { if (e.target.id === "modal") closeModal(); });

  /* ---------------------------------------------------------------- api */
  async function api(path, opts = {}) {
    const headers = Object.assign({}, opts.headers || {}, { "X-Dub-Key": st.key });
    let r;
    try { r = await fetch(API + path, Object.assign({}, opts, { headers })); }
    catch (e) { throw new Error("net"); }
    if (r.status === 401) { badKey(); throw new Error("code"); }
    if (!r.ok) throw new Error("http " + r.status);
    return r;
  }
  function badKey() {
    st.key = ""; LS.set("dub.key", null);
    askCode("Kod noto‘g‘ri yoki o‘zgargan. Qaytadan kiriting.");
  }
  let codeWait = [];
  function needCode() {
    if (st.key) return Promise.resolve();
    return new Promise((res, rej) => { codeWait.push([res, rej]); askCode(); });
  }
  function askCode(msg) {
    openModal(`
      <h2>Guruh kodi</h2>
      <p>Video va ovoz yozish faqat guruhimiz uchun. Kodni Maqsudjondan oling, bir marta kiritasiz.</p>
      <form id="codeForm" autocomplete="off">
        <input id="codeIn" name="code" autocapitalize="off" autocorrect="off" spellcheck="false" placeholder="kod" required>
        <button class="btn primary" type="submit">Kirish</button>
      </form>
      <p class="err" id="codeErr">${msg ? esc(msg) : ""}</p>`, () => {
      const w = codeWait; codeWait = [];
      if (!st.key) w.forEach(([, rej]) => rej(new Error("closed")));
    });
    const inp = $("#codeIn"); setTimeout(() => inp.focus(), 60);
    $("#codeForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const v = inp.value.trim().toLowerCase(); if (!v) return;
      $("#codeErr").textContent = "Tekshirilmoqda…"; $("#codeErr").className = "wait";
      try {
        const r = await fetch(API + "/api/check", { headers: { "X-Dub-Key": v } });
        if (r.status === 401) { $("#codeErr").className = "err"; $("#codeErr").textContent = "Kod noto‘g‘ri."; return; }
        if (!r.ok) throw new Error("http");
      } catch (err) { $("#codeErr").className = "err"; $("#codeErr").textContent = "Internet yo‘q yoki server javob bermadi. Yana urinib ko‘ring."; return; }
      st.key = v; LS.set("dub.key", v);
      const w = codeWait; codeWait = [];
      closeModal(); w.forEach(([res]) => res());
      toast("Kirdingiz ✓"); refreshTakes();
    });
  }

  async function refreshTakes() {
    if (!st.key) return;
    try {
      const r = await api("/api/takes");
      const j = await r.json();
      setTakes(j.takes || []);
    } catch (e) { if (e.message !== "code") toast("Holatni yuklab bo‘lmadi. Internetni tekshiring."); }
  }
  /* the line id of a take in this project, or null for the other project's takes ("R1.01" belongs to robot) */
  const localId = (line) => (PFX ? (line.startsWith(PFX) ? line.slice(PFX.length) : null) : /^[A-Z]\d/.test(line) ? null : line);
  function setTakes(list) {
    st.takes = list; st.latest = {};
    for (const t of list) {
      const id = localId(t.line); if (!id || !BY_ID[id]) continue;
      const c = st.latest[id]; if (!c || t.created > c.created) st.latest[id] = t;
    }
    st.loaded = true; render();
    if (S.open && S.mode === "studio" && !["rec", "play", "saving", "stopping"].includes(S.phase)) renderStage();
  }

  /* ---------------------------------------------------------------- views */
  const ICON = `<img src="${esc(D.icon)}?v=${V}" alt="" width="64" height="64">`;
  function projHTML() {
    if (ORDER.length < 2) return "";
    return `<div class="proj" role="group" aria-label="Variant">${ORDER.map((id) => { const p = ALL[id];
      return `<button type="button" class="${id === PID ? "on" : ""}" data-act="proj" data-arg="${esc(id)}" aria-pressed="${id === PID}">
        <img src="${esc(p.icon)}?v=${p.version}" alt="" width="26" height="26"><span><small>${p.option} · ${esc(p.kind)}</small><b>${esc(p.title)}</b></span></button>`;
    }).join("")}</div>`;
  }
  function progHTML(done, total, segs) {
    const bars = segs || `<i style="width:${(100 * done) / total}%"></i>`;
    return `<div class="prog"><div class="pt"><span>Tasdiqlangan gaplar</span><b>${done} / ${total}</b></div><div class="pbar">${bars}</div></div>`;
  }
  function codeBanner() {
    return st.key ? "" : `<div class="banner"><span>Video va ovoz yozish uchun guruh kodi kerak.</span><button class="btn small primary" data-act="code">Kodni kiritish</button></div>`;
  }
  function infoHTML() {
    return `
    <details><summary>Qanday ishlaydi?</summary><div class="in"><ol>
      <li>Ismingizni tanlang va guruh kodini kiriting (bir marta).</li>
      <li><b>Gaplarim</b>dan gapni bosing. Avval <b>Asl variant</b>ni ko‘ring: filmda shu joy qanday va qachon gapiriladi.</li>
      <li><b>Yozish</b>ni bosing. Video ovozsiz boshlanadi: 3, 2, 1, keyin matn yonib boradi. So‘zlar yonishi bilan birga gapiring.</li>
      <li><b>Videoda tinglash</b> bilan tekshiring. Yoqsa <b>Tasdiqlash</b>, yoqmasa <b>Qayta yozish</b>. Tasdiqlangan ovoz serverga saqlanadi.</li>
      <li><b>Sahnalar</b> bo‘limida butun sahnani hammamizning ovozimiz bilan ko‘rsa bo‘ladi.</li>
    </ol></div></details>
    <details><summary>Yaxshi ovoz uchun maslahatlar</summary><div class="in"><ul>
      <li>Jim xonada yozing: eshik va deraza yopiq, konditsioner o‘chiq.</li>
      <li>Telefonni og‘izdan 15–20 sm uzoqda ushlang. Har safar bir xil masofada.</li>
      <li>Quloqchin shart emas: yozish paytida video ovozsiz bo‘ladi.</li>
      <li><b>Ekranda</b> degan gaplarda qahramonning labiga qarab gapiring. <b>Ovoz ortda</b> gaplarda erkinroq bo‘lsa ham mayli.</li>
      <li>Filmdagidek hissiyot bilan gapiring. Kulgili joylarda jilmayib gapirsangiz, ovozda eshitiladi.</li>
      ${(D.tips || []).map((t) => `<li>${esc(t)}</li>`).join("")}
      <li>Ovoz yozish ishlamasa, sahifani Safari yoki Chrome’da oching. Telegram ichidagi brauzerda mikrofon ishlamasligi mumkin.</li>
    </ul></div></details>
    <details><summary>Oxirida qanday video chiqadi?</summary><div class="in"><ul>
      ${D.final.map((t) => `<li>${esc(t)}</li>`).join("")}
    </ul></div></details>`;
  }

  const COUNT = ["", "Bir", "Ikki", "Uch", "To‘rt", "Besh"];
  function absentHTML() {
    if (!STORED || CAST_BY[STORED]) return "";
    const has = ORDER.filter((id) => ALL[id].cast.some((c) => c.name === STORED));
    if (!has.length) return "";
    return `<div class="banner note"><span>${esc(STORED)}, bu variantda sizga hali rol yo‘q. Sizning gaplaringiz: ${has.map((id) =>
      `<button type="button" class="linkish" data-act="proj" data-arg="${esc(id)}">${esc(ALL[id].title)}</button>`).join(", ")}.</span></div>`;
  }

  function homeHTML() {
    const total = LINES.length;
    const segs = D.cast.map((c) => `<i style="--c:${c.color};width:${(100 * doneCount(linesOf(c.name))) / total}%"></i>`).join("");
    return `
    <section class="hero">
      ${ICON}
      <p class="kicker" style="margin-top:10px">Speaking · ${D.option}-variant · ${esc(D.kind)}</p>
      <h1>${esc(D.title)}</h1>
      <p class="ed">${esc(D.edition)}</p>
      <p class="lead">${esc(D.about)}</p>
      <p class="lead small">Dublyaj studiyasi: har kim o‘z gaplarini shu yerda, videoga qarab yozadi.${ORDER.length > 1 ? ` ${COUNT[ORDER.length] || ORDER.length} variant bor: har birini guruh bo‘lib yozamiz.` : ""}</p>
      ${st.loaded ? progHTML(doneCount(LINES), total, segs) : ""}
    </section>
    ${absentHTML()}
    <h2 class="h">Siz kimsiz?</h2>
    <div class="people">${D.cast.map((c) => {
      const ls = linesOf(c.name);
      return `<button class="person" data-act="pick" data-arg="${esc(c.name)}" style="--c:${c.color}">
        <span class="pn">${esc(c.name)}</span><span class="pr">${esc(c.about)}</span>
        <span class="pc">${ls.length} ta gap · ${wordsOf(ls)} so‘z${st.loaded ? ` · <b>${doneCount(ls)} tayyor</b>` : ""}</span></button>`;
    }).join("")}</div>
    ${codeBanner()}
    <h2 class="h">Ma’lumot</h2>
    ${infoHTML()}`;
  }

  function lineRow(l) {
    const t = st.latest[l.id], p = personOf(l);
    const stat = t ? (t.flag ? `<span class="ls flag" title="Qayta yozish so‘ralgan">⚑</span>` : `<span class="ls ok">✓</span>`) : `<span class="ls">●</span>`;
    return `<button class="line" data-act="line" data-arg="${l.id}" style="--c:${p.color}">
      <span class="lid">${l.id}</span><span class="lt">${esc(l.text)}</span>
      <span class="lm">${esc(D.roles[l.role])} · ${modeLabel(l)} · ${(l.e - l.s).toFixed(1)} s</span>${stat}</button>`;
  }

  function mineHTML() {
    const c = CAST_BY[st.person], ls = linesOf(c.name), d = doneCount(ls);
    const next = ls.find((l) => !st.latest[l.id] || st.latest[l.id].flag);
    let h = `<section class="mehead" style="--c:${c.color}">
      <p class="kicker">Mening gaplarim</p><h1 class="me">${esc(c.name)}</h1><p class="pr">${esc(c.about)}</p>
      ${st.loaded ? progHTML(d, ls.length) : ""}
      ${next ? `<button class="btn primary big" data-act="line" data-arg="${next.id}">● ${d ? "Davom etish" : "Boshlash"}: ${next.id}</button>`
             : st.loaded ? `<p class="alldone">Hamma gaplaringiz tayyor! Rahmat 🎬</p>` : ""}
    </section>${codeBanner()}`;
    for (const sc of D.scenes) {
      const mine = sc.lines.filter((l) => personOf(l).name === c.name);
      if (!mine.length) continue;
      h += `<h3 class="sh"><span>${sc.n}</span>${esc(sc.title)} <small>${esc(sc.en)}</small></h3><div class="lines">${mine.map(lineRow).join("")}</div>`;
    }
    return h;
  }

  function scenesHTML() {
    let h = `<section class="pagehead"><p class="kicker">Sahnalar</p><h1>Butun sahnani ko‘rish</h1>
      <p class="lead"><b>Asl ovozda</b>: filmning o‘zi, pastda bizning gaplar. <b>Bizning ovozda</b>: tasdiqlangan ovozlarimiz bilan, hali yozilmagan joylar jim.</p></section>${codeBanner()}`;
    for (const sc of D.scenes) {
      h += `<section class="scene">
        <div class="scn"><span class="sn">${sc.n}</span><div><h3>${esc(sc.title)} <small>${esc(sc.en)}</small></h3>
        <p>${fmtDur(sc.length)} · ${sc.lines.length} ta gap${st.loaded ? ` · <b>${doneCount(sc.lines)} tayyor</b>` : ""}</p></div></div>
        <div class="row2"><button class="btn" data-act="scene" data-arg="${sc.key}" data-mode="orig">▶ Asl ovozda</button>
        <button class="btn primary" data-act="scene" data-arg="${sc.key}" data-mode="ours">▶ Bizning ovozda</button></div>
        <ol class="mini">${sc.lines.map((l) => {
          const t = st.latest[l.id], p = personOf(l);
          const ms = t ? (t.flag ? `<span class="ms flag">⚑</span>` : `<span class="ms ok">✓</span>`) : `<span class="ms">–</span>`;
          return `<li style="--c:${p.color}"><button class="mi" data-act="line" data-arg="${l.id}"><span class="dot"></span>
            <span class="mid">${l.id}</span><span class="mt">${esc(l.text)}</span><span class="mw">${esc(p.name)}</span>${ms}</button></li>`;
        }).join("")}</ol></section>`;
    }
    return h;
  }

  function scriptHTML() {
    let h = `<section class="pagehead"><p class="kicker">Ssenariy</p><h1>To‘liq matn</h1>
      <p class="lead">${LINES.length} ta gap, ${D.scenes.length} sahna. ${st.person ? "Sizning gaplaringiz ajratib ko‘rsatilgan." : ""}</p></section>
      <div class="who-sum">${D.cast.map((c) => { const ls = linesOf(c.name);
        return `<div style="--c:${c.color}"><b>${esc(c.name)}</b><span>${esc(c.about)}</span><span>${ls.length} gap · ${wordsOf(ls)} so‘z</span></div>`; }).join("")}</div>`;
    for (const sc of D.scenes) {
      h += `<h3 class="sh"><span>${sc.n}</span>${esc(sc.title)} <small>${esc(sc.en)} · ${fmtDur(sc.length)}</small></h3><div class="script">`;
      for (const l of sc.lines) {
        const p = personOf(l);
        h += `<p class="sl${p.name === st.person ? " mine" : ""}" style="--c:${p.color}"><span class="sid">${l.id}</span>
          <span class="sw">${esc(D.roles[l.role]).toUpperCase()} <i>· ${esc(p.name)} · ${modeLabel(l)}</i></span><span class="stx">${esc(l.text)}</span></p>`;
      }
      h += `</div>`;
    }
    return h;
  }

  function renderTop() {
    const c = st.person && CAST_BY[st.person];
    $("#topR").innerHTML = (c ? `<button class="chip" data-act="who" style="--c:${c.color}" aria-label="Ismni almashtirish"><i></i>${esc(c.name)}</button>` : "")
      + `<button class="chip q" data-act="help" aria-label="Yordam">?</button>`;
  }
  function render() {
    renderTop();
    const tabs = $("#tabs");
    if (!st.person) {
      tabs.hidden = true;
      $("#view").innerHTML = projHTML() + homeHTML();
      return;
    }
    tabs.hidden = false;
    $$("#tabs button").forEach((b) => b.classList.toggle("on", b.dataset.arg === st.tab));
    $("#view").innerHTML = projHTML() + (st.tab === "scenes" ? scenesHTML() : st.tab === "script" ? scriptHTML() : mineHTML());
  }

  /* ---------------------------------------------------------------- media cache */
  const Media = {
    urls: {}, raw: new Map(), bufs: new Map(), cacheName: "dub-media-v1",
    async cached(url) {
      try { if (!window.caches) return null; const c = await caches.open(this.cacheName); const m = await c.match(url); return m ? await m.blob() : null; }
      catch (e) { return null; }
    },
    async store(url, blob, type) {
      try { if (!window.caches) return; const c = await caches.open(this.cacheName); await c.put(url, new Response(blob, { headers: { "Content-Type": type } })); }
      catch (e) { /* storage full or unavailable */ }
    },
    async video(sc, onp) {
      if (this.urls[sc.key]) return this.urls[sc.key];
      const path = "/api/video/" + sc.key + "?v=" + V, url = API + path;
      let blob = await this.cached(url);
      if (!blob) {
        const r = await api(path);
        const total = Number(r.headers.get("X-Size")) || sc.bytes || 0;
        if (r.body && r.body.getReader) {
          const rd = r.body.getReader(), parts = []; let got = 0;
          for (;;) {
            const { done, value } = await rd.read(); if (done) break;
            parts.push(value); got += value.length; if (onp && total) onp(got / total, total);
          }
          blob = new Blob(parts, { type: "video/mp4" });
        } else blob = new Blob([await r.blob()], { type: "video/mp4" });
        this.store(url, blob, "video/mp4");
      }
      return (this.urls[sc.key] = URL.createObjectURL(blob));
    },
    async takeRaw(t) {
      if (this.raw.has(t.id)) return this.raw.get(t.id);
      const path = "/api/takes/" + t.id + "/audio", url = API + path;
      let blob = await this.cached(url);
      if (!blob) { const r = await api(path); blob = await r.blob(); this.store(url, blob, "audio/wav"); }
      const ab = await blob.arrayBuffer(); this.raw.set(t.id, ab); return ab;
    },
    async takeBuffer(t) {
      if (this.bufs.has(t.id)) return this.bufs.get(t.id);
      const buf = await AudioEng.decode((await this.takeRaw(t)).slice(0));
      this.bufs.set(t.id, buf); return buf;
    },
    keepLocal(id, blob) {
      blob.arrayBuffer().then((ab) => this.raw.set(id, ab)).catch(() => {});
      this.store(API + "/api/takes/" + id + "/audio", blob, "audio/wav");
    },
  };

  /* ---------------------------------------------------------------- audio */
  const AudioEng = {
    ctx: null, worklet: null,
    get() {
      if (!this.ctx || this.ctx.state === "closed") {
        const C = window.AudioContext || window.webkitAudioContext;
        this.ctx = new C({ latencyHint: "interactive" }); this.worklet = null;
      }
      return this.ctx;
    },
    resume() { // call synchronously inside a tap
      const c = this.get();
      if (c.state !== "running") { try { const p = c.resume(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* ignore */ } }
      return c;
    },
    async reset() { const c = this.ctx; this.ctx = null; this.worklet = null; if (c) { try { await c.close(); } catch (e) { /* ignore */ } } },
    session(type) { try { if (navigator.audioSession) navigator.audioSession.type = type; } catch (e) { /* ignore */ } },
    decode(ab) {
      const c = this.get();
      return new Promise((res, rej) => { const p = c.decodeAudioData(ab, res, rej); if (p && p.then) p.then(res, rej); });
    },
  };

  const Rec = {
    stream: null, src: null, node: null, sink: null, fake: null, chunks: [], t0: null, peak: 0, inLat: 0, rate: 48000, on: false, stopCb: null,
    async open() {
      const ctx = AudioEng.get();
      if (FAKE_MIC) {
        const osc = ctx.createOscillator(), g = ctx.createGain(); osc.frequency.value = 190; g.gain.value = 0;
        const t = ctx.currentTime;
        for (let k = 0; k < 60; k += 1) { g.gain.setValueAtTime(0, t + k * 0.5); g.gain.setValueAtTime(k % 3 ? 0.35 : 0, t + k * 0.5 + 0.1); }
        osc.connect(g); osc.start(); this.fake = osc; this.src = g;
      } else {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { const e = new Error("nomedia"); e.name = "NoMedia"; throw e; }
        this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: 1 } });
        const tr = this.stream.getAudioTracks()[0], s = tr && tr.getSettings ? tr.getSettings() : {};
        this.inLat = typeof s.latency === "number" && s.latency > 0 && s.latency < 0.5 ? s.latency : 0;
        this.src = ctx.createMediaStreamSource(this.stream);
      }
      this.rate = ctx.sampleRate;
      if (ctx.audioWorklet && window.AudioWorkletNode) {
        if (AudioEng.worklet !== ctx) { await ctx.audioWorklet.addModule("rec-worklet.js?v=" + V); AudioEng.worklet = ctx; }
        this.node = new AudioWorkletNode(ctx, "rec-tap", { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1], channelCount: 1, channelCountMode: "explicit" });
        this.node.port.onmessage = (e) => this.msg(e.data);
      } else {
        const sp = ctx.createScriptProcessor(4096, 1, 1);
        sp.onaudioprocess = (e) => {
          const ch = e.inputBuffer.getChannelData(0); let pk = 0;
          for (let i = 0; i < ch.length; i++) { const v = Math.abs(ch[i]); if (v > pk) pk = v; }
          if (this.on) this.msg({ type: "data", buf: new Float32Array(ch), t: e.playbackTime - ch.length / ctx.sampleRate, pk });
          else this.msg({ type: "lvl", pk });
        };
        this.node = sp;
      }
      this.sink = ctx.createGain(); this.sink.gain.value = 0;
      this.src.connect(this.node); this.node.connect(this.sink); this.sink.connect(ctx.destination);
    },
    start() { this.chunks = []; this.t0 = null; this.peak = 0; this.on = true; if (this.node && this.node.port) this.node.port.postMessage("start"); },
    stop() {
      return new Promise((res) => {
        const finish = () => {
          this.on = false;
          const n = this.chunks.reduce((a, c) => a + c.length, 0), out = new Float32Array(n); let o = 0;
          for (const c of this.chunks) { out.set(c, o); o += c.length; }
          res({ samples: out, rate: this.rate, t0: this.t0, peak: this.peak });
        };
        if (this.node && this.node.port) {
          this.stopCb = finish; this.node.port.postMessage("stop");
          setTimeout(() => { if (this.stopCb) { this.stopCb = null; finish(); } }, 900);
        } else finish();
      });
    },
    msg(d) {
      if (d.type === "data") { if (this.t0 === null) this.t0 = d.t; this.chunks.push(d.buf); if (d.pk > this.peak) this.peak = d.pk; meter(d.pk); }
      else if (d.type === "lvl") meter(d.pk);
      else if (d.type === "stopped") { const f = this.stopCb; this.stopCb = null; if (f) f(); }
    },
    async close() {
      this.on = false;
      for (const n of [this.src, this.node, this.sink]) { try { if (n) n.disconnect(); } catch (e) { /* ignore */ } }
      if (this.node && this.node.port) this.node.port.onmessage = null;
      if (this.fake) { try { this.fake.stop(); } catch (e) { /* ignore */ } this.fake = null; }
      if (this.stream) { this.stream.getTracks().forEach((t) => t.stop()); this.stream = null; }
      this.src = this.node = this.sink = null;
      await AudioEng.reset(); // iOS: gives the loud speaker back after recording
      AudioEng.session("playback");
    },
  };
  function meter(pk) { const m = $("#stMeter i"); if (m) m.style.width = Math.min(100, Math.round(Math.sqrt(pk) * 100)) + "%"; }

  function encodeWav(x, rate) {
    const n = x.length, buf = new ArrayBuffer(44 + n * 2), dv = new DataView(buf);
    const w = (o, s) => { for (let i = 0; i < s.length; i++) dv.setUint8(o + i, s.charCodeAt(i)); };
    w(0, "RIFF"); dv.setUint32(4, 36 + n * 2, true); w(8, "WAVE"); w(12, "fmt "); dv.setUint32(16, 16, true);
    dv.setUint16(20, 1, true); dv.setUint16(22, 1, true); dv.setUint32(24, rate, true); dv.setUint32(28, rate * 2, true);
    dv.setUint16(32, 2, true); dv.setUint16(34, 16, true); w(36, "data"); dv.setUint32(40, n * 2, true);
    for (let i = 0, o = 44; i < n; i++, o += 2) { const s = clamp(x[i], -1, 1); dv.setInt16(o, s < 0 ? s * 0x8000 : s * 0x7fff, true); }
    return new Blob([buf], { type: "audio/wav" });
  }

  function upload(url, blob, onp) {
    return new Promise((res, rej) => {
      const x = new XMLHttpRequest();
      x.open("POST", url); x.timeout = 120000;
      x.setRequestHeader("X-Dub-Key", st.key); x.setRequestHeader("Content-Type", "audio/wav");
      x.upload.onprogress = (e) => { if (e.lengthComputable && onp) onp(e.loaded / e.total); };
      x.onload = () => {
        if (x.status === 401) { badKey(); rej(new Error("code")); return; }
        if (x.status < 200 || x.status >= 300) { rej(new Error("http " + x.status)); return; }
        try { res(JSON.parse(x.responseText)); } catch (e) { rej(e); }
      };
      x.onerror = () => rej(new Error("net")); x.ontimeout = () => rej(new Error("timeout"));
      x.send(blob);
    });
  }

  /* take analysis: when did the voice start and end, compared with the film */
  function analyze(tk, l) {
    const x = tk.samples, hop = Math.max(1, Math.round(tk.rate * 0.02)), nF = Math.floor(x.length / hop);
    if (nF < 5) return { silent: true };
    const env = new Float32Array(nF);
    for (let f = 0; f < nF; f++) { let s = 0; for (let i = f * hop, e = i + hop; i < e; i++) s += x[i] * x[i]; env[f] = Math.sqrt(s / hop); }
    const sorted = Array.from(env).sort((a, b) => a - b), q = (p) => sorted[Math.min(nF - 1, Math.floor(p * nF))];
    const thr = Math.max(0.01, q(0.1) * 4, q(0.97) * 0.16);
    let on = -1, off = -1, run = 0;
    for (let f = 0; f < nF; f++) {
      if (env[f] > thr) { run++; if (run === 4 && on < 0) on = f - 3; if (run >= 4) off = f; } else run = 0;
    }
    if (on < 0) return { silent: true };
    const ts = tk.vt0 + on * 0.02, te = tk.vt0 + (off + 1) * 0.02;
    return { ts, te, dStart: ts - l.s, len: te - ts, target: l.e - l.s };
  }
  function takeHints(tk, l) {
    const a = analyze(tk, l), out = [];
    if (a.silent || tk.peak < 0.015) return [["err", "Ovoz deyarli eshitilmadi. Mikrofon to‘sib qo‘yilmaganini tekshirib, yaqinroq gapiring."]];
    if (tk.peak > 0.985) out.push(["warn", "Ovoz juda baland, xirillashi mumkin. Telefonni sal uzoqroq ushlang."]);
    else if (tk.peak < 0.08) out.push(["warn", "Ovoz past. Telefonni yaqinroq ushlang yoki balandroq gapiring."]);
    if (a.dStart < -0.5) out.push(["warn", `Sal erta boshladingiz (~${(-a.dStart).toFixed(1)} s). Matn yona boshlaganda gapiring.`]);
    else if (a.dStart > 0.6) out.push(["warn", `Sal kech boshladingiz (~${a.dStart.toFixed(1)} s). “1” dan keyin darhol gapiring.`]);
    if (a.target > 1 && a.len > a.target * 1.35 + 0.4) out.push(["warn", `Gap filmdagidan uzunroq chiqdi (${a.len.toFixed(1)} s, kerak ~${a.target.toFixed(1)} s). Sal tezroq ayting.`]);
    else if (a.target > 1.5 && a.len < a.target * 0.6 - 0.3) out.push(["warn", `Gap qisqaroq chiqdi (${a.len.toFixed(1)} s, kerak ~${a.target.toFixed(1)} s). Sekinroq, ifoda bilan ayting.`]);
    if (!out.length) out.push(["good", "Zo‘r! Vaqti filmga mos tushdi."]);
    else out.push(["", "Kichik farqlar montajda to‘g‘rilanadi. Yoqsa, baribir tasdiqlashingiz mumkin."]);
    return out;
  }

  /* ---------------------------------------------------------------- stage */
  const S = { open: false, mode: "studio", line: null, scene: null, sceneMode: "orig", phase: "idle", nav: [], ws: 0, we: 0,
    take: null, offsets: [], sources: [], raf: 0, playEnd: 0, save: 0, words: null, sub: null, cd: "", lock: null, pushed: false };
  const VID = () => $("#stv");

  function once(el, ev, ms) {
    return new Promise((res) => { let t = 0; const f = () => { clearTimeout(t); el.removeEventListener(ev, f); res(true); }; el.addEventListener(ev, f); t = setTimeout(() => { el.removeEventListener(ev, f); res(false); }, ms); });
  }
  function seekTo(t) {
    const v = VID();
    if (Math.abs(v.currentTime - t) < 0.02 && v.readyState >= 2) return Promise.resolve();
    const p = once(v, "seeked", 4000); v.currentTime = t; return p;
  }
  function setLoad(text) { const el = $("#stLoad"); if (text == null) { el.hidden = true; return; } el.hidden = false; $("#stLoadT").textContent = text; }

  async function loadVideo(sc) {
    const v = VID();
    if (v.dataset.scene === sc.key && v.readyState >= 1) return;
    setLoad("Video yuklanmoqda…");
    const url = await Media.video(sc, (p, total) => setLoad(`Video yuklanmoqda… ${Math.round(p * 100)}% (${(total / 1048576).toFixed(0)} MB, faqat birinchi marta)`));
    v.src = url; v.dataset.scene = sc.key; v.load();
    await once(v, "loadedmetadata", 15000);
    setLoad(null);
  }

  function showStage() {
    if (!S.open) {
      S.open = true; $("#stage").hidden = false; document.body.style.overflow = "hidden";
      try { history.pushState({ stage: 1 }, ""); S.pushed = true; } catch (e) { S.pushed = false; }
      if (navigator.wakeLock && navigator.wakeLock.request) navigator.wakeLock.request("screen").then((l) => (S.lock = l)).catch(() => {});
    }
    $("#stage").scrollTop = 0;
  }
  async function closeStage(fromPop) {
    await stopAll();
    S.open = false; $("#stage").hidden = true; document.body.style.overflow = "";
    if (S.lock) { S.lock.release().catch(() => {}); S.lock = null; }
    if (S.pushed && !fromPop) { S.pushed = false; history.back(); } else S.pushed = false;
    render();
  }
  window.addEventListener("popstate", () => { if (S.open) closeStage(true); else closeModal(); });

  async function stopAll() {
    cancelAnimationFrame(S.raf);
    stopSources();
    const v = VID(); if (!v.paused) v.pause();
    if (S.phase === "rec" || S.phase === "stopping") { try { await Rec.stop(); } catch (e) { /* ignore */ } }
    if (Rec.src || Rec.stream) await Rec.close();
    $("#stRec").hidden = true; $("#stMeter").hidden = true; setCount("");
  }
  function stopSources() { for (const s of S.sources) { try { s.stop(); } catch (e) { /* ignore */ } } S.sources = []; }

  async function openStudio(id) {
    const l = BY_ID[id]; if (!l) return;
    if (!st.key) { try { await needCode(); } catch (e) { return; } }
    await stopAll();
    const mine = personOf(l).name === st.person;
    Object.assign(S, { mode: "studio", line: l, scene: l.scene, take: null, phase: "loading", offsets: [], sub: null,
      ws: Math.max(0, l.s - PRE), we: Math.min(l.scene.length - 0.05, l.e + TAIL),
      nav: mine ? linesOf(st.person).map((x) => x.id) : l.scene.lines.map((x) => x.id) });
    showStage(); renderStage();
    try { await loadVideo(l.scene); }
    catch (e) { if (S.line !== l) return; S.phase = "error"; setLoad(null); renderStage("Videoni yuklab bo‘lmadi. Internetni tekshirib, qayta urinib ko‘ring.", "err"); return; }
    if (S.line !== l || S.mode !== "studio") return;
    await seekTo(S.ws);
    S.phase = "ready"; renderStage(); paint(S.ws);
  }

  async function openScene(key, mode) {
    const sc = D.scenes.find((s) => s.key === key); if (!sc) return;
    if (!st.key) { try { await needCode(); } catch (e) { return; } }
    await stopAll();
    Object.assign(S, { mode: "scene", scene: sc, line: null, sceneMode: mode, phase: "loading", ws: 0, we: sc.length, sub: null,
      nav: D.scenes.map((s) => s.key) });
    showStage(); renderStage();
    try {
      await loadVideo(sc);
      if (mode === "ours") await loadSceneTakes(sc);
    } catch (e) { if (S.scene !== sc) return; S.phase = "error"; setLoad(null); renderStage("Yuklab bo‘lmadi. Internetni tekshirib, qayta urinib ko‘ring.", "err"); return; }
    if (S.scene !== sc || S.mode !== "scene") return;
    await seekTo(0.9); S.fresh = true;
    S.phase = "ready"; renderStage(); paint(0);
  }
  async function loadSceneTakes(sc) {
    const ts = sc.lines.map((l) => st.latest[l.id]).filter(Boolean);
    let i = 0;
    for (const t of ts) { setLoad(`Ovozlar yuklanmoqda… ${i}/${ts.length}`); await Media.takeBuffer(t); i++; }
    setLoad(null);
  }

  /* text with per-word highlight */
  function lineHTML(spans) {
    return spans.map((sp, ci) => `<span class="ch" data-c="${ci}">` + sp.t.split(/\s+/).filter(Boolean).map((w) => `<span class="w">${esc(w)}</span>`).join(" ") + `</span>`).join("");
  }
  function bindWords(root, spans) {
    S.words = spans.map((sp, ci) => { const els = $$(`.ch[data-c="${ci}"] .w`, root); els.n = -1; return { sp, els }; });
  }
  function paintWords(t, live) {
    if (!S.words) return;
    for (const { sp, els } of S.words) {
      const p = live ? (t - sp.s) / Math.max(0.25, sp.e - sp.s) : 1;
      const n = p <= 0 ? 0 : p >= 1 ? els.length : Math.ceil(p * els.length);
      if (els.n !== n) { els.forEach((el, k) => el.classList.toggle("on", k < n)); els.n = n; }
    }
  }
  function setCount(txt, go) {
    if (S.cd === txt) return; S.cd = txt;
    $("#stCount").innerHTML = txt ? `<span class="${go ? "go" : ""}">${esc(txt)}</span>` : "";
  }

  /* called every frame while playing or recording, and once after loading */
  function paint(t) {
    const live = S.phase === "rec" || S.phase === "play";
    if (S.mode === "studio") {
      const l = S.line;
      paintWords(t, live);
      const bar = $("#sbar i"); if (bar) bar.style.width = (live ? clamp((t - l.s) / (l.e - l.s), 0, 1) * 100 : 0) + "%";
      const cue = $("#cuePrev"); if (cue) { const pl = l.scene.lines[l.li - 1]; cue.classList.toggle("on", live && t >= pl.s - 0.1 && t <= pl.e + 0.2); }
      if (live) {
        const d = l.s - t;
        if (d > 0 && d <= 3.05) setCount(String(Math.ceil(d - 0.05)));
        else if (S.phase === "rec" && d <= 0 && d > -0.7) setCount("Gapiring!", true);
        else setCount("");
      } else setCount("");
      if (S.phase === "rec") $("#stRecT").textContent = fmtDur(Math.max(0, t - S.ws));
    } else {
      const sc = S.scene;
      const cur = sc.subs.find((x) => t >= x.show && t < x.hide) || null;
      if (cur !== S.sub) {
        S.sub = cur;
        const box = $("#sub");
        if (box) {
          if (!cur) { box.innerHTML = ""; S.words = null; }
          else {
            const l = BY_ID[cur.id], p = personOf(l), taken = !!st.latest[l.id];
            const spans = l.spans.filter((sp) => sp.t === cur.t && (cur.s == null || Math.abs(sp.s - cur.s) < 0.02));
            const sp = spans.length ? spans : [{ s: cur.show, e: cur.hide, t: cur.t }];
            box.innerHTML = `<div style="--c:${p.color}"><div class="who">${esc(D.roles[l.role])} <i>· ${esc(p.name)} · ${l.id}${S.sceneMode === "ours" && !taken ? " · hali yozilmagan" : ""}</i></div>
              <div class="bigline${S.sceneMode === "ours" && !taken ? "" : " live"}">${lineHTML(sp)}</div></div>`;
            bindWords(box, sp);
          }
        }
      }
      if (cur) paintWords(t, live);
      const bar = $("#sbar i"); if (bar) bar.style.width = (100 * t) / sc.length + "%";
    }
  }

  function loop() {
    cancelAnimationFrame(S.raf);
    const tick = () => {
      const v = VID(), t = v.currentTime;
      if (S.phase === "rec" && !v.paused && !v.seeking && v.readyState >= 2 && AudioEng.ctx && AudioEng.ctx.state === "running") S.offsets.push(t - AudioEng.ctx.currentTime);
      paint(t);
      if (S.phase === "rec" && (t >= S.we || v.ended)) { stopRec(); return; }
      if (S.phase === "play" && (t >= S.playEnd || v.ended)) { stopPlay(); return; }
      S.raf = requestAnimationFrame(tick);
    };
    S.raf = requestAnimationFrame(tick);
  }

  /* schedule recorded takes so that each one lines up with the picture */
  function schedule(items) {
    const v = VID(), ctx = AudioEng.ctx, offs = [];
    const step = () => {
      if (S.phase !== "play" || !ctx || ctx !== AudioEng.ctx) return;
      if (ctx.state === "running" && !v.paused && !v.seeking && v.readyState >= 2) offs.push(v.currentTime - ctx.currentTime);
      if (offs.length < 6) { requestAnimationFrame(step); return; }
      const off = median(offs), lat = ctx.outputLatency || ctx.baseLatency || 0;
      for (const it of items) {
        const from = Math.max(it.from != null ? it.from : -1e9, it.vt0), to = Math.min(it.to != null ? it.to : 1e9, it.vt0 + it.buf.duration);
        let T = from - off - lat, bo = from - it.vt0, dur = to - from;
        const now = ctx.currentTime + 0.03;
        if (T < now) { const skip = now - T; T = now; bo += skip; dur -= skip; }
        if (dur <= 0.05) continue;
        const src = ctx.createBufferSource(), g = ctx.createGain();
        src.buffer = it.buf; src.connect(g); g.connect(ctx.destination);
        if (it.from != null) { g.gain.setValueAtTime(0, T); g.gain.linearRampToValueAtTime(1, T + 0.04); g.gain.setValueAtTime(1, T + dur - 0.06); g.gain.linearRampToValueAtTime(0, T + dur); }
        src.start(T, bo, dur); S.sources.push(src);
      }
    };
    requestAnimationFrame(step);
  }

  /* --- studio actions */
  async function startRec() {
    if (S.phase !== "ready" && S.phase !== "review" && S.phase !== "saved") return;
    const l = S.line, v = VID();
    AudioEng.session("play-and-record"); AudioEng.resume();
    v.muted = true; S.phase = "arming"; renderStage();
    try { await Rec.open(); }
    catch (e) {
      await Rec.close(); S.phase = "ready";
      const name = e && e.name;
      const msg = name === "NotAllowedError" || name === "SecurityError"
        ? "Mikrofonga ruxsat berilmadi. Brauzer sozlamalarida maqsudjon.com uchun mikrofonni yoqing va sahifani yangilang. Telegram ichida ochgan bo‘lsangiz, Safari yoki Chrome’da oching."
        : name === "NotFoundError" ? "Mikrofon topilmadi."
        : name === "NoMedia" ? "Bu brauzerda ovoz yozib bo‘lmaydi. Sahifani Safari yoki Chrome’da oching."
        : "Mikrofonni ochib bo‘lmadi" + (name ? ` (${esc(name)})` : "") + ". Sahifani yangilab, qayta urinib ko‘ring.";
      renderStage(msg, "err"); return;
    }
    if (S.line !== l || !S.open) { await Rec.close(); return; }
    await seekTo(S.ws);
    S.offsets = []; S.take = null; Rec.start();
    S.phase = "rec"; renderStage();
    $("#stRec").hidden = false; $("#stMeter").hidden = false;
    try { await v.play(); } catch (e) { await stopRec(); renderStage("Video o‘ynamadi. Qayta urinib ko‘ring.", "err"); return; }
    loop();
  }
  async function stopRec() {
    if (S.phase !== "rec") return;
    S.phase = "stopping"; cancelAnimationFrame(S.raf);
    const v = VID(); v.pause(); setCount("");
    $("#stRec").hidden = true; $("#stMeter").hidden = true;
    const res = await Rec.stop(), off = median(S.offsets), inLat = Rec.inLat;
    await Rec.close();
    if (!res || !res.samples.length || res.t0 == null || off == null) {
      S.phase = "ready"; renderStage("Yozib bo‘lmadi. Qayta urinib ko‘ring.", "err"); return;
    }
    S.take = { samples: res.samples, rate: res.rate, vt0: res.t0 - inLat + off, dur: res.samples.length / res.rate, peak: res.peak };
    S.phase = "review"; renderStage(); await seekTo(S.ws); paint(S.ws);
  }
  async function playWindow(kind) {
    const l = S.line, v = VID();
    if (kind === "orig") { // unmuted video: start inside the tap
      stopSources(); v.muted = false; v.currentTime = S.ws;
      S.phase = "play"; S.playEnd = S.we; renderStage();
      const p = v.play(); if (p && p.catch) p.catch(() => { S.phase = "ready"; renderStage("Video o‘ynamadi. Yana bir bor bosing.", "err"); });
      loop(); return;
    }
    AudioEng.session("playback"); const ctx = AudioEng.resume();
    let buf, vt0;
    try {
      if (kind === "take") {
        buf = ctx.createBuffer(1, S.take.samples.length, S.take.rate);
        if (buf.copyToChannel) buf.copyToChannel(S.take.samples, 0); else buf.getChannelData(0).set(S.take.samples);
        vt0 = S.take.vt0;
      } else {
        const t = st.latest[l.id]; if (!t) return;
        setLoad("Ovoz yuklanmoqda…"); buf = await Media.takeBuffer(t); setLoad(null); vt0 = t.vt0;
      }
    } catch (e) { setLoad(null); renderStage("Ovozni yuklab bo‘lmadi.", "err"); return; }
    stopSources(); v.muted = true;
    S.back = S.phase; S.phase = "play"; S.playEnd = S.we; renderStage();
    await seekTo(S.ws);
    try { await v.play(); } catch (e) { S.phase = S.back; renderStage("Video o‘ynamadi.", "err"); return; }
    loop(); schedule([{ buf, vt0 }]);
  }
  function stopPlay() {
    cancelAnimationFrame(S.raf); stopSources();
    const v = VID(); if (!v.paused) v.pause(); v.muted = true; setCount("");
    if (S.mode === "studio") S.phase = S.take ? "review" : S.savedNow ? "saved" : "ready";
    else S.phase = "ready";
    renderStage();
    if (S.mode === "studio") seekTo(S.ws).then(() => paint(S.ws)); else paint(VID().currentTime);
  }
  async function approve() {
    if (S.phase !== "review" || !S.take) return;
    const l = S.line, tk = S.take;
    S.phase = "saving"; S.save = 0; renderStage();
    const wav = encodeWav(tk.samples, tk.rate);
    const q = new URLSearchParams({ line: PFX + l.id, person: st.person, rate: String(tk.rate), dur: tk.dur.toFixed(3), vt0: tk.vt0.toFixed(3), peak: tk.peak.toFixed(3) });
    try {
      const res = await upload(API + "/api/takes?" + q, wav, (p) => { S.save = p; const b = $("#saveBtn"); if (b) b.textContent = `Saqlanmoqda… ${Math.round(p * 100)}%`; });
      Media.keepLocal(res.take.id, wav);
      S.take = null; S.savedNow = true; S.phase = "saved";
      setTakes(st.takes.concat([res.take]));
      if (S.line === l) renderStage(); toast("✓ Tasdiqlandi va saqlandi");
    } catch (e) {
      S.phase = "review";
      if (S.line === l) renderStage(e.message === "code" ? "Guruh kodi kerak." : "Saqlab bo‘lmadi. Internetni tekshirib, yana “Tasdiqlash”ni bosing.", "err");
    }
  }
  async function flagTake() {
    const t = st.latest[S.line.id]; if (!t) return;
    let note = null;
    if (!t.flag) { note = window.prompt("Nima uchun qayta yozish kerak? (ixtiyoriy)", ""); if (note === null) return; }
    try {
      await api(`/api/takes/${t.id}/flag`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ flag: !t.flag, note }) });
      toast(t.flag ? "So‘rov olib tashlandi" : "⚑ Qayta yozish so‘raldi"); refreshTakes();
    } catch (e) { toast("Bo‘lmadi. Qayta urinib ko‘ring."); }
  }
  async function removeTake() {
    const t = st.latest[S.line.id]; if (!t) return;
    if (!window.confirm("Tasdiqlangan ovozni o‘chirasizmi? Shundan keyin bu gap yozilmagan bo‘lib qoladi.")) return;
    try { await api(`/api/takes/${t.id}/remove`, { method: "POST" }); S.savedNow = false; toast("O‘chirildi"); refreshTakes(); }
    catch (e) { toast("Bo‘lmadi. Qayta urinib ko‘ring."); }
  }
  function goNav(dir) {
    const i = S.nav.indexOf(S.mode === "studio" ? S.line.id : S.scene.key), j = i + dir;
    if (j < 0 || j >= S.nav.length) return;
    S.savedNow = false;
    if (S.mode === "studio") openStudio(S.nav[j]); else openScene(S.nav[j], S.sceneMode);
  }

  /* --- scene player */
  async function playScene() {
    const sc = S.scene, v = VID();
    if (S.sceneMode === "orig") {
      stopSources(); v.muted = false;
      if (S.fresh || v.currentTime >= sc.length - 0.3) v.currentTime = 0;
      S.fresh = false;
      S.phase = "play"; S.playEnd = sc.length; renderStage();
      const p = v.play(); if (p && p.catch) p.catch(() => { S.phase = "ready"; renderStage("Video o‘ynamadi. Yana bir bor bosing.", "err"); });
      loop(); return;
    }
    AudioEng.session("playback"); AudioEng.resume();
    const items = [];
    try {
      for (const l of sc.lines) { const t = st.latest[l.id]; if (t) items.push({ buf: await Media.takeBuffer(t), vt0: t.vt0, from: l.s - 0.45, to: l.e + 0.9 }); }
    } catch (e) { renderStage("Ovozlarni yuklab bo‘lmadi.", "err"); return; }
    stopSources(); v.muted = true;
    if (S.fresh || v.currentTime >= sc.length - 0.3) await seekTo(0);
    S.fresh = false;
    S.phase = "play"; S.playEnd = sc.length; renderStage();
    try { await v.play(); } catch (e) { S.phase = "ready"; renderStage("Video o‘ynamadi.", "err"); return; }
    loop(); schedule(items);
  }
  async function switchSceneMode() {
    const mode = S.sceneMode === "orig" ? "ours" : "orig";
    stopPlay(); S.sceneMode = mode;
    if (mode === "ours") { S.phase = "loading"; renderStage(); try { await loadSceneTakes(S.scene); } catch (e) { /* shown on play */ } S.phase = "ready"; }
    S.sub = null; renderStage(); paint(VID().currentTime);
  }

  /* --- stage rendering */
  function btn(act, label, cls = "", extra = "") { return `<button class="btn ${cls}" data-act="${act}" ${extra}>${label}</button>`; }
  function renderStage(msg, kind) {
    if (!S.open) return;
    const body = $("#stBody");
    if (S.mode === "scene") {
      const sc = S.scene, d = doneCount(sc.lines), i = S.nav.indexOf(sc.key);
      $("#stTitle").innerHTML = `<b>${sc.n} · ${esc(sc.title)}</b> · ${S.sceneMode === "ours" ? "bizning ovozda" : "asl ovozda"}`;
      $("#stPrev").disabled = i <= 0; $("#stNext").disabled = i >= S.nav.length - 1;
      $("#stTag").textContent = S.sceneMode === "ours" ? `${d}/${sc.lines.length} tayyor` : "asl ovoz";
      let h = `<div class="sub" id="sub"></div><div class="sbar" id="sbar"><i></i></div>`;
      if (msg) h += `<div class="hint ${kind || ""}">${msg}</div>`;
      h += `<div class="acts">`;
      if (S.phase === "play") h += btn("stop", "■ To‘xtatish", "wide");
      else h += btn("playscene", S.phase === "loading" ? "Yuklanmoqda…" : "▶ Boshlash", "primary", S.phase === "ready" ? "" : "disabled")
        + btn("restart", "⟲ Boshidan", "", S.phase === "ready" ? "" : "disabled");
      h += btn("scenemode", S.sceneMode === "ours" ? "Asl ovozga o‘tish" : "Bizning ovozga o‘tish", "wide ghost", S.phase === "play" || S.phase === "loading" ? "disabled" : "");
      h += `</div>`;
      if (S.sceneMode === "ours") h += `<p class="meta">Tasdiqlangan ovozlar: ${d} / ${sc.lines.length}. Yozilmagan gaplar jim o‘tadi. Musiqa yakuniy videoda qaytadi.</p>`;
      body.innerHTML = h; S.sub = undefined; paint(VID().currentTime);
      return;
    }
    const l = S.line, p = personOf(l), mine = p.name === st.person, saved = st.latest[l.id];
    const i = S.nav.indexOf(l.id);
    $("#stTitle").innerHTML = `<b>${l.id}</b> · ${esc(D.roles[l.role])} · ${esc(p.name)}${i >= 0 ? ` · ${i + 1}/${S.nav.length}` : ""}`;
    $("#stPrev").disabled = i <= 0; $("#stNext").disabled = i < 0 || i >= S.nav.length - 1;
    $("#stTag").textContent = modeLabel(l);
    const prev = l.scene.lines[l.li - 1], next = l.scene.lines[l.li + 1];
    let h = "";
    if (prev) { const pp = personOf(prev); h += `<div class="cue" id="cuePrev" style="--c:${pp.color}">Oldin: <b>${esc(D.roles[prev.role])}</b> (${esc(pp.name)}): ${esc(prev.text)}</div>`; }
    h += `<div style="--c:${p.color};display:grid;gap:8px"><div class="who">${esc(D.roles[l.role])} <i>· ${esc(p.name)} · ${modeLabel(l)} · ${(l.e - l.s).toFixed(1)} s</i></div>
      <div class="bigline${S.phase === "rec" ? " live" : ""}" id="big">${lineHTML(l.spans)}</div><div class="sbar" id="sbar"><i></i></div></div>`;
    if (msg) h += `<div class="hint ${kind || ""}">${msg}</div>`;
    if (!mine && S.phase !== "loading") h += `<div class="hint">Bu gap <b style="color:${p.color}">${esc(p.name)}</b>niki. Siz faqat ko‘rib, tinglay olasiz.</div>`;
    h += `<div class="acts">`;
    const ph = S.phase;
    if (ph === "loading" || ph === "arming") h += btn("noop", ph === "arming" ? "Mikrofon ochilmoqda…" : "Yuklanmoqda…", "wide", "disabled");
    else if (ph === "error") h += btn("retry", "Qayta urinish", "wide primary");
    else if (ph === "rec") h += btn("stoprec", "■ To‘xtatish", "wide rec");
    else if (ph === "stopping") h += btn("noop", "Saqlanmoqda…", "wide", "disabled");
    else if (ph === "play") h += btn("stop", "■ To‘xtatish", "wide");
    else if (ph === "review") h += btn("playtake", "▶ Videoda tinglash") + btn("rec", "↺ Qayta yozish") + btn("approve", "✓ Tasdiqlash", "wide ok");
    else if (ph === "saving") h += `<button class="btn wide" id="saveBtn" disabled>Saqlanmoqda… ${Math.round(S.save * 100)}%</button>`;
    else if (ph === "saved") h += btn("nextline", "Keyingi gap →", "wide primary", i >= 0 && i < S.nav.length - 1 ? "" : "disabled") + btn("playsaved", "▶ Tinglash") + btn("rec", "↺ Qayta yozish");
    else { // ready
      h += btn("orig", "▶ Asl variant", mine ? "" : "wide");
      if (mine) h += btn("rec", saved ? "● Qayta yozish" : "● Yozish", "rec");
    }
    h += `</div>`;
    if (ph === "review" && S.take) {
      h += `<canvas class="wave" id="wave" aria-label="Ovoz to‘lqini"></canvas><p class="meta">Sariq oraliq: filmda shu gap aytiladigan vaqt.</p>`;
      h += takeHints(S.take, l).map(([k, t]) => `<div class="hint ${k}">${t}</div>`).join("");
    }
    if (saved && (ph === "ready" || ph === "saved")) {
      h += `<div class="saved"><span><b>✓ Tasdiqlangan</b> · ${esc(saved.person)} · ${fmtWhen(saved.created)}${saved.flag ? `<br><span style="color:var(--warn)">⚑ Qayta yozish so‘ralgan${saved.note ? ": " + esc(saved.note) : ""}</span>` : ""}</span>
        <span style="display:flex;gap:8px;flex-wrap:wrap">${ph === "ready" ? btn("playsaved", "▶ Tinglash", "small") : ""}${btn("flag", saved.flag ? "⚑ So‘rovni olib tashlash" : "⚑ Qayta yozish so‘rash", "small ghost")}${mine ? btn("remove", "O‘chirish", "small ghost") : ""}</span></div>`;
    }
    if (next) { const np = personOf(next); h += `<div class="cue">Keyin: <b style="color:${np.color}">${esc(D.roles[next.role])}</b> (${esc(np.name)}): ${esc(short(next.text, 90))}</div>`; }
    body.innerHTML = h;
    bindWords(body, l.spans); S.cd = null; setCount("");
    if (ph === "review" && S.take) drawWave(S.take, l);
    paint(VID().currentTime);
  }

  function drawWave(tk, l) {
    const cv = $("#wave"); if (!cv) return;
    const dpr = window.devicePixelRatio || 1, w = cv.clientWidth || 600, h = cv.clientHeight || 72;
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
    const g = cv.getContext("2d"); g.scale(dpr, dpr);
    const dur = tk.samples.length / tk.rate, X = (t) => ((t - tk.vt0) / dur) * w;
    g.fillStyle = "rgba(242,210,122,.16)";
    for (const sp of l.spans) g.fillRect(X(sp.s), 0, Math.max(2, X(sp.e) - X(sp.s)), h);
    g.fillStyle = personOf(l).color;
    const x = tk.samples, step = x.length / w;
    for (let px = 0; px < w; px++) {
      let pk = 0; const a = Math.floor(px * step), b = Math.min(x.length, Math.floor((px + 1) * step));
      for (let k = a; k < b; k++) { const v = x[k] < 0 ? -x[k] : x[k]; if (v > pk) pk = v; }
      const hh = Math.max(1, Math.sqrt(pk) * (h - 10)); g.fillRect(px, (h - hh) / 2, 1, hh);
    }
  }

  /* ---------------------------------------------------------------- events */
  const ACTS = {
    proj: (id) => {
      if (id === PID || !ALL[id]) return;
      LS.set("dub.project", id);
      const q = new URLSearchParams(location.search); q.set("p", id);
      location.replace(location.pathname + "?" + q.toString());
    },
    home: () => { if (S.open) closeStage(); st.tab = "mine"; LS.set("dub.tab", "mine"); render(); window.scrollTo(0, 0); },
    pick: (name) => { st.person = name; LS.set("dub.person", name); st.tab = "mine"; LS.set("dub.tab", "mine"); render(); window.scrollTo(0, 0); if (!st.key) needCode().catch(() => {}); },
    who: () => { st.person = null; LS.set("dub.person", null); render(); window.scrollTo(0, 0); },
    tab: (t) => { st.tab = t; LS.set("dub.tab", t); render(); window.scrollTo(0, 0); },
    code: () => needCode().catch(() => {}),
    help: () => openModal(`<h2>Yordam</h2>${infoHTML()}<p style="margin-top:14px"><button class="btn wide primary" data-act="closemodal" style="width:100%">Tushunarli</button></p>`),
    closemodal: () => closeModal(),
    line: (id) => openStudio(id),
    scene: (key, el) => openScene(key, el.dataset.mode || "orig"),
    close: () => closeStage(false),
    prev: () => goNav(-1),
    nextline: () => goNav(1),
    retry: () => (S.mode === "studio" ? openStudio(S.line.id) : openScene(S.scene.key, S.sceneMode)),
    orig: () => playWindow("orig"),
    rec: () => { S.savedNow = false; startRec(); },
    stoprec: () => stopRec(),
    stop: () => stopPlay(),
    playtake: () => playWindow("take"),
    playsaved: () => playWindow("saved"),
    approve: () => approve(),
    flag: () => flagTake(),
    remove: () => removeTake(),
    playscene: () => playScene(),
    restart: async () => { stopPlay(); await seekTo(0.9); S.fresh = true; S.sub = undefined; paint(0); },
    scenemode: () => switchSceneMode(),
    noop: () => {},
  };
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-act]"); if (!b || b.disabled) return;
    const f = ACTS[b.dataset.act]; if (!f) return;
    e.preventDefault(); f(b.dataset.arg, b, e);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { if (!$("#modal").hidden) closeModal(); else if (S.open) closeStage(false); }
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && !S.open) refreshTakes();
    if (document.visibilityState === "hidden" && S.open && S.phase === "play") stopPlay();
    if (document.visibilityState === "hidden" && S.open && S.phase === "rec") stopRec();
  });
  window.addEventListener("resize", () => { if (S.open && S.phase === "review" && S.take) drawWave(S.take, S.line); });

  /* header, tab title and theme for the chosen project */
  document.documentElement.dataset.proj = PID;
  document.title = `${D.title}: ${D.edition} · Dublyaj studiyasi`;
  $(".brand").innerHTML = `<img src="${esc(D.icon)}?v=${V}" alt="" width="22" height="22"><span><b>${esc(D.title)}</b> · ${esc(D.edition)}</span>`;
  const fav = $('link[rel="icon"]'); if (fav) fav.href = D.icon;

  render();
  refreshTakes();
  window.__dub = { PID, st, S, BY_ID, API }; // for debugging in the console
})();
