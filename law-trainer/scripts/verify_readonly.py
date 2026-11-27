"""בדיקה שהאפליקציה לא שינתה דבר בתיקיית הקורסים.
שימוש:
  python3 scripts/verify_readonly.py before   # לפני קליטה – שומר תמונת מצב
  python3 scripts/verify_readonly.py after    # אחרי קליטה – משווה
תמונת המצב נשמרת ב-data/ (לא בתיקיית הקורסים)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import config, ingest  # noqa: E402

snap_file = config.DATA_DIR / "readonly_snapshot.json"
mode = sys.argv[1] if len(sys.argv) > 1 else "after"
src = config.SOURCE_DIR
if not src.is_dir():
    sys.exit(f"תיקייה לא נמצאה: {src}")
print(f"סורק (קריאה בלבד): {src}")
snap = {k: list(v) for k, v in ingest.snapshot(src).items()}
if mode == "before":
    snap_file.write_text(json.dumps(snap, ensure_ascii=False))
    print(f"נשמרה תמונת מצב של {len(snap)} קבצים.")
else:
    old = json.loads(snap_file.read_text())
    added = sorted(set(snap) - set(old))
    removed = sorted(set(old) - set(snap))
    changed = sorted(k for k in set(old) & set(snap) if old[k] != snap[k])
    if not (added or removed or changed):
        print(f"✅ תקין: {len(snap)} קבצים, אף קובץ לא נוסף, נמחק או השתנה.")
    else:
        print("❌ נמצאו שינויים (ייתכן שמקורם ב-iCloud או בעריכה שלך, לא באפליקציה):")
        for name, lst in (("נוספו", added), ("נמחקו", removed), ("השתנו", changed)):
            for x in lst:
                print(f"  {name}: {x}")
        sys.exit(1)
