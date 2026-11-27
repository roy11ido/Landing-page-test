"""בדיקה מול Claude API האמיתי: מבחן קצר אחד + בדיקה. עלות משוערת: כ-$1.
שימוש: .venv/bin/python scripts/smoke_real_api.py
רץ על מסד נתונים זמני – לא נוגע בנתונים שלך."""
import os
import sys
import tempfile
from pathlib import Path

os.environ["LAW_DATA_DIR"] = tempfile.mkdtemp(prefix="law-smoke-")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import db, exams, llm  # noqa: E402

db.init()
print("1/2 כותב מבחן (Opus)…")
eid, aid = exams.create_exam(None, "הטעיה באי-גילוי בחוזה מכר דירה", 2, 20, 200, "חומר סגור")
v = exams.attempt_view(aid)
assert "solution" not in v, "דליפת מחוון!"
print("   ✓", v["exam"]["title"], "|", v["exam"]["n_issues"], "סוגיות")
exams.submit(aid, "ראובן הטעה את שמעון לפי ס' 15 לחוק החוזים כי לא גילה על הרטיבות. שמעון רשאי לבטל.")
print("2/2 בודק (Opus)…")
score = exams.grade(aid)
v = exams.attempt_view(aid)
print(f"   ✓ ציון: {score}/100 | {v['grade']['overall']}")
print(f"   הפניות: {[(r['ref'], r['verified']) for r in v['solution']['legal_refs']]}")
print(f"עלות כוללת: ${llm.usage_summary()['today']:.3f}")
print("✅ החיבור ל-API תקין")
