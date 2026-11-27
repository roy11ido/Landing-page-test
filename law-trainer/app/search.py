"""חיפוש טקסט מלא בעברית: נרמול ניקוד ותחיליות (ו/ה/ב/ל/מ/ש/כ)."""
import re
from . import db

NIQQUD = re.compile(r"[֑-ׇ]")
WORD = re.compile(r"[א-תA-Za-z0-9]+")
PREFIXES = "והבלמשכ"
FINALS = str.maketrans("ךםןףץ", "כמנפצ")
STOP = set("של את על עם או גם כי אם לא זה זו הוא היא הם הן יש אין כל בין אך רק עד אל מן".split())


def _variants(tok):
    tok = tok.translate(FINALS)
    out = {tok}
    t = tok
    for _ in range(2):  # עד 2 אותיות תחילית (למשל "וה", "שב")
        if len(t) > 3 and t[0] in PREFIXES:
            t = t[1:]
            out.add(t)
    return out


def normalize(text):
    text = NIQQUD.sub("", text or "").replace('"', "").replace("״", "").replace("'", "")
    toks = []
    for w in WORD.findall(text.lower()):
        toks.extend(_variants(w))
    return " ".join(toks)


def index_chunk(conn, chunk_id, text):
    conn.execute("INSERT INTO chunks_fts(rowid, norm) VALUES (?, ?)", (chunk_id, normalize(text)))


def search(course_id, q, limit=12, doc_types=None):
    terms = []
    seen = set()
    for w in WORD.findall(NIQQUD.sub("", q.replace('"', "").replace("״", "")).lower()):
        if w in STOP or len(w) < 2:
            continue
        for v in _variants(w):
            if v not in seen:
                seen.add(v)
                terms.append('"' + v + '"')
    if not terms:
        return []
    match = " OR ".join(terms)
    sql = ("SELECT c.id, c.file_id, c.text, c.loc_type, c.loc, f.rel_path, f.doc_type, bm25(chunks_fts) AS rank "
           "FROM chunks_fts JOIN chunks c ON c.id = chunks_fts.rowid JOIN files f ON f.id = c.file_id "
           "WHERE chunks_fts MATCH ? AND c.course_id = ?")
    args = [match, course_id]
    if doc_types:
        sql += " AND f.doc_type IN (%s)" % ",".join("?" * len(doc_types))
        args += list(doc_types)
    sql += " ORDER BY rank LIMIT ?"
    args.append(limit)
    return db.query(sql, args)


def source_label(row):
    kind = {"page": "עמ'", "slide": "שקף", "para": "פסקה"}.get(row["loc_type"], "")
    return f"{row['rel_path']}, {kind} {row['loc']}"
