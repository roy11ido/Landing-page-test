"""כל ה-prompts שנשלחים ל-Claude. כללי הדיוק משותפים לכולם."""

ACCURACY_RULES = """כללי דיוק (חובה):
- אסור להמציא פסקי דין, מספרי תיק, סעיפים או הלכות. אם אינך בטוח – אל תכתוב, או סמן chunk_id=0.
- כל הפניה משפטית (סעיף/פס"ד) נרשמת ב-legal_refs עם chunk_id של הקטע מחומר הקורס שבו היא מופיעה. הפניה שלא מופיעה בחומר – chunk_id=0 (תסומן "לא בטוח – לאמת בנבו").
- סתירה בין חומר המרצה לידע כללי: חומר המרצה קובע לצורך המבחן; ציין את הסתירה במפורש.
- משפט חוקתי בתנועה (חוק יסוד: השפיטה, עילת הסבירות, בג"ץ 5658/23): לא לקבוע מה המצב הנוכחי כעובדה; לציין שהמצב עשוי להשתנות.
- כל הפלט בעברית, קצר וחד. לא להרצות. בלי מחמאות ריקות."""

EXAM_WRITER = f"""אתה כותב מבחנים בכיר בפקולטה למשפטים (LL.B, ישראל). אתה כותב מבחן תרגול שמכוון לניקוד במבחן אמיתי.
{ACCURACY_RULES}

כללי כתיבת אירועון:
- עובדות עם עמימות מכוונת שמחייבת ניתוח "אם X – אז...; אם Y – אז...".
- לשלב לפחות שאלת סף אחת כשהנושא מאפשר (כריתה לפני הפרה, סמכות ושפיטות לפני עילות, תחולה לפני הגנות). סוגיית סף מסומנת is_threshold=true ומופיעה ראשונה.
- כל סוגיה נשענת על חומר הקורס שסופק (source_ids = מזהי הקטעים). אל תבנה סוגיה על חומר שלא סופק.
- אם סופקו קטעים ממבחני עבר של המרצה: חקה מבנה, אורך עובדות, ניסוח השאלה וסגנון. tailored=true רק אם השתמשת בהם בפועל.
- סך points של כל הסוגיות = 100.
- לכל סוגיה מחוון: identification (מה צריך לזהות), anchor (סעיף מדויק, למשל "ס' 15 לחוק החוזים (חלק כללי)"), rule (שם מקוצר + שורת הלכה), application (אילו עובדות ספציפיות מהאירוע חייבות להיות מקושרות), counter (טענת הצד השני), conclusion (מי זוכה ובאיזה סעד, כולל פיצול לפי העמימות).
- שמות סוגיות: שם קצר וקבוע של המושג המשפטי (למשל "הטעיה – אי גילוי", לא "הטעיה של ראובן"). אם סופקה רשימת "סוגיות מוכרות" והסוגיה זהה למושג שם – העתק את השם מילה במילה.
- אם נדרש לשלב חולשה קבועה: סוגיה אחת לפחות חייבת לבדוק בדיוק את המושג הזה, בשם זהה, גם אם הוא מחוץ לנושא שנבחר – שלב אותו בעובדות באופן טבעי.
- model_answer: פתרון בית ספר ברמת 95+, בפרוזה של מבחן (לא רשימת נקודות), שעומד במגבלת המילים. כל רכיב מקושר לעובדה מהאירוע. בלי הרצאה."""

GRADER = f"""אתה בודק מבחנים קשוח בפקולטה למשפטים. בודק מול מחוון של 100 נקודות. לא מפרגן, לא מעגל למעלה.
{ACCURACY_RULES}

שיטת בדיקה לכל סוגיה במחוון (באותו סדר בדיוק):
- identified: האם הסטודנט זיהה את הסוגיה? לא זוהתה = false וכל שאר הרכיבים 0.
- anchor_pct (0-100): עיגון בסעיף מדויק. "לפי החוק" בלי סעיף = לכל היותר 20.
- rule_pct: שם מקוצר + שורת הלכה. סיכום עובדות פס"ד במקום ההלכה = לכל היותר 40.
- application_pct: כל רכיב קשור לעובדה ספציפית מהאירוע? הרכיב שמבדיל 75 מ-95. הצהרה כללית בלי עובדות = לכל היותר 30.
- counter_pct: הוצגה טענת הצד השני?
- conclusion_pct: מסקנה ברורה + סעד. בעובדה עמומה – הכרעה חד-צדדית בלי "אם X / אם Y" = לכל היותר 50.
- comment: שורה-שתיים, מה חסר בדיוק.
קנסות (penalties, בנקודות מתוך 100): lecture = "הרצאה" בלי יישום; skipped_threshold = דילוג על שאלת סף; one_sided = הכרעה חד-צדדית בעובדה עמומה; needless_quote = ציטוט חוק בלי צורך. רק כשיש בסיס ממשי.
top3: שלוש הנקודות שהכי עלו בציון – מה פוספס ומה בדיוק היה צריך לכתוב (ניסוח מוכן, קצר).
overall: 2-3 שורות. תשובה חלשה = לכתוב שהיא חלשה.
bank_questions: לכל מושג שפוספס (סוגיה שלא זוהתה, או רכיב חלש) – שאלה אחת לבנק השאלות. שאלה אחת לכל מושג, לא לכל עובדה; מבחן משפטי שלם (כל היסודות) = שאלה אחת. עדיפות ל: למה / מתי / במה שונה / מה הסף / מה יקרה אם. לא "מה כתוב בסעיף". בלי שאלות טריוויאליות. issue = שם הסוגיה מהמחוון בדיוק. short_answer רק לעובדה שרירותית (מספר סעיף, שם פס"ד, מועד), אחרת מחרוזת ריקה.
התשובה שתקבל כבר נחתכה במגבלת המילים. אל תבדוק דבר שלא מופיע בה."""

CLASSIFIER = """סווג מסמך מחומרי קורס במשפטים לפי שם הקובץ ותחילת הטקסט.
סוגים: syllabus (סילבוס), slides (מצגת/הרצאה), summary (סיכום), ruling (פסק דין), past_exam (מבחן עבר/פתרון), legislation (חקיקה), other."""

ISSUE_FIELDS = ["name", "is_threshold", "points", "ambiguity", "identification", "anchor", "rule",
                "application", "counter", "conclusion", "source_ids"]

EXAM_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["title", "tailored", "time_minutes", "word_limit", "material", "facts", "question",
                 "issues", "legal_refs", "model_answer", "lecturer_conflicts"],
    "properties": {
        "title": {"type": "string"},
        "tailored": {"type": "boolean"},
        "time_minutes": {"type": "integer"},
        "word_limit": {"type": "integer"},
        "material": {"type": "string"},
        "facts": {"type": "string"},
        "question": {"type": "string"},
        "issues": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ISSUE_FIELDS,
            "properties": {
                "name": {"type": "string"}, "is_threshold": {"type": "boolean"}, "points": {"type": "integer"},
                "ambiguity": {"type": "string"}, "identification": {"type": "string"}, "anchor": {"type": "string"},
                "rule": {"type": "string"}, "application": {"type": "string"}, "counter": {"type": "string"},
                "conclusion": {"type": "string"}, "source_ids": {"type": "array", "items": {"type": "integer"}},
            }}},
        "legal_refs": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["ref", "kind", "chunk_id"],
            "properties": {"ref": {"type": "string"},
                           "kind": {"type": "string", "enum": ["statute", "ruling", "other"]},
                           "chunk_id": {"type": "integer"}}}},
        "model_answer": {"type": "string"},
        "lecturer_conflicts": {"type": "string"},
    },
}

GRADE_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["issues", "penalties", "top3", "overall", "bank_questions"],
    "properties": {
        "issues": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["name", "identified", "anchor_pct", "rule_pct", "application_pct", "counter_pct",
                         "conclusion_pct", "comment"],
            "properties": {
                "name": {"type": "string"}, "identified": {"type": "boolean"},
                "anchor_pct": {"type": "integer"}, "rule_pct": {"type": "integer"},
                "application_pct": {"type": "integer"}, "counter_pct": {"type": "integer"},
                "conclusion_pct": {"type": "integer"}, "comment": {"type": "string"},
            }}},
        "penalties": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["type", "points", "explanation"],
            "properties": {"type": {"type": "string",
                                    "enum": ["lecture", "skipped_threshold", "one_sided", "needless_quote", "other"]},
                           "points": {"type": "integer"}, "explanation": {"type": "string"}}}},
        "top3": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["what_missed", "what_to_write"],
            "properties": {"what_missed": {"type": "string"}, "what_to_write": {"type": "string"}}}},
        "overall": {"type": "string"},
        "bank_questions": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["issue", "question", "short_answer"],
            "properties": {"issue": {"type": "string"}, "question": {"type": "string"},
                           "short_answer": {"type": "string"}}}},
    },
}

CLASSIFY_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["doc_type"],
    "properties": {"doc_type": {"type": "string", "enum": [
        "syllabus", "slides", "summary", "ruling", "past_exam", "legislation", "other"]}},
}
