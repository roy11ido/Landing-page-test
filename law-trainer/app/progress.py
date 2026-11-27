"""יומן טעויות, חולשות קבועות ודשבורד."""
import re
import time

from . import config, db

PUNCT = re.compile(r"[^\wא-ת ]+")


def issue_key(name):
    """נרמול שם סוגיה להשוואה: בלי פיסוק/רווחים כפולים/אותיות סופיות."""
    s = PUNCT.sub(" ", (name or "").translate(str.maketrans("ךםןףץ", "כמנפצ"))).strip()
    return re.sub(r"\s+", " ", s)


def _where(course_id, alias=""):
    a = alias + "." if alias else ""
    if course_id is None:
        return "1=1", ()
    if course_id == 0:
        return f"{a}course_id IS NULL", ()
    return f"{a}course_id=?", (course_id,)


def mistakes(course_id=None):
    w, args = _where(course_id, "m")
    rows = db.query(f"SELECT m.*, c.name AS course FROM mistakes m LEFT JOIN courses c ON c.id=m.course_id "
                    f"WHERE {w} ORDER BY m.id DESC LIMIT 500", args)
    weak = {x["key"] for x in weaknesses(course_id)}  # רק פתוחות
    for r in rows:
        r["persistent"] = (r["course_id"], issue_key(r["issue"])) in weak
    return rows


def weaknesses(course_id=None, include_closed=False):
    """סוגיה שפוספסה בשני מבחנים שונים או יותר = חולשה קבועה.
    נסגרת כשבמבחן מאוחר יותר אותה סוגיה קיבלה 80%+ (או, למגבלת מילים, מבחן בלי חריגה)."""
    w, args = _where(course_id, "m")
    rows = db.query(f"SELECT m.course_id, m.issue, m.error_type, m.attempt_id, a.submitted_at AS ts "
                    f"FROM mistakes m JOIN attempts a ON a.id=m.attempt_id WHERE {w} ORDER BY a.submitted_at", args)
    groups = {}
    for r in rows:
        g = groups.setdefault((r["course_id"], issue_key(r["issue"])), {
            "course_id": r["course_id"], "issue": r["issue"], "attempts": set(), "types": {}, "last_miss": 0})
        g["attempts"].add(r["attempt_id"])
        g["types"][r["error_type"]] = g["types"].get(r["error_type"], 0) + 1
        g["last_miss"] = max(g["last_miss"], r["ts"] or 0)
        g["issue"] = r["issue"]  # השם האחרון
    out = []
    for (cid, key), g in groups.items():
        if len(g["attempts"]) < 2:
            continue
        closed = _closed_after(cid, key, g)
        if closed and not include_closed:
            continue
        out.append({"key": (cid, key), "course_id": cid, "issue": g["issue"], "misses": len(g["attempts"]),
                    "types": [config.COMPONENT_LABELS.get(t, t) for t, _ in sorted(g["types"].items(), key=lambda x: -x[1])],
                    "error_types": list(g["types"]), "open": not closed})
    out.sort(key=lambda x: (-x["misses"], x["issue"]))
    return out


def _closed_after(cid, key, g):
    if set(g["types"]) == {"words"}:
        we, eargs = _where(cid, "e")
        later = db.one(f"SELECT 1 FROM attempts a JOIN exams e ON e.id=a.exam_id WHERE {we} AND a.status='graded' "
                       f"AND a.cut_at IS NULL AND json_extract(e.public_json, '$.word_limit') > 0 AND a.submitted_at>? LIMIT 1",
                       eargs + (g["last_miss"],))
        return bool(later)
    w, args = _where(cid)
    res = db.query(f"SELECT issue, points, got FROM issue_results WHERE {w} AND ts>?", args + (g["last_miss"],))
    return any(issue_key(r["issue"]) == key and r["points"] and r["got"] / r["points"] >= 0.8 for r in res)


def open_weakness_names(course_id, n=3):
    if not course_id:
        return []
    return [w["issue"] for w in weaknesses(course_id)[:n] if w["issue"] not in ("מגבלת מילים",)]


def known_issue_names(course_id, n=40):
    if not course_id:
        return []
    rows = db.query("SELECT issue, MAX(ts) t FROM issue_results WHERE course_id=? GROUP BY issue ORDER BY t DESC LIMIT ?",
                    (course_id, n))
    return [r["issue"] for r in rows]


def missed_issues(course_id, n=6):
    """סוגיות שפוספסו – למבחן מיומן הטעויות. קודם חולשות קבועות פתוחות, אחר כך השאר לפי תדירות."""
    w, args = _where(course_id)
    rows = db.query(f"SELECT issue, error_type, COUNT(*) n, MAX(id) last FROM mistakes WHERE {w} AND error_type!='words' "
                    f"GROUP BY issue, error_type ORDER BY n DESC, last DESC", args)
    weak = {issue_key(x["issue"]) for x in weaknesses(course_id)}
    agg = {}
    for r in rows:
        k = issue_key(r["issue"])
        a = agg.setdefault(k, {"issue": r["issue"], "types": [], "n": 0, "weak": k in weak})
        a["types"].append(config.COMPONENT_LABELS.get(r["error_type"], r["error_type"]))
        a["n"] += r["n"]
    return sorted(agg.values(), key=lambda a: (not a["weak"], -a["n"]))[:n]


def dashboard(course_id=None):
    w, args = _where(course_id, "e")
    series = db.query(f"SELECT a.id, a.score, a.submitted_at AS ts, e.kind, e.course_id, e.public_json FROM attempts a "
                      f"JOIN exams e ON e.id=a.exam_id WHERE {w} AND a.status='graded' ORDER BY a.submitted_at", args)
    import json
    for s in series:
        s["title"] = json.loads(s.pop("public_json")).get("title")
        s["date"] = time.strftime("%d/%m", time.localtime(s["ts"] or 0))
    wm, margs = _where(course_id, "m")
    lost = db.query(f"SELECT error_type, SUM(component_max - component_score) AS pts, COUNT(*) n FROM mistakes m "
                    f"WHERE {wm} GROUP BY error_type", margs)
    wq, qargs = _where(course_id)
    status = {r["status"]: r["n"] for r in db.query(f"SELECT status, COUNT(*) n FROM questions WHERE {wq} GROUP BY status", qargs)}
    scores = [s["score"] for s in series]
    last5, prev5 = scores[-5:], scores[-10:-5]
    return {
        "series": series,
        "lost": sorted([{"type": r["error_type"], "label": config.COMPONENT_LABELS.get(r["error_type"], r["error_type"]),
                         "points": round(r["pts"] or 0, 1), "count": r["n"]} for r in lost], key=lambda x: -x["points"]),
        "weaknesses": [{k: v for k, v in x.items() if k != "key"} for x in weaknesses(course_id)],
        "status": {"red": status.get("red", 0), "yellow": status.get("yellow", 0), "green": status.get("green", 0)},
        "stats": {"n": len(scores), "last": scores[-1] if scores else None,
                  "avg5": round(sum(last5) / len(last5), 1) if last5 else None,
                  "prev5": round(sum(prev5) / len(prev5), 1) if prev5 else None},
    }
