"use strict";
const $app = document.getElementById("app");
const S = { status: null, docTypes: {}, timers: [] };
const LABELS = { anchor: "עיגון", rule: "הלכה", application: "יישום", counter: "טענת נגד", conclusion: "מסקנה וסעד",
  identification: "זיהוי", threshold: "סף", words: "מילים" };
const PEN = { lecture: "הרצאה בלי יישום", skipped_threshold: "דילוג על שאלת סף", one_sided: "הכרעה חד-צדדית בעובדה עמומה",
  needless_quote: "ציטוט חוק בלי צורך", other: "אחר" };

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const words = t => (t.match(/\S+/g) || []).length;
const fmtTime = s => { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60;
  return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0"); };
const scoreCls = s => s >= 85 ? "s-ok" : s >= 65 ? "s-mid" : "s-bad";

async function api(path, opts = {}) {
  const o = { headers: {}, ...opts };
  if (o.body && !(o.body instanceof FormData)) { o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(o.body); }
  const r = await fetch(path, o);
  if (r.status === 401) { location.hash = "#/login"; throw new Error("נדרשת התחברות"); }
  const ct = r.headers.get("content-type") || "";
  const data = ct.includes("json") ? await r.json() : await r.blob();
  if (!r.ok) throw new Error(data.detail || "שגיאה " + r.status);
  return data;
}

async function waitJob(jobId, onTick) {
  const t0 = Date.now();
  for (;;) {
    const j = await api("/api/jobs/" + jobId);
    if (j.status === "done") return j.result;
    if (j.status === "error") throw new Error(j.error);
    onTick && onTick(Math.round((Date.now() - t0) / 1000));
    await new Promise(r => setTimeout(r, 2500));
  }
}

async function refreshCost() {
  try { const u = await api("/api/usage"); document.getElementById("cost").textContent = `$${u.today.toFixed(2)} היום · $${u.month.toFixed(2)} החודש`; } catch (e) {}
}

function clearTimers() { S.timers.forEach(clearInterval); S.timers = []; }
function view(html) { $app.innerHTML = html; window.scrollTo(0, 0); }
function busy(msg) { return `<div class="card"><span class="spinner"></span><span id="busy">${esc(msg)}</span></div>`; }
function errBox(e) { return `<div class="card err">${esc(e.message || e)}</div>`; }

async function courseOptions(selected) {
  const cs = await api("/api/courses");
  return `<option value="">— בלי קורס (מבחן כללי) —</option>` +
    cs.map(c => `<option value="${c.id}" ${String(c.id) === String(selected) ? "selected" : ""}>${esc(c.name)}</option>`).join("");
}

// ---------------- screens ----------------
const routes = {
  async "login"() {
    view(`<h1>כניסה</h1><div class="card"><label>קוד</label><input id="pin" type="password" inputmode="numeric" autocomplete="current-password">
      <p></p><button class="full" id="go">כניסה</button><p id="m" class="err"></p></div>`);
    document.getElementById("go").onclick = async () => {
      try { await api("/api/login", { method: "POST", body: { pin: document.getElementById("pin").value } }); location.hash = "#/"; }
      catch (e) { document.getElementById("m").textContent = e.message; }
    };
  },

  async ""() {
    const st = S.status = await api("/api/status"); S.docTypes = st.doc_types;
    const warn = [];
    if (!st.api_key) warn.push("חסר ANTHROPIC_API_KEY – יצירת מבחנים ובדיקה לא יעבדו.");
    if (!st.source_exists) warn.push("תיקיית הקורסים לא נמצאה: " + esc(st.source_dir));
    if (!st.pin) warn.push("אין קוד כניסה (LAW_PIN). כל מי שברשת יכול להשתמש באפליקציה.");
    const hist = await api("/api/attempts");
    const last = hist.filter(a => a.status === "graded").slice(0, 5);
    view(`${warn.map(w => `<div class="warn">${w}</div>`).join("")}
      <div class="grid">
        <a class="tile" href="#/practice">📝 תרגול נושא<small>אירועון 2–3 סוגיות, טיימר ובדיקה</small></a>
        <a class="tile" href="#/check">🔍 בדיקת תשובה<small>הדבקת שאלה + תשובה</small></a>
        <a class="tile" href="#/courses">📚 קורסים<small>קליטת חומר וסיווג</small></a>
        <a class="tile" href="#/mistakes">❌ יומן טעויות<small>חולשות קבועות + מבחן מהטעויות</small></a>
        <a class="tile" href="#/dashboard">📈 התקדמות<small>ציונים, נקודות שאבדו, 🔴🟡🟢</small></a>
        <a class="tile" href="#/history">🗂️ היסטוריה<small>כל המבחנים</small></a>
      </div>
      <h2>ציונים אחרונים</h2>
      <div class="card list">${last.length ? last.map(a => `<a href="#/attempt/${a.id}"><span>${esc(a.title || "מבחן")}</span>
        <b class="${scoreCls(a.score)}">${a.score}</b></a>`).join("") : `<p class="muted">עוד אין מבחנים בדוקים.</p>`}
        ${hist.length ? `<p class="small"><a href="#/history">כל ההיסטוריה ←</a></p>` : ""}</div>
      <h2>גיבוי</h2><div class="card"><button class="sec" id="bk">הורד גיבוי (קובץ אחד)</button></div>`);
    document.getElementById("bk").onclick = backup;
  },

  async "courses"() {
    const [cs, dirs] = await Promise.all([api("/api/courses"), api("/api/source/dirs")]);
    view(`<h1>קורסים</h1>
      <div class="card list">${cs.length ? cs.map(c => `<a href="#/course/${c.id}"><span>${esc(c.name)}</span>
        <span class="muted small">${c.n_files} קבצים · ${c.n_chunks} קטעים</span></a>`).join("") : `<p class="muted">אין קורסים עדיין.</p>`}</div>
      <h2>הוספת קורס</h2>
      <div class="card">
        <label>שם הקורס</label><input id="cn" placeholder="למשל: דיני חוזים">
        <label>תיקייה בחומרי התואר (קריאה בלבד)</label>
        <select id="cd"><option value="">— בלי תיקייה (העלאה ידנית בלבד) —</option>
          ${dirs.map(d => `<option value="${esc(d.rel)}">${"· ".repeat(d.depth - 1)}${esc(d.rel.split("/").pop())} (${d.files})</option>`).join("")}</select>
        <label>מרצה (לא חובה)</label><input id="cl">
        <p></p><button class="full" id="add">הוסף וקלוט</button><div id="m"></div>
      </div>`);
    document.getElementById("cd").onchange = e => { const n = document.getElementById("cn"); if (!n.value) n.value = e.target.value.split("/").pop(); };
    document.getElementById("add").onclick = async () => {
      const m = document.getElementById("m");
      try {
        const r = await api("/api/courses", { method: "POST", body: { name: document.getElementById("cn").value.trim() || "קורס",
          rel: document.getElementById("cd").value, lecturer: document.getElementById("cl").value } });
        if (r.job_id) { m.innerHTML = busy("קולט קבצים…"); await waitJob(r.job_id, s => { const b = document.getElementById("busy"); if (b) b.textContent = `קולט קבצים… ${s} שנ'`; }); }
        location.hash = "#/course/" + r.course_id;
      } catch (e) { m.innerHTML = errBox(e); }
    };
  },

  async "course"(id) {
    const [cs, files] = await Promise.all([api("/api/courses"), api(`/api/courses/${id}/files`)]);
    const c = cs.find(x => String(x.id) === id) || {};
    const types = S.docTypes && Object.keys(S.docTypes).length ? S.docTypes : (await api("/api/status")).doc_types;
    const opts = sel => Object.entries(types).map(([k, v]) => `<option value="${k}" ${k === sel ? "selected" : ""}>${v}</option>`).join("");
    const pending = files.filter(f => !f.doc_type_confirmed).length;
    view(`<h1>${esc(c.name)}</h1>
      <div class="card small">${files.length} קבצים · ${c.n_chunks} קטעים${c.lecturer ? " · מרצה: " + esc(c.lecturer) : ""}
        ${pending ? `<br><b>${pending} סיווגים ממתינים לאישור</b> – לבדוק את העמודה "סוג" ולתקן אם צריך.` : ""}</div>
      <div class="row"><a class="btn" href="#/practice?course=${id}">תרגול נושא</a>
        ${c.source_path ? `<button class="sec" id="rs">סרוק שוב</button>` : ""}</div>
      <div id="m"></div>
      <h2>מקור מרכזי ("תנ"ך" הקורס)</h2>
      <div class="card"><select id="bible"><option value="">— לא נבחר —</option>${files.map(f =>
        `<option value="${f.id}" ${f.id === c.bible_file_id ? "selected" : ""}>${esc(f.rel_path)}</option>`).join("")}</select></div>
      <h2>קבצים</h2>
      <div class="card tbl-wrap"><table><tr><th>קובץ</th><th>סוג</th><th></th></tr>
        ${files.map(f => `<tr><td>${esc(f.rel_path)}${f.note ? `<br><span class="err small">${esc(f.note)}</span>` : ""}
          <br><span class="muted small">${f.n_chunks} קטעים</span></td>
          <td><select data-f="${f.id}">${opts(f.doc_type)}</select></td>
          <td>${f.doc_type_confirmed ? "✓" : `<button class="sec small" data-ok="${f.id}">אשר</button>`}</td></tr>`).join("")}</table></div>
      <h2>העלאה ידנית</h2>
      <div class="card"><input type="file" id="up" accept=".pdf,.docx,.pptx,.txt,.md"><p class="small muted">נשמר בתיקיית האפליקציה בלבד.</p></div>`);
    $app.querySelectorAll("select[data-f]").forEach(s => s.onchange = async () => { await api("/api/files/" + s.dataset.f, { method: "PATCH", body: { doc_type: s.value } }); routes.course(id); });
    $app.querySelectorAll("button[data-ok]").forEach(b => b.onclick = async () => {
      const s = $app.querySelector(`select[data-f="${b.dataset.ok}"]`);
      await api("/api/files/" + b.dataset.ok, { method: "PATCH", body: { doc_type: s.value } }); routes.course(id); });
    document.getElementById("bible").onchange = e => api(`/api/courses/${id}`, { method: "PATCH", body: { bible_file_id: Number(e.target.value) || null } });
    const rs = document.getElementById("rs");
    if (rs) rs.onclick = async () => { const m = document.getElementById("m"); m.innerHTML = busy("סורק…");
      try { const r = await api(`/api/courses/${id}/rescan`, { method: "POST" }); const res = await waitJob(r.job_id);
        m.innerHTML = `<div class="card small">נוספו ${res.added} · עודכנו ${res.updated} · ללא שינוי ${res.unchanged}
          ${res.icloud.length ? `<br><b>לא הורדו מ-iCloud (לפתוח ב-Finder ולסרוק שוב):</b><br>${res.icloud.map(esc).join("<br>")}` : ""}
          ${res.skipped.length ? `<br><b>דולגו:</b><br>${res.skipped.map(esc).join("<br>")}` : ""}</div>`;
      } catch (e) { m.innerHTML = errBox(e); } };
    document.getElementById("up").onchange = async e => {
      const fd = new FormData(); fd.append("file", e.target.files[0]);
      const m = document.getElementById("m"); m.innerHTML = busy("מעלה…");
      try { await api(`/api/courses/${id}/upload`, { method: "POST", body: fd }); routes.course(id); } catch (er) { m.innerHTML = errBox(er); }
    };
  },

  async "practice"(_, q) {
    view(`<h1>תרגול נושא</h1><div class="card">
      <label>קורס</label><select id="c">${await courseOptions(q.get("course"))}</select>
      <label>נושא</label><input id="t" placeholder="למשל: הטעיה (ס' 15) מול טעות (ס' 14)">
      <div class="row"><div><label>סוגיות</label><select id="n"><option>2</option><option selected>3</option></select></div>
        <div><label>זמן (דק')</label><input id="tm" type="number" value="45" min="5" max="240"></div></div>
      <div class="row"><div><label>מגבלת מילים</label><input id="wl" type="number" value="600" min="0"></div>
        <div><label>חומר</label><select id="mt"><option>חומר סגור</option><option>חומר פתוח</option></select></div></div>
      <p class="small muted">הטיימר מתחיל כשהמבחן מוצג. התשובה והמחוון לא יוצגו לפני הגשה.</p>
      <button class="full" id="go">צור מבחן</button><div id="m"></div></div>`);
    document.getElementById("go").onclick = async () => {
      const topic = document.getElementById("t").value.trim(); const m = document.getElementById("m");
      if (!topic) { m.innerHTML = errBox("חסר נושא"); return; }
      document.getElementById("go").disabled = true; m.innerHTML = busy("כותב מבחן… (1–3 דק')");
      try {
        const r = await api("/api/exams/topic", { method: "POST", body: { course_id: Number(document.getElementById("c").value) || null, topic,
          n_issues: Number(document.getElementById("n").value), time_minutes: Number(document.getElementById("tm").value),
          word_limit: Number(document.getElementById("wl").value), material: document.getElementById("mt").value } });
        const res = await waitJob(r.job_id, s => { const b = document.getElementById("busy"); if (b) b.textContent = `כותב מבחן… ${s} שנ'`; });
        location.hash = "#/attempt/" + res.attempt_id;
      } catch (e) { m.innerHTML = errBox(e); document.getElementById("go").disabled = false; }
    };
  },

  async "check"() {
    view(`<h1>בדיקת תשובה</h1><div class="card">
      <label>קורס</label><select id="c">${await courseOptions()}</select>
      <label>השאלה (כולל העובדות)</label><textarea id="q"></textarea>
      <label>התשובה שלי</label><textarea id="a"></textarea><div class="small muted" id="wc">0 מילים</div>
      <label>מגבלת מילים (0 = ללא)</label><input id="wl" type="number" value="0" min="0">
      <p></p><button class="full" id="go">בדוק</button><div id="m"></div></div>`);
    const a = document.getElementById("a"); a.oninput = () => document.getElementById("wc").textContent = words(a.value) + " מילים";
    document.getElementById("go").onclick = async () => {
      const m = document.getElementById("m"); document.getElementById("go").disabled = true;
      m.innerHTML = busy("בונה מחוון ובודק… (2–4 דק')");
      try {
        const r = await api("/api/check", { method: "POST", body: { course_id: Number(document.getElementById("c").value) || null,
          question: document.getElementById("q").value, answer: a.value, word_limit: Number(document.getElementById("wl").value) } });
        const res = await waitJob(r.job_id, s => { const b = document.getElementById("busy"); if (b) b.textContent = `בונה מחוון ובודק… ${s} שנ'`; });
        location.hash = "#/attempt/" + res.attempt_id;
      } catch (e) { m.innerHTML = errBox(e); document.getElementById("go").disabled = false; }
    };
  },

  async "attempt"(id) {
    const a = await api("/api/attempts/" + id);
    if (a.status === "writing") return writeScreen(a);
    if (a.status === "graded") return resultScreen(a);
    view(`<h1>${esc(a.exam.title)}</h1>${busy("בודק את התשובה… (1–3 דק')")}<div id="m"></div>`);
    if (a.status === "grade_error") {
      document.getElementById("m").innerHTML = `<div class="card err">הבדיקה נכשלה.</div><button id="rg">בדוק שוב</button>`;
      document.getElementById("rg").onclick = async () => { const r = await api(`/api/attempts/${id}/regrade`, { method: "POST" });
        await waitJob(r.job_id).catch(() => {}); routes.attempt(id); };
      return;
    }
    const t = setInterval(async () => { const x = await api("/api/attempts/" + id); if (x.status !== "grading" && x.status !== "submitted") { clearTimers(); routes.attempt(id); } }, 3000);
    S.timers.push(t);
  },

  async "history"() {
    const hist = await api("/api/attempts");
    view(`<h1>היסטוריה</h1><div class="card list">${hist.map(a => `<a href="#/attempt/${a.id}"><span>${esc(a.title || "מבחן")}
      <span class="muted small">${a.kind === "pasted" ? "· בדיקת תשובה" : ""}</span></span>
      <b class="${a.score != null ? scoreCls(a.score) : "muted"}">${a.score ?? (a.status === "writing" ? "בכתיבה" : "…")}</b></a>`).join("") || "<p class='muted'>ריק</p>"}</div>`);
  },

  async "mistakes"(_, q) {
    const cid = q.get("course") ?? "";
    const [ms, weak, missed] = await Promise.all([api("/api/mistakes?course_id=" + cid), api("/api/weaknesses?course_id=" + cid),
      cid !== "" ? api("/api/mistakes/missed?course_id=" + cid) : Promise.resolve([])]);
    view(`<h1>יומן טעויות</h1>
      <div class="filters"><select id="cf">${await courseFilter(cid)}</select></div>
      <h2>חולשות קבועות פתוחות</h2>
      <div class="card">${weak.length ? weak.map(w => `<div>⚠️ <b>${esc(w.issue)}</b> <span class="muted small">· ${w.misses} מבחנים · ${w.types.map(esc).join(", ")}</span></div>`).join("")
        + `<p class="small muted">חולשה קבועה נכנסת אוטומטית למבחן התרגול הבא בקורס.</p>` : `<p class="muted">אין. (סוגיה שפוספסה בשני מבחנים הופכת לחולשה קבועה.)</p>`}</div>
      <h2>מבחן מיומן הטעויות</h2>
      <div class="card">${cid === "" ? `<p class="muted">לבחור קורס למעלה.</p>` : missed.length ? `
        <p class="small">ייבנה רק מהסוגיות: ${missed.slice(0, 4).map(m => esc(m.issue)).join(" · ")}</p>
        <div class="row"><div><label>זמן (דק')</label><input id="tm" type="number" value="45"></div>
          <div><label>מגבלת מילים</label><input id="wl" type="number" value="600"></div></div><p></p>
        <button class="full" id="mx">צור מבחן מהטעויות</button><div id="m"></div>` : `<p class="muted">אין עדיין טעויות בקורס הזה.</p>`}</div>
      <h2>כל הטעויות</h2>
      <div class="card tbl-wrap"><table><tr><th>תאריך</th><th>סוגיה</th><th>סוג הטעות</th><th>ציון</th></tr>
      ${ms.map(m => `<tr><td class="small"><a href="#/attempt/${m.attempt_id}">${esc(String(m.date).split("-").reverse().slice(0, 2).join("/"))}</a></td>
        <td>${esc(m.issue)}${m.persistent ? ` <span class="tag weak">חולשה קבועה</span>` : ""}${m.note ? `<br><span class="muted small">${esc(m.note)}</span>` : ""}</td>
        <td>${LABELS[m.error_type] || esc(m.error_type)}</td><td class="small">${m.component_score}/${m.component_max}</td></tr>`).join("")
        || `<tr><td colspan="4" class="muted">ריק</td></tr>`}</table></div>`);
    document.getElementById("cf").onchange = e => { location.hash = "#/mistakes?course=" + e.target.value; };
    const mx = document.getElementById("mx");
    if (mx) mx.onclick = async () => {
      const m = document.getElementById("m"); mx.disabled = true; m.innerHTML = busy("כותב מבחן מהטעויות…");
      try {
        const r = await api("/api/exams/mistakes", { method: "POST", body: { course_id: cid === "0" ? null : Number(cid),
          time_minutes: Number(document.getElementById("tm").value), word_limit: Number(document.getElementById("wl").value) } });
        const res = await waitJob(r.job_id, s => { const b = document.getElementById("busy"); if (b) b.textContent = `כותב מבחן מהטעויות… ${s} שנ'`; });
        location.hash = "#/attempt/" + res.attempt_id;
      } catch (e) { m.innerHTML = errBox(e); mx.disabled = false; }
    };
  },

  async "dashboard"(_, q) {
    const cid = q.get("course") ?? "";
    const d = await api("/api/dashboard?course_id=" + cid);
    const st = d.stats, trend = st.avg5 != null && st.prev5 != null ? st.avg5 - st.prev5 : null;
    const tot = d.status.red + d.status.yellow + d.status.green;
    const maxLost = Math.max(1, ...d.lost.map(x => x.points));
    view(`<h1>התקדמות</h1>
      <div class="filters"><select id="cf">${await courseFilter(cid)}</select></div>
      <div class="stats">
        <div class="stat"><span>ציון אחרון</span><b>${st.last ?? "—"}</b></div>
        <div class="stat"><span>ממוצע 5 אחרונים</span><b>${st.avg5 ?? "—"}</b></div>
        <div class="stat"><span>מגמה (מול 5 קודמים)</span><b>${trend == null ? "—" : (trend >= 0 ? "▲ " : "▼ ") + Math.abs(trend).toFixed(1)}</b></div>
      </div>
      <div class="card"><h3>ציון לאורך זמן</h3>${d.series.length ? `<div class="chart" id="lc"></div>
        <details><summary class="small">טבלה</summary><table>${d.series.map(x => `<tr><td>${esc(x.date)}</td><td>${esc(x.title)}</td><td>${x.score}</td></tr>`).join("")}</table></details>`
        : `<p class="muted">עוד אין מבחנים בדוקים.</p>`}</div>
      <div class="card"><h3>איפה הולכות הנקודות</h3>${d.lost.length ? `<div class="bars">${d.lost.map(x => `<span>${esc(x.label)}</span>
        <div class="bar-row" title="${x.count} טעויות"><div class="bar" style="width:${(85 * x.points / maxLost).toFixed(1)}%"></div><span class="v">${x.points}</span></div>`).join("")}</div>
        <p class="small muted">סך הנקודות שאבדו לפי סוג טעות, בכל המבחנים.</p>` : `<p class="muted">אין נתונים.</p>`}</div>
      <div class="card"><h3>חולשות קבועות פתוחות</h3>${d.weaknesses.length ? d.weaknesses.map(w => `<div>⚠️ <b>${esc(w.issue)}</b> <span class="muted small">· ${w.misses} מבחנים · ${w.types.map(esc).join(", ")}</span></div>`).join("") : `<p class="muted">אין.</p>`}</div>
      <div class="card"><h3>בנק שאלות</h3>
        ${tot ? `<div class="stack">${[["red", "--st-crit"], ["yellow", "--st-warn"], ["green", "--st-good"]].filter(([k]) => d.status[k]).map(([k, c]) =>
          `<div style="flex:${d.status[k]};background:var(${c})"></div>`).join("")}</div>` : ""}
        <div class="small"><span class="dot" style="background:var(--st-crit)"></span>🔴 לא יודע ${d.status.red} ·
          <span class="dot" style="background:var(--st-warn)"></span>🟡 חלקי ${d.status.yellow} ·
          <span class="dot" style="background:var(--st-good)"></span>🟢 יודע ${d.status.green}</div>
        <p class="small muted">כל טעות במבחן נכנסת לבנק כשאלה חדשה (🔴). הדריל ייבנה בשלב 3.</p></div>`);
    document.getElementById("cf").onchange = e => { location.hash = "#/dashboard?course=" + e.target.value; };
    if (d.series.length) lineChart(document.getElementById("lc"), d.series);
  },
};

async function courseFilter(sel) {
  const cs = await api("/api/courses");
  return `<option value="">כל הקורסים</option>` + cs.map(c => `<option value="${c.id}" ${String(c.id) === String(sel) ? "selected" : ""}>${esc(c.name)}</option>`).join("")
    + `<option value="0" ${sel === "0" ? "selected" : ""}>בלי קורס</option>`;
}

function lineChart(el, pts) {
  const W = el.clientWidth || 320, H = 190, L = 30, R = 34, T = 12, B = 24;
  const x = i => pts.length === 1 ? (L + W - R) / 2 : L + i * (W - L - R) / (pts.length - 1);
  const y = v => T + (100 - v) * (H - T - B) / 100;
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg"); svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("height", H);
  svg.setAttribute("role", "img"); svg.setAttribute("aria-label", "ציון לאורך זמן");
  const add = (tag, at, txt) => { const e = document.createElementNS(ns, tag); for (const k in at) e.setAttribute(k, at[k]); if (txt != null) e.textContent = txt; svg.appendChild(e); return e; };
  [0, 50, 100].forEach(v => { add("line", { x1: L, x2: W - R, y1: y(v), y2: y(v), stroke: "var(--grid)", "stroke-width": 1 });
    add("text", { x: L - 6, y: y(v) + 4, "text-anchor": "end", "font-size": 11, fill: "var(--axis)" }, v); });
  add("line", { x1: L, x2: W - R, y1: y(95), y2: y(95), stroke: "var(--axis)", "stroke-width": 1, "stroke-dasharray": "4 4" });
  add("text", { x: L + 4, y: y(95) + 14, "font-size": 11, fill: "var(--muted)" }, "יעד 95");
  add("polyline", { points: pts.map((p, i) => `${x(i)},${y(p.score)}`).join(" "), fill: "none", stroke: "var(--series-1)",
    "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" });
  add("text", { x: L, y: H - 6, "font-size": 11, fill: "var(--axis)" }, pts[0].date);
  if (pts.length > 1) add("text", { x: W - R, y: H - 6, "text-anchor": "end", "font-size": 11, fill: "var(--axis)" }, pts[pts.length - 1].date);
  const last = pts[pts.length - 1];
  add("text", { x: x(pts.length - 1), y: last.score > 80 ? y(last.score) + 18 : y(last.score) - 10, "text-anchor": "middle", "font-size": 12, "font-weight": 700, fill: "var(--ink)" }, last.score);
  const tip = document.createElement("div"); tip.className = "tip";
  pts.forEach((p, i) => {
    add("circle", { cx: x(i), cy: y(p.score), r: 4, fill: "var(--series-1)", stroke: "var(--card)", "stroke-width": 2 });
    const hit = add("circle", { cx: x(i), cy: y(p.score), r: 13, fill: "transparent", tabindex: 0, style: "cursor:pointer" });
    const show = () => { tip.innerHTML = ""; const b = document.createElement("b"); b.textContent = p.score;
      const t = document.createElement("div"); t.className = "muted"; t.textContent = `${p.date} · ${p.title || ""}`;
      tip.append(b, t); tip.style.display = "block";
      const px = x(i) * el.clientWidth / W; tip.style.top = Math.max(0, y(p.score) - 58) + "px";
      tip.style.left = Math.min(Math.max(0, px - tip.offsetWidth / 2), el.clientWidth - tip.offsetWidth) + "px"; };
    hit.addEventListener("pointerenter", show); hit.addEventListener("focus", show);
    hit.addEventListener("pointerleave", () => tip.style.display = "none"); hit.addEventListener("blur", () => tip.style.display = "none");
    hit.addEventListener("click", () => { location.hash = "#/attempt/" + p.id; });
  });
  el.append(svg, tip);
}


// ---------------- writing ----------------
function writeScreen(a) {
  const e = a.exam;
  const end = a.started_at + e.time_minutes * 60;
  const skew = Date.now() / 1000 - a.server_time;
  view(`${e.general ? `<div class="warn">מבחן כללי, לא מותאם למרצה (אין מספיק חומר קורס).</div>` : e.tailored ? `<div class="warn">מותאם למבחני עבר של המרצה.</div>` : ""}
    ${e.constitutional_warning ? `<div class="warn">${esc(e.constitutional_warning)}</div>` : ""}
    <h1>${esc(e.title)}</h1>
    <div class="card small"><b>זמן:</b> ${e.time_minutes} דק' · <b>מגבלת מילים:</b> ${e.word_limit || "ללא"} · <b>${esc(e.material)}</b></div>
    <div class="card facts">${esc(e.facts)}</div>
    ${e.question ? `<div class="card"><b>${esc(e.question)}</b></div>` : ""}
    <textarea id="answer" placeholder="כתוב כאן את התשובה…">${esc(a.draft || "")}</textarea>
    <p class="small muted" id="saved">טיוטה נשמרת אוטומטית.</p>
    <div class="writebar"><span class="timer" id="tm"></span><span class="wc" id="wc"></span><button id="sub">הגש</button></div>`);
  const ta = document.getElementById("answer"), tm = document.getElementById("tm"), wc = document.getElementById("wc");
  let lastSaved = a.draft || "", submitting = false;
  const upd = () => { const n = words(ta.value); wc.textContent = e.word_limit ? `${n}/${e.word_limit}` : `${n} מילים`;
    wc.classList.toggle("over", !!e.word_limit && n > e.word_limit); };
  const save = async () => { if (ta.value === lastSaved) return; const v = ta.value;
    try { await api(`/api/attempts/${a.id}/draft`, { method: "PUT", body: { text: v } }); lastSaved = v;
      document.getElementById("saved").textContent = "נשמר " + new Date().toLocaleTimeString("he-IL"); } catch (er) {} };
  const doSubmit = async auto => {
    if (submitting) return; if (!auto && !confirm("להגיש? אחרי הגשה אי אפשר לערוך.")) return;
    submitting = true; clearTimers();
    try { await api(`/api/attempts/${a.id}/submit`, { method: "POST", body: { text: ta.value } }); } catch (er) {}
    routes.attempt(String(a.id));
  };
  ta.oninput = upd; upd();
  const tick = () => { const left = end - (Date.now() / 1000 - skew); tm.textContent = "⏱ " + fmtTime(left);
    tm.classList.toggle("low", left < 300); if (left <= 0) doSubmit(true); };
  tick();
  S.timers.push(setInterval(tick, 1000), setInterval(save, 10000));
  window.onbeforeunload = () => { save(); };
  document.getElementById("sub").onclick = () => doSubmit(false);
}

// ---------------- results ----------------
function answerWithCut(text, cut) {
  if (cut == null) return esc(text);
  return esc(text.slice(0, cut)) + `<span class="cutmark">✂ כאן נחתך – לא נבדק</span><span class="cut">${esc(text.slice(cut))}</span>`;
}

function resultScreen(a) {
  const g = a.grade, sol = a.solution, e = a.exam;
  const comps = ["anchor", "rule", "application", "counter", "conclusion"];
  const srcs = Object.fromEntries((sol.issues || []).map(i => [i.name, i.sources || []]));
  view(`<h1>${esc(e.title)}</h1>
    ${g.constitutional_warning ? `<div class="warn">${esc(g.constitutional_warning)}</div>` : ""}
    <div class="card"><div class="score ${scoreCls(a.score)}">${a.score}<span class="small muted">/100</span></div>
      <p>${esc(g.overall)}</p><p class="small muted">${a.word_count} מילים${g.word_limit ? ` (מגבלה ${g.word_limit})` : ""} · עלות סשן: $${(a.cost || 0).toFixed(2)}</p></div>
    <h2>3 הנקודות שהכי עלו לך</h2>
    ${(g.top3 || []).map((t, i) => `<div class="card"><b>${i + 1}. ${esc(t.what_missed)}</b><p class="small">✍️ ${esc(t.what_to_write)}</p></div>`).join("")}
    <h2>פירוט לפי סוגיה</h2>
    ${g.issues.map(i => `<div class="card"><h3>${esc(i.name)} ${i.is_threshold ? `<span class="tag">סף</span>` : ""}${i.from_weakness ? `<span class="tag weak">חולשה קבועה</span>` : ""}
      <span class="${scoreCls(100 * i.got / (i.points || 1))}">${i.got}/${i.points}</span></h3>
      ${!i.identified ? `<p class="err">לא זוהתה – 0 לכל הסוגיה.</p>` : `<div class="tbl-wrap"><table><tr>${comps.map(c => `<th>${LABELS[c]}</th>`).join("")}</tr>
        <tr>${comps.map(c => `<td>${i.components[c]}/${i.max_components[c]}</td>`).join("")}</tr></table></div>`}
      <p class="small">${esc(i.comment)}</p>
      ${(srcs[i.name] || []).length ? `<p class="small muted">מקור: ${srcs[i.name].map(esc).join(" · ")}</p>` : ""}</div>`).join("")}
    ${g.penalties.length ? `<h2>קנסות</h2><div class="card">${g.penalties.map(p => `<div>−${p.points} · <b>${PEN[p.type] || p.type}</b>: ${esc(p.explanation)}</div>`).join("")}</div>` : ""}
    <h2>התשובה שלך</h2><div class="card ans">${answerWithCut(a.answer || "", g.cut_at)}</div>
    <h2>פתרון בית ספר</h2><div class="card ans">${esc(sol.model_answer)}</div>
    ${sol.lecturer_conflicts ? `<div class="warn"><b>סתירה בין חומר המרצה לידע כללי:</b> ${esc(sol.lecturer_conflicts)}</div>` : ""}
    <h2>הפניות</h2><div class="card">${(sol.legal_refs || []).map(r => `<div>${esc(r.ref)} ${r.verified
      ? `<span class="tag ver">✓ ${esc(r.source)}</span>` : `<span class="tag unv">${esc(r.label)}</span>`}</div>`).join("") || "<p class='muted'>אין</p>"}</div>
    <details><summary>המחוון המלא</summary>${(sol.issues || []).map(i => `<div class="card small"><b>${esc(i.name)}</b> (${i.points} נק')
      <div>זיהוי: ${esc(i.identification)}</div><div>עיגון: ${esc(i.anchor)}</div><div>הלכה: ${esc(i.rule)}</div>
      <div>יישום: ${esc(i.application)}</div><div>טענת נגד: ${esc(i.counter)}</div><div>מסקנה: ${esc(i.conclusion)}</div>
      ${i.ambiguity ? `<div>עמימות: ${esc(i.ambiguity)}</div>` : ""}</div>`).join("")}</details>
    <p><a class="btn full" href="#/practice${a.course_id ? "?course=" + a.course_id : ""}">מבחן נוסף</a></p>`);
}

async function backup() {
  const r = await fetch("/api/backup", { method: "POST" }); const b = await r.blob();
  const name = (r.headers.get("content-disposition") || "").match(/filename="?([^"]+)"?/)?.[1] || "backup.db";
  const u = URL.createObjectURL(b); const l = document.createElement("a"); l.href = u; l.download = name; l.click(); URL.revokeObjectURL(u);
}

async function router() {
  clearTimers(); window.onbeforeunload = null;
  const [path, qs] = location.hash.replace(/^#\/?/, "").split("?");
  const [name, arg] = path.split("/");
  const fn = routes[name] ?? routes[""];
  try { await fn(arg, new URLSearchParams(qs || "")); } catch (e) { if (name !== "login") view(errBox(e)); }
  refreshCost();
}
window.addEventListener("hashchange", router);
router();
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) navigator.serviceWorker.register("/sw.js");
