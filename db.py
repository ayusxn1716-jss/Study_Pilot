import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone

from flask import g, request

import data

DB_PATH = os.environ.get("STUDYPILOT_DB", os.path.join(os.path.dirname(__file__), "studypilot.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, pw_hash TEXT NOT NULL,
  avatar TEXT DEFAULT 'pilo', xp INTEGER DEFAULT 0, streak INTEGER DEFAULT 0, best_streak INTEGER DEFAULT 0,
  last_active TEXT, prefs TEXT DEFAULT '{}', created_at TEXT);
CREATE TABLE IF NOT EXISTS profiles(
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, exam_id TEXT NOT NULL, title TEXT, variant TEXT,
  exam_date TEXT, target TEXT, level TEXT DEFAULT 'beginner', hours_per_day REAL DEFAULT 1.5,
  days_per_week INTEGER DEFAULT 6, learn_style TEXT DEFAULT 'mixed', language TEXT DEFAULT 'English',
  active INTEGER DEFAULT 1, created_at TEXT, attempts_since_reflect INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS syllabus_nodes(
  id INTEGER PRIMARY KEY, profile_id INTEGER NOT NULL, topic_id TEXT NOT NULL, section TEXT, title TEXT,
  weight INTEGER DEFAULT 2, note TEXT DEFAULT '', gen TEXT, sort INTEGER DEFAULT 0, learned_at TEXT,
  UNIQUE(profile_id, topic_id));
CREATE TABLE IF NOT EXISTS questions(
  id INTEGER PRIMARY KEY, topic_id TEXT NOT NULL, source_type TEXT NOT NULL, difficulty INTEGER DEFAULT 2,
  q TEXT NOT NULL, options TEXT NOT NULL, answer INTEGER NOT NULL, explanation TEXT DEFAULT '',
  owner_id INTEGER, reported INTEGER DEFAULT 0, created_at TEXT);
CREATE INDEX IF NOT EXISTS idx_q_topic ON questions(topic_id);
CREATE TABLE IF NOT EXISTS attempts(
  id INTEGER PRIMARY KEY, user_id INTEGER, profile_id INTEGER, question_id INTEGER, topic_id TEXT,
  selected INTEGER, correct INTEGER, time_spent REAL, confidence INTEGER, error_tag TEXT, mode TEXT,
  hints_used INTEGER DEFAULT 0, difficulty INTEGER, created_at TEXT);
CREATE INDEX IF NOT EXISTS idx_att_prof ON attempts(profile_id, created_at);
CREATE TABLE IF NOT EXISTS topic_stats(
  profile_id INTEGER, topic_id TEXT, attempts INTEGER DEFAULT 0, correct INTEGER DEFAULT 0,
  mastery REAL DEFAULT 0.0, diff_target REAL DEFAULT 1.5, avg_time REAL DEFAULT 0, last_seen TEXT,
  PRIMARY KEY(profile_id, topic_id));
CREATE TABLE IF NOT EXISTS revision_items(
  id INTEGER PRIMARY KEY, user_id INTEGER, profile_id INTEGER, topic_id TEXT, question_id INTEGER,
  front TEXT, back TEXT, kind TEXT DEFAULT 'question', due_at TEXT, interval_days REAL DEFAULT 1,
  ease REAL DEFAULT 2.3, reps INTEGER DEFAULT 0, status TEXT DEFAULT 'active', created_at TEXT);
CREATE TABLE IF NOT EXISTS plan_tasks(
  id INTEGER PRIMARY KEY, profile_id INTEGER, day TEXT, type TEXT, topic_id TEXT, title TEXT,
  minutes INTEGER, status TEXT DEFAULT 'todo', reason TEXT DEFAULT '', user_added INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS library(
  id INTEGER PRIMARY KEY, user_id INTEGER, profile_id INTEGER, title TEXT, text TEXT, topic_id TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS chunks(
  id INTEGER PRIMARY KEY, item_id INTEGER, profile_id INTEGER, user_id INTEGER, text TEXT, idx INTEGER);
CREATE TABLE IF NOT EXISTS tutor_msgs(
  id INTEGER PRIMARY KEY, user_id INTEGER, profile_id INTEGER, role TEXT, content TEXT, mode TEXT,
  topic_id TEXT, sources TEXT, rating INTEGER DEFAULT 0, grounded INTEGER DEFAULT 0, created_at TEXT);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY, user_id INTEGER, profile_id INTEGER, type TEXT, xp INTEGER DEFAULT 0,
  ref TEXT, day TEXT, created_at TEXT);
CREATE INDEX IF NOT EXISTS idx_ev_user ON events(user_id, day);
CREATE TABLE IF NOT EXISTS badges(user_id INTEGER, badge_id TEXT, earned_at TEXT, PRIMARY KEY(user_id, badge_id));
CREATE TABLE IF NOT EXISTS agent_memory(
  id INTEGER PRIMARY KEY, profile_id INTEGER, kind TEXT, text TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS focus_sessions(
  id INTEGER PRIMARY KEY, user_id INTEGER, profile_id INTEGER, minutes INTEGER, created_at TEXT);
CREATE TABLE IF NOT EXISTS mock_tests(
  id INTEGER PRIMARY KEY, user_id INTEGER, profile_id INTEGER, title TEXT, question_ids TEXT,
  duration_min INTEGER, status TEXT DEFAULT 'active', started_at TEXT, submitted_at TEXT, result TEXT);
"""


def now_dt():
    return datetime.now(timezone.utc)


def iso(dt=None):
    return (dt or now_dt()).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def tz_offset_minutes():
    try:
        return int(request.headers.get("X-TZ-Offset", "0"))
    except Exception:
        return 0


def local_now():
    # JS getTimezoneOffset() is minutes *behind* UTC, so local = utc - offset
    return now_dt() - timedelta(minutes=tz_offset_minutes())


def today():
    return local_now().strftime("%Y-%m-%d")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def close_db(_=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def q1(sql, args=()):
    r = get_db().execute(sql, args).fetchone()
    return dict(r) if r else None


def qa(sql, args=()):
    return [dict(r) for r in get_db().execute(sql, args).fetchall()]


def ex(sql, args=()):
    cur = get_db().execute(sql, args)
    get_db().commit()
    return cur.lastrowid


def init_db():
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)
    count = con.execute("SELECT COUNT(*) FROM questions WHERE source_type='sample'").fetchone()[0]
    if count == 0:
        for (topic, d, text, opts, ans, exp) in data.Q:
            con.execute(
                "INSERT INTO questions(topic_id,source_type,difficulty,q,options,answer,explanation,created_at) VALUES(?,?,?,?,?,?,?,?)",
                (topic, "sample", d, text, json.dumps(opts), ans, exp, iso()),
            )
    con.commit()
    con.close()
