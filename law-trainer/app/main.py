import hashlib
import hmac
import json
import secrets
import threading
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import config, db, exams, ingest, llm, progress, prompts

db.init()
app = FastAPI(title="מאמן מבחנים")
STATIC = config.BASE_DIR / "static"


def _secret():
    if config.SECRET:
        return config.SECRET
    r = db.one("SELECT value FROM settings WHERE key='secret'")
    if r:
        return r["value"]
    s = secrets.token_hex(32)
    with db.tx() as c:
        c.execute("INSERT INTO settings(key, value) VALUES ('secret', ?)", (s,))
    return s


def _token():
    return hmac.new(_secret().encode(), config.PIN.encode(), hashlib.sha256).hexdigest()


@app.middleware("http")
async def auth(request: Request, call_next):
    p = request.url.path
    if config.PIN and p.startswith("/api/") and p != "/api/login":
        if not hmac.compare_digest(request.cookies.get("auth", ""), _token()):
            return JSONResponse({"detail": "נדרשת התחברות"}, status_code=401)
    return await call_next(request)


class Login(BaseModel):
    pin: str


@app.post("/api/login")
def login(body: Login):
    if config.PIN and not hmac.compare_digest(body.pin, config.PIN):
        time.sleep(1)
        raise HTTPException(401, "קוד שגוי")
    r = JSONResponse({"ok": True})
    r.set_cookie("auth", _token(), httponly=True, samesite="strict", max_age=60 * 60 * 24 * 90)
    return r


# ---------- jobs ----------
def run_job(kind, fn):
    jid = uuid.uuid4().hex[:12]
    with db.tx() as c:
        c.execute("INSERT INTO jobs(id, kind, status) VALUES (?,?,'running')", (jid, kind))

    def work():
        try:
            res = fn()
            with db.tx() as c:
                c.execute("UPDATE jobs SET status='done', result=? WHERE id=?", (json.dumps(res, ensure_ascii=False), jid))
        except Exception as e:
            msg = str(e) if isinstance(e, llm.LLMError) else f"{e.__class__.__name__}: {e}"
            with db.tx() as c:
                c.execute("UPDATE jobs SET status='error', error=? WHERE id=?", (msg, jid))

    threading.Thread(target=work, daemon=True).start()
    return {"job_id": jid}


@app.get("/api/jobs/{jid}")
def job(jid: str):
    j = db.one("SELECT * FROM jobs WHERE id=?", (jid,))
    if not j:
        raise HTTPException(404)
    j["result"] = json.loads(j["result"]) if j["result"] else None
    return j


# ---------- status ----------
@app.get("/api/status")
def status():
    import os
    return {"source_dir": str(config.SOURCE_DIR), "source_exists": config.SOURCE_DIR.is_dir(),
            "api_key": bool(os.environ.get("ANTHROPIC_API_KEY")), "pin": bool(config.PIN),
            "models": {"strong": config.MODEL_STRONG, "cheap": config.MODEL_CHEAP},
            "usage": llm.usage_summary(), "doc_types": ingest.DOC_TYPES}


@app.get("/api/usage")
def usage(ref: str = None):
    return llm.usage_summary(ref)


# ---------- courses ----------
def classify(rel, text):
    d = llm.call_json("classify", prompts.CLASSIFIER, f"קובץ: {rel}\n\n{text[:1500]}", prompts.CLASSIFY_SCHEMA,
                      strong=False, effort="low", max_tokens=500, ref="ingest")
    return d.get("doc_type")


@app.get("/api/source/dirs")
def source_dirs():
    return ingest.list_course_dirs()


class NewCourse(BaseModel):
    name: str
    rel: str = ""
    lecturer: str = ""


def _source_path(rel):
    root = config.SOURCE_DIR.resolve()
    p = (root / rel).resolve()
    if root not in p.parents and p != root:
        raise HTTPException(400, "נתיב מחוץ לתיקיית המקור")
    return p


def _scan(cid, folder):
    import os
    cls = classify if os.environ.get("ANTHROPIC_API_KEY") else None
    return ingest.scan_course(cid, folder, cls)


@app.post("/api/courses")
def create_course(body: NewCourse):
    folder = _source_path(body.rel) if body.rel else None
    if folder and not folder.is_dir():
        raise HTTPException(400, "התיקייה לא קיימת")
    with db.tx() as c:
        cur = c.execute("INSERT INTO courses(name, source_path, lecturer) VALUES (?,?,?)",
                        (body.name, str(folder) if folder else None, body.lecturer))
        cid = cur.lastrowid
    if folder:
        return {"course_id": cid, **run_job("ingest", lambda: _scan(cid, folder))}
    return {"course_id": cid}


@app.get("/api/courses")
def courses():
    return db.query("SELECT c.*, (SELECT COUNT(*) FROM files f WHERE f.course_id=c.id) AS n_files, "
                    "(SELECT COUNT(*) FROM chunks k WHERE k.course_id=c.id) AS n_chunks FROM courses c ORDER BY c.name")


@app.post("/api/courses/{cid}/rescan")
def rescan(cid: int):
    c = db.one("SELECT * FROM courses WHERE id=?", (cid,))
    if not c or not c["source_path"]:
        raise HTTPException(400, "לקורס אין תיקיית מקור")
    return run_job("ingest", lambda: _scan(cid, Path(c["source_path"])))


class CoursePatch(BaseModel):
    name: str = None
    lecturer: str = None
    bible_file_id: int = None


@app.patch("/api/courses/{cid}")
def patch_course(cid: int, body: CoursePatch):
    with db.tx() as c:
        for k, v in body.model_dump(exclude_none=True).items():
            c.execute(f"UPDATE courses SET {k}=? WHERE id=?", (v, cid))
    return {"ok": True}


@app.get("/api/courses/{cid}/files")
def course_files(cid: int):
    return db.query("SELECT id, rel_path, origin, doc_type, doc_type_confirmed, status, note, n_chunks, size "
                    "FROM files WHERE course_id=? ORDER BY rel_path", (cid,))


class FilePatch(BaseModel):
    doc_type: str


@app.patch("/api/files/{fid}")
def patch_file(fid: int, body: FilePatch):
    if body.doc_type not in ingest.DOC_TYPES:
        raise HTTPException(400, "סוג לא חוקי")
    with db.tx() as c:
        c.execute("UPDATE files SET doc_type=?, doc_type_confirmed=1 WHERE id=?", (body.doc_type, fid))
    return {"ok": True}


@app.post("/api/courses/{cid}/upload")
async def upload(cid: int, file: UploadFile = File(...)):
    name = Path(file.filename).name
    if Path(name).suffix.lower() not in ingest.SUPPORTED:
        raise HTTPException(400, "פורמט לא נתמך (PDF/DOCX/PPTX/TXT)")
    data = await file.read()
    dest = config.UPLOADS_DIR / str(cid)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / name).write_bytes(data)  # נשמר בתיקיית האפליקציה בלבד
    res = ingest.ingest_bytes(cid, "העלאות/" + name, str(dest / name), data, "upload", None)
    return {"result": res}


# ---------- exams ----------
class TopicExam(BaseModel):
    course_id: int = None
    topic: str
    n_issues: int = 3
    time_minutes: int = 45
    word_limit: int = 600
    material: str = "חומר סגור"


@app.post("/api/exams/topic")
def topic_exam(b: TopicExam):
    n = max(2, min(3, b.n_issues))

    def fn():
        eid, aid = exams.create_exam(b.course_id, b.topic, n, b.time_minutes, b.word_limit, b.material)
        return {"exam_id": eid, "attempt_id": aid}
    return run_job("exam", fn)


class CheckAnswer(BaseModel):
    course_id: int = None
    question: str
    answer: str
    word_limit: int = 0


@app.post("/api/check")
def check_answer(b: CheckAnswer):
    if not b.question.strip() or not b.answer.strip():
        raise HTTPException(400, "חסרה שאלה או תשובה")

    def fn():
        eid, aid = exams.create_exam(b.course_id, "", 0, 0, b.word_limit or 0, "", given_question=b.question,
                                     kind="pasted")
        exams.submit(aid, b.answer)
        exams.grade(aid)
        return {"attempt_id": aid}
    return run_job("check", fn)


@app.get("/api/attempts")
def attempts(course_id: int = None):
    sql = ("SELECT a.id, a.status, a.score, a.submitted_at, a.started_at, e.course_id, e.kind, e.public_json "
           "FROM attempts a JOIN exams e ON e.id=a.exam_id")
    rows = db.query(sql + (" WHERE e.course_id=?" if course_id else "") + " ORDER BY a.id DESC LIMIT 100",
                    (course_id,) if course_id else ())
    for r in rows:
        r["title"] = json.loads(r.pop("public_json")).get("title")
    return rows


@app.get("/api/attempts/{aid}")
def attempt(aid: int):
    v = exams.attempt_view(aid)
    if not v:
        raise HTTPException(404)
    v["cost"] = llm.usage_summary(f"attempt:{aid}")["ref"]
    return v


class Draft(BaseModel):
    text: str


@app.put("/api/attempts/{aid}/draft")
def draft(aid: int, b: Draft):
    exams.save_draft(aid, b.text)
    return {"ok": True, "words": exams.count_words(b.text)}


@app.post("/api/attempts/{aid}/submit")
def submit(aid: int, b: Draft):
    if not exams.submit(aid, b.text):
        raise HTTPException(409, "המבחן כבר הוגש")
    return run_job("grade", lambda: {"score": exams.grade(aid), "attempt_id": aid})


@app.post("/api/attempts/{aid}/regrade")
def regrade(aid: int):
    if not exams.retry_grade_allowed(aid):
        raise HTTPException(409, "אין מה לבדוק מחדש")
    return run_job("grade", lambda: {"score": exams.grade(aid), "attempt_id": aid})


def _cid(course_id: str = None):
    """'' / None = כל הקורסים, '0' = בלי קורס, אחרת מזהה."""
    return None if course_id in (None, "", "all") else int(course_id)


@app.get("/api/mistakes")
def mistakes(course_id: str = None):
    rows = progress.mistakes(_cid(course_id))
    for r in rows:
        r.pop("key", None)
    return rows


@app.get("/api/weaknesses")
def weaknesses(course_id: str = None):
    return [{k: v for k, v in w.items() if k != "key"} for w in progress.weaknesses(_cid(course_id))]


@app.get("/api/dashboard")
def dashboard(course_id: str = None):
    return progress.dashboard(_cid(course_id))


@app.get("/api/mistakes/missed")
def missed(course_id: str = None):
    return progress.missed_issues(_cid(course_id))


class MistakesExam(BaseModel):
    course_id: int = None
    time_minutes: int = 45
    word_limit: int = 600
    material: str = "חומר סגור"


@app.post("/api/exams/mistakes")
def mistakes_exam(b: MistakesExam):
    m = progress.missed_issues(b.course_id if b.course_id is not None else 0, 4)
    if not m:
        raise HTTPException(400, "אין עדיין טעויות ביומן לקורס הזה")

    def fn():
        eid, aid = exams.create_exam(b.course_id, "", len(m), b.time_minutes, b.word_limit, b.material,
                                     kind="mistakes", missed=m)
        return {"exam_id": eid, "attempt_id": aid}
    return run_job("exam", fn)


# ---------- backup ----------
@app.post("/api/backup")
def backup():
    name = time.strftime("backup-%Y%m%d-%H%M%S.db")
    dest = config.BACKUPS_DIR / name
    db.backup(dest)
    return FileResponse(dest, filename=name, media_type="application/octet-stream")


# ---------- static ----------
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(STATIC / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
def sw():
    return FileResponse(STATIC / "sw.js", media_type="application/javascript")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")
