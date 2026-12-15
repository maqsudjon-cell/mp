// aifu-dub: the small API behind maqsudjon.com/dub (AIFU Edition dubbing studio, four options:
// 1. Forrest Gump, lines 1.01..B.09, videos S1..S4; 2. The Wild Robot, lines R1.01..R3.15, videos R1..R3;
// 3. Kung Fu Panda, lines P1.01..P4.12, videos P1..P4; 4. Rick and Morty, lines M1.01..M3.48, videos M1..M3).
// KV "MEDIA": scene videos (video/S1..S4, video/R1..R3, video/P1..P4, video/M1..M3) and recorded takes (take/<id>, WAV).
// D1 "DB": one row per approved take. The newest "ok" take of a line is the one used in the final mix.
// Every route except /api/health needs the group code in the X-Dub-Key header (secret DUB_CODE).

const LINE_RE = /^(?:[RPM]?[1-6]|B)\.\d{2}$/;
const NAME_RE = /^[A-Za-zÀ-ɏʻ‘’' -]{2,24}$/;
const ID_RE = /^[a-z0-9-]{8,40}$/;
const MAX_TAKE = 12 * 1024 * 1024;

function corsHeaders(req, env) {
  const origin = req.headers.get("Origin") || "";
  const allowed = (env.ALLOWED_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);
  const h = {
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "X-Dub-Key, Content-Type",
    "Access-Control-Expose-Headers": "X-Size",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin",
  };
  if (allowed.includes(origin)) h["Access-Control-Allow-Origin"] = origin;
  return h;
}

function json(data, status, h) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...h },
  });
}

function authed(req, env) {
  const got = (req.headers.get("X-Dub-Key") || "").trim().toLowerCase();
  const want = (env.DUB_CODE || "").trim().toLowerCase();
  if (!want || got.length !== want.length) return false;
  let d = 0;
  for (let i = 0; i < want.length; i++) d |= got.charCodeAt(i) ^ want.charCodeAt(i);
  return d === 0;
}

function num(v, lo, hi) {
  const x = Number(v);
  return Number.isFinite(x) && x >= lo && x <= hi ? x : null;
}

function newId() {
  const r = crypto.getRandomValues(new Uint8Array(6));
  return Date.now().toString(36) + "-" + [...r].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function listTakes(env) {
  const { results } = await env.DB.prepare(
    "SELECT id, line, person, created, bytes, rate, dur, vt0, peak, flag, note FROM takes WHERE status = 'ok' ORDER BY created"
  ).all();
  return results;
}

async function addTake(req, env, url) {
  const q = url.searchParams;
  const line = q.get("line") || "";
  const person = (q.get("person") || "").trim();
  if (!LINE_RE.test(line)) return [400, { error: "line" }];
  if (!NAME_RE.test(person)) return [400, { error: "person" }];
  const len = Number(req.headers.get("Content-Length") || "0");
  if (len > MAX_TAKE) return [413, { error: "too big" }];
  const body = await req.arrayBuffer();
  if (body.byteLength < 1000 || body.byteLength > MAX_TAKE) return [400, { error: "size" }];
  const head = new Uint8Array(body, 0, 12);
  const tag = String.fromCharCode(...head.slice(0, 4)) + String.fromCharCode(...head.slice(8, 12));
  if (tag !== "RIFFWAVE") return [400, { error: "wav" }];
  const id = newId();
  const row = {
    id, line, person,
    created: Date.now(),
    bytes: body.byteLength,
    rate: num(q.get("rate"), 8000, 192000),
    dur: num(q.get("dur"), 0, 300),
    vt0: num(q.get("vt0"), -10, 400),
    peak: num(q.get("peak"), 0, 1),
    ua: (req.headers.get("User-Agent") || "").slice(0, 160),
  };
  await env.MEDIA.put("take/" + id, body, { metadata: { line, person, bytes: row.bytes } });
  await env.DB.prepare(
    "INSERT INTO takes (id, line, person, created, bytes, rate, dur, vt0, peak, ua) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
  ).bind(row.id, row.line, row.person, row.created, row.bytes, row.rate, row.dur, row.vt0, row.peak, row.ua).run();
  delete row.ua;
  return [200, { take: { ...row, flag: 0, note: null } }];
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const h = corsHeaders(req, env);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: h });
    const p = url.pathname.replace(/\/+$/, "");
    try {
      if (p === "/api/health") return json({ ok: true }, 200, h);
      if (!p.startsWith("/api/")) return json({ error: "not found" }, 404, h);
      if (!authed(req, env)) return json({ error: "code" }, 401, h);

      if (p === "/api/check") return json({ ok: true }, 200, h);

      if (p === "/api/takes" && req.method === "GET") return json({ takes: await listTakes(env) }, 200, h);

      if (p === "/api/takes" && req.method === "POST") {
        const [status, data] = await addTake(req, env, url);
        return json(data, status, h);
      }

      let m = p.match(/^\/api\/takes\/([^/]+)\/audio$/);
      if (m && req.method === "GET") {
        if (!ID_RE.test(m[1])) return json({ error: "id" }, 400, h);
        const body = await env.MEDIA.get("take/" + m[1], { type: "stream" });
        if (!body) return json({ error: "not found" }, 404, h);
        return new Response(body, {
          headers: { "Content-Type": "audio/wav", "Cache-Control": "private, max-age=31536000, immutable", ...h },
        });
      }

      m = p.match(/^\/api\/takes\/([^/]+)\/(remove|flag)$/);
      if (m && req.method === "POST") {
        if (!ID_RE.test(m[1])) return json({ error: "id" }, 400, h);
        if (m[2] === "remove") {
          const r = await env.DB.prepare("UPDATE takes SET status = 'removed' WHERE id = ?").bind(m[1]).run();
          return json({ ok: r.meta.changes > 0 }, 200, h);
        }
        let b = {};
        try { b = await req.json(); } catch (e) { /* empty body */ }
        const flag = b.flag ? 1 : 0;
        const note = typeof b.note === "string" ? b.note.slice(0, 200) : null;
        const r = await env.DB.prepare("UPDATE takes SET flag = ?, note = ? WHERE id = ?").bind(flag, note, m[1]).run();
        return json({ ok: r.meta.changes > 0 }, 200, h);
      }

      m = p.match(/^\/api\/video\/(S[1-4]|[RPM][1-6])$/);
      if (m && req.method === "GET") {
        const r = await env.MEDIA.getWithMetadata("video/" + m[1], { type: "stream" });
        if (!r || !r.value) return json({ error: "not found" }, 404, h);
        const size = r.metadata && r.metadata.size ? String(r.metadata.size) : "";
        return new Response(r.value, {
          headers: { "Content-Type": "video/mp4", "Cache-Control": "private, max-age=86400", "X-Size": size, ...h },
        });
      }

      return json({ error: "not found" }, 404, h);
    } catch (e) {
      return json({ error: "server", detail: String((e && e.message) || e).slice(0, 200) }, 500, h);
    }
  },
};
