import sqlite3
import threading
from contextlib import contextmanager
from . import config

_lock = threading.Lock()

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS courses (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, source_path TEXT UNIQUE,
  lecturer TEXT, bible_file_id INTEGER, created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS files (
  id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id),
  rel_path TEXT NOT NULL, abs_path TEXT NOT NULL, origin TEXT DEFAULT 'scan',
  sha256 TEXT, size INTEGER, mtime REAL, doc_type TEXT, doc_type_confirmed INTEGER DEFAULT 0,
  status TEXT DEFAULT 'ok', note TEXT, n_chunks INTEGER DEFAULT 0,
  ingested_at TEXT DEFAULT (datetime('now','localtime')), UNIQUE(course_id, rel_path));
CREATE TABLE IF NOT EXISTS chunks (
  id INTEGER PRIMARY KEY, file_id INTEGER NOT NULL REFERENCES files(id) ON DELETE CASCADE,
  course_id INTEGER NOT NULL, loc_type TEXT, loc INTEGER, text TEXT NOT NULL);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(norm, tokenize='unicode61');
CREATE TABLE IF NOT EXISTS exams (
  id INTEGER PRIMARY KEY, course_id INTEGER, kind TEXT, topic TEXT,
  public_json TEXT NOT NULL, secret_json TEXT NOT NULL,
  created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS attempts (
  id INTEGER PRIMARY KEY, exam_id INTEGER NOT NULL REFERENCES exams(id),
  status TEXT DEFAULT 'writing', draft TEXT DEFAULT '', answer TEXT,
  started_at REAL, submitted_at REAL, word_count INTEGER, cut_at INTEGER,
  score REAL, grade_json TEXT);
CREATE TABLE IF NOT EXISTS mistakes (
  id INTEGER PRIMARY KEY, course_id INTEGER, attempt_id INTEGER, date TEXT DEFAULT (date('now','localtime')),
  issue TEXT, error_type TEXT, component_score REAL, component_max REAL, note TEXT);
CREATE TABLE IF NOT EXISTS issue_results (
  id INTEGER PRIMARY KEY, attempt_id INTEGER, course_id INTEGER, issue TEXT, points REAL, got REAL,
  identified INTEGER, ts REAL);
CREATE TABLE IF NOT EXISTS questions (
  id INTEGER PRIMARY KEY, course_id INTEGER, topic TEXT, question TEXT NOT NULL, short_answer TEXT,
  status TEXT DEFAULT 'red', last_date TEXT, source TEXT, source_ref TEXT,
  created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY, kind TEXT, status TEXT, result TEXT, error TEXT,
  created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS api_usage (
  id INTEGER PRIMARY KEY, ts TEXT DEFAULT (datetime('now','localtime')), task TEXT, model TEXT,
  input_tokens INTEGER, output_tokens INTEGER, cache_write INTEGER, cache_read INTEGER,
  cost_usd REAL, ref TEXT);
"""


def connect():
    conn = sqlite3.connect(config.DB_PATH, check_same_thread=False, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def tx():
    with _lock:
        conn = connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()


def query(sql, args=()):
    conn = connect()
    try:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()


def one(sql, args=()):
    rows = query(sql, args)
    return rows[0] if rows else None


def init():
    with tx() as c:
        c.executescript(SCHEMA)
        _backfill_issue_results(c)


def _backfill_issue_results(c):
    """מבחנים שנבדקו לפני שלב 2: ממלא issue_results מתוך grade_json."""
    import json
    rows = c.execute("SELECT a.id, a.grade_json, a.submitted_at, e.course_id FROM attempts a JOIN exams e ON e.id=a.exam_id "
                     "WHERE a.status='graded' AND a.id NOT IN (SELECT DISTINCT attempt_id FROM issue_results)").fetchall()
    for r in rows:
        for i in json.loads(r["grade_json"]).get("issues", []):
            c.execute("INSERT INTO issue_results(attempt_id, course_id, issue, points, got, identified, ts) VALUES (?,?,?,?,?,?,?)",
                      (r["id"], r["course_id"], i["name"], i["points"], i["got"], int(i["identified"]), r["submitted_at"]))


def backup(dest):
    """גיבוי עקבי של כל המסד לקובץ אחד."""
    src = connect()
    out = sqlite3.connect(dest)
    try:
        src.backup(out)
    finally:
        out.close()
        src.close()
