-- DocX 委托贷款审单台 · SQLite 建表脚本
-- 用法：python deploy/init_db.py  （幂等，可重复执行）
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS cases (
  id            TEXT PRIMARY KEY,
  name          TEXT NOT NULL,
  applicant     TEXT,
  apply_amount  REAL,
  status        TEXT NOT NULL DEFAULT 'draft',
  verdict       TEXT,
  config_json   TEXT NOT NULL DEFAULT '{}',
  review_json   TEXT,
  extraction_json TEXT,
  created_at    TEXT NOT NULL,
  updated_at    TEXT
);

CREATE TABLE IF NOT EXISTS case_files (
  id        TEXT PRIMARY KEY,
  case_id   TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  name      TEXT NOT NULL,
  stored    TEXT NOT NULL,
  size      INTEGER NOT NULL DEFAULT 0,
  kind      TEXT,
  pages_json TEXT,
  added_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_case_files_case ON case_files(case_id);

CREATE TABLE IF NOT EXISTS extractions (
  case_id   TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  field     TEXT NOT NULL,
  value     REAL,
  text_value TEXT,
  file_id   TEXT,
  page      INTEGER,
  quote     TEXT,
  raw       TEXT
);
CREATE INDEX IF NOT EXISTS ix_extractions_case ON extractions(case_id, field);

CREATE TABLE IF NOT EXISTS gate_results (
  case_id   TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  gate      TEXT NOT NULL,
  name      TEXT,
  grp       TEXT,
  status    TEXT,
  note      TEXT,
  evidence_json TEXT,
  updated_at TEXT,
  PRIMARY KEY (case_id, gate)
);

CREATE TABLE IF NOT EXISTS skills (
  id        TEXT PRIMARY KEY,
  name      TEXT NOT NULL,
  grp       TEXT,
  enabled   INTEGER NOT NULL DEFAULT 1,
  config_json TEXT NOT NULL DEFAULT '{}',
  card_md   TEXT,
  updated_at TEXT
);

CREATE TABLE IF NOT EXISTS model_endpoints (
  id        TEXT PRIMARY KEY,
  name      TEXT NOT NULL,
  base_url  TEXT,
  model     TEXT,
  key_ref   TEXT,
  temperature REAL DEFAULT 0.1,
  timeout_s INTEGER DEFAULT 60,
  retries   INTEGER DEFAULT 2,
  enabled   INTEGER NOT NULL DEFAULT 1,
  last_ok   INTEGER,
  checked_at TEXT
);

CREATE TABLE IF NOT EXISTS adjudications (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  case_id   TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  gate      TEXT,
  decision  TEXT NOT NULL,
  operator  TEXT,
  reason    TEXT,
  ts        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_adj_case ON adjudications(case_id);

CREATE TABLE IF NOT EXISTS settings (
  k         TEXT PRIMARY KEY,
  v         TEXT NOT NULL,
  updated_at TEXT
);

CREATE TABLE IF NOT EXISTS audit (
  id        INTEGER PRIMARY KEY AUTOINCREMENT,
  ts        TEXT NOT NULL,
  actor     TEXT,
  action    TEXT NOT NULL,
  target    TEXT,
  payload_json TEXT
);
CREATE INDEX IF NOT EXISTS ix_audit_target ON audit(target);

CREATE TABLE IF NOT EXISTS schema_meta (
  k TEXT PRIMARY KEY,
  v TEXT
);
INSERT OR IGNORE INTO schema_meta(k, v) VALUES ('version', '1');
