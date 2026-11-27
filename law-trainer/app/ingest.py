"""קליטת חומר הקורס. קריאה בלבד: כל קובץ נקרא פעם אחת כבייטים ("rb") ומפוענח מהזיכרון.
אף פונקציה כאן לא כותבת, מזיזה או משנה דבר בתיקיית המקור."""
import hashlib
import io
import os
import re
from pathlib import Path

from . import config, db, search

SUPPORTED = {".pdf", ".docx", ".pptx", ".txt", ".md"}
MAX_CHUNK = 1800
DOC_TYPES = {
    "syllabus": "סילבוס", "slides": "מצגת", "summary": "סיכום",
    "ruling": "פסק דין", "past_exam": "מבחן עבר", "legislation": "חקיקה", "other": "אחר",
}


# ---------- קריאה ----------
def read_bytes(path: Path) -> bytes:
    with open(path, "rb") as f:  # קריאה בלבד
        return f.read()


def extract(name: str, data: bytes):
    """מחזיר רשימת (loc_type, loc, text)."""
    ext = Path(name).suffix.lower()
    out = []
    if ext == ".pdf":
        import pymupdf
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            for i, page in enumerate(doc, 1):
                out.append(("page", i, fix_rtl(page.get_text("text"))))
    elif ext == ".docx":
        import docx
        d = docx.Document(io.BytesIO(data))
        paras = [p.text for p in d.paragraphs if p.text.strip()]
        for t in d.tables:
            for row in t.rows:
                paras.append(" | ".join(c.text for c in row.cells))
        buf, start = [], 1
        for i, p in enumerate(paras, 1):
            buf.append(p)
            if sum(len(x) for x in buf) > MAX_CHUNK * 0.8:
                out.append(("para", start, "\n".join(buf)))
                buf, start = [], i + 1
        if buf:
            out.append(("para", start, "\n".join(buf)))
    elif ext == ".pptx":
        from pptx import Presentation
        prs = Presentation(io.BytesIO(data))
        for i, slide in enumerate(prs.slides, 1):
            parts = []
            for shp in slide.shapes:
                if shp.has_text_frame:
                    parts.append(shp.text_frame.text)
                if getattr(shp, "has_table", False) and shp.has_table:
                    for row in shp.table.rows:
                        parts.append(" | ".join(c.text for c in row.cells))
            if slide.has_notes_slide:
                notes = slide.notes_slide.notes_text_frame.text
                if notes.strip():
                    parts.append("הערות: " + notes)
            out.append(("slide", i, "\n".join(parts)))
    elif ext in (".txt", ".md"):
        text = data.decode("utf-8", errors="replace")
        for i in range(0, len(text), MAX_CHUNK):
            out.append(("para", i // MAX_CHUNK + 1, text[i:i + MAX_CHUNK]))
    # פיצול יחידות ארוכות, שמירה על מספר העמוד/שקף
    final = []
    for lt, loc, text in out:
        text = re.sub(r"[ \t]+", " ", text or "").strip()
        if len(text) < 20:
            continue
        for j in range(0, len(text), MAX_CHUNK):
            final.append((lt, loc, text[j:j + MAX_CHUNK]))
    return final


HEB = re.compile(r"[\u05D0-\u05EA]")


def fix_rtl(text):
    """PDF בעברית: סוגריים לעתים הפוכים. אם בשורה עברית סוגר מופיע לפני פותח – מחליפים."""
    out = []
    for line in text.splitlines():
        if HEB.search(line):
            o, c = line.find("("), line.find(")")
            if c != -1 and (o == -1 or c < o):
                line = line.translate(str.maketrans("()", ")("))
        out.append(line)
    return "\n".join(out)


def guess_doc_type(rel_path: str, first_text: str = "") -> str:
    n = rel_path.lower()
    t = (first_text or "")[:600]
    if re.search(r"סילבוס|syllabus|תכנית הקורס|סילאבוס", n + t):
        return "syllabus"
    if re.search(r"מבחן|בחינה|מועד א|מועד ב|exam|פתרון|בוחן", n):
        return "past_exam"
    if re.search(r"סיכום|summary", n):
        return "summary"
    if re.search(r'פס"ד|פסק.?דין|ע"א|בג"ץ|רע"א|דנ"א|ע"פ|ruling', n + t[:200]):
        return "ruling"
    if re.search(r"חוק |פקודת|תקנות", n):
        return "legislation"
    if n.endswith(".pptx") or re.search(r"מצגת|הרצאה|שיעור|lecture", n):
        return "slides"
    return "other"


def is_icloud_stub(name: str) -> bool:
    return name.startswith(".") and name.endswith(".icloud")


# ---------- סריקה ----------
def list_course_dirs(root: Path = None, depth: int = 3):
    """תתי-תיקיות עד עומק 3 (שנה/סמסטר/קורס) – לבחירת קורס."""
    root = Path(root or config.SOURCE_DIR)
    if not root.is_dir():
        return []
    res = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        d = len(rel.parts)
        dirnames[:] = sorted(x for x in dirnames if not x.startswith("."))
        if d >= depth:
            dirnames[:] = []
        if d == 0:
            continue
        n_files = sum(1 for _ in Path(dirpath).rglob("*") if _.suffix.lower() in SUPPORTED)
        res.append({"rel": str(rel), "depth": d, "files": n_files})
    return res


def scan_course(course_id: int, folder: Path, classify=None):
    """קולט את כל הקבצים הנתמכים בתיקייה. מחזיר סיכום."""
    folder = Path(folder)
    summary = {"added": 0, "updated": 0, "unchanged": 0, "skipped": [], "icloud": []}
    for dirpath, dirnames, filenames in os.walk(folder):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for fn in sorted(filenames):
            p = Path(dirpath) / fn
            rel = str(p.relative_to(folder))
            if is_icloud_stub(fn):
                summary["icloud"].append(rel[:-7].replace("/.", "/").lstrip("."))
                continue
            if fn.startswith(".") or fn.startswith("~$"):
                continue
            if p.suffix.lower() not in SUPPORTED:
                if p.suffix.lower() in (".doc", ".ppt"):
                    summary["skipped"].append(rel + " (פורמט ישן – לשמור כ-DOCX/PPTX)")
                continue
            res = ingest_bytes(course_id, rel, str(p), read_bytes(p), "scan", classify, os.stat(p))
            summary[res] += 1
    return summary


def ingest_bytes(course_id, rel, abs_path, data, origin="scan", classify=None, st=None):
    sha = hashlib.sha256(data).hexdigest()
    existing = db.one("SELECT * FROM files WHERE course_id=? AND rel_path=?", (course_id, rel))
    if existing and existing["sha256"] == sha:
        return "unchanged"
    try:
        chunks = extract(rel, data)
        status, note = ("ok", None) if chunks else ("empty", "לא חולץ טקסט (ייתכן PDF סרוק)")
    except Exception as e:  # קובץ פגום/מוצפן
        chunks, status, note = [], "error", f"שגיאת חילוץ: {e.__class__.__name__}"
    first = chunks[0][2] if chunks else ""
    doc_type = guess_doc_type(rel, first)
    if doc_type == "other" and classify and chunks:
        try:
            doc_type = classify(rel, first) or "other"
        except Exception:
            pass
    with db.tx() as c:
        if existing:
            ids = [r[0] for r in c.execute("SELECT id FROM chunks WHERE file_id=?", (existing["id"],))]
            for i in ids:
                c.execute("DELETE FROM chunks_fts WHERE rowid=?", (i,))
            c.execute("DELETE FROM chunks WHERE file_id=?", (existing["id"],))
            fid = existing["id"]
            keep_type = existing["doc_type"] if existing["doc_type_confirmed"] else doc_type
            c.execute("UPDATE files SET sha256=?, size=?, mtime=?, doc_type=?, status=?, note=?, n_chunks=?, "
                      "ingested_at=datetime('now','localtime') WHERE id=?",
                      (sha, len(data), st.st_mtime if st else None, keep_type, status, note, len(chunks), fid))
        else:
            cur = c.execute("INSERT INTO files(course_id, rel_path, abs_path, origin, sha256, size, mtime, doc_type, "
                            "status, note, n_chunks) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                            (course_id, rel, abs_path, origin, sha, len(data), st.st_mtime if st else None,
                             doc_type, status, note, len(chunks)))
            fid = cur.lastrowid
        for lt, loc, text in chunks:
            cur = c.execute("INSERT INTO chunks(file_id, course_id, loc_type, loc, text) VALUES (?,?,?,?,?)",
                            (fid, course_id, lt, loc, text))
            search.index_chunk(c, cur.lastrowid, text)
    return "updated" if existing else "added"


# ---------- אימות קריאה בלבד ----------
def snapshot(folder: Path):
    """מיפוי נתיב -> (גודל, mtime, sha256) לכל קובץ. משמש לבדיקה שלא שונה דבר."""
    snap = {}
    for dirpath, _, filenames in os.walk(folder):
        for fn in filenames:
            p = Path(dirpath) / fn
            st = os.stat(p)
            snap[str(p.relative_to(folder))] = (st.st_size, st.st_mtime_ns, hashlib.sha256(read_bytes(p)).hexdigest())
    return snap
