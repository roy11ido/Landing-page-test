"""שלב 2: יומן טעויות, חולשה קבועה, מבחן מיומן הטעויות, בנק שאלות מטעויות, דשבורד."""
from tests.test_e2e import env, wait  # noqa: F401


def make_course(c):
    rel = next(d["rel"] for d in c.get("/api/source/dirs").json() if d["rel"].endswith("דיני חוזים"))
    r = c.post("/api/courses", json={"name": "דיני חוזים", "rel": rel}).json()
    wait(c, r["job_id"])
    return r["course_id"]


def run_exam(c, cid, topic="הטעיה"):
    r = c.post("/api/exams/topic", json={"course_id": cid, "topic": topic, "word_limit": 500}).json()
    aid = wait(c, r["job_id"])["attempt_id"]
    r = c.post(f"/api/attempts/{aid}/submit", json={"text": "תשובה"}).json()
    wait(c, r["job_id"])
    return aid


def perfect(names):
    return {"issues": [{"name": n, "identified": True, "anchor_pct": 100, "rule_pct": 100, "application_pct": 100,
                        "counter_pct": 100, "conclusion_pct": 100, "comment": ""} for n in names],
            "penalties": [], "top3": [], "overall": "טוב", "bank_questions": []}


def test_persistent_weakness_cycle(env):
    c, calls = env["client"], env["calls"]
    cid = make_course(c)

    a1 = run_exam(c, cid)
    assert c.get(f"/api/weaknesses?course_id={cid}").json() == []  # פעם אחת = עדיין לא קבועה
    # שאלות בנק נוצרו מהטעויות, בסטטוס אדום
    d = c.get(f"/api/dashboard?course_id={cid}").json()
    assert d["status"]["red"] == 2

    # מבחן שני: הפרומפט כבר מכיר את שמות הסוגיות
    run_exam(c, cid)
    write_prompt = [x for x in calls if x["task"] == "exam_write"][-1]["user"]
    assert "סוגיות מוכרות" in write_prompt and "כריתת חוזה" in write_prompt
    # אותה שאלה לא נכנסת פעמיים לבנק
    assert c.get(f"/api/dashboard?course_id={cid}").json()["status"]["red"] == 2

    weak = c.get(f"/api/weaknesses?course_id={cid}").json()
    names = {w["issue"] for w in weak}
    assert {"כריתת חוזה", "הטעיה באי-גילוי"} <= names
    assert all(w["misses"] >= 2 and w["open"] for w in weak)
    ms = c.get(f"/api/mistakes?course_id={cid}").json()
    assert any(m["persistent"] and m["issue"] == "כריתת חוזה" for m in ms)

    # מבחן שלישי: החולשה הקבועה נכנסת אוטומטית
    env["override"]["grade"] = perfect(["כריתת חוזה", "הטעיה באי-גילוי", "טעות"])
    run_exam(c, cid, "כפייה")
    write_prompt = [x for x in calls if x["task"] == "exam_write"][-1]["user"]
    assert "חובה לשלב חולשה קבועה" in write_prompt
    # אחרי 100% בסוגיות – החולשות נסגרות (רק מגבלת מילים/סף-קנס יכולות להישאר)
    weak = c.get(f"/api/weaknesses?course_id={cid}").json()
    assert not {"כריתת חוזה", "הטעיה באי-גילוי"} & {w["issue"] for w in weak}

    # דשבורד
    d = c.get(f"/api/dashboard?course_id={cid}").json()
    assert [s["score"] for s in d["series"]][-1] == 100.0 and d["stats"]["n"] == 3
    lost = {x["type"]: x["points"] for x in d["lost"]}
    assert lost["threshold"] > 0 and lost["application"] > 0
    assert d["lost"] == sorted(d["lost"], key=lambda x: -x["points"])


def test_mistakes_exam(env):
    c, calls = env["client"], env["calls"]
    cid = make_course(c)
    assert c.post("/api/exams/mistakes", json={"course_id": cid}).status_code == 400  # יומן ריק
    run_exam(c, cid)
    missed = c.get(f"/api/mistakes/missed?course_id={cid}").json()
    assert missed and missed[0]["issue"]
    r = c.post("/api/exams/mistakes", json={"course_id": cid}).json()
    aid = wait(c, r["job_id"])["attempt_id"]
    prompt = [x for x in calls if x["task"] == "exam_write"][-1]["user"]
    assert "מבחן מיומן הטעויות" in prompt and "כריתת חוזה" in prompt and "חובה לשלב חולשה" not in prompt
    v = c.get(f"/api/attempts/{aid}").json()
    assert v["exam"]["kind"] == "mistakes" and "solution" not in v


def test_backfill(env):
    """מסד מגרסת שלב 1 (בלי issue_results) – מתמלא אוטומטית."""
    from app import db
    c = env["client"]
    cid = make_course(c)
    run_exam(c, cid)
    with db.tx() as x:
        x.execute("DELETE FROM issue_results")
    db.init()
    assert db.one("SELECT COUNT(*) n FROM issue_results")["n"] == 3
