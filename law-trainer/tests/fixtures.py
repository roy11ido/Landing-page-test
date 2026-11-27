"""יוצר תיקיית קורס דמה (PDF/DOCX/PPTX בעברית) לבדיקות."""
from pathlib import Path


def make_demo_course(root: Path):
    import docx
    import pymupdf
    from pptx import Presentation
    course = root / "שנה א" / "סמסטר א" / "דיני חוזים"
    course.mkdir(parents=True, exist_ok=True)
    d = docx.Document()
    d.add_paragraph("סילבוס – דיני חוזים. נושאים: כריתה, הצעה וקיבול, פגמים בכריתה: טעות, הטעיה, כפייה, עושק.")
    d.add_paragraph("ציון: מבחן סופי 100%. חומר סגור. 3 שעות.")
    d.save(course / "סילבוס דיני חוזים.docx")
    prs = Presentation()
    for title, body in [
        ("הטעיה", "סעיף 15 לחוק החוזים (חלק כללי): מי שהתקשר בחוזה עקב טעות שהיא תוצאת הטעיה שהטעהו הצד השני רשאי לבטל את החוזה. הטעיה כוללת אי-גילוי עובדות שלפי דין, נוהג או נסיבות היה על הצד השני לגלותן."),
        ("טעות", "סעיף 14 לחוק החוזים: טעות יסודית שהצד השני ידע או היה עליו לדעת – רשאי לבטל. טעות בכדאיות העסקה אינה עילת ביטול."),
        ("חובת גילוי", "ע\"א 838/75 ספיר נ' רייך: חובת גילוי נגזרת מחובת תום הלב במשא ומתן (ס' 12)."),
    ]:
        s = prs.slides.add_slide(prs.slide_layouts[1])
        s.shapes.title.text = title
        s.placeholders[1].text = body
    prs.save(course / "מצגת הרצאה 3 - פגמים בכריתה.pptx")
    pdf = pymupdf.open()
    p = pdf.new_page()
    p.insert_htmlbox(pymupdf.Rect(40, 40, 560, 800), '<p dir="rtl">מבחן מועד א תשפ"ה. אירוע: ראובן מכר לשמעון דירה ולא גילה '
                     'על רטיבות קשה בקירות. שמעון גילה לאחר חודש. דונו בזכויות הצדדים. מגבלה: 800 מילים.</p>')
    pdf.save(course / "מבחן מועד א 2025.pdf")
    (course / ".הרצאה 4.pdf.icloud").write_bytes(b"stub")
    return course
