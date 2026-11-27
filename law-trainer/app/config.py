"""הגדרות. כל הנתונים נשמרים תחת DATA_DIR. תיקיית המקור לקריאה בלבד."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("LAW_DATA_DIR", BASE_DIR / "data"))
DB_PATH = DATA_DIR / "app.db"
UPLOADS_DIR = DATA_DIR / "uploads"
BACKUPS_DIR = DATA_DIR / "backups"

# תיקיית חומרי הקורס – קריאה בלבד. אסור לכתוב אליה.
SOURCE_DIR = Path(os.environ.get(
    "LAW_SOURCE_DIR", str(Path.home() / "Desktop" / "תואר ראשון LLB"))).expanduser()

PIN = os.environ.get("LAW_PIN", "")  # ריק = בלי נעילה (לא מומלץ ברשת ביתית)
SECRET = os.environ.get("LAW_SECRET", "")  # נוצר אוטומטית אם ריק

MODEL_STRONG = os.environ.get("LAW_MODEL_STRONG", "claude-opus-5-5")
MODEL_CHEAP = os.environ.get("LAW_MODEL_CHEAP", "claude-haiku-5-5")

# מחירים ל-1M טוקנים (USD): input, output, cache_write(5m), cache_read
PRICES = {
    "claude-opus-5-5": (4.00, 20.00, 5.00, 0.20),
    "claude-haiku-5-5": (0.10, 0.50, 0.125, 0.01),
    "claude-opus-4-8": (5.00, 25.00, 6.25, 0.50),
    "claude-opus-5": (5.00, 25.00, 6.25, 0.50),
}

# משקלי רכיבים בתוך סוגיה (זיהוי הוא שער: לא זוהתה = 0 לכל הסוגיה)
COMPONENT_WEIGHTS = {
    "anchor": 0.15,      # עיגון
    "rule": 0.20,        # הלכה
    "application": 0.35, # יישום
    "counter": 0.15,     # טענת נגד
    "conclusion": 0.15,  # מסקנה וסעד
}
COMPONENT_LABELS = {
    "identification": "זיהוי", "anchor": "עיגון", "rule": "הלכה",
    "application": "יישום", "counter": "טענת נגד", "conclusion": "מסקנה וסעד",
    "threshold": "סף", "words": "מילים",
}
MAX_PENALTY = 15

CONSTITUTIONAL_KEYWORDS = [
    "חוק יסוד: השפיטה", "חוק-יסוד: השפיטה", "עילת הסבירות", "סבירות קיצונית",
    "5658/23", "פסקת התגברות", "הרפורמה המשפטית", "ועדה לבחירת שופטים",
]
CONSTITUTIONAL_WARNING = (
    "⚠️ משפט חוקתי בתנועה: המצב המשפטי בנושא הזה (חוק יסוד: השפיטה, עילת הסבירות, "
    "בג\"ץ 5658/23) עשוי להשתנות. לבדוק עדכונים לפני הסתמכות על המצב הנוכחי."
)
UNVERIFIED_LABEL = "לא בטוח – לאמת בנבו"

for d in (DATA_DIR, UPLOADS_DIR, BACKUPS_DIR):
    d.mkdir(parents=True, exist_ok=True)
