/* maqsudjon.com/dub/ad: the owner's own dubbing room. Four short ads that interrupt the class film; one voice, his.
   Shares only the style sheet and the recorder worklet with the group's studio one folder up. Its storage keys, its
   media cache, its API (_dub/ad-worker) and its code are separate, so nothing here can touch the group's takes.
   Without the code this page is empty: words, pictures and sound all come from the API.
   The video is always muted. Music and effects, the sample voice, the original sound and the takes are played by
   Web Audio, started in step with the picture. No build step. */
(() => {
  "use strict";
  const LS = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* private mode */ } },
  };
  const QS = new URLSearchParams(location.search);
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const isLocal = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
  const API = (isLocal && QS.get("api")) || "https://aifu-dub-ad.maqsudjon-polatov.workers.dev";
  const FAKE_MIC = isLocal && QS.has("fakemic");
  const PRE = 3.0, TAIL = 1.0; // seconds of film before and after a line
  const WORKLET = "../rec-worklet.js?v=4", CACHE = "dubad-media-v1";
  const pad = (n) => String(n).padStart(2, "0");
  const fmt = (s) => Math.floor(s / 60) + ":" + pad(Math.floor(s % 60));
  const fmtWhen = (ms) => { const d = new Date(ms); return `${d.getDate()}.${pad(d.getMonth() + 1)} ${pad(d.getHours())}:${pad(d.getMinutes())}`; };
  const median = (a) => { if (!a.length) return null; const b = a.slice().sort((x, y) => x - y); return b[b.length >> 1]; };
  const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);

  /* ---------------------------------------------------------------- state */
  const st = { key: LS.get("dubad.key") || "", ads: null, takes: [], latest: {}, ad: null };
  const BY_ID = {};
  const COLORS = { A1: "#93a8ff", A2: "#f2d27a", A3: "#ff9d8a", A4: "#62d3a6" };
  const done = (ls) => ls.filter((l) => st.latest[l.id]).length;
  const allLines = () => st.ads.flatMap((a) => a.lines);

  let toastT = 0;
  function toast(msg) {
    const t = $("#toast"); t.textContent = msg; t.classList.add("on");
    clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove("on"), 2600);
  }

  /* ---------------------------------------------------------------- api */
  async function api(path, opts = {}) {
    let r;
    try { r = await fetch(API + path, Object.assign({}, opts, { headers: Object.assign({}, opts.headers || {}, { "X-Dub-Key": st.key }) })); }
    catch (e) { throw new Error("net"); }
    if (r.status === 401) { lock("Kod notöğri."); throw new Error("code"); }
    if (!r.ok) throw new Error("http " + r.status);
    return r;
  }
  async function load() {
    const j = await (await api("/api/data")).json();
    st.ads = j.ads;
    for (const a of j.ads) {
      a.color = COLORS[a.key] || "#f2d27a";
      a.lines.forEach((l, i) => { l.ad = a; l.i = i; l.s = l.spans[0].s; l.e = l.spans[l.spans.length - 1].e; BY_ID[l.id] = l; });
    }
    st.ad = j.ads.find((a) => a.key === LS.get("dubad.ad")) || j.ads.find((a) => done(a.lines) < a.lines.length) || j.ads[0];
    setTakes(j.takes || []); Media.sweep();
  }
  function setTakes(list) {
    st.takes = list; st.latest = {};
    for (const t of list) { const c = st.latest[t.line]; if (BY_ID[t.line] && (!c || t.created > c.created)) st.latest[t.line] = t; }
    render();
  }

  /* ---------------------------------------------------------------- views */
  function lock(msg) {
    st.key = ""; LS.set("dubad.key", null); st.ads = null;
    if (S.open) closeStage(false);
    $("#topR").innerHTML = "";
    $("#view").innerHTML = `<section class="lock"><div class="screen" aria-hidden="true"><b>ad</b></div>
      <p class="lead">Bu xona kod bilan oçiladi.</p>
      <form id="codeForm"><input id="codeIn" type="password" autocomplete="current-password" aria-label="Kod" placeholder="kod" required>
      <button class="btn primary" type="submit">Kiriş</button></form><p class="msg${msg ? " err" : ""}" id="codeMsg">${esc(msg || "")}</p></section>`;
    $("#codeForm").addEventListener("submit", (e) => { e.preventDefault(); enter($("#codeIn").value.trim()); });
    if (matchMedia("(hover: hover)").matches) $("#codeIn").focus();
  }
  async function enter(code) {
    if (!code) return;
    const m = $("#codeMsg"); m.className = "msg"; m.textContent = "Tekşirilmoqda…";
    st.key = code;
    try { await load(); LS.set("dubad.key", code); }
    catch (e) {
      if (e.message === "code") return; // lock() has already said so
      st.key = ""; m.className = "msg err"; m.textContent = "Server javob bermadi. Internetni tekşirib, yana urinib köring.";
    }
  }
  async function start() {
    if (!st.key) { lock(); return; }
    $("#view").innerHTML = `<section class="lock"><div class="spin"></div></section>`;
    try { await load(); }
    catch (e) {
      if (e.message === "code") return;
      $("#view").innerHTML = `<section class="lock"><p class="lead">Internet yöq yoki server javob bermadi.</p><button class="btn primary" type="button" data-act="reload">Qayta uriniş</button></section>`;
    }
  }

  function render() {
    if (!st.ads) return;
    const a = st.ad, ls = a.lines, d = done(ls), all = allLines(), D = done(all), next = ls.find((l) => !st.latest[l.id]), i = st.ads.indexOf(a);
    const later = st.ads.find((x) => x !== a && done(x.lines) < x.lines.length);
    $("#topR").innerHTML = `<span class="chip" style="cursor:default">${D} / ${all.length}</span>`;
    $("#view").innerHTML = `
    <div class="proj" role="group" aria-label="Reklama">${st.ads.map((x, k) => `<button type="button" style="--c:${x.color}" class="${x === a ? "on" : ""}" data-act="ad" data-arg="${x.key}" aria-pressed="${x === a}">
      <small>${k + 1} · ${fmt(x.length)}</small><b>${esc(x.title)}</b><small class="${done(x.lines) === x.lines.length ? "full" : ""}">${done(x.lines)} / ${x.lines.length}</small></button>`).join("")}</div>
    <button type="button" class="poster" data-act="watch" data-arg="${d ? "mine" : "guide"}" aria-label="Reklamani köriş"><img src="${a.poster}" alt=""><span>▶ ${d ? "Mening ovozim bilan" : "Namuna ovozi bilan"}</span></button>
    <section class="adh" style="--c:${a.color}"><p class="kicker">${i + 1}-reklama · ${fmt(a.length)}</p><h1>${esc(a.en)}</h1><p>${esc(a.place)}</p>
      <div class="prog"><div class="pt"><span>Tasdiqlangan gaplar</span><b>${d} / ${ls.length}</b></div><div class="pbar"><i style="width:${(100 * d) / ls.length}%"></i></div></div>
      ${next ? `<button class="btn primary big" data-act="line" data-arg="${next.id}">● ${d ? "Davom etiş" : "Boşlaş"}: ${next.id}</button>`
        : D === all.length ? `<p class="alldone">Hamma ${all.length} gap tayyor! Endi Claude’ga «tayyor, endi montaj» deb yozing. 🎬</p>`
        : `<p class="alldone">Bu reklama tayyor ✓</p><button class="btn primary big" data-act="ad" data-arg="${later.key}">Keyingi reklama: ${esc(later.title)} →</button>`}
      <div class="row3"><button class="btn" data-act="watch" data-arg="guide">▶ Namuna</button>${a.orig ? `<button class="btn" data-act="watch" data-arg="orig">▶ Asl ovoz</button>` : ""}<button class="btn" data-act="watch" data-arg="mine">▶ Mening ovozim</button></div></section>
    <div class="lines">${ls.map((l) => `<button class="line" data-act="line" data-arg="${l.id}" style="--c:${a.color}"><span class="lid">${l.id}</span><span class="lt">${esc(l.text)}</span>
      <span class="lm">${(l.e - l.s).toFixed(1)} s${l.free ? " · labsiz" : ""} · <i>${esc(l.hint)}</i></span>${st.latest[l.id] ? `<span class="ls ok">✓</span>` : `<span class="ls">●</span>`}</button>`).join("")}</div>
    <details><summary>Qanday işlaydi?</summary><div class="in"><ol>
      <li>Gapni bosing. Avval <b>Namuna</b>ni eşiting: matn qaysi tezlikda aytilişi şundan bilinadi. <b>Asl ovoz</b>da boşlovçining özi gapiradi.</li>
      <li><b>Yoziş</b>ni bosing. Video ovozsiz yuradi: 3, 2, 1, keyin sözlar yonib boradi. Yongan sözni ayting.</li>
      <li><b>Tinglaş</b>da ovozingiz musiqa va effektlar bilan birga eşitiladi. Yoqsa <b>Tasdiqlaş</b>.</li>
      <li>Xohlagan payt qayta yozsa böladi: eng oxirgi tasdiqlangani olinadi.</li>
      <li>Jim xona, telefon yoki noutbuk oğizdan 20 sm narida, har safar bir xil masofada. Ovoz tozalanişi, balandligi va vaqti montajda tekislanadi.</li>
    </ol></div></details>
    <p class="meta" style="margin-top:16px">Bu reklamalar faqat sinfda köriş uçun. <button type="button" class="linkish" data-act="logout">Çiqiş</button></p>`;
  }

  /* ---------------------------------------------------------------- media */
  const AudioEng = {
    ctx: null, worklet: null,
    get() {
      if (!this.ctx || this.ctx.state === "closed") { this.ctx = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: "interactive" }); this.worklet = null; }
      return this.ctx;
    },
    resume() { // call inside a tap
      const c = this.get();
      if (c.state !== "running") { try { const p = c.resume(); if (p && p.catch) p.catch(() => {}); } catch (e) { /* ignore */ } }
      return c;
    },
    async reset() { const c = this.ctx; this.ctx = null; this.worklet = null; if (c) { try { await c.close(); } catch (e) { /* ignore */ } } },
    session(type) { try { if (navigator.audioSession) navigator.audioSession.type = type; } catch (e) { /* ignore */ } },
    decode(ab) { const c = this.get(); return new Promise((res, rej) => { const p = c.decodeAudioData(ab, res, rej); if (p && p.then) p.then(res, rej); }); },
  };

  const Media = {
    urls: {}, bufs: new Map(),
    fileUrl: (a, f) => `${API}/api/media/${a.key}.${f}?v=${a.files[f].v}`,
    async cached(url) { try { const c = await caches.open(CACHE), m = await c.match(url); return m ? await m.blob() : null; } catch (e) { return null; } },
    async store(url, blob) { try { const c = await caches.open(CACHE); await c.put(url, new Response(blob, { headers: { "Content-Type": blob.type } })); } catch (e) { /* storage full or unavailable */ } },
    async sweep() { // forget files of older versions
      try {
        const keep = new Set(st.ads.flatMap((a) => Object.keys(a.files).map((f) => this.fileUrl(a, f)))), c = await caches.open(CACHE);
        for (const r of await c.keys()) if (r.url.includes("/api/media/") && !keep.has(r.url)) c.delete(r);
      } catch (e) { /* no cache storage */ }
    },
    async blob(url, type, size, onp) {
      let b = await this.cached(url); if (b) return b;
      const r = await api(url.slice(API.length)), rd = r.body.getReader(), parts = []; let got = 0;
      for (;;) { const { done: end, value } = await rd.read(); if (end) break; parts.push(value); got += value.length; if (onp && size) onp(Math.min(1, got / size)); }
      b = new Blob(parts, { type }); this.store(url, b); return b;
    },
    async video(a, onp) { return this.urls[a.key] || (this.urls[a.key] = URL.createObjectURL(await this.blob(this.fileUrl(a, "mp4"), "video/mp4", a.files.mp4.size, onp))); },
    async buffer(id, url, type) {
      if (!this.bufs.has(id)) { const p = this.blob(url, type).then((b) => b.arrayBuffer()).then((ab) => AudioEng.decode(ab)); this.bufs.set(id, p); p.catch(() => this.bufs.delete(id)); }
      return this.bufs.get(id);
    },
    track(a, kind) { return this.buffer(a.key + kind, this.fileUrl(a, kind + ".flac"), "audio/flac"); }, // kind: me (music and effects), guide, orig
    take(t) { return this.buffer(t.id, `${API}/api/takes/${t.id}/audio`, "audio/wav"); },
  };

  const Rec = {
    stream: null, src: null, node: null, sink: null, fake: null, chunks: [], t0: null, peak: 0, inLat: 0, rate: 48000, stopCb: null,
    async open() {
      const ctx = AudioEng.get();
      if (FAKE_MIC) {
        const osc = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime; osc.frequency.value = 190; g.gain.value = 0;
        for (let k = 0; k < 60; k++) { g.gain.setValueAtTime(0, t + k * 0.5); g.gain.setValueAtTime(k % 3 ? 0.35 : 0, t + k * 0.5 + 0.1); }
        osc.connect(g); osc.start(); this.fake = osc; this.src = g;
      } else {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) throw Object.assign(new Error("nomedia"), { name: "NoMedia" });
        this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: 1 } });
        const tr = this.stream.getAudioTracks()[0], s = tr && tr.getSettings ? tr.getSettings() : {};
        this.inLat = typeof s.latency === "number" && s.latency > 0 && s.latency < 0.5 ? s.latency : 0;
        this.src = ctx.createMediaStreamSource(this.stream);
      }
      this.rate = ctx.sampleRate;
      if (AudioEng.worklet !== ctx) { await ctx.audioWorklet.addModule(WORKLET); AudioEng.worklet = ctx; }
      this.node = new AudioWorkletNode(ctx, "rec-tap", { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1], channelCount: 1, channelCountMode: "explicit" });
      this.node.port.onmessage = (e) => this.msg(e.data);
      this.sink = ctx.createGain(); this.sink.gain.value = 0;
      this.src.connect(this.node); this.node.connect(this.sink); this.sink.connect(ctx.destination);
    },
    start() { this.chunks = []; this.t0 = null; this.peak = 0; this.node.port.postMessage("start"); },
    stop() {
      return new Promise((res) => {
        const finish = () => {
          const out = new Float32Array(this.chunks.reduce((a, c) => a + c.length, 0)); let o = 0;
          for (const c of this.chunks) { out.set(c, o); o += c.length; }
          res({ samples: out, rate: this.rate, t0: this.t0, peak: this.peak });
        };
        if (!this.node) { finish(); return; }
        this.stopCb = finish; this.node.port.postMessage("stop");
        setTimeout(() => { if (this.stopCb) { this.stopCb = null; finish(); } }, 900);
      });
    },
    msg(d) {
      if (d.type === "data") { if (this.t0 === null) this.t0 = d.t; this.chunks.push(d.buf); if (d.pk > this.peak) this.peak = d.pk; meter(d.pk); }
      else if (d.type === "lvl") meter(d.pk);
      else if (d.type === "stopped") { const f = this.stopCb; this.stopCb = null; if (f) f(); }
    },
    async close() {
      for (const n of [this.src, this.node, this.sink]) { try { if (n) n.disconnect(); } catch (e) { /* ignore */ } }
      if (this.node) this.node.port.onmessage = null;
      if (this.fake) { try { this.fake.stop(); } catch (e) { /* ignore */ } this.fake = null; }
      if (this.stream) { this.stream.getTracks().forEach((t) => t.stop()); this.stream = null; }
      this.src = this.node = this.sink = null;
      await AudioEng.reset(); AudioEng.session("playback"); // iOS: gives the loud speaker back after recording
    },
  };
  function meter(pk) { const m = $("#stMeter i"); if (m) m.style.width = Math.min(100, Math.round(Math.sqrt(pk) * 100)) + "%"; }

  function encodeWav(x, rate) {
    const n = x.length, buf = new ArrayBuffer(44 + n * 2), dv = new DataView(buf), w = (o, s) => { for (let i = 0; i < s.length; i++) dv.setUint8(o + i, s.charCodeAt(i)); };
    w(0, "RIFF"); dv.setUint32(4, 36 + n * 2, true); w(8, "WAVEfmt "); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 1, true);
    dv.setUint32(24, rate, true); dv.setUint32(28, rate * 2, true); dv.setUint16(32, 2, true); dv.setUint16(34, 16, true); w(36, "data"); dv.setUint32(40, n * 2, true);
    for (let i = 0, o = 44; i < n; i++, o += 2) { const s = clamp(x[i], -1, 1); dv.setInt16(o, s < 0 ? s * 0x8000 : s * 0x7fff, true); }
    return new Blob([buf], { type: "audio/wav" });
  }
  function upload(url, blob, onp) {
    return new Promise((res, rej) => {
      const x = new XMLHttpRequest();
      x.open("POST", url); x.timeout = 120000; x.setRequestHeader("X-Dub-Key", st.key); x.setRequestHeader("Content-Type", "audio/wav");
      x.upload.onprogress = (e) => { if (e.lengthComputable) onp(e.loaded / e.total); };
      x.onload = () => { if (x.status !== 200) { rej(new Error("http " + x.status)); return; } try { res(JSON.parse(x.responseText)); } catch (e) { rej(e); } };
      x.onerror = () => rej(new Error("net")); x.ontimeout = () => rej(new Error("timeout")); x.send(blob);
    });
  }

  /* loudness of the spoken parts, so every voice plays equally loud in the preview (the final mix does it properly) */
  function voiceGain(buf) {
    if (buf.vg) return buf.vg;
    const x = buf.getChannelData(0), h = Math.round(buf.sampleRate * 0.02), e = []; let pk = 0;
    for (let i = 0; i + h <= x.length; i += h) { let s = 0; for (let k = i; k < i + h; k++) { s += x[k] * x[k]; const v = Math.abs(x[k]); if (v > pk) pk = v; } e.push(s / h); }
    const top = e.slice().sort((a, b) => b - a)[Math.floor(e.length * 0.03)] || 0, on = e.filter((v) => v > top * 0.05), rms = Math.sqrt(on.reduce((a, v) => a + v, 0) / (on.length || 1));
    return (buf.vg = rms > 1e-4 ? clamp(0.12 / rms, 0.2, Math.min(12, 0.9 / Math.max(pk, 1e-3))) : 1);
  }

  /* when did the voice start and end, compared with the picture */
  function hints(tk, l) {
    const x = tk.samples, hop = Math.round(tk.rate * 0.02), nF = Math.floor(x.length / hop), env = new Float32Array(nF);
    for (let f = 0; f < nF; f++) { let s = 0; for (let i = f * hop; i < (f + 1) * hop; i++) s += x[i] * x[i]; env[f] = Math.sqrt(s / hop); }
    const sorted = Array.from(env).sort((a, b) => a - b), q = (p) => sorted[Math.min(nF - 1, Math.floor(p * nF))] || 0, thr = Math.max(0.006, q(0.1) * 4, q(0.97) * 0.16);
    let on = -1, off = -1, run = 0;
    for (let f = 0; f < nF; f++) if (env[f] > thr) { run++; if (run === 4 && on < 0) on = f - 3; if (run >= 4) off = f; } else run = 0;
    if (on < 0 || tk.peak < 0.015) return [["err", "Ovoz deyarli eşitilmadi. Mikrofonni tekşirib, yaqinroq gapiring."]];
    const ds = tk.vt0 + on * 0.02 - l.s, len = (off + 1 - on) * 0.02, want = l.e - l.s, out = [];
    if (tk.peak > 0.985) out.push(["warn", "Ovoz juda baland, xirillaşi mumkin. Mikrofondan sal uzoqlaşing."]);
    else if (tk.peak < 0.06) out.push(["warn", "Ovoz past. Yaqinroq yoki balandroq gapiring."]);
    if (ds < -0.4) out.push(["warn", `Sal erta boşladingiz (${(-ds).toFixed(1)} s).`]);
    else if (ds > 0.45) out.push(["warn", `Sal keç boşladingiz (${ds.toFixed(1)} s).`]);
    if (len > want * 1.25 + 0.3) out.push(["warn", `Uzunroq çiqdi: ${len.toFixed(1)} s, kerak ${want.toFixed(1)} s. Sal tezroq ayting.`]);
    else if (want > 1.2 && len < want * 0.65 - 0.2) out.push(["warn", `Qisqaroq çiqdi: ${len.toFixed(1)} s, kerak ${want.toFixed(1)} s. Çözibroq, ifoda bilan ayting.`]);
    if (!out.length) out.push(["good", "Zör! Vaqti videoga mos tuşdi."]); else if (out.every(([k]) => k === "warn")) out.push(["", "Kiçik farqlar montajda töğrilanadi. Yoqsa, tasdiqlayvering."]);
    return out;
  }

  /* ---------------------------------------------------------------- stage: one line (mode "line") or the whole ad ("watch") */
  const S = { open: false, mode: "line", ad: null, line: null, voice: "guide", phase: "idle", ws: 0, we: 0, lead: 0, take: null, offsets: [], sources: [], items: null, raf: 0, words: null, sub: null, cd: "", lock: null, pushed: false, run: 0 };
  const VID = () => $("#stv");
  function once(el, ev, ms) { return new Promise((res) => { let t = 0; const f = () => { clearTimeout(t); el.removeEventListener(ev, f); res(true); }; el.addEventListener(ev, f); t = setTimeout(() => { el.removeEventListener(ev, f); res(false); }, ms); }); }
  function seekTo(t) { const v = VID(); if (Math.abs(v.currentTime - t) < 0.015 && v.readyState >= 2) return Promise.resolve(); const p = once(v, "seeked", 4000); v.currentTime = t; return p; }
  function setLoad(text) { const el = $("#stLoad"); el.hidden = text == null; if (text != null) $("#stLoadT").textContent = text; }
  async function loadVideo(a) {
    const v = VID(); if (v.dataset.ad === a.key && v.readyState >= 1) return;
    const mb = (a.files.mp4.size / 1048576).toFixed(0); setLoad("Video yuklanmoqda…");
    v.src = await Media.video(a, (p) => setLoad(`Video yuklanmoqda… ${Math.round(p * 100)}% (${mb} MB, faqat birinçi marta)`));
    v.dataset.ad = a.key; v.load(); await once(v, "loadedmetadata", 15000);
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
    await stopAll(); S.open = false; $("#stage").hidden = true; document.body.style.overflow = "";
    if (S.lock) { S.lock.release().catch(() => {}); S.lock = null; }
    if (S.pushed && !fromPop) { S.pushed = false; history.back(); } else S.pushed = false;
    render();
  }
  window.addEventListener("popstate", () => { if (S.open) closeStage(true); });
  function stopSources() { for (const s of S.sources) { try { s.stop(); } catch (e) { /* ignore */ } } S.sources = []; S.items = null; }
  async function stopAll() {
    S.run++; cancelAnimationFrame(S.raf); stopSources(); VID().pause();
    if (S.phase === "rec" || S.phase === "stopping") { try { await Rec.stop(); } catch (e) { /* ignore */ } }
    if (Rec.src || Rec.stream) await Rec.close();
    $("#stRec").hidden = true; $("#stMeter").hidden = true; setCount("");
  }

  async function openStage(set) {
    await stopAll(); const run = S.run;
    Object.assign(S, { take: null, phase: "loading", offsets: [], sub: undefined }, set); showStage(); renderStage();
    try { await loadVideo(S.ad); if (S.run !== run) return; setLoad("Ovozlar yuklanmoqda…"); await Promise.all(["me", "guide"].map((k) => Media.track(S.ad, k))); }
    catch (e) { if (S.run !== run) return; setLoad(null); S.phase = "error"; renderStage("Yuklab bölmadi. Internetni tekşirib, qayta urinib köring.", "err"); return; }
    if (S.run !== run) return;
    setLoad(null); await seekTo(S.mode === "line" ? S.ws : 0.9); if (S.run !== run) return;
    S.phase = "ready"; renderStage();
  }
  function openLine(id) {
    const l = BY_ID[id]; if (!l) return;
    return openStage({ mode: "line", ad: l.ad, line: l, ws: Math.max(0, l.s - PRE), we: Math.min(l.ad.length - 0.05, l.e + TAIL), lead: Math.max(0, PRE - l.s) });
  }
  function openWatch(voice) { return openStage({ mode: "watch", ad: st.ad, line: null, voice, ws: 0, we: st.ad.length - 0.04, lead: 0, fresh: true }); }

  /* what is heard between two moments of the ad. voice: guide, orig, mine (approved takes) or take (the one just recorded) */
  async function soundOf(voice, from, to) {
    const a = S.ad, W = (buf, o = {}) => Object.assign({ buf, at: 0, from, to, gain: 1 }, o);
    if (voice === "orig") return [W(await Media.track(a, "orig"))];
    const out = [W(await Media.track(a, "me"))];
    if (voice === "guide") { out.push(W(await Media.track(a, "guide"))); return out; }
    for (const l of a.lines) {
      const fresh = voice === "take" && l === S.line; let buf, at;
      if (fresh) { buf = AudioEng.get().createBuffer(1, S.take.samples.length, S.take.rate); buf.getChannelData(0).set(S.take.samples); at = S.take.vt0; }
      else { const t = st.latest[l.id]; if (!t || l.e + 0.6 < from || l.s - 0.3 > to) continue; buf = await Media.take(t); at = t.vt0; }
      const nx = a.lines[l.i + 1], lone = S.mode === "line" && l === S.line; // alone on its stage a take is heard whole
      out.push(W(buf, { at, gain: voiceGain(buf), from: lone ? from : Math.max(from, l.s - 0.35), to: lone ? to : Math.min(to, l.e + 0.7, nx ? Math.max(l.e + 0.1, nx.s + 0.15) : 1e9) }));
    }
    return out;
  }
  /* start the sounds in step with the picture: off = video time minus audio time. Watched all along: if the picture
     stumbles (a slow phone) the sounds are started again at the right place */
  function follow(items) {
    stopSources(); S.items = items; const v = VID(), ctx = AudioEng.ctx, offs = []; let cur = null;
    const step = () => {
      if (S.items !== items || S.phase !== "play" || ctx !== AudioEng.ctx) return;
      if (ctx.state === "running" && !v.paused && !v.seeking && v.readyState >= 2) {
        offs.push(v.currentTime - ctx.currentTime); if (offs.length > 15) offs.shift(); const m = median(offs);
        if (cur === null ? offs.length >= 6 : offs.length === 15 && Math.abs(m - cur) > 0.07) { cur = m; begin(items, m); }
      }
      requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  function begin(items, off) {
    const ctx = AudioEng.ctx, lat = ctx.outputLatency || ctx.baseLatency || 0;
    for (const s of S.sources) { try { s.stop(); } catch (e) { /* ignore */ } } S.sources = [];
    for (const it of items) {
      const from = Math.max(it.from, it.at), to = Math.min(it.to, it.at + it.buf.duration); let T = from - off - lat, bo = from - it.at, dur = to - from;
      const now = ctx.currentTime + 0.03; if (T < now) { bo += now - T; dur -= now - T; T = now; }
      if (dur <= 0.05) continue;
      const src = ctx.createBufferSource(), g = ctx.createGain(); src.buffer = it.buf; src.connect(g); g.connect(ctx.destination);
      g.gain.setValueAtTime(0, T); g.gain.linearRampToValueAtTime(it.gain, T + 0.02); g.gain.setValueAtTime(it.gain, T + dur - 0.03); g.gain.linearRampToValueAtTime(0, T + dur);
      src.start(T, bo, dur); S.sources.push(src);
    }
  }

  async function play(voice, from) {
    AudioEng.session("playback"); AudioEng.resume(); const run = ++S.run, back = S.phase, v = VID(); cancelAnimationFrame(S.raf); v.pause(); stopSources();
    S.voice = voice; S.phase = "loading"; renderStage(); setLoad("Ovoz yuklanmoqda…");
    let items; try { items = await soundOf(voice, from, S.we); } catch (e) { if (S.run !== run) return; setLoad(null); S.phase = back; renderStage("Ovozni yuklab bölmadi. Internetni tekşiring.", "err"); return; }
    if (S.run !== run) return; setLoad(null); await seekTo(from); if (S.run !== run) return;
    v.muted = true; S.phase = "play"; S.back = back; renderStage();
    try { await v.play(); } catch (e) { if (S.run !== run) return; S.phase = back; renderStage("Video öynamadi. Yana bir bor bosing.", "err"); return; }
    if (S.run !== run) return; loop(); follow(items);
  }
  function stopPlay() {
    S.run++; cancelAnimationFrame(S.raf); stopSources(); const v = VID(); v.pause(); setLoad(null); setCount("");
    S.phase = S.mode === "line" ? (S.take ? "review" : S.savedNow ? "saved" : "ready") : "ready"; renderStage();
    if (S.mode === "line") seekTo(S.ws).then(() => paint(S.ws)); else paint(v.currentTime);
  }

  /* called every frame while playing or recording. Before the first frame can move (a line at the very start of the ad)
     time runs below zero, so the count-in is always three seconds */
  function loop() {
    cancelAnimationFrame(S.raf);
    const tick = () => {
      const v = VID(), ctx = AudioEng.ctx; let t = v.currentTime;
      if (S.phase === "rec" && S.hold != null) {
        if (ctx.state !== "running") ctx.resume().catch(() => {});
        t = S.ws - (S.hold - ctx.currentTime);
        if (t >= S.ws) { S.hold = null; v.play().catch(() => stopRec()); t = S.ws; }
      } else if (S.phase === "rec" && !v.paused && !v.seeking && v.readyState >= 2 && ctx && ctx.state === "running") S.offsets.push(t - ctx.currentTime);
      paint(t);
      if (S.phase === "rec" && S.hold == null && (t >= S.we || v.ended)) { stopRec(); return; }
      if (S.phase === "play" && (t >= S.we || v.ended)) { if (S.mode === "watch") S.fresh = true; stopPlay(); return; }
      S.raf = requestAnimationFrame(tick);
    };
    S.raf = requestAnimationFrame(tick);
  }

  async function startRec() {
    if (!["ready", "review", "saved"].includes(S.phase)) return;
    AudioEng.session("play-and-record"); AudioEng.resume(); const run = ++S.run, v = VID(); v.muted = true; S.phase = "arming"; renderStage();
    try { await Rec.open(); }
    catch (e) {
      await Rec.close(); if (S.run !== run) return; S.phase = S.take ? "review" : "ready"; const n = e && e.name;
      renderStage(n === "NotAllowedError" || n === "SecurityError" ? "Mikrofonga ruxsat berilmadi. Brauzer sozlamalarida maqsudjon.com uçun mikrofonni yoqing va sahifani yangilang."
        : n === "NotFoundError" ? "Mikrofon topilmadi." : n === "NoMedia" ? "Bu brauzerda ovoz yozib bölmaydi. Safari yoki Chrome’da oçing." : `Mikrofonni oçib bölmadi${n ? ` (${esc(n)})` : ""}. Sahifani yangilab, qayta urinib köring.`, "err");
      return;
    }
    if (S.run !== run) { await Rec.close(); return; }
    await seekTo(S.ws); if (S.run !== run) { await Rec.close(); return; }
    S.offsets = []; S.take = null; S.savedNow = false; Rec.start(); S.phase = "rec"; S.hold = S.lead > 0.02 ? AudioEng.ctx.currentTime + S.lead : null; renderStage();
    $("#stRec").hidden = false; $("#stMeter").hidden = false;
    if (S.hold == null) { try { await v.play(); } catch (e) { await stopRec(); renderStage("Video öynamadi. Qayta urinib köring.", "err"); return; } }
    loop();
  }
  async function stopRec() {
    if (S.phase !== "rec") return;
    S.phase = "stopping"; cancelAnimationFrame(S.raf); const run = S.run; VID().pause(); setCount(""); $("#stRec").hidden = true; $("#stMeter").hidden = true;
    const r = await Rec.stop(), off = median(S.offsets), inLat = Rec.inLat; await Rec.close(); if (S.run !== run) return;
    if (!r.samples.length || r.t0 == null || off == null) { S.phase = "ready"; renderStage("Yozib bölmadi. Qayta urinib köring.", "err"); return; }
    S.take = { samples: r.samples, rate: r.rate, vt0: r.t0 - inLat + off, dur: r.samples.length / r.rate, peak: r.peak };
    S.phase = "review"; renderStage(); await seekTo(S.ws); paint(S.ws);
  }
  async function approve() {
    if (S.phase !== "review" || !S.take) return;
    const l = S.line, tk = S.take, run = S.run, wav = encodeWav(tk.samples, tk.rate); S.phase = "saving"; renderStage();
    const q = new URLSearchParams({ line: l.id, rate: String(tk.rate), dur: tk.dur.toFixed(3), vt0: tk.vt0.toFixed(4), peak: tk.peak.toFixed(3) });
    try {
      const r = await upload(API + "/api/takes?" + q, wav, (p) => { const b = $("#saveBtn"); if (b) b.textContent = `Saqlanmoqda… ${Math.round(p * 100)}%`; });
      Media.store(`${API}/api/takes/${r.take.id}/audio`, wav); if (S.run === run) { S.take = null; S.savedNow = true; S.phase = "saved"; }
      setTakes(st.takes.concat([r.take])); if (S.run === run) renderStage(); toast("✓ Tasdiqlandi va saqlandi");
    } catch (e) { if (S.run === run) { S.phase = "review"; renderStage("Saqlab bölmadi. Internetni tekşirib, yana “Tasdiqlaş”ni bosing.", "err"); } }
  }
  async function removeTake() {
    const t = st.latest[S.line.id]; if (!t || !window.confirm("Tasdiqlangan ovozni öçirasizmi?")) return;
    try { await api(`/api/takes/${t.id}/remove`, { method: "POST" }); S.savedNow = false; if (S.phase === "saved") S.phase = "ready"; setTakes(st.takes.filter((x) => x.id !== t.id)); renderStage(); toast("Öçirildi"); }
    catch (e) { toast("Bölmadi. Qayta urinib köring."); }
  }
  function go(dir) {
    if (S.phase === "rec" || S.phase === "saving") return; S.savedNow = false;
    if (S.mode === "line") { const n = S.ad.lines[S.line.i + dir]; if (n) openLine(n.id); return; }
    const a = st.ads[st.ads.indexOf(S.ad) + dir]; if (a) { pick(a.key); openWatch(S.voice === "orig" && !a.orig ? "guide" : S.voice); }
  }
  function pick(key) { st.ad = st.ads.find((a) => a.key === key) || st.ad; LS.set("dubad.ad", st.ad.key); }

  /* ---------------------------------------------------------------- drawing the stage */
  const spansHTML = (spans) => spans.map((sp, i) => `<span class="ch" data-c="${i}">` + sp.t.split(/\s+/).map((w) => `<span class="w">${esc(w)}</span>`).join(" ") + `</span>`).join("");
  function bindWords(root, spans) { S.words = spans.map((sp, i) => { const els = $$(`.ch[data-c="${i}"] .w`, root); els.n = -1; return { sp, els }; }); }
  function setCount(txt, go1) { if (S.cd === txt) return; S.cd = txt; $("#stCount").innerHTML = txt ? `<span class="${go1 ? "go" : ""}">${esc(txt)}</span>` : ""; }
  function paint(t) {
    const live = S.phase === "rec" || S.phase === "play", bar = $("#sbar i");
    if (S.mode === "watch") {
      const cur = S.ad.lines.find((l) => t >= l.s - 0.12 && t <= l.e + 0.25) || null, box = $("#sub"), sk = $("#seek");
      if (cur !== S.sub && box) {
        S.sub = cur; S.words = null; box.innerHTML = cur ? `<div style="--c:${S.ad.color}"><div class="who">${cur.id}${S.voice === "mine" && !st.latest[cur.id] ? " <i>· hali yozilmagan</i>" : ""}</div><div class="bigline live">${spansHTML(cur.spans)}</div></div>` : "";
        if (cur) bindWords(box, cur.spans);
      }
      if (sk && document.activeElement !== sk) sk.value = t; const tm = $("#tm"); if (tm) tm.textContent = `${fmt(t)} / ${fmt(S.ad.length)}`;
    } else {
      const l = S.line, d = l.s - t; if (bar) bar.style.width = (live ? clamp((t - l.s) / (l.e - l.s), 0, 1) * 100 : 0) + "%";
      const cue = $("#cuePrev"), pl = S.ad.lines[l.i - 1]; if (cue && pl) cue.classList.toggle("on", live && t >= pl.s - 0.1 && t <= pl.e + 0.2);
      if (live && d > 0 && d <= 3.05) setCount(String(Math.ceil(d - 0.05))); else if (S.phase === "rec" && d <= 0 && d > -0.5) setCount("Gapiring!", true); else setCount("");
      if (S.phase === "rec") $("#stRecT").textContent = fmt(Math.max(0, t - S.ws + S.lead));
    }
    for (const { sp, els } of S.words || []) {
      const p = live ? (t - sp.s) / Math.max(0.2, sp.e - sp.s) : 1, n = p <= 0 ? 0 : p >= 1 ? els.length : Math.ceil(p * els.length);
      if (els.n !== n) { els.forEach((el, k) => el.classList.toggle("on", k < n)); els.n = n; }
    }
  }
  const btn = (act, label, cls = "", extra = "") => `<button type="button" class="btn ${cls}" data-act="${act}" ${extra}>${label}</button>`;
  function renderStage(msg, kind) {
    if (!S.open) return; const a = S.ad, ph = S.phase, body = $("#stBody"), m = msg ? `<div class="hint ${kind || ""}">${msg}</div>` : "";
    if (S.mode === "watch") {
      const i = st.ads.indexOf(a), d = done(a.lines), busy = ph === "loading";
      $("#stTitle").innerHTML = `<b>${i + 1} · ${esc(a.title)}</b>`; $("#stPrev").disabled = i <= 0; $("#stNext").disabled = i >= st.ads.length - 1; $("#stTag").textContent = "";
      const v = (k, label) => btn("voice", label, S.voice === k ? "on" : "", `data-arg="${k}" aria-pressed="${S.voice === k}"${busy ? " disabled" : ""}`);
      body.innerHTML = `<input class="seek" id="seek" type="range" min="0" max="${(a.length - 0.05).toFixed(2)}" step="0.01" value="0" aria-label="Vaqt"><div class="sub" id="sub"></div>${m}
        <div class="acts">${ph === "play" ? btn("stop", "■ Töxtatiş", "wide") : ph === "error" ? btn("retry", "Qayta uriniş", "wide primary") : btn("go", busy ? "Yuklanmoqda…" : "▶ Boşlaş", "primary wide", busy ? "disabled" : "")}</div>
        <div class="row3">${v("guide", "Namuna")}${a.orig ? v("orig", "Asl ovoz") : ""}${v("mine", `Men · ${d}/${a.lines.length}`)}</div><p class="meta" id="tm"></p>`;
      $("#seek").addEventListener("input", (e) => scrub(Number(e.target.value))); $("#seek").addEventListener("change", (e) => e.target.blur());
      S.sub = undefined; paint(VID().currentTime); return;
    }
    const l = S.line, t = st.latest[l.id], i = l.i, n = a.lines.length, last = i === n - 1, pl = a.lines[i - 1], nl = a.lines[i + 1];
    $("#stTitle").innerHTML = `<b>${l.id}</b> · ${esc(a.title)} · ${i + 1}/${n}`; $("#stPrev").disabled = i <= 0; $("#stNext").disabled = last; $("#stTag").textContent = l.free ? "labsiz" : "labga qarab";
    let h = pl ? `<div class="cue" id="cuePrev" style="--c:${a.color}">Oldin: ${esc(pl.text)}</div>` : "";
    h += `<div style="--c:${a.color};display:grid;gap:8px"><div class="who">${(l.e - l.s).toFixed(1)} s</div><div class="bigline${ph === "rec" ? " live" : ""}" id="big">${spansHTML(l.spans)}</div><div class="sbar" id="sbar"><i></i></div></div>`;
    if (ph !== "rec" && ph !== "review") h += `<div class="hint dir">🎭 ${esc(l.hint)}</div>`;
    h += m + `<div class="acts">`;
    if (ph === "loading" || ph === "arming" || ph === "stopping") h += btn("noop", ph === "arming" ? "Mikrofon oçilmoqda…" : "Bir soniya…", "wide", "disabled");
    else if (ph === "error") h += btn("retry", "Qayta uriniş", "wide primary");
    else if (ph === "rec") h += btn("stoprec", "■ Töxtatiş", "wide rec");
    else if (ph === "play") h += btn("stop", "■ Töxtatiş", "wide");
    else if (ph === "saving") h += `<button class="btn wide" id="saveBtn" disabled>Saqlanmoqda… 0%</button>`;
    else if (ph === "review") h += btn("playtake", "▶ Tinglaş") + btn("rec", "↺ Qayta yoziş") + btn("approve", "✓ Tasdiqlaş", "wide ok");
    else if (ph === "saved") h += (last ? btn("close", "Röyxatga qaytiş", "wide primary") : btn("next", "Keyingi gap →", "wide primary")) + btn("playsaved", "▶ Tinglaş") + btn("rec", "↺ Qayta yoziş");
    else h += btn("guide", "▶ Namuna", l.orig ? "" : "wide") + (l.orig ? btn("orig", "▶ Asl ovoz") : "") + btn("rec", t ? "● Qayta yoziş" : "● Yoziş", "rec wide");
    h += `</div>`;
    if (ph === "review") h += `<canvas class="wave" id="wave" aria-label="Ovoz tölqini"></canvas><p class="meta">Sariq oraliq: şu gap aytiladigan vaqt.</p>` + hints(S.take, l).map(([k, x]) => `<div class="hint ${k}">${x}</div>`).join("");
    if (t && (ph === "ready" || ph === "saved")) h += `<div class="saved"><span><b>✓ Tasdiqlangan</b> · ${fmtWhen(t.created)}</span><span style="display:flex;gap:8px">${ph === "ready" ? btn("playsaved", "▶ Tinglaş", "small") : ""}${btn("remove", "Öçiriş", "small ghost")}</span></div>`;
    if (nl) h += `<div class="cue">Keyin: ${esc(nl.text)}</div>`;
    h += `<p class="keys"><kbd>Probel</kbd> yoziş, töxtatiş, tinglaş · <kbd>Enter</kbd> tasdiqlaş, keyingi gap · <kbd>R</kbd> qayta yoziş · <kbd>N</kbd> namuna${l.orig ? " · <kbd>A</kbd> asl ovoz" : ""}</p>`;
    body.innerHTML = h; bindWords(body, l.spans); S.cd = null; setCount(""); if (ph === "review") wave(S.take, l); if (ph !== "rec") paint(VID().currentTime);
  }
  async function scrub(t) { if (S.phase === "play") { play(S.voice, t); return; } S.fresh = false; VID().currentTime = t; paint(t); }
  function wave(tk, l) {
    const cv = $("#wave"), dpr = window.devicePixelRatio || 1, w = cv.clientWidth || 600, h = cv.clientHeight || 72; cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
    const g = cv.getContext("2d"), X = (t) => ((t - tk.vt0) / tk.dur) * w, x = tk.samples, q = x.length / w; g.scale(dpr, dpr); g.fillStyle = "rgba(242,210,122,.18)";
    for (const sp of l.spans) g.fillRect(X(sp.s), 0, Math.max(2, X(sp.e) - X(sp.s)), h); g.fillStyle = l.ad.color;
    for (let px = 0; px < w; px++) { let pk = 0; for (let k = Math.floor(px * q), b = Math.min(x.length, Math.floor((px + 1) * q)); k < b; k++) { const v = Math.abs(x[k]); if (v > pk) pk = v; } const hh = Math.max(1, Math.sqrt(pk) * (h - 10)); g.fillRect(px, (h - hh) / 2, 1, hh); }
  }

  /* ---------------------------------------------------------------- events */
  const ACTS = {
    home: () => { if (S.open) closeStage(false); window.scrollTo(0, 0); }, reload: () => start(),
    logout: () => lock(), ad: (k) => { pick(k); render(); window.scrollTo(0, 0); }, line: (id) => openLine(id), watch: (v) => openWatch(v),
    close: () => closeStage(false), prev: () => go(-1), next: () => go(1), retry: () => (S.mode === "line" ? openLine(S.line.id) : openWatch(S.voice)),
    guide: () => play("guide", S.ws), orig: () => play("orig", S.ws), playtake: () => play("take", S.ws), playsaved: () => play("mine", S.ws),
    rec: () => startRec(), stoprec: () => stopRec(), stop: () => stopPlay(), approve: () => approve(), remove: () => removeTake(),
    go: () => { const t = S.fresh || VID().currentTime > S.we - 0.3 ? 0 : VID().currentTime; S.fresh = false; play(S.voice, t); },
    voice: (v) => { if (S.phase === "play") play(v, VID().currentTime); else { S.voice = v; renderStage(); } },
    noop: () => {},
  };
  document.addEventListener("click", (e) => { const b = e.target.closest("[data-act]"); if (!b || b.disabled) return; e.preventDefault(); if (b.blur) b.blur(); ACTS[b.dataset.act](b.dataset.arg); });
  document.addEventListener("keydown", (e) => {
    if (!S.open || e.metaKey || e.ctrlKey || e.altKey || e.repeat) return; const ph = S.phase, k = e.key.toLowerCase(), idle = ["ready", "review", "saved"].includes(ph); let f = null;
    if (k === "escape") f = () => closeStage(false);
    else if (S.mode === "watch") { if (k === " ") f = ph === "play" ? stopPlay : ph === "ready" ? ACTS.go : null; }
    else if (k === " ") f = ph === "rec" ? stopRec : ph === "play" ? stopPlay : ph === "ready" ? startRec : ph === "review" ? ACTS.playtake : ph === "saved" ? ACTS.playsaved : null;
    else if (k === "enter") f = ph === "review" ? approve : ph === "saved" ? (S.line.i < S.ad.lines.length - 1 ? ACTS.next : ACTS.close) : null;
    else if (k === "r" && idle) f = startRec;
    else if (k === "n" && (idle || ph === "play")) f = ACTS.guide;
    else if (k === "a" && S.line.orig && (idle || ph === "play")) f = ACTS.orig;
    else if (k === "arrowleft" && ph !== "rec") f = ACTS.prev;
    else if (k === "arrowright" && ph !== "rec") f = ACTS.next;
    if (f) { e.preventDefault(); f(); } else if (k === " ") e.preventDefault();
  });
  document.addEventListener("visibilitychange", () => { if (document.visibilityState !== "hidden" || !S.open) return; if (S.phase === "play") stopPlay(); if (S.phase === "rec") stopRec(); });
  window.addEventListener("beforeunload", (e) => { if (S.open && S.take) e.preventDefault(); });
  window.addEventListener("resize", () => { if (S.open && S.phase === "review" && S.take) wave(S.take, S.line); });

  start();
  if (isLocal) window.__ad = { st, S, BY_ID, AudioEng, Media, API }; // for the local tests
})();
