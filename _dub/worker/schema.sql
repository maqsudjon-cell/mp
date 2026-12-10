-- One row per approved take. Uploading a take is approving it; the newest 'ok' take of a line wins.
CREATE TABLE IF NOT EXISTS takes (
  id      TEXT PRIMARY KEY,
  line    TEXT NOT NULL,             -- script line id, e.g. 2.03 or B.05
  person  TEXT NOT NULL,             -- who recorded it
  created INTEGER NOT NULL,          -- ms since epoch
  bytes   INTEGER NOT NULL,
  rate    INTEGER,                   -- WAV sample rate
  dur     REAL,                      -- seconds
  vt0     REAL,                      -- scene-video time of the first sample (sync anchor)
  peak    REAL,                      -- 0..1
  status  TEXT NOT NULL DEFAULT 'ok',-- ok | removed
  flag    INTEGER NOT NULL DEFAULT 0,-- 1 = the group asked for a redo
  note    TEXT,
  ua      TEXT
);
CREATE INDEX IF NOT EXISTS takes_line ON takes (line, created);
