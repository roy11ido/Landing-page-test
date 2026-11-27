"""יצירת מבחן, בדיקה, ציון. המחוון (secret_json) לא יוצא מהשרת לפני הגשה."""
import json
import re
import time

from . import config, db, llm, progress, prompts, search

TOKEN = re.compile(r"\S+")


# ---------- מילים ----------
def count_words(text):
    return len(TOKEN.findall(text or ""))


def cut_to_limit(text, limit):
    """מחזיר (טקסט_נבדק, אינדקס_חיתוך_בתווים או None)."""
    if not limit:
        return text, None
    for i, m in enumerate(TOKEN.finditer(text or ""), 1):
        if i == limit:
            return text[:m.end()], m.end()
    return text, None


# ---------- הקשר מהקורס ----------
def gather_context(course_id, query, k=14):
    if not course_id:
        return {"text": "", "ids": set(), "has_past": False, "chunks": {}}
    hits = search.search(course_id, query, k)
    past = search.search(course_id, query, 3, doc_types=["past_exam"])
    if not past:
        past = db.query("SELECT c.id, c.file_id, c.text, c.loc_type, c.loc, f.rel_path, f.doc_type FROM chunks c "
                        "JOIN files f ON f.id=c.file_id WHERE c.course_id=? AND f.doc_type='past_exam' "
                        "ORDER BY f.id, c.loc LIMIT 3", (course_id,))
    syl = db.query("SELECT c.id, c.file_id, c.text, c.loc_type, c.loc, f.rel_path, f.doc_type FROM chunks c "
                   "JOIN files f ON f.id=c.file_id WHERE c.course_id=? AND f.doc_type='syllabus' "
                   "ORDER BY f.id, c.loc LIMIT 2", (course_id,))
    course = db.one("SELECT * FROM courses WHERE id=?", (course_id,))
    bible = course.get("bible_file_id") if course else None
    chunks, parts = {}, []

    def add(title, rows):
        if not rows:
            return
        parts.append(f"## {title}")
        for r in rows:
            if r["id"] in chunks:
                continue
            chunks[r["id"]] = r
            tag = " (מקור מרכזי של הקורס)" if bible and r.get("file_id") == bible else ""
            parts.append(f"[#{r['id']}] {search.source_label(r)}{tag}\n{r['text']}")

    add("סילבוס", syl)
    add("מבחני עבר של המרצה (לחיקוי מבנה וסגנון)", past)
    add("חומר רלוונטי מהקורס", hits)
    return {"text": "\n\n".join(parts), "ids": set(chunks), "has_past": bool(past), "chunks": chunks}


# ---------- אימות הפניות ----------
def verify_refs(refs, ctx):
    out = []
    for r in refs or []:
        ok = False
        cid = r.get("chunk_id") or 0
        if cid and cid in ctx["chunks"]:
            nums = re.findall(r"\d+", r.get("ref", ""))
            text = ctx["chunks"][cid]["text"]
            ok = all(n in text for n in nums) if nums else True
        src = search.source_label(ctx["chunks"][cid]) if ok else None
        out.append({"ref": r.get("ref"), "kind": r.get("kind"), "verified": ok,
                    "source": src, "label": None if ok else config.UNVERIFIED_LABEL})
    return out


def constitutional(*texts):
    blob = " ".join(t or "" for t in texts)
    return any(k in blob for k in config.CONSTITUTIONAL_KEYWORDS)


# ---------- יצירת מבחן ----------
def create_exam(course_id, topic, n_issues=3, time_minutes=45, word_limit=600, material="חומר סגור",
                given_question=None, kind="topic", missed=None):
    query = (given_question or "")[:600] + " " + (topic or "") + " " + " ".join(m["issue"] for m in missed or [])
    ctx = gather_context(course_id, query)
    general = not ctx["ids"]
    known = progress.known_issue_names(course_id)
    forced = [] if given_question or missed else progress.open_weakness_names(course_id, 1)
    req = []
    if missed:
        req.append("משימה: מבחן מיומן הטעויות. אירועון אחד שבנוי רק מהסוגיות הבאות, שפוספסו בעבר "
                   "(שם הסוגיה במחוון זהה לשם כאן; ברכיבים שפוספסו – לבנות עובדות שמחייבות בדיוק אותם):\n" +
                   "\n".join(f"- {m['issue']} (פוספס: {', '.join(m['types'])})" for m in missed))
    elif given_question:
        req.append("משימה: אל תכתוב שאלה חדשה. השתמש בשאלה הבאה כפי שהיא (העתק ל-facts ול-question), "
                   "ובנה עבורה מחוון ופתרון בית ספר.\n\n<שאלה>\n" + given_question + "\n</שאלה>")
    else:
        req.append(f"משימה: כתוב אירועון קצר לתרגול נושא: «{topic}». {n_issues} סוגיות בדיוק.")
    req.append(f"זמן: {time_minutes} דקות. מגבלת מילים לתשובה: {word_limit or 'ללא'}. {material}.")
    if forced:
        req.append(f"חובה לשלב חולשה קבועה (סוגיה נוספת מעבר ל-{n_issues}, בשם זהה): {forced[0]}")
    if known:
        req.append("סוגיות מוכרות בקורס (להשתמש בשם זהה אם רלוונטי): " + " | ".join(known))
    if general:
        req.append("אין חומר קורס זמין. כתוב מבחן כללי, tailored=false, וכל ההפניות chunk_id=0.")
    user = ("<חומר_הקורס>\n" + ctx["text"] + "\n</חומר_הקורס>\n\n" if ctx["text"] else "") + "\n".join(req)
    data = llm.call_json("exam_write", prompts.EXAM_WRITER, user, prompts.EXAM_SCHEMA, strong=True,
                         effort="high", ref=f"exam:{topic or 'pasted'}")
    issues = data.get("issues") or []
    total = sum(max(0, i.get("points", 0)) for i in issues) or 1
    for i in issues:  # נרמול ל-100
        i["points"] = round(100 * max(0, i.get("points", 0)) / total, 1)
        i["source_ids"] = [s for s in i.get("source_ids", []) if s in ctx["ids"]]
        i["sources"] = [search.source_label(ctx["chunks"][s]) for s in i["source_ids"]]
    refs = verify_refs(data.get("legal_refs"), ctx)
    wl = word_limit if word_limit is not None else data.get("word_limit")
    public = {
        "title": data.get("title") or topic, "topic": topic, "kind": kind,
        "time_minutes": time_minutes, "word_limit": wl, "material": material,
        "facts": given_question if given_question else data.get("facts"),
        "question": "" if given_question else data.get("question"),
        "tailored": bool(data.get("tailored")) and ctx["has_past"],
        "general": general,
        "constitutional_warning": config.CONSTITUTIONAL_WARNING if constitutional(
            topic, data.get("facts"), data.get("model_answer")) else None,
        "n_issues": len(issues),
    }
    if missed:
        public["title"] = public["title"] or "מבחן מיומן הטעויות"
    fk = {progress.issue_key(f) for f in forced}
    for i in issues:
        i["from_weakness"] = progress.issue_key(i["name"]) in fk
    secret = {"forced_weakness": forced, "issues": issues, "legal_refs": refs, "model_answer": data.get("model_answer"),
              "lecturer_conflicts": data.get("lecturer_conflicts")}
    with db.tx() as c:
        cur = c.execute("INSERT INTO exams(course_id, kind, topic, public_json, secret_json) VALUES (?,?,?,?,?)",
                        (course_id, kind, topic, json.dumps(public, ensure_ascii=False),
                         json.dumps(secret, ensure_ascii=False)))
        exam_id = cur.lastrowid
        cur = c.execute("INSERT INTO attempts(exam_id, started_at) VALUES (?,?)", (exam_id, time.time()))
        attempt_id = cur.lastrowid
    return exam_id, attempt_id


# ---------- תצוגה ציבורית (לפני הגשה) ----------
PUBLIC_ATTEMPT_FIELDS = ("id", "exam_id", "status", "draft", "started_at", "submitted_at", "word_count", "cut_at")


def attempt_view(attempt_id):
    """זה הדבר היחיד שהדפדפן מקבל. secret_json נכלל רק אחרי הגשה + בדיקה."""
    a = db.one("SELECT * FROM attempts WHERE id=?", (attempt_id,))
    if not a:
        return None
    e = db.one("SELECT * FROM exams WHERE id=?", (a["exam_id"],))
    view = {k: a[k] for k in PUBLIC_ATTEMPT_FIELDS}
    view["exam"] = json.loads(e["public_json"])
    view["course_id"] = e["course_id"]
    view["server_time"] = time.time()
    if a["status"] in ("graded",):
        view["answer"] = a["answer"]
        view["score"] = a["score"]
        view["grade"] = json.loads(a["grade_json"])
        view["solution"] = json.loads(e["secret_json"])
    elif a["status"] in ("submitted", "grading", "grade_error"):
        view["answer"] = a["answer"]
    return view


def save_draft(attempt_id, text):
    with db.tx() as c:
        c.execute("UPDATE attempts SET draft=? WHERE id=? AND status='writing'", (text, attempt_id))


def submit(attempt_id, text):
    a = db.one("SELECT * FROM attempts WHERE id=?", (attempt_id,))
    if not a or a["status"] != "writing":
        return False
    e = db.one("SELECT public_json FROM exams WHERE id=?", (a["exam_id"],))
    wl = json.loads(e["public_json"]).get("word_limit")
    _, cut = cut_to_limit(text, wl)
    with db.tx() as c:
        c.execute("UPDATE attempts SET status='submitted', answer=?, draft=?, submitted_at=?, word_count=?, cut_at=? "
                  "WHERE id=?", (text, text, time.time(), count_words(text), cut, attempt_id))
    return True


# ---------- בדיקה ----------
def compute_score(issues, graded, penalties, cut):
    by_name = {g.get("name"): g for g in graded}
    rows, total, mistakes = [], 0.0, []
    for idx, iss in enumerate(issues):
        g = graded[idx] if idx < len(graded) else by_name.get(iss["name"], {})
        P = iss["points"]
        comp = {}
        if not g.get("identified"):
            got = 0.0
            comp = {k: 0.0 for k in config.COMPONENT_WEIGHTS}
            mistakes.append((iss["name"], "threshold" if iss.get("is_threshold") else "identification", 0.0, P,
                             g.get("comment", "")))
        else:
            got = 0.0
            for k, w in config.COMPONENT_WEIGHTS.items():
                pct = max(0, min(100, int(g.get(k + "_pct", 0))))
                pts = round(P * w * pct / 100, 1)
                comp[k] = pts
                got += pts
                if pct < 70:
                    mistakes.append((iss["name"], k, pts, round(P * w, 1), g.get("comment", "")))
        total += got
        rows.append({"name": iss["name"], "points": P, "got": round(got, 1), "identified": bool(g.get("identified")),
                     "components": comp, "max_components": {k: round(P * w, 1) for k, w in config.COMPONENT_WEIGHTS.items()},
                     "comment": g.get("comment", ""), "is_threshold": iss.get("is_threshold", False)})
    pen_total = 0
    clean_pen = []
    for p in penalties or []:
        pts = max(0, min(10, int(p.get("points", 0))))
        if pts and pen_total + pts <= config.MAX_PENALTY:
            pen_total += pts
            clean_pen.append({**p, "points": pts})
            if p.get("type") == "skipped_threshold":
                mistakes.append(("שאלת סף", "threshold", 0, pts, p.get("explanation", "")))
    if cut is not None:
        mistakes.append(("מגבלת מילים", "words", 0, 0, "חריגה – מה שמעבר לגבול לא נבדק"))
    score = round(max(0.0, total - pen_total), 1)
    return score, rows, clean_pen, mistakes


def grade(attempt_id):
    a = db.one("SELECT * FROM attempts WHERE id=?", (attempt_id,))
    e = db.one("SELECT * FROM exams WHERE id=?", (a["exam_id"],))
    pub, sec = json.loads(e["public_json"]), json.loads(e["secret_json"])
    with db.tx() as c:
        c.execute("UPDATE attempts SET status='grading' WHERE id=?", (attempt_id,))
    try:
        checked, cut = cut_to_limit(a["answer"], pub.get("word_limit"))
        rubric = [{k: i[k] for k in ("name", "is_threshold", "points", "ambiguity", "identification", "anchor",
                                     "rule", "application", "counter", "conclusion")} for i in sec["issues"]]
        user = (f"<שאלה>\n{pub.get('facts')}\n\n{pub.get('question') or ''}\n</שאלה>\n\n"
                f"<מחוון>\n{json.dumps(rubric, ensure_ascii=False, indent=1)}\n</מחוון>\n\n"
                f"<פתרון_בית_ספר>\n{sec.get('model_answer')}\n</פתרון_בית_ספר>\n\n"
                f"<תשובת_הסטודנט מגבלת_מילים=\"{pub.get('word_limit') or 'ללא'}\" נחתכה=\"{'כן' if cut else 'לא'}\">\n"
                f"{checked}\n</תשובת_הסטודנט>")
        g = llm.call_json("grade", prompts.GRADER, user, prompts.GRADE_SCHEMA, strong=True, effort="high",
                          ref=f"attempt:{attempt_id}")
        score, rows, pens, mistakes = compute_score(sec["issues"], g.get("issues", []), g.get("penalties"), cut)
        result = {"issues": rows, "penalties": pens, "top3": g.get("top3", [])[:3], "overall": g.get("overall", ""),
                  "cut_at": cut, "word_limit": pub.get("word_limit"),
                  "constitutional_warning": pub.get("constitutional_warning") or (
                      config.CONSTITUTIONAL_WARNING if constitutional(g.get("overall")) else None)}
        with db.tx() as c:
            c.execute("UPDATE attempts SET status='graded', score=?, grade_json=? WHERE id=?",
                      (score, json.dumps(result, ensure_ascii=False), attempt_id))
            now = time.time()
            for r in result["issues"]:
                c.execute("INSERT INTO issue_results(attempt_id, course_id, issue, points, got, identified, ts) "
                          "VALUES (?,?,?,?,?,?,?)", (attempt_id, e["course_id"], r["name"], r["points"], r["got"],
                                                     int(r["identified"]), a["submitted_at"] or now))
            existing = {q[0] for q in c.execute("SELECT question FROM questions WHERE course_id IS ?", (e["course_id"],))}
            for q in g.get("bank_questions") or []:
                if q.get("question") and q["question"] not in existing:
                    c.execute("INSERT INTO questions(course_id, topic, question, short_answer, status, source, source_ref) "
                              "VALUES (?,?,?,?, 'red', 'mistake', ?)", (e["course_id"], q.get("issue"), q["question"],
                                                                       q.get("short_answer") or None, f"attempt:{attempt_id}"))
                    existing.add(q["question"])
            for issue, etype, sc, mx, note in mistakes:
                c.execute("INSERT INTO mistakes(course_id, attempt_id, issue, error_type, component_score, component_max, note) "
                          "VALUES (?,?,?,?,?,?,?)", (e["course_id"], attempt_id, issue, etype, sc, mx, note))
        return score
    except Exception:
        with db.tx() as c:
            c.execute("UPDATE attempts SET status='grade_error' WHERE id=?", (attempt_id,))
        raise


def retry_grade_allowed(attempt_id):
    a = db.one("SELECT status FROM attempts WHERE id=?", (attempt_id,))
    return a and a["status"] in ("submitted", "grade_error")
