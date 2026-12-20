import hashlib
import io
import json
import math
import os
import random
import re
import time
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, jsonify, request, send_from_directory, session
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

import agent
import data
from db import close_db, ex, init_db, iso, local_now, now_dt, parse, q1, qa, today

BASE = os.path.dirname(os.path.abspath(__file__))


def _load_env():
    p = os.path.join(BASE, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.split("#")[0].strip()
            if "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_env()


def _secret():
    s = os.environ.get("STUDYPILOT_SECRET")
    if s:
        return s
    path = os.path.join(BASE, ".secret")
    if not os.path.exists(path):
        open(path, "w").write(os.urandom(32).hex())
    return open(path).read().strip()


app = Flask(__name__, static_folder="static", static_url_path="/static")
app.secret_key = _secret()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=6 * 1024 * 1024,
                  PERMANENT_SESSION_LIFETIME=timedelta(days=60))
app.teardown_appcontext(close_db)
signer = URLSafeTimedSerializer(app.secret_key, salt="puzzle")
init_db()


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def err(msg, code=400):
    return jsonify({"error": msg}), code


def login_required(f):
    @wraps(f)
    def w(*a, **k):
        if not session.get("uid"):
            return err("Please log in to continue.", 401)
        return f(*a, **k)
    return w


def me():
    return q1("SELECT * FROM users WHERE id=?", (session["uid"],))


def active_profile(uid):
    return q1("SELECT * FROM profiles WHERE user_id=? AND active=1 ORDER BY id DESC LIMIT 1", (uid,))


def need_profile(f):
    @wraps(f)
    def w(*a, **k):
        p = active_profile(session["uid"])
        if not p:
            return err("Set up an exam goal first.", 409)
        return f(p, *a, **k)
    return w


def level_of(xp):
    return int(math.sqrt(xp / 60)) + 1


def level_progress(xp):
    lv = level_of(xp)
    lo, hi = 60 * (lv - 1) ** 2, 60 * lv ** 2
    return {"level": lv, "into": xp - lo, "span": hi - lo}


BADGES = {
    "first_steps": ("First steps", "Answered your first question"),
    "century": ("Century", "Answered 100 questions"),
    "streak3": ("3-day streak", "Studied 3 days in a row"),
    "streak7": ("Week warrior", "Studied 7 days in a row"),
    "topic_master": ("Topic master", "Mastered a topic (80%+ with 5+ answers)"),
    "mock_first": ("Test taker", "Completed a mock test"),
    "focus_first": ("Deep focus", "Finished a focus session"),
    "quest_first": ("Quest done", "Completed an Exam Quest"),
    "comeback": ("Welcome back", "Returned after a break of 3+ days"),
    "reviser": ("Memory keeper", "Reviewed 20 revision items"),
}


def user_public(u):
    lp = level_progress(u["xp"])
    return {"id": u["id"], "name": u["name"], "email": u["email"], "avatar": u["avatar"], "xp": u["xp"],
            "level": lp["level"], "level_into": lp["into"], "level_span": lp["span"], "streak": u["streak"],
            "best_streak": u["best_streak"], "prefs": json.loads(u["prefs"] or "{}"),
            "badges": [dict(id=b["badge_id"], title=BADGES.get(b["badge_id"], (b["badge_id"], ""))[0],
                            desc=BADGES.get(b["badge_id"], ("", ""))[1], at=b["earned_at"])
                       for b in qa("SELECT * FROM badges WHERE user_id=? ORDER BY earned_at", (u["id"],))]}


def touch_streak(u):
    t = today()
    last = u["last_active"]
    streak, comeback = u["streak"], False
    if last == t:
        return u, False
    if last:
        gap = (datetime.strptime(t, "%Y-%m-%d") - datetime.strptime(last, "%Y-%m-%d")).days
        if gap <= 2:               # one rest day is forgiven
            streak += 1
        else:
            streak = 1
            comeback = gap >= 3
    else:
        streak = 1
    ex("UPDATE users SET streak=?, best_streak=MAX(best_streak,?), last_active=? WHERE id=?", (streak, streak, t, u["id"]))
    return q1("SELECT * FROM users WHERE id=?", (u["id"],)), comeback


def grant_badge(uid, bid):
    if q1("SELECT 1 x FROM badges WHERE user_id=? AND badge_id=?", (uid, bid)):
        return None
    ex("INSERT INTO badges(user_id,badge_id,earned_at) VALUES(?,?,?)", (uid, bid, iso()))
    return {"id": bid, "title": BADGES[bid][0], "desc": BADGES[bid][1]}


def award(uid, pid, etype, xp, ref="", cap=None, meaningful=True):
    """Server-side XP. Frontend can never set XP. Repeats of the same ref on the same day give 0."""
    day = today()
    out = {"xp": 0, "new_badges": [], "level_up": False}
    if ref and q1("SELECT 1 x FROM events WHERE user_id=? AND type=? AND ref=? AND day=?", (uid, etype, ref, day)):
        xp = 0
    if cap is not None and xp:
        used = q1("SELECT COALESCE(SUM(xp),0) s FROM events WHERE user_id=? AND type=? AND day=?", (uid, etype, day))["s"]
        xp = max(0, min(xp, cap - used))
    u = q1("SELECT * FROM users WHERE id=?", (uid,))
    before = level_of(u["xp"])
    if xp or meaningful:
        ex("INSERT INTO events(user_id,profile_id,type,xp,ref,day,created_at) VALUES(?,?,?,?,?,?,?)", (uid, pid, etype, xp, ref, day, iso()))
    if xp:
        ex("UPDATE users SET xp=xp+? WHERE id=?", (xp, uid))
    comeback = False
    if meaningful:
        u, comeback = touch_streak(q1("SELECT * FROM users WHERE id=?", (uid,)))
    u = q1("SELECT * FROM users WHERE id=?", (uid,))
    out["xp"] = xp
    out["level_up"] = level_of(u["xp"]) > before
    out["level"] = level_of(u["xp"])
    out["streak"] = u["streak"]
    nb = []
    if comeback:
        nb.append(grant_badge(uid, "comeback"))
    if u["streak"] >= 3:
        nb.append(grant_badge(uid, "streak3"))
    if u["streak"] >= 7:
        nb.append(grant_badge(uid, "streak7"))
    out["new_badges"] = [b for b in nb if b]
    return out


def add_badge(out, uid, bid):
    b = grant_badge(uid, bid)
    if b:
        out["new_badges"].append(b)


# --------------------------------------------------------------------------
# auth
# --------------------------------------------------------------------------
_login_hits = {}


@app.post("/api/auth/signup")
def signup():
    d = request.get_json(force=True, silent=True) or {}
    name, email, pw = (d.get("name") or "").strip(), (d.get("email") or "").strip().lower(), d.get("password") or ""
    if not name or len(name) > 40:
        return err("Enter your name (up to 40 characters).")
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return err("Enter a valid email address.")
    if len(pw) < 8:
        return err("Use a password with at least 8 characters.")
    if q1("SELECT 1 x FROM users WHERE email=?", (email,)):
        return err("An account with this email already exists. Try logging in.", 409)
    uid = ex("INSERT INTO users(email,name,pw_hash,avatar,created_at) VALUES(?,?,?,?,?)",
             (email, name, generate_password_hash(pw), d.get("avatar") or "pilo", iso()))
    session.permanent = True
    session["uid"] = uid
    return jsonify({"user": user_public(me())})


@app.post("/api/auth/login")
def login():
    d = request.get_json(force=True, silent=True) or {}
    ip = request.remote_addr
    hits = [t for t in _login_hits.get(ip, []) if time.time() - t < 60]
    if len(hits) >= 8:
        return err("Too many attempts. Wait a minute and try again.", 429)
    u = q1("SELECT * FROM users WHERE email=?", ((d.get("email") or "").strip().lower(),))
    if not u or not check_password_hash(u["pw_hash"], d.get("password") or ""):
        _login_hits[ip] = hits + [time.time()]
        return err("Email or password is incorrect.", 401)
    session.permanent = True
    session["uid"] = u["id"]
    return jsonify({"user": user_public(u)})


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})


@app.get("/api/me")
def get_me():
    if not session.get("uid"):
        return jsonify({"user": None, "ai": agent.llm_available()})
    u = me()
    if not u:
        session.clear()
        return jsonify({"user": None, "ai": agent.llm_available()})
    ps = qa("SELECT * FROM profiles WHERE user_id=? ORDER BY id", (u["id"],))
    return jsonify({"user": user_public(u), "profiles": [profile_public(p) for p in ps],
                    "active_profile": next((p["id"] for p in ps if p["active"]), None), "ai": agent.llm_available()})


@app.patch("/api/me")
@login_required
def patch_me():
    d = request.get_json(force=True, silent=True) or {}
    u = me()
    if "name" in d and d["name"].strip():
        ex("UPDATE users SET name=? WHERE id=?", (d["name"].strip()[:40], u["id"]))
    if d.get("avatar") in ("pilo", "bunny", "cat", "bear", "owl"):
        ex("UPDATE users SET avatar=? WHERE id=?", (d["avatar"], u["id"]))
    if isinstance(d.get("prefs"), dict):
        prefs = json.loads(u["prefs"] or "{}")
        prefs.update({k: v for k, v in d["prefs"].items() if k in ("reduced_motion", "sound", "reminder_time", "show_in_leagues")})
        ex("UPDATE users SET prefs=? WHERE id=?", (json.dumps(prefs), u["id"]))
    if d.get("new_password"):
        if not check_password_hash(u["pw_hash"], d.get("old_password") or ""):
            return err("Current password is incorrect.", 403)
        if len(d["new_password"]) < 8:
            return err("Use a new password with at least 8 characters.")
        ex("UPDATE users SET pw_hash=? WHERE id=?", (generate_password_hash(d["new_password"]), u["id"]))
    return jsonify({"user": user_public(me())})


@app.get("/api/export")
@login_required
def export():
    uid = session["uid"]
    out = {"user": {k: v for k, v in me().items() if k != "pw_hash"}}
    for t in ("profiles", "attempts", "revision_items", "library", "tutor_msgs", "events", "badges", "focus_sessions", "mock_tests"):
        out[t] = qa(f"SELECT * FROM {t} WHERE user_id=?", (uid,))
    resp = jsonify(out)
    resp.headers["Content-Disposition"] = "attachment; filename=studypilot-export.json"
    return resp


@app.delete("/api/me")
@login_required
def delete_me():
    uid = session["uid"]
    for p in qa("SELECT id FROM profiles WHERE user_id=?", (uid,)):
        wipe_profile(p["id"])
    for t in ("badges", "events", "attempts", "revision_items", "library", "chunks", "tutor_msgs", "focus_sessions", "mock_tests"):
        ex(f"DELETE FROM {t} WHERE user_id=?", (uid,))
    ex("DELETE FROM questions WHERE owner_id=?", (uid,))
    ex("DELETE FROM users WHERE id=?", (uid,))
    session.clear()
    return jsonify({"ok": True})


# --------------------------------------------------------------------------
# exams + profiles
# --------------------------------------------------------------------------
def profile_public(p):
    e = data.EXAMS.get(p["exam_id"], {})
    return {"id": p["id"], "exam_id": p["exam_id"], "title": p["title"] or e.get("name"), "exam_name": e.get("name", p["title"]),
            "variant": p["variant"], "exam_date": p["exam_date"], "target": p["target"], "level": p["level"],
            "hours_per_day": p["hours_per_day"], "days_per_week": p["days_per_week"], "learn_style": p["learn_style"],
            "language": p["language"], "active": bool(p["active"]), "color": e.get("color", "blue")}


def wipe_profile(pid):
    for t in ("syllabus_nodes", "topic_stats", "plan_tasks", "agent_memory", "attempts", "revision_items", "library", "chunks", "tutor_msgs", "focus_sessions", "mock_tests", "events"):
        ex(f"DELETE FROM {t} WHERE profile_id=?", (pid,))
    ex("DELETE FROM profiles WHERE id=?", (pid,))


@app.get("/api/exams")
def exams():
    qtxt = (request.args.get("query") or "").lower()
    return jsonify({"exams": [data.exam_public(k) for k, v in data.EXAMS.items() if qtxt in v["name"].lower() or qtxt in v["category"].lower()]})


@app.get("/api/exams/<eid>/topics")
def exam_topics(eid):
    e = data.EXAMS.get(eid)
    if not e:
        return err("Exam not found.", 404)
    return jsonify({"topics": [{"id": t["id"], "title": t["title"]} for s in e["sections"] for t in s["topics"]]})


@app.post("/api/profiles")
@login_required
def create_profile():
    d = request.get_json(force=True, silent=True) or {}
    eid = d.get("exam_id")
    if eid not in data.EXAMS:
        return err("Choose an exam from the list, or pick 'My own goal'.")
    e = data.EXAMS[eid]
    uid = session["uid"]
    title = (d.get("title") or e["name"]).strip()[:60]
    level = d.get("level") if d.get("level") in agent.LEVEL_PRIOR else "beginner"
    hours = max(0.5, min(12.0, float(d.get("hours_per_day") or 1.5)))
    dpw = max(1, min(7, int(d.get("days_per_week") or 6)))
    ed = d.get("exam_date") or None
    if ed:
        try:
            datetime.strptime(ed, "%Y-%m-%d")
        except ValueError:
            return err("Use a valid exam date.")
    ex("UPDATE profiles SET active=0 WHERE user_id=?", (uid,))
    pid = ex("INSERT INTO profiles(user_id,exam_id,title,variant,exam_date,target,level,hours_per_day,days_per_week,learn_style,language,active,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,1,?)",
             (uid, eid, title, d.get("variant"), ed, (d.get("target") or "")[:80], level, hours, dpw,
              d.get("learn_style") or "mixed", d.get("language") or "English", iso()))
    sort = 0
    if e.get("custom"):
        names = [t.strip()[:60] for t in (d.get("topics") or []) if t and t.strip()][:40]
        if not names:
            names = ["Topic 1"]
        for i, nm in enumerate(names):
            ex("INSERT INTO syllabus_nodes(profile_id,topic_id,section,title,weight,sort) VALUES(?,?,?,?,?,?)",
               (pid, f"c{pid}.{i + 1}", "My topics", nm, 2, i))
    else:
        for s in e["sections"]:
            for t in s["topics"]:
                ex("INSERT INTO syllabus_nodes(profile_id,topic_id,section,title,weight,note,gen,sort) VALUES(?,?,?,?,?,?,?,?)",
                   (pid, t["id"], s["title"], t["title"], t["weight"], t["note"], t["gen"], sort))
                sort += 1
    p = q1("SELECT * FROM profiles WHERE id=?", (pid,))
    hard = set(d.get("difficult") or [])
    for n in qa("SELECT topic_id FROM syllabus_nodes WHERE profile_id=?", (pid,)):
        st = agent.get_stats(p, n["topic_id"])
        if n["topic_id"] in hard:
            ex("UPDATE topic_stats SET mastery=MAX(0, mastery-0.05), diff_target=1.0 WHERE profile_id=? AND topic_id=?", (pid, n["topic_id"]))
    agent.build_plan(p)
    agent.reflect(p)
    return jsonify({"profile": profile_public(p)})


@app.patch("/api/profiles/<int:pid>")
@login_required
def patch_profile(pid):
    p = q1("SELECT * FROM profiles WHERE id=? AND user_id=?", (pid, session["uid"]))
    if not p:
        return err("Profile not found.", 404)
    d = request.get_json(force=True, silent=True) or {}
    if d.get("activate"):
        ex("UPDATE profiles SET active=0 WHERE user_id=?", (session["uid"],))
        ex("UPDATE profiles SET active=1 WHERE id=?", (pid,))
    replan = False
    for f in ("title", "variant", "exam_date", "target", "level", "learn_style", "language"):
        if f in d:
            ex(f"UPDATE profiles SET {f}=? WHERE id=?", ((d[f] or None) if f == "exam_date" else d[f], pid))
            replan = replan or f in ("exam_date", "level")
    if "hours_per_day" in d:
        ex("UPDATE profiles SET hours_per_day=? WHERE id=?", (max(0.5, min(12.0, float(d["hours_per_day"]))), pid)); replan = True
    if "days_per_week" in d:
        ex("UPDATE profiles SET days_per_week=? WHERE id=?", (max(1, min(7, int(d["days_per_week"]))), pid)); replan = True
    p = q1("SELECT * FROM profiles WHERE id=?", (pid,))
    if replan:
        agent.build_plan(p)
    return jsonify({"profile": profile_public(p)})


@app.delete("/api/profiles/<int:pid>")
@login_required
def delete_profile(pid):
    if not q1("SELECT 1 x FROM profiles WHERE id=? AND user_id=?", (pid, session["uid"])):
        return err("Profile not found.", 404)
    wipe_profile(pid)
    left = qa("SELECT id FROM profiles WHERE user_id=? ORDER BY id DESC", (session["uid"],))
    if left:
        ex("UPDATE profiles SET active=1 WHERE id=?", (left[0]["id"],))
    return jsonify({"ok": True})


# --------------------------------------------------------------------------
# syllabus
# --------------------------------------------------------------------------
def topic_rows(p):
    nodes = qa("SELECT * FROM syllabus_nodes WHERE profile_id=? ORDER BY sort,id", (p["id"],))
    out = []
    for n in nodes:
        st = agent.get_stats(p, n["topic_id"])
        qc = q1("SELECT COUNT(*) c FROM questions WHERE topic_id=? AND reported<3 AND (owner_id IS NULL OR owner_id=?)", (n["topic_id"], p["user_id"]))["c"]
        out.append({"topic_id": n["topic_id"], "section": n["section"], "title": n["title"], "weight": n["weight"], "note": n["note"],
                    "mastery": round(st["mastery"], 3) if st["attempts"] else 0.0, "attempts": st["attempts"],
                    "accuracy": round(st["correct"] / st["attempts"], 3) if st["attempts"] else None,
                    "status": agent.status_of(st["mastery"], st["attempts"], bool(n["learned_at"])),
                    "learned": bool(n["learned_at"]), "questions": qc, "generated": bool(n["gen"])})
    return out


@app.get("/api/syllabus")
@login_required
@need_profile
def syllabus(p):
    return jsonify({"topics": topic_rows(p)})


@app.post("/api/syllabus")
@login_required
@need_profile
def add_topic(p):
    d = request.get_json(force=True, silent=True) or {}
    title = (d.get("title") or "").strip()[:60]
    if not title:
        return err("Give the topic a name.")
    n = q1("SELECT COUNT(*) c FROM syllabus_nodes WHERE profile_id=?", (p["id"],))["c"]
    tid = f"c{p['id']}.{n + 1}.{random.randint(100, 999)}"
    ex("INSERT INTO syllabus_nodes(profile_id,topic_id,section,title,weight,note,sort) VALUES(?,?,?,?,?,?,?)",
       (p["id"], tid, (d.get("section") or "My topics")[:40], title, max(1, min(3, int(d.get("weight") or 2))), (d.get("note") or "")[:1500], n + 1))
    return jsonify({"topic_id": tid})


@app.patch("/api/syllabus/<tid>")
@login_required
@need_profile
def patch_topic(p, tid):
    d = request.get_json(force=True, silent=True) or {}
    n = q1("SELECT * FROM syllabus_nodes WHERE profile_id=? AND topic_id=?", (p["id"], tid))
    if not n:
        return err("Topic not found.", 404)
    if "weight" in d:
        ex("UPDATE syllabus_nodes SET weight=? WHERE id=?", (max(1, min(3, int(d["weight"]))), n["id"]))
    if "note" in d:
        ex("UPDATE syllabus_nodes SET note=? WHERE id=?", (str(d["note"])[:1500], n["id"]))
    if "title" in d and d["title"].strip():
        ex("UPDATE syllabus_nodes SET title=? WHERE id=?", (d["title"].strip()[:60], n["id"]))
    return jsonify({"ok": True})


@app.delete("/api/syllabus/<tid>")
@login_required
@need_profile
def del_topic(p, tid):
    ex("DELETE FROM syllabus_nodes WHERE profile_id=? AND topic_id=?", (p["id"], tid))
    ex("DELETE FROM topic_stats WHERE profile_id=? AND topic_id=?", (p["id"], tid))
    ex("DELETE FROM plan_tasks WHERE profile_id=? AND topic_id=? AND status='todo'", (p["id"], tid))
    return jsonify({"ok": True})


@app.post("/api/topics/<tid>/learned")
@login_required
@need_profile
def topic_learned(p, tid):
    n = q1("SELECT * FROM syllabus_nodes WHERE profile_id=? AND topic_id=?", (p["id"], tid))
    if not n:
        return err("Topic not found.", 404)
    ex("UPDATE syllabus_nodes SET learned_at=? WHERE id=?", (iso(), n["id"]))
    ex("UPDATE plan_tasks SET status='done' WHERE profile_id=? AND topic_id=? AND type='learn' AND day=?", (p["id"], tid, today()))
    out = award(session["uid"], p["id"], "lesson", 15, ref=tid, cap=90)
    return jsonify(out)


# --------------------------------------------------------------------------
# practice / attempts
# --------------------------------------------------------------------------
def record_attempt(u, p, qrow, selected, time_spent, confidence, mode, hints=0, give_xp=True):
    correct = int(selected == qrow["answer"])
    st = agent.get_stats(p, qrow["topic_id"])
    new_m = agent.update_mastery(st["mastery"], bool(correct), qrow["difficulty"], st["attempts"], confidence)
    n = st["attempts"] + 1
    avg_t = ((st["avg_time"] or 0) * st["attempts"] + (time_spent or 0)) / n
    ex("UPDATE topic_stats SET attempts=?, correct=correct+?, mastery=?, avg_time=?, last_seen=? WHERE profile_id=? AND topic_id=?",
       (n, correct, new_m, avg_t, iso(), p["id"], qrow["topic_id"]))
    aid = ex("INSERT INTO attempts(user_id,profile_id,question_id,topic_id,selected,correct,time_spent,confidence,mode,hints_used,difficulty,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
             (u["id"], p["id"], qrow["id"], qrow["topic_id"], selected, correct, time_spent, confidence, mode, hints, qrow["difficulty"], iso()))
    agent.adapt_difficulty(p["id"], qrow["topic_id"])
    agent.schedule_revision(u["id"], p["id"], qrow, bool(correct), confidence)
    ex("UPDATE profiles SET attempts_since_reflect=attempts_since_reflect+1 WHERE id=?", (p["id"],))
    xp = 0
    out = {"xp": 0, "new_badges": [], "level_up": False, "streak": u["streak"], "level": level_of(u["xp"])}
    if give_xp:
        base = {1: 8, 2: 10, 3: 14}.get(qrow["difficulty"], 10) if correct else 0
        if hints:
            base = base // 2
        out = award(u["id"], p["id"], "q_correct" if correct else "q_wrong", base, ref=f"q{qrow['id']}", cap=300)
    total = q1("SELECT COUNT(*) c FROM attempts WHERE user_id=?", (u["id"],))["c"]
    add_badge(out, u["id"], "first_steps")
    if total >= 100:
        add_badge(out, u["id"], "century")
    if new_m >= 0.8 and n >= 5:
        add_badge(out, u["id"], "topic_master")
    return aid, correct, new_m, out


@app.post("/api/practice/start")
@login_required
@need_profile
def practice_start(p):
    d = request.get_json(force=True, silent=True) or {}
    mode = d.get("mode") or "mixed"
    n = max(1, min(30, int(d.get("n") or 5)))
    topic = d.get("topic_id")
    if topic:
        tids = [topic]
    else:
        tids = [r["topic_id"] for r in qa("SELECT topic_id FROM syllabus_nodes WHERE profile_id=?", (p["id"],))]
    if mode == "weak":
        tids = [t for t, _ in agent.priorities(p, tids)[:4]]
    qs = agent.pick_questions(session["uid"], p, tids, n, "mistakes" if mode == "mistakes" else "mixed")
    note = None
    if len(qs) < n and topic and agent.llm_available() and mode != "mistakes":
        node = q1("SELECT * FROM syllabus_nodes WHERE profile_id=? AND topic_id=?", (p["id"], topic))
        try:
            st = agent.get_stats(p, topic)
            for g in agent.ai_generate_questions(p, node, n - len(qs), max(1, min(3, round(st["diff_target"])))):
                qid = agent._store_generated(topic, max(1, min(3, round(st["diff_target"]))), g, "ai", session["uid"])
                qs.append(q1("SELECT * FROM questions WHERE id=?", (qid,)))
        except Exception as e:
            note = "AI question generation failed: " + str(e)[:120]
    if not qs:
        why = "No mistakes to replay yet. Nice." if mode == "mistakes" else "No questions for this topic yet. Add your own, or connect an AI key to generate them."
        return jsonify({"questions": [], "message": why})
    return jsonify({"questions": [agent.public_q(r) for r in qs], "note": note})


@app.post("/api/attempts")
@login_required
@need_profile
def attempt(p):
    d = request.get_json(force=True, silent=True) or {}
    qrow = q1("SELECT * FROM questions WHERE id=?", (d.get("question_id"),))
    if not qrow or (qrow["owner_id"] and qrow["owner_id"] != session["uid"]):
        return err("Question not found.", 404)
    sel = d.get("selected")
    if not isinstance(sel, int) or sel < -1 or sel > 3:
        return err("Pick one of the options.")
    mode = d.get("mode") or "practice"
    conf = d.get("confidence") if d.get("confidence") in (1, 2, 3) else None
    u = me()
    aid, correct, new_m, out = record_attempt(u, p, qrow, sel, min(float(d.get("time_spent") or 0), 900), conf, mode, int(d.get("hints_used") or 0))
    if mode == "daily" and correct:
        bonus = award(u["id"], p["id"], "daily", 15, ref=today(), meaningful=False)
        out["xp"] += bonus["xp"]
    p2 = q1("SELECT * FROM profiles WHERE id=?", (p["id"],))
    reflected = False
    if p2["attempts_since_reflect"] >= 10:
        agent.reflect(p2)
        reflected = True
    opts = json.loads(qrow["options"])
    st = agent.get_stats(p, qrow["topic_id"])
    out.update({"attempt_id": aid, "correct": bool(correct), "answer": qrow["answer"], "explanation": qrow["explanation"],
                "mastery": round(new_m, 3), "status": agent.status_of(new_m, st["attempts"]), "reflected": reflected,
                "source_type": qrow["source_type"], "options": opts})
    return jsonify(out)


@app.post("/api/attempts/<int:aid>/tag")
@login_required
def tag_attempt(aid):
    d = request.get_json(force=True, silent=True) or {}
    tag = d.get("tag")
    if tag not in ("concept_gap", "calculation", "misread", "time_pressure", "guess", "careless", None):
        return err("Unknown error type.")
    ex("UPDATE attempts SET error_tag=? WHERE id=? AND user_id=?", (tag, aid, session["uid"]))
    return jsonify({"ok": True})


@app.post("/api/practice/finish")
@login_required
@need_profile
def practice_finish(p):
    d = request.get_json(force=True, silent=True) or {}
    if d.get("topic_id"):
        ex("UPDATE plan_tasks SET status='done' WHERE profile_id=? AND topic_id=? AND type='practice' AND day=? AND status='todo'", (p["id"], d["topic_id"], today()))
    return jsonify({"ok": True})


@app.post("/api/practice/generate")
@login_required
@need_profile
def practice_generate(p):
    d = request.get_json(force=True, silent=True) or {}
    node = q1("SELECT * FROM syllabus_nodes WHERE profile_id=? AND topic_id=?", (p["id"], d.get("topic_id")))
    if not node:
        return err("Pick a topic first.")
    if not agent.llm_available():
        return err("AI question generation needs an ANTHROPIC_API_KEY on the server. You can still add your own questions.", 503)
    diff = max(1, min(3, int(d.get("difficulty") or 2)))
    try:
        items = agent.ai_generate_questions(p, node, max(1, min(8, int(d.get("n") or 5))), diff)
    except Exception as e:
        return err(str(e)[:200], 502)
    for g in items:
        agent._store_generated(node["topic_id"], diff, g, "ai", session["uid"])
    return jsonify({"created": len(items)})


@app.post("/api/questions")
@login_required
@need_profile
def add_question(p):
    d = request.get_json(force=True, silent=True) or {}
    opts = [str(o).strip() for o in (d.get("options") or []) if str(o).strip()]
    if not q1("SELECT 1 x FROM syllabus_nodes WHERE profile_id=? AND topic_id=?", (p["id"], d.get("topic_id"))):
        return err("Pick a topic.")
    if not (d.get("q") or "").strip() or len(opts) < 2 or not isinstance(d.get("answer"), int) or not (0 <= d["answer"] < len(opts)):
        return err("Add a question, at least two options, and mark the correct one.")
    qid = agent._store_generated(d["topic_id"], max(1, min(3, int(d.get("difficulty") or 2))),
                                 {"q": d["q"].strip()[:600], "options": opts[:5], "answer": d["answer"], "explanation": (d.get("explanation") or "")[:800]}, "user", session["uid"])
    return jsonify({"id": qid})


@app.post("/api/questions/<int:qid>/hint")
@login_required
def hint_q(qid):
    qrow = q1("SELECT * FROM questions WHERE id=?", (qid,))
    if not qrow:
        return err("Question not found.", 404)
    gone = set((request.get_json(force=True, silent=True) or {}).get("eliminated") or [])
    n = len(json.loads(qrow["options"]))
    pool = [i for i in range(n) if i != qrow["answer"] and i not in gone]
    if len(pool) <= 1:
        return err("No more hints for this question.")
    return jsonify({"eliminate": random.choice(pool)})


@app.post("/api/questions/<int:qid>/report")
@login_required
def report_q(qid):
    ex("UPDATE questions SET reported=reported+1 WHERE id=?", (qid,))
    return jsonify({"ok": True})


# diagnostic ---------------------------------------------------------------
@app.post("/api/diagnostic/start")
@login_required
@need_profile
def diagnostic(p):
    tids = [r["topic_id"] for r in qa("SELECT topic_id FROM syllabus_nodes WHERE profile_id=? ORDER BY sort", (p["id"],))]
    qs = agent.pick_questions(session["uid"], p, tids, min(10, max(5, len(tids))), "mixed")
    return jsonify({"questions": [agent.public_q(r) for r in qs]})


# daily challenge ------------------------------------------------------------
@app.get("/api/daily")
@login_required
@need_profile
def daily(p):
    done = q1("SELECT 1 x FROM events WHERE user_id=? AND type='daily' AND day=?", (session["uid"], today()))
    tids = [r["topic_id"] for r in qa("SELECT topic_id FROM syllabus_nodes WHERE profile_id=?", (p["id"],))]
    if not tids:
        return jsonify({"question": None})
    ph = ",".join("?" * len(tids))
    pool = qa(f"SELECT * FROM questions WHERE topic_id IN ({ph}) AND owner_id IS NULL AND source_type='sample' AND reported<3 ORDER BY id", tids)
    if not pool:
        qs = agent.pick_questions(session["uid"], p, tids, 1, "mixed")
        pool = qs
    if not pool:
        return jsonify({"question": None})
    h = int(hashlib.md5(f"{today()}-{p['id']}".encode()).hexdigest(), 16)
    qrow = pool[h % len(pool)]
    attempted = q1("SELECT correct FROM attempts WHERE profile_id=? AND question_id=? AND mode='daily' AND created_at>=?", (p["id"], qrow["id"], iso(now_dt() - timedelta(hours=30))))
    return jsonify({"question": agent.public_q(qrow), "done": bool(done), "attempted": bool(attempted)})


# --------------------------------------------------------------------------
# puzzle lab
# --------------------------------------------------------------------------
@app.get("/api/puzzle")
@login_required
def puzzle():
    kind = request.args.get("kind", "seq")
    level = max(1, min(3, int(request.args.get("level", 1))))
    rng = random.Random()
    pz = data.puzzle_sequence(rng, level) if kind == "seq" else data.puzzle_math(rng, level)
    token = signer.dumps({"a": pz["answer"], "k": kind, "r": random.random()})
    return jsonify({"prompt": pz["prompt"], "options": pz["options"], "token": token, "kind": kind})


@app.post("/api/puzzle/answer")
@login_required
def puzzle_answer():
    d = request.get_json(force=True, silent=True) or {}
    try:
        tok = signer.loads(d.get("token", ""), max_age=300)
    except BadSignature:
        return err("This puzzle expired. Start a new one.")
    ok = d.get("choice") == tok["a"]
    pid = (active_profile(session["uid"]) or {}).get("id")
    out = {"correct": ok, "answer": tok["a"], "xp": 0}
    if ok:
        a = award(session["uid"], pid, "puzzle", 3, ref="", cap=30, meaningful=False)
        out["xp"] = a["xp"]
    return jsonify(out)


# --------------------------------------------------------------------------
# quests, focus
# --------------------------------------------------------------------------
@app.post("/api/quest/complete")
@login_required
@need_profile
def quest_complete(p):
    d = request.get_json(force=True, silent=True) or {}
    n = q1("SELECT * FROM syllabus_nodes WHERE profile_id=? AND topic_id=?", (p["id"], d.get("topic_id")))
    if not n:
        return err("Topic not found.", 404)
    ex("UPDATE syllabus_nodes SET learned_at=COALESCE(learned_at,?) WHERE id=?", (iso(), n["id"]))
    out = award(session["uid"], p["id"], "quest", 40, ref=n["topic_id"], cap=120)
    if n["note"] and not q1("SELECT 1 x FROM revision_items WHERE profile_id=? AND topic_id=? AND kind='card'", (p["id"], n["topic_id"])):
        ex("INSERT INTO revision_items(user_id,profile_id,topic_id,front,back,kind,due_at,created_at) VALUES(?,?,?,?,?,?,?,?)",
           (session["uid"], p["id"], n["topic_id"], f"Recall the key ideas of: {n['title']}", n["note"], "card", iso(now_dt() + timedelta(days=1)), iso()))
    add_badge(out, session["uid"], "quest_first")
    out["revise_on"] = (local_now() + timedelta(days=1)).strftime("%Y-%m-%d")
    return jsonify(out)


def garden_stage(total):
    return 0 if total < 25 else 1 if total < 120 else 2 if total < 300 else 3 if total < 600 else 4


@app.get("/api/focus")
@login_required
@need_profile
def focus_get(p):
    tot = q1("SELECT COALESCE(SUM(minutes),0) s FROM focus_sessions WHERE user_id=?", (session["uid"],))["s"]
    todayc = q1("SELECT COALESCE(SUM(minutes),0) s FROM focus_sessions WHERE user_id=? AND created_at>=?", (session["uid"], iso(now_dt() - timedelta(hours=24))))["s"]
    return jsonify({"total": tot, "last24h": todayc, "stage": garden_stage(tot)})


@app.post("/api/focus")
@login_required
@need_profile
def focus_post(p):
    d = request.get_json(force=True, silent=True) or {}
    m = int(d.get("minutes") or 0)
    if m < 5 or m > 120:
        return err("Focus sessions count from 5 to 120 minutes.")
    ex("INSERT INTO focus_sessions(user_id,profile_id,minutes,created_at) VALUES(?,?,?,?)", (session["uid"], p["id"], m, iso()))
    out = award(session["uid"], p["id"], "focus", min(m // 5, 6), cap=24, meaningful=False)
    add_badge(out, session["uid"], "focus_first")
    tot = q1("SELECT COALESCE(SUM(minutes),0) s FROM focus_sessions WHERE user_id=?", (session["uid"],))["s"]
    out.update({"total": tot, "stage": garden_stage(tot)})
    return jsonify(out)


# --------------------------------------------------------------------------
# plan
# --------------------------------------------------------------------------
@app.get("/api/plan")
@login_required
@need_profile
def plan_get(p):
    if not q1("SELECT 1 x FROM plan_tasks WHERE profile_id=? AND day>=?", (p["id"], today())):
        agent.build_plan(p)
    tasks = qa("SELECT * FROM plan_tasks WHERE profile_id=? AND day>=? AND day<=? ORDER BY day, id", (p["id"], today(), (local_now() + timedelta(days=7)).strftime("%Y-%m-%d")))
    return jsonify({"tasks": tasks, "pace": agent.pace_estimate(p), "today": today()})


@app.post("/api/plan/regenerate")
@login_required
@need_profile
def plan_regen(p):
    agent.reflect(p)
    agent.build_plan(p)
    return plan_get()


@app.post("/api/plan/task")
@login_required
@need_profile
def plan_add(p):
    d = request.get_json(force=True, silent=True) or {}
    title = (d.get("title") or "").strip()[:80]
    if not title:
        return err("Give the task a title.")
    tid = ex("INSERT INTO plan_tasks(profile_id,day,type,topic_id,title,minutes,reason,user_added) VALUES(?,?,?,?,?,?,?,1)",
             (p["id"], d.get("day") or today(), "custom", d.get("topic_id"), title, max(5, min(240, int(d.get("minutes") or 20))), "Added by you."))
    return jsonify({"id": tid})


@app.patch("/api/plan/task/<int:tid>")
@login_required
@need_profile
def plan_patch(p, tid):
    d = request.get_json(force=True, silent=True) or {}
    t = q1("SELECT * FROM plan_tasks WHERE id=? AND profile_id=?", (tid, p["id"]))
    if not t:
        return err("Task not found.", 404)
    if d.get("status") in ("todo", "done", "skipped"):
        ex("UPDATE plan_tasks SET status=? WHERE id=?", (d["status"], tid))
    if "minutes" in d:
        ex("UPDATE plan_tasks SET minutes=? WHERE id=?", (max(5, min(240, int(d["minutes"]))), tid))
    if d.get("day"):
        ex("UPDATE plan_tasks SET day=? WHERE id=?", (d["day"], tid))
    return jsonify({"ok": True})


@app.delete("/api/plan/task/<int:tid>")
@login_required
@need_profile
def plan_del(p, tid):
    ex("DELETE FROM plan_tasks WHERE id=? AND profile_id=?", (tid, p["id"]))
    return jsonify({"ok": True})


# --------------------------------------------------------------------------
# revision
# --------------------------------------------------------------------------
@app.get("/api/revision")
@login_required
@need_profile
def revision(p):
    due = qa("SELECT * FROM revision_items WHERE profile_id=? AND status='active' AND due_at<=? ORDER BY due_at LIMIT 30", (p["id"], iso()))
    upcoming = q1("SELECT COUNT(*) c FROM revision_items WHERE profile_id=? AND status='active' AND due_at>?", (p["id"], iso()))["c"]
    return jsonify({"due": due, "upcoming": upcoming})


@app.post("/api/revision")
@login_required
@need_profile
def revision_add(p):
    d = request.get_json(force=True, silent=True) or {}
    front, back = (d.get("front") or "").strip()[:400], (d.get("back") or "").strip()[:1500]
    if not front or not back:
        return err("A card needs a front and a back.")
    rid = ex("INSERT INTO revision_items(user_id,profile_id,topic_id,front,back,kind,due_at,created_at) VALUES(?,?,?,?,?,?,?,?)",
             (session["uid"], p["id"], d.get("topic_id"), front, back, "card", iso(now_dt() + timedelta(hours=4)), iso()))
    return jsonify({"id": rid})


@app.post("/api/revision/<int:rid>/review")
@login_required
@need_profile
def revision_review(p, rid):
    item = q1("SELECT * FROM revision_items WHERE id=? AND profile_id=?", (rid, p["id"]))
    if not item:
        return err("Card not found.", 404)
    d = request.get_json(force=True, silent=True) or {}
    knew = d.get("result") == "know"
    agent.apply_review(item, knew)
    out = award(session["uid"], p["id"], "revision", 5 if knew else 2, ref=f"r{rid}", cap=100)
    done = q1("SELECT COUNT(*) c FROM events WHERE user_id=? AND type='revision'", (session["uid"],))["c"]
    if done >= 20:
        add_badge(out, session["uid"], "reviser")
    ex("UPDATE plan_tasks SET status='done' WHERE profile_id=? AND type='revise' AND day=? AND status='todo' AND (SELECT COUNT(*) FROM events WHERE user_id=? AND type='revision' AND day=?)>=5",
       (p["id"], today(), session["uid"], today()))
    return jsonify(out)


# --------------------------------------------------------------------------
# mock tests
# --------------------------------------------------------------------------
@app.post("/api/tests")
@login_required
@need_profile
def test_create(p):
    d = request.get_json(force=True, silent=True) or {}
    n = max(5, min(40, int(d.get("n") or 15)))
    tids = d.get("topic_ids") or [r["topic_id"] for r in qa("SELECT topic_id FROM syllabus_nodes WHERE profile_id=?", (p["id"],))]
    qs = agent.pick_questions(session["uid"], p, tids, n, "mixed")
    if len(qs) < 5:
        return err("Not enough questions yet for a mock test. Practice a few topics, add your own questions, or enable AI generation.")
    dur = max(5, int(round(len(qs) * 1.5)))
    tid = ex("INSERT INTO mock_tests(user_id,profile_id,title,question_ids,duration_min,started_at) VALUES(?,?,?,?,?,?)",
             (session["uid"], p["id"], d.get("title") or f"Practice mock · {len(qs)} questions", json.dumps([q["id"] for q in qs]), dur, iso()))
    return jsonify({"id": tid, "duration_min": dur, "questions": [agent.public_q(q) for q in qs], "started_at": iso()})


@app.get("/api/tests")
@login_required
@need_profile
def tests_list(p):
    rows = qa("SELECT id,title,status,started_at,submitted_at,result,duration_min FROM mock_tests WHERE profile_id=? ORDER BY id DESC LIMIT 20", (p["id"],))
    for r in rows:
        r["result"] = json.loads(r["result"]) if r["result"] else None
    return jsonify({"tests": rows})


@app.get("/api/tests/<int:tid>")
@login_required
def test_get(tid):
    t = q1("SELECT * FROM mock_tests WHERE id=? AND user_id=?", (tid, session["uid"]))
    if not t:
        return err("Test not found.", 404)
    ids = json.loads(t["question_ids"])
    ph = ",".join("?" * len(ids))
    rows = {r["id"]: r for r in qa(f"SELECT * FROM questions WHERE id IN ({ph})", ids)}
    out = {"id": t["id"], "title": t["title"], "status": t["status"], "duration_min": t["duration_min"], "started_at": t["started_at"]}
    if t["status"] == "submitted":
        out["result"] = json.loads(t["result"])
    else:
        out["questions"] = [agent.public_q(rows[i]) for i in ids if i in rows]
    return jsonify(out)


@app.post("/api/tests/<int:tid>/submit")
@login_required
@need_profile
def test_submit(p, tid):
    t = q1("SELECT * FROM mock_tests WHERE id=? AND user_id=?", (tid, session["uid"]))
    if not t:
        return err("Test not found.", 404)
    if t["status"] == "submitted":
        return jsonify({"result": json.loads(t["result"])})
    d = request.get_json(force=True, silent=True) or {}
    answers = {str(a["question_id"]): a for a in (d.get("answers") or []) if isinstance(a, dict) and "question_id" in a}
    ids = json.loads(t["question_ids"])
    u = me()
    nodes = {r["topic_id"]: r["title"] for r in qa("SELECT topic_id,title FROM syllabus_nodes WHERE profile_id=?", (p["id"],))}
    rows, by_topic, correct_n, att_n, tot_time = [], {}, 0, 0, 0
    for qid in ids:
        qrow = q1("SELECT * FROM questions WHERE id=?", (qid,))
        if not qrow:
            continue
        a = answers.get(str(qid), {})
        sel = a.get("selected")
        ts = min(float(a.get("time_spent") or 0), 1800)
        tot_time += ts
        tag, aid = None, None
        if isinstance(sel, int) and 0 <= sel < 4:
            att_n += 1
            aid, ok, _, _ = record_attempt(u, p, qrow, sel, ts, None, "mock", 0, give_xp=False)
            correct_n += ok
            if not ok:
                avg = (q1("SELECT avg_time FROM topic_stats WHERE profile_id=? AND topic_id=?", (p["id"], qrow["topic_id"])) or {"avg_time": 0})["avg_time"] or 0
                tag = "careless" if ts and ts < 12 else "concept_gap"
                ex("UPDATE attempts SET error_tag=? WHERE id=?", (tag, aid))
        else:
            ok = 0
            tag = "time_pressure"
        b = by_topic.setdefault(qrow["topic_id"], {"topic_id": qrow["topic_id"], "title": nodes.get(qrow["topic_id"], qrow["topic_id"]), "total": 0, "correct": 0, "attempted": 0})
        b["total"] += 1
        b["correct"] += int(bool(ok)) if isinstance(sel, int) else 0
        b["attempted"] += 1 if isinstance(sel, int) and 0 <= sel < 4 else 0
        rows.append({"question_id": qid, "attempt_id": aid, "q": qrow["q"], "options": json.loads(qrow["options"]), "selected": sel if isinstance(sel, int) else None,
                     "answer": qrow["answer"], "correct": bool(ok) if isinstance(sel, int) else False, "explanation": qrow["explanation"],
                     "time_spent": round(ts, 1), "topic": nodes.get(qrow["topic_id"], ""), "tag": tag, "source_type": qrow["source_type"]})
    total = len(rows)
    weak = sorted([b for b in by_topic.values() if b["total"] and b["correct"] / b["total"] < 0.6], key=lambda b: b["correct"] / b["total"])[:3]
    actions = [f"Revise {b['title']} ({b['correct']}/{b['total']} correct)" for b in weak] or ["Great test. Keep rotating topics and retake a mock next week."]
    result = {"score": correct_n, "total": total, "attempted": att_n, "accuracy": round(correct_n / att_n, 3) if att_n else 0,
              "time_total": round(tot_time), "avg_time": round(tot_time / total, 1) if total else 0,
              "topics": list(by_topic.values()), "rows": rows, "actions": actions,
              "note": "Practice mock: scoring is +1 per correct answer, no negative marking. Not the official exam pattern."}
    ex("UPDATE mock_tests SET status='submitted', submitted_at=?, result=? WHERE id=?", (iso(), json.dumps(result), tid))
    out = award(u["id"], p["id"], "mock", 50, ref=f"t{tid}")
    add_badge(out, u["id"], "mock_first")
    for b in weak:  # post-test action plan
        ex("INSERT INTO plan_tasks(profile_id,day,type,topic_id,title,minutes,reason) VALUES(?,?,?,?,?,?,?)",
           (p["id"], (local_now() + timedelta(days=1)).strftime("%Y-%m-%d"), "practice", b["topic_id"], f"Practice: {b['title']}", 20, "Added after your mock test."))
    ex("UPDATE plan_tasks SET status='done' WHERE profile_id=? AND type='mock' AND day=? AND status='todo'", (p["id"], today()))
    agent.reflect(q1("SELECT * FROM profiles WHERE id=?", (p["id"],)))
    out["result"] = result
    return jsonify(out)


# --------------------------------------------------------------------------
# library (notes) + tutor
# --------------------------------------------------------------------------
def extract_text(fs):
    name = (fs.filename or "").lower()
    raw = fs.read()
    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError:
            raise ValueError("PDF reading needs the 'pypdf' package: pip install pypdf. You can also paste the text.")
        r = PdfReader(io.BytesIO(raw))
        return "\n\n".join((pg.extract_text() or "") for pg in r.pages[:60])
    if name.endswith((".txt", ".md", ".csv")):
        return raw.decode("utf-8", "ignore")
    raise ValueError("Upload a PDF, .txt or .md file, or paste your notes as text.")


@app.get("/api/library")
@login_required
@need_profile
def lib_list(p):
    rows = qa("SELECT id,title,topic_id,created_at,LENGTH(text) chars FROM library WHERE profile_id=? ORDER BY id DESC", (p["id"],))
    return jsonify({"items": rows})


@app.post("/api/library")
@login_required
@need_profile
def lib_add(p):
    if request.files.get("file"):
        try:
            text = extract_text(request.files["file"])
        except ValueError as e:
            return err(str(e))
        title = request.form.get("title") or request.files["file"].filename
        topic = request.form.get("topic_id") or None
    else:
        d = request.get_json(force=True, silent=True) or {}
        text, title, topic = d.get("text") or "", d.get("title") or "Untitled notes", d.get("topic_id")
    text = text.strip()
    if len(text) < 20:
        return err("Add at least a few sentences of notes.")
    text = text[:200000]
    iid = ex("INSERT INTO library(user_id,profile_id,title,text,topic_id,created_at) VALUES(?,?,?,?,?,?)", (session["uid"], p["id"], title[:80], text, topic, iso()))
    for i, c in enumerate(agent.chunk_text(text)):
        ex("INSERT INTO chunks(item_id,profile_id,user_id,text,idx) VALUES(?,?,?,?,?)", (iid, p["id"], session["uid"], c, i))
    return jsonify({"id": iid})


@app.delete("/api/library/<int:iid>")
@login_required
@need_profile
def lib_del(p, iid):
    ex("DELETE FROM chunks WHERE item_id=? AND profile_id=?", (iid, p["id"]))
    ex("DELETE FROM library WHERE id=? AND profile_id=?", (iid, p["id"]))
    return jsonify({"ok": True})


@app.post("/api/tutor")
@login_required
@need_profile
def tutor(p):
    d = request.get_json(force=True, silent=True) or {}
    msg = (d.get("message") or "").strip()[:2000]
    if not msg:
        return err("Type your question first.")
    mode = d.get("mode") if d.get("mode") in agent.MODES else "explain_simple"
    topic = d.get("topic_id") or None
    hist = qa("SELECT role,content FROM tutor_msgs WHERE profile_id=? ORDER BY id DESC LIMIT 6", (p["id"],))[::-1]
    ex("INSERT INTO tutor_msgs(user_id,profile_id,role,content,mode,topic_id,created_at) VALUES(?,?,?,?,?,?,?)", (session["uid"], p["id"], "user", msg, mode, topic, iso()))
    text, sources, grounded, warn = agent.tutor_answer(me(), p, msg, mode, topic, hist)
    mid = ex("INSERT INTO tutor_msgs(user_id,profile_id,role,content,mode,topic_id,sources,grounded,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
             (session["uid"], p["id"], "assistant", text, mode, topic, json.dumps(sources), int(grounded), iso()))
    return jsonify({"id": mid, "content": text, "sources": sources, "grounded": grounded, "warning": warn, "ai": agent.llm_available()})


@app.get("/api/tutor/history")
@login_required
@need_profile
def tutor_hist(p):
    rows = qa("SELECT id,role,content,mode,topic_id,sources,rating,grounded FROM tutor_msgs WHERE profile_id=? ORDER BY id DESC LIMIT 40", (p["id"],))[::-1]
    for r in rows:
        r["sources"] = json.loads(r["sources"]) if r["sources"] else []
    return jsonify({"messages": rows})


@app.delete("/api/tutor/history")
@login_required
@need_profile
def tutor_clear(p):
    ex("DELETE FROM tutor_msgs WHERE profile_id=?", (p["id"],))
    return jsonify({"ok": True})


@app.post("/api/tutor/<int:mid>/rate")
@login_required
def tutor_rate(mid):
    d = request.get_json(force=True, silent=True) or {}
    r = 1 if d.get("rating") == 1 else -1 if d.get("rating") == -1 else 0
    ex("UPDATE tutor_msgs SET rating=? WHERE id=? AND user_id=?", (r, mid, session["uid"]))
    return jsonify({"ok": True})


# --------------------------------------------------------------------------
# analytics + agent view + home
# --------------------------------------------------------------------------
@app.get("/api/analytics")
@login_required
@need_profile
def analytics(p):
    topics = topic_rows(p)
    days = []
    for i in range(13, -1, -1):
        d0 = (local_now() - timedelta(days=i)).strftime("%Y-%m-%d")
        days.append(d0)
    allatt = qa("SELECT correct, time_spent, created_at FROM attempts WHERE profile_id=?", (p["id"],))
    off = timedelta(minutes=int(request.headers.get("X-TZ-Offset", "0") or 0))
    perday = {d0: [0, 0] for d0 in days}
    for a in allatt:
        d0 = (parse(a["created_at"]) - off).strftime("%Y-%m-%d")
        if d0 in perday:
            perday[d0][0] += 1
            perday[d0][1] += a["correct"]
    trend = [{"day": d0, "attempts": v[0], "accuracy": round(v[1] / v[0], 3) if v[0] else None} for d0, v in perday.items()]
    wk = qa("SELECT DISTINCT day FROM events WHERE user_id=? AND day>=? AND type IN ('q_correct','q_wrong','lesson','quest','revision','mock')", (session["uid"], days[-7]))
    tot = len(allatt)
    acc = round(sum(a["correct"] for a in allatt) / tot, 3) if tot else None
    rev_total = q1("SELECT COUNT(*) c FROM revision_items WHERE profile_id=?", (p["id"],))["c"]
    rev_due = agent.due_revision_count(p["id"])
    weak = sorted([t for t in topics if t["attempts"] > 0], key=lambda t: t["mastery"])[:4]
    focus = q1("SELECT COALESCE(SUM(minutes),0) s FROM focus_sessions WHERE profile_id=?", (p["id"],))["s"]
    errs = qa("SELECT error_tag t, COUNT(*) c FROM attempts WHERE profile_id=? AND correct=0 AND error_tag IS NOT NULL GROUP BY error_tag", (p["id"],))
    avg_m = round(sum(t["mastery"] for t in topics) / len(topics), 3) if topics else 0
    return jsonify({"topics": topics, "trend": trend, "week_days": [r["day"] for r in wk], "total_attempts": tot, "accuracy": acc,
                    "revision_due": rev_due, "revision_total": rev_total, "weak": weak, "focus_minutes": focus, "errors": errs,
                    "avg_mastery": avg_m, "avg_time": round(sum(a["time_spent"] or 0 for a in allatt) / tot, 1) if tot else 0})


@app.get("/api/agent")
@login_required
@need_profile
def agent_view(p):
    mem = qa("SELECT kind,text,created_at FROM agent_memory WHERE profile_id=? ORDER BY id", (p["id"],))
    rated = q1("SELECT COUNT(*) c FROM tutor_msgs WHERE profile_id=? AND rating!=0", (p["id"],))["c"]
    return jsonify({"memory": mem, "attempts_total": q1("SELECT COUNT(*) c FROM attempts WHERE profile_id=?", (p["id"],))["c"],
                    "attempts_until_reflection": max(0, 10 - p["attempts_since_reflect"]), "rated_answers": rated,
                    "ai": agent.llm_available(), "model": os.environ.get("STUDYPILOT_MODEL", "claude-sonnet-5-5") if agent.llm_available() else None})


@app.post("/api/agent/reflect")
@login_required
@need_profile
def agent_reflect(p):
    mem = agent.reflect(p)
    ex("DELETE FROM plan_tasks WHERE profile_id=? AND day>=? AND status='todo' AND user_added=0", (p["id"], today()))
    agent.build_plan(q1("SELECT * FROM profiles WHERE id=?", (p["id"],)))
    return jsonify({"memory": mem})


@app.get("/api/home")
@login_required
@need_profile
def home(p):
    u = me()
    if not q1("SELECT 1 x FROM plan_tasks WHERE profile_id=? AND day>=?", (p["id"], today())):
        agent.build_plan(p)
    tasks = qa("SELECT * FROM plan_tasks WHERE profile_id=? AND day=? ORDER BY id", (p["id"], today()))
    topics = topic_rows(p)
    started = [t for t in topics if t["attempts"] or t["learned"]]
    avg = sum(t["mastery"] for t in topics) / len(topics) if topics else 0
    last = q1("SELECT topic_id FROM attempts WHERE profile_id=? ORDER BY id DESC LIMIT 1", (p["id"],))
    cont = next((t for t in topics if last and t["topic_id"] == last["topic_id"]), None)
    if not cont and topics:
        cont = max(topics, key=lambda t: t["weight"] * (1 - t["mastery"]))
    pace = agent.pace_estimate(p)
    coach = q1("SELECT text FROM agent_memory WHERE profile_id=? AND kind='coach_note'", (p["id"],))
    weak = q1("SELECT text FROM agent_memory WHERE profile_id=? AND kind='weak_topics'", (p["id"],))
    focus = q1("SELECT COALESCE(SUM(minutes),0) s FROM focus_sessions WHERE user_id=?", (u["id"],))["s"]
    todays_xp = q1("SELECT COALESCE(SUM(xp),0) s FROM events WHERE user_id=? AND day=?", (u["id"], today()))["s"]
    studied_today = u["last_active"] == today()
    return jsonify({"user": user_public(u), "profile": profile_public(p), "tasks": tasks, "continue": cont, "avg_mastery": round(avg, 3),
                    "topics_started": len(started), "topics_total": len(topics), "pace": pace, "revision_due": agent.due_revision_count(p["id"]),
                    "coach": (coach or weak or {}).get("text"), "garden_stage": garden_stage(focus), "xp_today": todays_xp, "studied_today": studied_today,
                    "ai": agent.llm_available()})


# --------------------------------------------------------------------------
# static
# --------------------------------------------------------------------------
@app.get("/")
def index():
    return send_from_directory(os.path.join(BASE, "static"), "index.html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n  StudyPilot is running →  http://localhost:{port}\n  AI tutor: {'ON' if agent.llm_available() else 'offline mode (set ANTHROPIC_API_KEY to enable)'}\n")
    app.run(host="0.0.0.0", port=port, debug=False)
