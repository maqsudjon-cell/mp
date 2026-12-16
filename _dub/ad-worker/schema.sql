-- One row per approved take of the owner's own lines (A1.01 ...). The newest 'ok' take of a line wins.
CREATE TABLE IF NOT EXISTS takes (
  id      TEXT PRIMARY KEY,
  line    TEXT NOT NULL,
  created INTEGER NOT NULL,          -- ms since epoch
  bytes   INTEGER NOT NULL,
  rate    INTEGER,                   -- WAV sample rate
  dur     REAL,                      -- seconds
  vt0     REAL,                      -- time in the ad of the take's first sample (can be below 0: the count-in)
  peak    REAL,                      -- 0..1
  status  TEXT NOT NULL DEFAULT 'ok' -- ok | removed
);
CREATE INDEX IF NOT EXISTS takes_line ON takes (line, created);
