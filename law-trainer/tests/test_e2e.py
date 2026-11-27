"""מבחן מקצה לקצה עם מודל מדומה: קליטה → יצירה → כתיבה → הגשה → ציון → יומן טעויות.
בודק גם שהמחוון לא דולף לדפדפן לפני הגשה ושתיקיית המקור לא השתנתה."""
import importlib
import json
import os
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.fixtures import make_demo_course  # noqa: E402

SECRET_MARKERS = ["SECRET_MODEL_ANSWER_XYZ", "RUBRIC_ANCHOR_XYZ", "RUBRIC_RULE_XYZ"]


@pytest.fixture()
def env(tmp_path, monkeypatch):
    src = tmp_path / "source"
    make_demo_course(src)
    monkeypatch.setenv("LAW_SOURCE_DIR", str(src))
    monkeypatch.setenv("LAW_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("LAW_PIN", "")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    for m in [k for k in list(sys.modules) if k.startswith("app")]:
        del sys.modules[m]
    import app.config  # noqa
    import app.main as main
    importlib.reload(main)
    from app import llm, ingest
    calls = []
    override = {}

    def fake_call_json(task, system, user, schema, **kw):
        calls.append({"task": task, "user": user})
        if task == "exam_write":
            import re
            ids = [int(x) for x in re.findall(r"\[#(\d+)\]", user)]
            s15 = next((int(i) for i, body in re.findall(r"\[#(\d+)\][^\n]*\n([^\[]*)", user) if "סעיף 15" in body), 0)
            return {
                "title": "הטעיה במכר דירה", "tailored": True, "time_minutes": 45, "word_limit": 50,
                "material": "חומר סגור", "facts": "ראובן מכר לשמעון דירה ושתק על רטיבות.", "question": "דונו בזכויות הצדדים.",
                "issues": [
                    {"name": "כריתת חוזה", "is_threshold": True, "points": 20, "ambiguity": "", "identification": "לזהות כריתה",
                     "anchor": "RUBRIC_ANCHOR_XYZ", "rule": "RUBRIC_RULE_XYZ", "application": "חתימה", "counter": "אין",
                     "conclusion": "נכרת", "source_ids": ids[:1]},
                    {"name": "הטעיה באי-גילוי", "is_threshold": False, "points": 50, "ambiguity": "האם ידע",
                     "identification": "הטעיה", "anchor": "ס' 15", "rule": "ספיר נ' רייך", "application": "רטיבות",
                     "counter": "טעות בכדאיות", "conclusion": "ביטול", "source_ids": ids[:2]},
                    {"name": "טעות", "is_threshold": False, "points": 30, "ambiguity": "", "identification": "ס' 14",
                     "anchor": "ס' 14", "rule": "", "application": "", "counter": "", "conclusion": "", "source_ids": [999999]},
                ],
                "legal_refs": [{"ref": "ס' 15 לחוק החוזים (חלק כללי)", "kind": "statute", "chunk_id": s15},
                               {"ref": "ע\"א 1234/99 פלוני נ' אלמוני", "kind": "ruling", "chunk_id": 0}],
                "model_answer": "SECRET_MODEL_ANSWER_XYZ", "lecturer_conflicts": "",
            }
        if task == "grade" and "grade" in override:
            return override["grade"]
        if task == "grade":
            return {"bank_questions": [
                {"issue": "כריתת חוזה", "question": "מה הסף לגמירות דעת כשאין חתימה?", "short_answer": ""},
                {"issue": "הטעיה באי-גילוי", "question": "במה שונה הטעיה בשתיקה מטעות לפי ס' 14?", "short_answer": ""}],
                "issues": [
                {"name": "כריתת חוזה", "identified": False, "anchor_pct": 0, "rule_pct": 0, "application_pct": 0,
                 "counter_pct": 0, "conclusion_pct": 0, "comment": "דילגת על הסף"},
                {"name": "הטעיה באי-גילוי", "identified": True, "anchor_pct": 100, "rule_pct": 50, "application_pct": 40,
                 "counter_pct": 0, "conclusion_pct": 100, "comment": "יישום חלש"},
                {"name": "טעות", "identified": True, "anchor_pct": 100, "rule_pct": 100, "application_pct": 100,
                 "counter_pct": 100, "conclusion_pct": 100, "comment": ""}],
                "penalties": [{"type": "skipped_threshold", "points": 5, "explanation": "אין כריתה"},
                              {"type": "lecture", "points": 50, "explanation": "קנס מוגזם – צריך להיחתך"}],
                "top3": [{"what_missed": "כריתה", "what_to_write": "החוזה נכרת לפי ס' 1"}] * 3, "overall": "תשובה בינונית."}
        if task == "classify":
            return {"doc_type": "other"}
        raise AssertionError(task)

    monkeypatch.setattr(llm, "call_json", fake_call_json)
    from fastapi.testclient import TestClient
    return {"client": TestClient(main.app), "src": src, "calls": calls, "ingest": ingest, "override": override}


def wait(client, job_id):
    for _ in range(100):
        j = client.get(f"/api/jobs/{job_id}").json()
        if j["status"] != "running":
            assert j["status"] == "done", j["error"]
            return j["result"]
        time.sleep(0.05)
    raise TimeoutError


def test_full_flow(env):
    c, src, ingest = env["client"], env["src"], env["ingest"]
    before = ingest.snapshot(src)

    dirs = c.get("/api/source/dirs").json()
    rel = next(d["rel"] for d in dirs if d["rel"].endswith("דיני חוזים"))
    r = c.post("/api/courses", json={"name": "דיני חוזים", "rel": rel}).json()
    summ = wait(c, r["job_id"])
    assert summ["added"] == 3 and summ["icloud"], summ
    cid = r["course_id"]
    files = {f["rel_path"]: f for f in c.get(f"/api/courses/{cid}/files").json()}
    types = {k.split("/")[-1]: v["doc_type"] for k, v in files.items()}
    assert types["סילבוס דיני חוזים.docx"] == "syllabus"
    assert types["מבחן מועד א 2025.pdf"] == "past_exam"
    assert types["מצגת הרצאה 3 - פגמים בכריתה.pptx"] == "slides"

    # יצירת מבחן
    r = c.post("/api/exams/topic", json={"course_id": cid, "topic": "הטעיה ואי גילוי", "word_limit": 50}).json()
    res = wait(c, r["job_id"])
    aid = res["attempt_id"]
    prompt = env["calls"][-1]["user"]
    assert "סעיף 15" in prompt and "מבחני עבר" in prompt  # RAG החזיר את השקף ואת מבחן העבר

    # אין דליפה לפני הגשה
    raw = c.get(f"/api/attempts/{aid}").text
    for m in SECRET_MARKERS:
        assert m not in raw
    v = json.loads(raw)
    assert "solution" not in v and "grade" not in v and v["status"] == "writing"
    assert v["exam"]["tailored"] is True and v["exam"]["word_limit"] == 50
    # גם רשימות לא דולפות
    assert all(m not in c.get("/api/attempts").text for m in SECRET_MARKERS)

    # טיוטה
    answer = " ".join(["מילה"] * 60) + " סוף"
    assert c.put(f"/api/attempts/{aid}/draft", json={"text": answer}).json()["words"] == 61
    assert c.get(f"/api/attempts/{aid}").json()["draft"] == answer

    # הגשה ובדיקה
    r = c.post(f"/api/attempts/{aid}/submit", json={"text": answer}).json()
    wait(c, r["job_id"])
    grade_prompt = env["calls"][-1]["user"]
    assert "סוף" not in grade_prompt.split("<תשובת_הסטודנט")[1]  # מה שמעבר ל-50 מילים לא נשלח לבודק
    v = c.get(f"/api/attempts/{aid}").json()
    assert v["status"] == "graded"
    # 0 (לא זוהה) + 50*(.15+.1+.14+0+.15)=27 + 30 = 57; קנסות: 5 + 10 (50 נחתך לתקרה של 10 לקנס) = 15 (תקרה כוללת) → 42
    assert v["score"] == 42.0, v["score"]
    assert v["grade"]["cut_at"] is not None
    assert v["solution"]["model_answer"] == "SECRET_MODEL_ANSWER_XYZ"
    refs = v["solution"]["legal_refs"]
    assert refs[0]["verified"] is True and "שקף" in refs[0]["source"] and refs[1]["label"] == "לא בטוח – לאמת בנבו"
    assert v["solution"]["issues"][2]["source_ids"] == []  # מזהה מקור מומצא הוסר

    # יומן טעויות
    ms = c.get("/api/mistakes").json()
    kinds = {m["error_type"] for m in ms}
    assert {"threshold", "application", "counter", "words"} <= kinds
    # הגשה כפולה חסומה
    assert c.post(f"/api/attempts/{aid}/submit", json={"text": "x"}).status_code == 409

    # תיקיית המקור לא השתנתה
    assert ingest.snapshot(src) == before


def test_check_answer_and_general(env):
    c = env["client"]
    r = c.post("/api/check", json={"question": "שאלה כלשהי על חוזים", "answer": "תשובה קצרה", "word_limit": 0}).json()
    res = wait(c, r["job_id"])
    v = c.get(f"/api/attempts/{res['attempt_id']}").json()
    assert v["status"] == "graded" and v["exam"]["general"] is True
    assert v["exam"]["facts"] == "שאלה כלשהי על חוזים"


def test_word_cut():
    from app import exams
    t, cut = exams.cut_to_limit("א ב  ג\nד ה", 3)
    assert t == "א ב  ג" and cut == 6
    assert exams.cut_to_limit("א ב", 5) == ("א ב", None)


def test_hebrew_prefix_search(env):
    from app.search import normalize
    n = normalize("והטעיה בחוזה")
    assert "הטעיה" in n.split() and "חוזה" in n.split()


def test_pin(env, monkeypatch):
    from app import config
    monkeypatch.setattr(config, "PIN", "1234")
    c = env["client"]
    assert c.get("/api/status").status_code == 401
    assert c.post("/api/login", json={"pin": "0000"}).status_code == 401
    assert c.post("/api/login", json={"pin": "1234"}).status_code == 200
    assert c.get("/api/status").status_code == 200
