// aifu-dub-ad: the small API behind maqsudjon.com/dub/ad, the owner's own dubbing room. It shares nothing with the
// group's studio (_dub/worker): its own KV, its own table, its own code.
// KV "MEDIA": data (the script, JSON), media/<file> (videos and sound tracks) and take/<id> (recorded lines, WAV).
// D1 "DB": one row per approved take; the newest "ok" take of a line is the one used in the final mix.
// Every route except /api/health needs the owner's code in the X-Dub-Key header (secret AD_CODE).

const LINE_RE = /^A[1-9]\.\d{2}$/;
const FILE_RE = /^A[1-9]\.(mp4|me\.flac|guide\.flac|orig\.flac)$/;
const TYPES = { mp4: "video/mp4", flac: "audio/flac" };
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

// letters and digits only, so "Tiiit 4821" and "tiiit-4821" are the same code
const plain = (s) => String(s || "").toLowerCase().replace(/[^a-z0-9]/g, "");
function authed(req, env) {
  const got = plain(req.headers.get("X-Dub-Key")), want = plain(env.AD_CODE);
  if (want.length < 8 || got.length !== want.length) return false;
  let d = 0;
  for (let i = 0; i < want.length; i++) d |= got.charCodeAt(i) ^ want.charCodeAt(i);
  return d === 0;
}

function num(v, lo, hi) {
  const x = Number(v);
  return v !== null && v !== "" && Number.isFinite(x) && x >= lo && x <= hi ? x : null;
}

function newId() {
  const r = crypto.getRandomValues(new Uint8Array(6));
  return Date.now().toString(36) + "-" + [...r].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function addTake(req, env, url) {
  const q = url.searchParams, line = q.get("line") || "";
  if (!LINE_RE.test(line)) return [400, { error: "line" }];
  if (Number(req.headers.get("Content-Length") || "0") > MAX_TAKE) return [413, { error: "too big" }];
  const body = await req.arrayBuffer();
  if (body.byteLength < 1000 || body.byteLength > MAX_TAKE) return [400, { error: "size" }];
  const head = new Uint8Array(body, 0, 12);
  if (String.fromCharCode(...head.slice(0, 4), ...head.slice(8, 12)) !== "RIFFWAVE") return [400, { error: "wav" }];
  const row = {
    id: newId(), line, created: Date.now(), bytes: body.byteLength,
    rate: num(q.get("rate"), 8000, 192000), dur: num(q.get("dur"), 0, 300), vt0: num(q.get("vt0"), -15, 400), peak: num(q.get("peak"), 0, 1),
  };
  if (row.vt0 === null || row.dur === null) return [400, { error: "time" }];
  await env.MEDIA.put("take/" + row.id, body, { metadata: { line, bytes: row.bytes } });
  await env.DB.prepare("INSERT INTO takes (id, line, created, bytes, rate, dur, vt0, peak) VALUES (?, ?, ?, ?, ?, ?, ?, ?)")
    .bind(row.id, row.line, row.created, row.bytes, row.rate, row.dur, row.vt0, row.peak).run();
  return [200, { take: row }];
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url), h = corsHeaders(req, env);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: h });
    const p = url.pathname.replace(/\/+$/, "");
    try {
      if (p === "/api/health") return json({ ok: true }, 200, h);
      if (!p.startsWith("/api/")) return json({ error: "not found" }, 404, h);
      if (!authed(req, env)) return json({ error: "code" }, 401, h);

      if (p === "/api/data" && req.method === "GET") {
        const [data, { results }] = await Promise.all([
          env.MEDIA.get("data", { type: "json" }),
          env.DB.prepare("SELECT id, line, created, bytes, rate, dur, vt0, peak FROM takes WHERE status = 'ok' ORDER BY created").all(),
        ]);
        return data ? json({ ...data, takes: results }, 200, h) : json({ error: "no data" }, 404, h);
      }

      let m = p.match(/^\/api\/media\/([^/]+)$/);
      if (m && req.method === "GET") {
        if (!FILE_RE.test(m[1])) return json({ error: "name" }, 400, h);
        const r = await env.MEDIA.getWithMetadata("media/" + m[1], { type: "stream" });
        if (!r || !r.value) return json({ error: "not found" }, 404, h);
        return new Response(r.value, {
          headers: {
            "Content-Type": TYPES[m[1].split(".").pop()], "Cache-Control": "private, max-age=86400",
            "X-Size": r.metadata && r.metadata.size ? String(r.metadata.size) : "", ...h,
          },
        });
      }

      if (p === "/api/takes" && req.method === "POST") {
        const [status, data] = await addTake(req, env, url);
        return json(data, status, h);
      }

      m = p.match(/^\/api\/takes\/([^/]+)\/(audio|remove)$/);
      if (m) {
        if (!ID_RE.test(m[1])) return json({ error: "id" }, 400, h);
        if (m[2] === "audio" && req.method === "GET") {
          const body = await env.MEDIA.get("take/" + m[1], { type: "stream" });
          if (!body) return json({ error: "not found" }, 404, h);
          return new Response(body, { headers: { "Content-Type": "audio/wav", "Cache-Control": "private, max-age=31536000, immutable", ...h } });
        }
        if (m[2] === "remove" && req.method === "POST") {
          const r = await env.DB.prepare("UPDATE takes SET status = 'removed' WHERE id = ?").bind(m[1]).run();
          return json({ ok: r.meta.changes > 0 }, 200, h);
        }
      }
      return json({ error: "not found" }, 404, h);
    } catch (e) {
      return json({ error: "server", detail: String((e && e.message) || e).slice(0, 200) }, 500, h);
    }
  },
};
