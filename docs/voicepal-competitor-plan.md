# תוכנית ביצוע: אפליקציית Voice-to-Content שמנצחת את Voicepal

> שם עבודה: **Tellr** (שם זמני — לבדוק זמינות דומיין/App Store/סימן מסחר).
> תאריך: 3.12.2026. גרסה 1.0.

**מקרא תיוג:**
- **[ממצא מחקר]** — מתוך מחקר המשתמשים על Voicepal (דצמבר 2026, ~45 פריטים, ~15 קריטיים). אות חזק-בינוני, לא מדגם מייצג.
- **[עובדה מאומתת]** — נבדק מול מקור. כאן: רק מחירי Claude API (מחירון Anthropic, עדכון 3.11.2026).
- **[השערה — לבדוק]** — הנחה שלי. כל מספר שאין לידו מקור הוא השערה.
- **לא מאומת — לבדוק** — מחיר/יכולת של צד שלישי שלא אומת בגלישה.

## הנחות בסיס (שדות שלא מולאו)

| שדה | הנחה |
|---|---|
| צוות | הנחה: מייסד יחיד + כלי קוד AI. פרילנסר עיצוב ל-~40 שעות. |
| תקציב ל-MVP | הנחה: $12,000 (לא כולל משכורת מייסד). |
| זמן ל-MVP | הנחה: 90 יום (ציבורי ב-App Store ביום 84). |
| שוק יעד | הנחה: אנגלית גלובלית, עם תמיכה רב-לשונית אוטומטית. עברית = שוק בטא/מבחן, לא wedge ראשי (נימוק בסעיף 1.3). |
| יתרון הפצה | הנחה: אין קהל קיים. ההפצה נבנית מ-founder-led content + קהילות + דפי השוואה. זה הסיכון השני בגודלו. |

## עדכון 1.1 — אחרי קריאת דוח המחקר המלא

| נושא | מה חדש בדוח | השפעה על התוכנית |
|---|---|---|
| מחירי מתחרים | [ממצא מחקר, נוב׳ 2026] AudioPen: חינם עד 3 דק'/הקלטה (ייתכן מגבלת 10 פתקים), Prime חד-פעמי $33/3 ח', $99/שנה, $159/שנתיים. Cleft: Basic חינם (5 דק', on-device), Plus $6.99/ח' או $39.99/שנה. Wispr Flow: 2,000 מילים/שבוע בדסקטופ, 1,000 במובייל; Pro $15/ח' או $144/שנה. | טבלה 1.7 עודכנה. **השנתי שלנו ($59.99) יקר מ-Cleft ($39.99).** מצדיקים רק עם מראיין + Android. ניסוי מחיר A/B שנתי $49.99 מול $59.99 בשבוע 2 אחרי השקה. |
| מתחרה חסר | Voicenotes מוזכר בהשוואות משתמשים | להוסיף לבדיקת מתחרים ביום 2 (Next step #2). |
| Benchmark שימור | Voicepal טענה ל-"96% retention in the first month" בבטא + 1,000 משלמים × ~$9 לפני השקה (נתוני החברה, לא מאומתים) | יעד D30 שלנו (20%) הוא למשתמשים חינמיים מהחנות — לא בר-השוואה. לבטא משלמת: יעד שימור חודש 1 ≥ 80%. |
| הפצה | רוב משתמשי Voicepal מגיעים דרך הקהל של Ali Abdaal | מאשר: היתרון של Voicepal הוא הפצה, לא מוצר. Risk #3 (אין הפצה) נשאר הסיכון המעשי הגדול. |
| Lifetime | "Lifetime price-lock" של Voicepal נתפס "a bit off"; ביקורות חיוביות מפורטות כוללות קישורי affiliate | Lifetime $149 שלנו: ניסוח כ"Founding member — 500 seats", לא "price-lock". דף השוואה בלי affiliates. |
| Android | Google Play: דירוג נמוך מ-iOS, אין תגובות מפתח ב-2026 | Android נשאר wedge חשוב (Cleft ‏Apple-only). לא לוותר עליו מעבר ליום ~110. |
| מחירים אזוריים של Voicepal | £7.99/£69.99, CA$12.99/CA$119.99, A$14.99/A$149.99 | עוגן לתמחור אזורי שלנו: תמיד ≥ 20% מתחת ל-Voicepal בכל אזור. |
| בעיות שתוקנו | 2.5.0 (5.11.2026) שחזור הקלטות + השהיה בשיחה; 2.5.1 (24.11.2026) העלאה וסוללה | "Every recording is safe" כבר לא בידול בלעדי. המסר משתנה ל-"Saved every 5 seconds — see it on screen" (אמינות **גלויה**). לבדוק שוב ביקורות Voicepal בפברואר 2027. |

---

## 0. תקציר מנהלים

1. **ההימור:** המשתמשים משלמים ל-Voicepal על **המראיין** (שאלות המשך), לא על הטיוטה [ממצא מחקר]. נבנה מוצר שהמראיין הוא הליבה, והטיוטה משנית.
2. **ה-wedge:** "מראיין שנשאר איתך" — שאלות שאפשר לנווט (skip / refresh / deeper / angle), זיכרון בין סשנים, ו**אפס הקלטות אבודות** — עם ניסיון אמיתי של 7 ימים / 10 סשנים.
3. **מודל עסקי:** Free לתמיד (3 סשני ראיון בשבוע, הקלטה בלי הגבלה), Pro ב-$7.99/חודש או $59.99/שנה, מחירים מוצגים לפני הורדה, תמחור אזורי, תזכורת לפני חיוב, ביטול בטאפ אחד.
4. **פלטפורמה:** Expo (React Native) + מודול הקלטה נייטיב. iOS ביום 84, Android בבטא ביום 90.
5. **יעד 90 יום:** 1,000 התקנות, 300 משתמשים שעברו "aha", 60 משלמים, 0 הקלטות אבודות מאומתות, D30 ≥ 20% [השערה — לבדוק].
6. **חפיר:** לא הפרומפט. החפיר = זיכרון הקשר אישי מצטבר + גרף רעיונות + מודל סגנון שנלמד משימוש. רק חלקו בר-הגנה.
7. **הסיכון הגדול ביותר:** "Custom GPT + תמלול טוב" משחזר את רוב הערך [ממצא מחקר], ו-ChatGPT/Claude מוסיפים מצב קולי עם זיכרון. אם בסוף יום 60 משתמשי הבטא לא מעדיפים אותנו על פני זרימת ChatGPT שלהם בשיעור ≥ 60% — עוצרים או משנים כיוון (סעיף 8.3).

---

## 1. אסטרטגיה

### 1.1 ICP

| פלח | מי | JTBD | טריגר |
|---|---|---|---|
| **ראשי: "Thinker-Writers"** | יוצרי ניוזלטר, LinkedIn/Substack, יועצים ומייסדים שכותבים 1–3 פוסטים בשבוע | "כשיש לי רעיון חצי-אפוי בהליכה, אני רוצה שמישהו ישאל אותי את השאלות הנכונות כדי שאגיע לטיוטה שנשמעת כמוני, בלי לשבת מול דף ריק" | נטשו את Voicepal אחרי ה-trial / מעתיקים תמלולים ל-ChatGPT / דדליין פרסום שבועי |
| משני 1: יומנאות קולית + ADHD | אנשים שמעבדים מחשבות בדיבור | "כשהראש מלא, אני רוצה לפרוק בדיבור ולקבל סדר, בלי לאבד את הרעיון" | הוצפו / שכחו רעיון / המלצה בקהילת ADHD |
| משני 2: סטודנטים לתארים מתקדמים / חוקרים | כותבי תזה, מאמרים | "כשאני תקוע בפרק, אני רוצה לחשוב בקול ולקבל שאלות שחושפות פערים בטיעון" | תקיעות בכתיבה, דדליין הגשה |

**מחוץ ל-ICP:** תמלול פגישות (Otter), הכתבה מערכתית (Wispr Flow).

### 1.2 מיצוב

- **קטגוריה (3 אופציות):**
  - "Voice notes" — רווי, מתחרה ב-AudioPen/Cleft על מחיר. ❌
  - "AI ghostwriter" — מבטיח טקסט מוגמר; זו בדיוק החולשה של Voicepal ("underwhelming draft") [ממצא מחקר]. ❌
  - **"AI interviewer for thinkers"** — ✅ מומלץ. הקטגוריה היחידה שבה אנחנו מובילים ואין מתחרה ישיר מלבד Voicepal.
- **Positioning:** לכותבים ואנשי מחשבה שחושבים הכי טוב בדיבור, Tellr הוא מראיין AI ששואל את השאלות הנכונות, זוכר את מה שכבר אמרת, ולעולם לא מאבד הקלטה — בניגוד ל-Voicepal, שמראיין גנרי ומחייב אחרי 24 שעות.
- **One-liner:** "Talk it out. Get asked the right questions. Keep your voice."

### 1.3 Wedge: למה עוברים

| ממי | למה עוברים אלינו | ראיה |
|---|---|---|
| Voicepal | ניסיון אמיתי, אמינות, מראיין שאפשר לנווט, ייצוא | [ממצא מחקר] חולשות 1–5 |
| AudioPen | יש מראיין; זיכרון נושאים מצטבר | [ממצא מחקר] אין interviewer ב-AudioPen |
| Cleft | יש מראיין; Android | [ממצא מחקר] Cleft Apple-only |
| זרימת ChatGPT ידנית | אפס העתק-הדבק, לכידה מהמסך הנעול, זיכרון לפי נושא | [השערה — לבדוק] |

**הערכת wedge עברי (Hebrew-first):**

| קריטריון | הערכה |
|---|---|
| גודל שוק | קטן. ~9–10M תושבים, חלק קטן כותבי תוכן שמשלמים על אפליקציות [השערה — לבדוק]. גם ב-5% חדירה לנישה — ARR של עשרות אלפי $, לא יותר. |
| תחרות | נמוכה בעברית. זה היתרון היחיד. |
| איכות STT | סיכון גבוה. WER בעברית גבוה משמעותית מאנגלית אצל רוב הספקים; קיימים מודלים פתוחים מכווננים לעברית (למשל פרויקט ivrit.ai) — לא מאומת — לבדוק איכות ורישוי. |
| עלות הנדסית | RTL מלא + פרומפטים בעברית + eval בעברית ≈ +15–20% זמן MVP [השערה — לבדוק]. |

**המלצה: נגד Hebrew-first כ-wedge ראשי.** בעד עברית כ**שוק בטא** (רשת המייסד, משוב מהיר) וכפיצ'ר V1 עם RTL מלא. נימוק בשורה: השוק קטן מכדי לממן מוצר מנוי, וה-STT מגדיל סיכון אמינות — שזה בדיוק המקום שבו אנחנו מבטיחים לנצח.

### 1.4 חפיר (Moat)

| מנגנון | בר-הגנה? | הערה |
|---|---|---|
| פרומפט המראיין | ❌ לא | ניתן להעתקה בשבוע [ממצא מחקר] |
| **זיכרון הקשר אישי** (מי אתה, קהל, טענות קודמות, מה כבר נשאל) | 🟡 בינוני | מצטבר עם שימוש = switching cost. ChatGPT Memory מתחרה כאן. |
| **גרף רעיונות מצטבר** (Topics + קשרים בין רעיונות לאורך חודשים) | 🟡 בינוני-חזק | נכס שהמשתמש לא רוצה לאבד. **חייב** ייצוא מלא — כדי לבנות אמון, לא נעילה. |
| מודל סגנון אישי (נלמד מעריכות) | 🟡 בינוני | נבנה מהדיפים של המשתמש בטיוטות. |
| אינטגרציות זרימת עבודה (Notion/Obsidian/Webhooks) | 🟢 חלש לבד, חזק בשילוב | מוריד חיכוך, לא חפיר. |
| Data network effects (דירוגי שאלות → שאלות טובות יותר לכולם) | 🟡 | אמיתי רק מעל ~10K דירוגים [השערה — לבדוק]. |
| מותג + אמון (אמינות, שירות) | 🟢 | Voicepal נכשל כאן [ממצא מחקר]; זול להשיג, קשה להעתיק מהר. |

**כנות:** בשנה הראשונה אין חפיר טכנולוגי. החפיר = מהירות ביצוע + אמון + הדאטה האישי שמצטבר.

### 1.5 מודל עסקי ותמחור

| רכיב | אופציות | המלצה |
|---|---|---|
| Trial | 24h (Voicepal) / 7 ימים / ללא trial + Free tier | **Free tier לתמיד + 7 ימי Pro בלי כרטיס אשראי בהרשמה.** נימוק: הנשירה הגדולה של Voicepal היא ה-trial [ממצא מחקר]; הרגל לא נבנה ב-24 שעות. |
| Free tier | — | הקלטה + תמלול ללא הגבלה (עד 10 דק' להקלטה), 3 סשני מראיין בשבוע, ייצוא Markdown. **הקלטה לעולם לא נחסמת** מאחורי paywall. |
| Pro חודשי | $7.99 | זול מ-Voicepal ($9.99 [ממצא מחקר]), יקר מ-Cleft ($6.99 [ממצא מחקר — לא מאומת]). |
| Pro שנתי | $59.99 | ~37% הנחה. |
| Lifetime | $149 — מוגבל ל-500 הראשונים | מימון מוקדם + מענה למי שמעדיף one-time (AudioPen). **סיכון:** עלות LLM מתמשכת → cap שימוש הוגן (fair-use) כתוב. |
| תמחור אזורי | Price tiers של App Store/Play לפי PPP | הודו/ברזיל/דרום-מזרח אסיה: ~40–50% מהמחיר האמריקאי [השערה — לבדוק מול עלות לשימוש]. |
| מחיר לפני הורדה | — | בכותרת המשנה של ה-App Store, בצילום המסך הראשון, בדף הבית ובדף /pricing. |

### 1.6 Unit economics

**הנחות שימוש (משתמש Pro פעיל, חודש):** [השערה — לבדוק בבטא]
- 30 סשנים, 2 דק' הקלטה ממוצעת + 3 תשובות של דקה = ~5 דק' אודיו לסשן → **150 דק' אודיו/חודש** (משתמש "כבד"); משתמש חציוני: 60 דק'.
- 5 שאלות לסשן, 15 טיוטות לחודש.

**מחירי מודלים** [עובדה מאומתת — מחירון Anthropic, 3.11.2026]:
| מודל | Input / 1M | Output / 1M |
|---|---|---|
| Claude Sonnet 5.5 | $2.00 | $10.00 |
| Claude Haiku 5.5 | $0.10 | $0.50 |
| Claude Opus 5.5 | $4.00 | $20.00 |

**STT:** טווח $0.003–$0.006/דקה לספקי ענן מובילים — **לא מאומת — לבדוק** (נשתמש ב-$0.006 כמקרה גרוע).

| רכיב עלות | חישוב (משתמש כבד) | $/חודש |
|---|---|---|
| STT | 150 דק' × $0.006 | 0.90 |
| שאלות מראיין (Sonnet 5.5) | 150 קריאות × (4K input × $2/M + 200 output × $10/M) = 150 × $0.010 | 1.50 |
| — אחרי prompt caching על context קבוע (~60% מה-input) | הנחה: חיסכון ~40% מ-input | ~1.00 |
| ניקוי (Haiku 5.5) | 30 × (3K in + 2K out) | 0.04 |
| טיוטות (Sonnet 5.5) | 15 × (6K in × $2/M + 2K out × $10/M) = 15 × $0.032 | 0.48 |
| זיכרון / סיכום נושאים (Haiku 5.5) | 30 × 5K tokens | 0.02 |
| אחסון (אודיו Opus 24kbps ≈ 11MB/שעה) + DB + egress | ~0.3GB | 0.05 |
| **סה"כ משתמש כבד** | | **~$2.50** |
| **סה"כ משתמש חציוני** (60 דק', 12 סשנים) | | **~$1.00** |

**מרווח גולמי:**
| | חודשי $7.99 | שנתי $59.99 (=$5.00/חודש) |
|---|---|---|
| עמלת חנות | 15% (Small Business Program — לא מאומת — לבדוק) | 15% |
| נטו | $6.79 | $4.25 |
| עלות חציונית | $1.00 | $1.00 |
| **מרווח גולמי** | **~85%** | **~76%** |
| מרווח במשתמש כבד | ~63% | ~41% |

**Free tier:** 3 סשנים/שבוע + 40 דק' STT ≈ $0.40/חודש למשתמש חינמי פעיל [השערה]. ביחס 10 חינמיים : 1 משלם → $4/חודש סבסוד למשלם. **זה הורג את המרווח.** תיקון: Free tier מראיין על **Haiku 5.5** במקום Sonnet (≈ $0.05/סשן פחות) ומגבלת 40 דק' STT/חודש → ~$0.15/חינמי. לבדוק פער איכות שאלות Haiku מול Sonnet ב-eval לפני ההחלטה.

**Break-even** (עלויות קבועות, ללא משכורת): $1,200/חודש (Supabase, Sentry, RevenueCat, PostHog, דומיין, כלים, $500 תוכן ממומן) → **~230 משלמים חודשיים** (בנטו ~$5.30 אחרי עלות משתנה וסבסוד חינמי). כולל משכורת מייסד $6,000 → **~1,370 משלמים**.

### 1.7 מטריצה תחרותית

מחירי מתחרים: [ממצא מחקר, נוב׳ 2026] מתוך דוח המחקר. לאמת שוב ביום פרסום דף ההשוואה.

| ממד | **Tellr** | Voicepal | AudioPen | Cleft | Wispr Flow |
|---|---|---|---|---|---|
| מראיין (שאלות המשך) | ✅ ניתן לניווט + זיכרון | ✅ גנרי, ללא שליטה | ❌ | ❌ | ❌ |
| ניסיון / חינם | Free לתמיד + 7 ימי Pro | 24h | Free: 3 דק'/הקלטה | Free: 5 דק', on-device | 1,000–2,000 מילים/שבוע |
| מחיר | $7.99/ח' · $59.99/שנה | $9.99/ח' · $89.99/שנה | one-time: $33/3ח' · $99/שנה · $159/שנתיים | $6.99/ח' · $39.99/שנה | $15/ח' · $144/שנה |
| אמינות הקלטה | local-first, resumable | בעיות מתועדות | לא נבדק | on-device | לא רלוונטי |
| שימור הקול | slider + diff | slider | בינוני | — | הכתבה בלבד |
| ארגון מצטבר | Topics + זיכרון | Streams | הערה בודדת | Markdown | ❌ |
| ייצוא | bulk, MD, Notion, Obsidian, Webhooks | אחד-אחד | Zapier, web | MD/Obsidian/Zapier | הדבקה בכל אפליקציה |
| פלטפורמות | iOS, Android (V1: web) | iOS, Android | web, Chrome, mobile | Apple בלבד | Desktop + mobile |
| Hands-free | ✅ V1 | ❌ | ❌ | ❌ | חלקי |
| שפות | זיהוי אוטומטי, עברית RTL ב-V1 | מוסתר בהגדרות | — | — | רב-לשוני |
| שירות | SLA 24h | לא עונים [ממצא מחקר] | — | — | — |

---

## 2. מוצר

### 2.1 עקרונות מוצר (חוקי עיצוב)

1. **ההקלטה קדושה.** קובץ נכתב לדיסק כל 5 שניות. שום שגיאה, paywall או לוגאאוט לא מוחקים הקלטה. אף פעם.
2. **המראיין הוא המוצר.** כל מסך מוביל לשאלה הבאה תוך ≤ 3 שניות מסיום הקלטה. הטיוטה היא בונוס.
3. **הקול שלך, לא של ה-AI.** ברירת מחדל = עריכה קלה. כל שינוי מהמילים המקוריות נראה ב-diff.
4. **לכידה בלי מסך.** הקלטה מתחילה מ-lock screen / widget / Action Button / כפתור אוזניות בטאפ אחד.
5. **3 מושגים בלבד.** Note, Topic, Output. כל פיצ'ר חדש משתמש בהם או לא נכנס.
6. **הוגנות כספית גלויה.** מחיר לפני הורדה, תזכורת 48h לפני חיוב, ביטול בטאפ אחד מתוך האפליקציה.
7. **הנתונים שלך יוצאים בלחיצה.** ייצוא מלא (אודיו + טקסט + Topics) בכל רגע, גם ב-Free.

### 2.2 טבלת עקיבות (Traceability)

| # | כאב Voicepal [ממצא מחקר] | הפתרון שלנו | שלב | מדד הצלחה |
|---|---|---|---|---|
| 1a | Trial 24h | Free לתמיד + 7 ימי Pro ללא כרטיס | MVP | Install→Aha ≥ 40% |
| 1b | Trial מוגבל ל-Stream אחד | Pro trial מלא, ללא מגבלת Topics | MVP | Trial→Paid ≥ 8% |
| 1c | מחיר לא גלוי לפני הורדה | מחיר בצילום מסך #1 ב-App Store + דף /pricing | MVP | 0 ביקורות "hidden price" |
| 1d | יקר מחוץ ל-US/UK | תמחור אזורי PPP | MVP | המרה ב-Tier 2/3 ≥ 70% מ-US |
| 2a | תקוע ב-processing | עיבוד אסינכרוני + תמלול מקומי כגיבוי + כפתור "retry" + timeout 60s | MVP | Processing > 60s < 1% |
| 2b | קריסה בשמירה | שמירה רציפה לדיסק (chunks של 5s), לא "save" בסוף | MVP | Crash-free sessions ≥ 99.7% |
| 2c | מיקרופון נעצר אחרי כמה סבבים | Audio session מנוהל נייטיב + watchdog שבודק רמת קלט כל 2s | MVP | Mic-drop events < 0.5% |
| 2d | הקלטות אבודות | Local-first + upload resumable + שחזור אחרי קריסה/ריבוט | MVP | 0 אבודות ל-1,000 |
| 3a | שאלות חוזרות/גנריות | מנוע שאלות עם היסטוריית "already asked" + סוגי שאלות + eval | MVP | דירוג שאלה ≥ 4.0/5 |
| 3b | אין steer/skip/refresh | 5 כפתורים: Skip · Refresh · Deeper · New angle · I'm done | MVP | ≥ 30% מהסשנים משתמשים בשליטה |
| 3c | "אמנזיה" באמצע סשן | הקשר סשן מלא + זיכרון Topic מתמשך | MVP (סשן) / V1 (cross-session) | "It remembered" ≥ 50% בסקר |
| 4a | חיוב אחרי ביטול | RevenueCat + webhook ביטול + בדיקה יומית + החזר אוטומטי במחלוקת | MVP | 0 תלונות חיוב-אחרי-ביטול |
| 4b | מיילים לא נענים | Support SLA 24h, inbox אחד, תבניות | MVP | First response ≤ 24h ב-95% |
| 4c | אין תגובות בחנות | תגובה לכל ביקורת ≤ 3★ תוך 48h | MVP | 100% כיסוי |
| 5a | ייצוא אחד-אחד | בחירה מרובה + bulk export (ZIP: MD + JSON + אודיו) | MVP | Export rate ≥ 25% |
| 5b | אין Notion/Obsidian/Zapier | Markdown + Obsidian (קובץ/Share) ב-MVP; Notion + Webhook ב-V1; Zapier ב-V2 | MVP/V1/V2 | שימוש באינטגרציה ≥ 15% מה-Pro |
| 5c | אין שיתוף LinkedIn/Threads | פורמטי Output: LinkedIn post, Thread, Newsletter | V1 | — |
| 5d | אין עריכת תמלול (Android) | עריכה inline בתמלול בשתי הפלטפורמות | MVP | — |
| 6a | כפתור הקלטה קטן | כפתור 96pt, 1/3 תחתון, אזור לחיצה 120pt | MVP | Time-to-record ≤ 1s |
| 6b | Waveform לא מגיב | Waveform חי + טיימר + "Saved locally ✓" | MVP | 0 תלונות "is it recording?" |
| 6c | שפות מוסתרות | זיהוי שפה אוטומטי + בורר שפה במסך ההקלטה | MVP | — |
| 6d | התחברות כפויה | שימוש אנונימי עד ייצוא/סנכרון/תשלום | MVP | Install→First recording ≥ 75% |
| 6e | תלוי מסך, אין hands-free | מצב Walk: שאלות מוקראות (TTS) + תשובה קולית + VAD | V1 | ≥ 20% מסשני Pro ב-Walk mode |
| 6f | עומס מושגים | 3 מושגים: Note / Topic / Output | MVP | ≥ 80% מבינים בבדיקת שימושיות של 5 משתמשים |
| 6g | Preset דורש פרופיל + דוגמאות | אפס הגדרה; סגנון נלמד משימוש | MVP (אפס הגדרה) / V1 (למידת סגנון) | Time-to-first-question ≤ 60s |

### 2.3 תכולה

**MVP (ימים 1–90)**
| פיצ'ר | נימוק |
|---|---|
| הקלטה local-first + רקע + lock screen | ליבה, כאב #2 |
| תמלול ענן + fallback מקומי | אמינות |
| מראיין v1: 5 שאלות, 5 פקדים, הקשר סשן | ה-aha |
| ניקוי בשמירת קול + slider 3 רמות | must-not-break |
| Topics (שיוך ידני + הצעה אוטומטית) | ארגון מצטבר |
| Output: "Clean notes" + "Draft" (פוסט כללי) | סגירת לולאה |
| Copy-to-LLM (תמלול + שאלות + תשובות בפורמט מוכן) | מה שמשתמשים כבר עושים [ממצא מחקר] |
| ייצוא bulk Markdown/ZIP | כאב #5 |
| Paywall הוגן + RevenueCat | מודל עסקי |
| Sentry + PostHog + התראות upload | תפעול |

**V1 (חודשים 4–6)**
| פיצ'ר | נימוק |
|---|---|
| זיכרון cross-session לפי Topic + "About me" | חפיר |
| Walk mode (hands-free, TTS, VAD) | must-not-break: לכידה מכל מקום |
| למידת סגנון מעריכות + diff view מלא | שימור קול |
| Notion + Webhooks + Obsidian sync | ייצוא |
| פורמטי LinkedIn/Thread/Newsletter | ICP ראשי |
| עברית RTL מלאה + eval בעברית | שוק בטא |
| Weekly Idea Recap (מייל/התראה) | שימור |

**V2 (חודשים 6–12)**
| פיצ'ר | נימוק |
|---|---|
| Web app + Chrome extension | כתיבה סופית קורית בדסקטופ |
| Zapier | אינטגרציות רחבות |
| גרף רעיונות ויזואלי + "connect ideas" | חפיר |
| CarPlay / Android Auto (audio-only) | נהיגה — בכפוף לאישור קטגוריה |
| On-device STT מלא ("audio never leaves device") | פרטיות, פלח Cleft |
| Team/Coach mode | הרחבת הכנסה |

### 2.4 מפרט המראיין

**לוגיקת יצירת שאלות (לכל סבב):**
1. קלט: תמלול הסבב האחרון, תמלולי הסבבים הקודמים בסשן, רשימת "שאלות שכבר נשאלו" (סשן + Topic), סיכום Topic (V1), "About me" (V1), מטרת הסשן (אם נבחרה).
2. שלב A (Haiku 5.5, זול ומהיר): חילוץ — טענות, דוגמאות חסרות, מונחים לא מוגדרים, סתירות, רגש, מספרים. פלט JSON.
3. שלב B (Sonnet 5.5): בחירת **סוג שאלה** לפי הפערים + ניסוח 3 מועמדות.
4. שלב C (קוד, לא LLM): סינון כפילויות — דמיון embedding ≥ 0.85 לשאלה קודמת ⇒ פסילה. בחירת המועמדת הראשונה שעברה.
5. השאלה מוצגת + מוקראת (אופציונלי). 2 המועמדות הנותרות נשמרות ל-"Refresh" מיידי (0 latency).

**סוגי שאלות (7):**
| סוג | מתי | דוגמה |
|---|---|---|
| Clarify | מונח עמום | "When you say 'leverage', what does that look like on a Monday?" |
| Example | טענה בלי סיפור | "When did this last happen to you?" |
| Challenge | טענה חזקה | "Who would disagree with this, and why might they be right?" |
| Why/So-what | אין השלכה | "Why should your reader care this week?" |
| Specificity | אין מספרים/שמות | "What's the number behind that?" |
| Connect | יש Topic קודם (V1) | "Last week you said X. Does this contradict it?" |
| Structure | ≥ 3 סבבים | "If this were 3 points, what are they?" |

**פקדים (MVP):**
| פקד | התנהגות |
|---|---|
| Skip | מוותר על השאלה, מסמן `skipped`, לא תחזור באותו Topic 14 יום |
| Refresh | מחליף למועמדת הבאה (מיידי) |
| Go deeper | אותו נושא, סוג Example/Specificity |
| New angle | כופה סוג שונה מ-3 השאלות האחרונות |
| I'm done | סוגר סשן → Output |
| (V1) Steer | טקסט/קול חופשי: "Ask me about pricing" |

**מתי מפסיקים לשאול:**
- אחרי 5 שאלות — מציעים "Done?" (לא כופים).
- כשהחילוץ מחזיר < 2 פערים — מציעים סיום.
- 2 Skip ברצף — שואלים "Want a different direction or wrap up?"
- תקרה קשיחה: 12 שאלות/סשן (שליטה בעלויות).

**זיכרון:**
- סשן: כל התמלולים בהקשר (בתוך 1M context, ללא בעיה).
- Topic (V1): `topic_summary` (≤ 800 טוקנים) מתעדכן אחרי כל סשן ב-Haiku; `asked_questions` עם embeddings; `open_threads` (שאלות שנשארו פתוחות).
- משתמש (V1): `about_me` (≤ 300 טוקנים) — נלמד, ניתן לעריכה וגלוי למשתמש.

**דירוג ושיפור:**
- 👍/👎 על כל שאלה (טאפ אחד, אופציונלי). 👎 פותח 3 סיבות: generic / repeated / off-topic.
- אות מרומז: זמן תשובה, אורך תשובה, Skip/Refresh.
- **מדד איכות שאלה (QQS):** (👍 + תשובות > 30s) / (שאלות שהוצגו). יעד ≥ 0.55 [השערה].
- שבועי: 50 שאלות עם 👎 → קבוצת eval → שינוי פרומפט → הרצה מחדש לפני deploy.

### 2.5 מפרט שימור הקול

| רמה | שם | מה משתנה |
|---|---|---|
| 1 | Verbatim+ | רק מילות מילוי (um, like, you know), חזרות, שגיאות תמלול |
| 2 (ברירת מחדל) | Clean | + פיסוק, פסקאות, משפטים שבורים מחוברים. אוצר המילים נשמר. |
| 3 | Polished | + סדר מחדש וקיצור. **אסור** להוסיף טענות/דוגמאות שלא נאמרו. |

- **Guardrail:** בדיקה אוטומטית — כל משפט בפלט חייב להיות ממופה לטווח בתמלול (Haiku, JSON). משפט ללא מיפוי ⇒ מסומן בצהוב "added".
- **Diff view:** טוגל "Show changes": מחוק = אפור עם קו, מוסף = מודגש. מקור: תמלול.
- **למידת סגנון (V1, בלי setup):** כל עריכה ידנית של המשתמש בטיוטה נשמרת כזוג (before, after). אחרי 5 זוגות — Haiku מחלץ `style_rules` (≤ 15 כללים, גלויים וניתנים למחיקה: "Never uses em dashes", "Short paragraphs"). מוזרק לפרומפט הטיוטה.

### 2.6 ייצוא ואינטגרציות

| יכולת | שלב | פירוט |
|---|---|---|
| Copy-to-LLM | MVP | פורמט: Context + Q&A + "Write a draft that…". כפתור אחד. |
| Copy / Share sheet | MVP | טקסט נקי |
| Markdown לכל Note | MVP | frontmatter: date, topic, tags |
| Bulk export | MVP | בחירה מרובה / Topic שלם / הכל → ZIP (MD + JSON + m4a) |
| Obsidian | MVP | Share ל-Obsidian / שמירה לתיקיית Files |
| Notion | V1 | OAuth, Page לכל Note בתוך Database נבחר |
| Webhook | V1 | POST JSON על "Output created" |
| Zapier | V2 | Trigger: New Note / New Output |
| פורמטים חברתיים | V1 | LinkedIn (≤ 3,000 תווים), X/Threads thread, Newsletter section |

### 2.7 מודל מושגים (3 בלבד)

| מושג שלנו | מחליף ב-Voicepal | מה זה |
|---|---|---|
| **Note** | Recording + Session + Shadow Reader | הקלטה אחת + השאלות והתשובות שלה |
| **Topic** | Stream + Space | אוסף Notes עם זיכרון משותף |
| **Output** | Preset + Draft | מה שיוצא מ-Note/Topic: Clean / Draft / LinkedIn וכו'. "סגנון" הוא הגדרה של Output, לא מושג. |

---

## 3. עיצוב / UX

### 3.1 ארכיטקטורת מידע

```
Tab bar (3):  [ Capture ]   [ Topics ]   [ Me ]
                  │             │           │
                  │             │           ├─ Plan & billing
                  │             │           ├─ Style (V1) / About me (V1)
                  │             │           ├─ Export all
                  │             │           ├─ Language
                  │             │           └─ Support / Privacy
                  │             └─ Topic → Note list → Note
                  └─ Record → Interview → Output → Export
Global: Lock-screen widget · Live Activity / ongoing notification · Recovery banner
```

### 3.2 מסכים מרכזיים

| מסך | מטרה | אלמנטים | פעולה ראשית |
|---|---|---|---|
| **Capture (בית)** | הקלטה בטאפ אחד | כפתור 96pt במרכז-תחתון; Topic נבחר (chip); 3 Notes אחרונות; באנר שחזור אם יש | Record |
| **Live recording** | ביטחון שזה מקליט | Waveform חי (60fps), טיימר, "Saved locally ✓ 0:42", בורר שפה, Pause, Stop גדול | Stop → שאלה |
| **Interview** | ה-aha | שאלה בגופן 28pt; 5 פקדים כ-chips; כפתור "Answer" (הקלטה); התקדמות 1/5; 👍/👎 | Answer |
| **Topic view** | ארגון מצטבר | סיכום Topic (V1), "Open questions", רשימת Notes, "New note in topic" | Record in topic |
| **Draft editor** | Output | טקסט ניתן לעריכה, Slider 1-2-3, טוגל Diff, Output type chips | Copy / Export |
| **Export** | יציאה | Format (MD / Text / Copy-to-LLM / Notion V1), Scope (Note / Topic / All), יעד | Export |
| **Paywall** | המרה הוגנת | מחיר בגדול, מה מקבלים (3 שורות), "Reminder 2 days before any charge", "Cancel in 1 tap", Free נשאר | Start 7-day Pro |
| **Settings (Me)** | שליטה | Plan, ביטול, שפה, פרטיות (מחיקת אודיו אחרי תמלול), Export all | — |

### 3.3 Onboarding — יעד: שאלה ראשונה ≤ 60 שניות

| שלב | זמן מצטבר | תוכן |
|---|---|---|
| 1 | 0–5s | מסך אחד: "Talk. Get asked. Keep your voice." + כפתור "Try it now" |
| 2 | 5–10s | הרשאת מיקרופון (עם הסבר בשורה אחת) |
| 3 | 10–15s | פרומפט פתיחה: "What's an idea you've been chewing on?" + 3 דוגמאות |
| 4 | 15–45s | הקלטה (המלצה: 20–30 שניות) |
| 5 | 45–55s | שאלה ראשונה מוצגת |
| 6 | אחרי תשובה 1 | הצעת התראות ("Remind me on walks") — לא קודם |
| 7 | אחרי Output ראשון | הצעת חשבון (לשמירה/סנכרון). **אין** login לפני aha. |

### 3.4 UX אמינות

| אלמנט | מפרט |
|---|---|
| כפתור הקלטה | 96pt, אזור לחיצה 120pt; מצבים: Idle (מלא), Recording (אדום + פולס), Paused (מתאר), Error (כתום + טקסט) |
| Waveform | מבוסס RMS אמיתי, עדכון כל 50ms. קלט שקט > 8s ⇒ "We can't hear you — check mic" |
| Saved locally | טקסט ירוק "Saved ✓ 0:42" מתעדכן כל 5s (חותמת chunk אחרון) |
| Offline badge | "Offline — recording safe, will process when online" |
| Upload state | ענן עם %: Queued / Uploading 64% / Processing / Done / Failed (Retry) |
| Recovery | בהפעלה אחרי קריסה: באנר "We recovered a 3:12 recording from 10:41" → [Process] [Discard] (Discard דורש אישור) |
| שיחת טלפון | iOS/Android: pause אוטומטי בהפרעה, שמירת chunk, התראה "Paused for call — tap to resume". **לא** resume אוטומטי (פרטיות). |
| Bluetooth מתנתק | מעבר אוטומטי למיקרופון מובנה + toast |

### 3.5 Hands-free / הליכה / נהיגה

| יכולת | שלב | היתכנות |
|---|---|---|
| Lock-screen: widget + Live Activity (iOS) / notification עם Stop (Android) | MVP | גבוהה |
| Action Button / Siri Shortcut "Start Tellr note" | MVP | גבוהה (App Intents) |
| כפתור אוזניות לסימון "done answering" | V1 | בינונית — לא מאומת — לבדוק התנהגות remote commands בזמן הקלטה |
| Walk mode: TTS של השאלה + VAD (2.5s שקט = סוף תשובה) + פקודות קוליות "skip / deeper / done" | V1 | בינונית; VAD ברעש רחוב = סיכון |
| CarPlay / Android Auto | V2 | **לא בטוח.** קטגוריות האפליקציות המותרות ב-CarPlay מוגבלות (audio, communication, וכו'); אפליקציית הקלטה+שאלות אולי לא תתאים — לא מאומת — לבדוק בהנחיות Apple/Google. חלופה ריאלית: Walk mode עובד גם ברכב דרך Bluetooth בלי מסך. |

### 3.6 RTL, רב-לשוניות ונגישות

- RTL (V1): `I18nManager` + layout לוגי (start/end) מהיום הראשון ב-MVP — עלות אפס עכשיו, כאב גדול אחר כך.
- טקסט מעורב (עברית + מונחים באנגלית): bidi isolation בכל שדה טקסט; Markdown export עם `dir="auto"`.
- זיהוי שפה אוטומטי פר הקלטה; המראיין עונה בשפת ההקלטה.
- נגישות: Dynamic Type עד XXXL, VoiceOver/TalkBack labels לכל פקד, ניגודיות AA, Haptic בהתחלה/סיום הקלטה, אין מידע שמועבר רק בצבע.

### 3.7 Paywall ו-Trial שלא מרגישים כמו פיתיון

- מוצג **אחרי** Output ראשון או בסשן ה-4 בשבוע — לא ב-onboarding.
- "7 days of Pro, free. No card needed." ← אין כרטיס = אין חיוב מפתיע.
- הצעה לשדרוג ביום 6 עם השוואה "what you used this week".
- אם המשתמש בחר בתוכנית עם trial דרך החנות: התראה + מייל 48h לפני חיוב (בנוסף לתזכורת החנות).
- "Cancel" ב-Me → Plan: טאפ אחד → deep link לניהול מנויים של החנות + הסבר בשורה.
- אחרי ביטול: הכל נשאר נגיש ב-Free, כולל ייצוא.

### 3.8 כיוון ויזואלי

1. טון: שקט, ממוקד, "מחברת טובה" — לא "AI נוצץ".
2. טיפוגרפיה: Serif לשאלות המראיין (תחושת שיחה), Sans לממשק. Inter + Source Serif (או חלופה עם תמיכה עברית: Heebo + Frank Ruhl Libre).
3. צבע: רקע נייר חמים / כהה פחם; צבע פעולה אחד (כתום-אדום) רק להקלטה; ירוק רק ל-"saved".
4. תנועה: רק פונקציונלית (waveform, פולס הקלטה).
5. אין אווטאר AI, אין "sparkles".

---

## 4. תוכנה / ארכיטקטורה

### 4.1 בחירת פלטפורמה

| אופציה | יתרון | חיסרון |
|---|---|---|
| Native (Swift + Kotlin) | שליטה מלאה באודיו ורקע | 2 קודבייסים למייסד יחיד = לא ריאלי ב-90 יום |
| Flutter | UI אחיד, ביצועים | Plugins אודיו רקע פחות בשלים; פחות עזרה מכלי AI [השערה] |
| **Expo / React Native + מודול נייטיב להקלטה** | קודבייס אחד, OTA updates, כלי AI חזקים ב-TS | חייבים לכתוב מודול Swift/Kotlin להקלטה (~1.5 שבועות) |

**המלצה: Expo (dev build) + Expo Module נייטיב להקלטה.** נימוק: UI משותף, והחלק הקריטי לאמינות (אודיו) נכתב נייטיב בכל מקרה.

### 4.2 דיאגרמת ארכיטקטורה

```
┌──────────────────────── Mobile (Expo RN) ────────────────────────┐
│ UI (TS) ── State (Zustand) ── Local DB (SQLite / op-sqlite)        │
│     │                                                             │
│ Native Recorder Module (Swift AVAudioEngine / Kotlin AudioRecord)  │
│   └─ writes 5s Opus/AAC chunks → app sandbox  ──┐                  │
│ Upload Queue (background tasks, resumable) ◄────┘                  │
│ On-device STT fallback (iOS SpeechAnalyzer / Android) [V1]         │
│ RevenueCat SDK · Sentry · PostHog                                  │
└──────────────┬────────────────────────────────────────────────────┘
               │ HTTPS (signed URLs, TUS/S3 multipart)
┌──────────────▼──────────────── Backend ───────────────────────────┐
│ Supabase: Auth (anon → linked) · Postgres + pgvector · Storage     │
│ Edge Functions / small Node service (Fly/Railway):                 │
│   ├─ /ingest   → assemble chunks → STT vendor (primary/fallback)   │
│   ├─ /interview→ Orchestrator: Haiku extract → Sonnet questions    │
│   │              → dedupe (pgvector) → store                       │
│   ├─ /output   → Haiku cleanup / Sonnet draft → grounding check    │
│   ├─ /memory   → Haiku topic summary (async, queue)                │
│   └─ /webhooks → RevenueCat events, Notion (V1)                    │
│ Queue: Postgres-based (pgmq) · Cron: daily billing reconciliation  │
│ Cost meter: tokens + STT minutes per user per day → table + alerts │
└───────────────────────────────────────────────────────────────────┘
External: STT vendor (cloud) · Anthropic API · RevenueCat · App Store / Play
```

### 4.3 "אף הקלטה לא הולכת לאיבוד"

**עיצוב:**
1. **Local-first:** המודול הנייטיב כותב chunk של 5s לקובץ נפרד + שורה ב-SQLite (`chunk_index`, `bytes`, `sha256`) **לפני** שה-UI מתעדכן.
2. **Journal:** רשומת `recording` במצב `recording` נוצרת בהתחלה. בהפעלה: כל רשומה במצב `recording` ללא process חי ⇒ "recovered".
3. **Upload:** Chunks עולים בזמן אמת כשיש רשת (multipart, idempotent לפי `recording_id + chunk_index`). השרת מאחד רק כשכל ה-hashes תואמים.
4. **מחיקה מקומית** רק אחרי: תמלול הצליח + אישור hash בשרת + 7 ימים (או ידנית).
5. **iOS:** `UIBackgroundModes: audio`, AVAudioSession `.playAndRecord`, טיפול ב-`interruptionNotification` ו-`routeChangeNotification`; `BGProcessingTask` להעלאה.
6. **Android:** Foreground Service מסוג `microphone` עם notification קבוע; טיפול ב-`AudioFocus`; WorkManager להעלאה; התאמה ל-Doze. בדיקת התנהגות יצרנים אגרסיביים (Xiaomi/Samsung/OnePlus) — לא מאומת — לבדוק לפי dontkillmyapp.com.
7. **Watchdog:** אם 8s ללא bytes חדשים בזמן "recording" ⇒ restart engine + אירוע Sentry.

**מטריצת בדיקות (חובה לפני release):**
| תרחיש | iOS | Android |
|---|---|---|
| נעילת מסך 30 דק' | ✅ | ✅ |
| שיחה נכנסת באמצע | ✅ | ✅ |
| Kill מ-app switcher | ✅ | ✅ |
| ריבוט מכשיר באמצע | ✅ | ✅ |
| מצב טיסה מתחילה ועד סוף + חזרה לרשת אחרי 24h | ✅ | ✅ |
| Bluetooth מתנתק | ✅ | ✅ |
| סוללה < 5% / Low Power Mode | ✅ | ✅ |
| דיסק מלא (< 50MB) | ✅ | ✅ |
| הקלטה של 60 דק' | ✅ | ✅ |
| עדכון אפליקציה עם הקלטה ממתינה | ✅ | ✅ |
| Siri/Assistant מופעל באמצע | ✅ | ✅ |
| 3 יצרני Android (Samsung, Xiaomi, Pixel) | — | ✅ |

**קריטריון:** 0 אובדן ב-200 הרצות של המטריצה (אוטומציה חלקית ב-Maestro + ידני).

### 4.4 STT

כל המחירים והדיוקים: **לא מאומת — לבדוק**. ההחלטה תתקבל ב-bake-off (שבוע 2).

| אופציה | דיוק אנגלית | עברית | Latency | עלות/דקה | פרטיות |
|---|---|---|---|---|---|
| OpenAI gpt-4o-transcribe / mini | גבוה | בינונית-טובה | בינוני | ~$0.003–0.006 | ענן |
| Deepgram (Nova) | גבוה | לבדוק תמיכה | נמוך מאוד | ~$0.004–0.005 | ענן |
| ElevenLabs Scribe | גבוה | לבדוק | בינוני | לבדוק | ענן |
| AssemblyAI | גבוה | לבדוק | בינוני | לבדוק | ענן |
| Whisper פתוח / מכוונן עברית (ivrit.ai) self-host | בינוני-גבוה | **הטוב ביותר בעברית [השערה]** | תלוי GPU | עלות GPU | שליטה מלאה |
| On-device (iOS SpeechAnalyzer / Android) | בינוני | חלש-בינוני | מיידי | $0 | מקסימלית |

**Bake-off:** 40 הקלטות אמיתיות (30 אנגלית במבטאים שונים + רעש רחוב, 10 עברית) → WER + זמן + עלות.
**המלצה מותנית:** ספק ענן אחד עם הדיוק הטוב ביותר בעלות ≤ $0.006 כראשי; ספק שני כ-fallback אוטומטי אחרי 2 כשלונות; On-device רק כתמלול טיוטה במצב offline (V1). נימוק: אמינות > עלות בשלב הזה.

### 4.5 שכבת LLM

| משימה | מודל | נימוק |
|---|---|---|
| חילוץ פערים מתשובה | Claude Haiku 5.5 | זול, JSON פשוט |
| שאלות מראיין (Pro) | Claude Sonnet 5.5 | איכות = המוצר |
| שאלות מראיין (Free) | Claude Haiku 5.5 | שליטה בעלות — בכפוף ל-eval |
| ניקוי טקסט (רמות 1–2) | Claude Haiku 5.5 | משימה מכנית |
| טיוטה / Polished | Claude Sonnet 5.5 | איכות כתיבה |
| Grounding check | Claude Haiku 5.5 | מיפוי משפטים |
| Judge ב-eval (offline) | Claude Opus 5.5 | דיוק שיפוט, לא בזמן אמת |

**עיצוב פרומפט המראיין:**
- System קבוע (cache): תפקיד "מראיין סקרן, לא מאמן"; כללים: שאלה אחת, ≤ 20 מילים, בשפת המשתמש, אסור לסכם/להחמיא/לייעץ, אסור לחזור על שאלה מהרשימה.
- System message באמצע השיחה להוראות משתנות (סוג שאלה כפוי ע"י פקד) — כדי לא לשבור cache.
- פלט מובנה (structured output): `{candidates: [{type, text, rationale}]}`.
- Fallback: אם המודל מחזיר refusal/timeout > 6s ⇒ שאלה מבנק שאלות סטטי לפי סוג (נבחרת לפי הפערים שחולצו).

**Eval harness:**
- סט 150 תשובות אמיתיות (מבטא) × הקשר.
- Judge (Opus 5.5) עם רובריקה: ספציפיות (1–5), חוסר חזרה (בינארי), רלוונטיות (1–5), "would a great editor ask this" (1–5).
- + 20 דירוגים אנושיים לשבוע לכיול ה-judge (התאמה ≥ 0.7).
- שער deploy: אין ירידה > 3% בציון ממוצע מול baseline.

**בקרת עלויות:**
- Prompt caching על system + הקשר Topic.
- תקרות: 12 שאלות/סשן; 60 סשנים/חודש ב-Pro (fair use); 10 דק' להקלטה ב-Free.
- מונה עלות לכל משתמש; התראה אם > $4/חודש.
- Batch API (50% הנחה) לסיכומי Topic ו-recap שבועי — לא בזמן אמת.

### 4.6 מודל נתונים

```
User (id, anon_id, email?, locale, plan, created_at)
 ├─ AboutMe (user_id, text, updated_at)                     [V1]
 ├─ StyleRule (id, user_id, rule, source_edit_ids, active)  [V1]
 ├─ Topic (id, user_id, title, summary, open_threads[], updated_at)
 │    └─ Note (id, topic_id?, user_id, status, lang, created_at)
 │         ├─ Recording (id, note_id, state, duration, local_path, remote_key)
 │         │    └─ Chunk (recording_id, idx, sha256, bytes, uploaded_at)
 │         ├─ Transcript (id, note_id, text, segments_json, vendor, wer_flag)
 │         ├─ Turn (id, note_id, idx, question_id?, answer_transcript_id)
 │         │    └─ Question (id, type, text, candidates_json, rating, skipped, embedding)
 │         └─ Output (id, note_id|topic_id, kind, level, text, grounding_json)
 │              └─ Edit (id, output_id, before, after)        [V1 → StyleRule]
 ├─ ExportJob (id, user_id, scope, format, status, url)
 ├─ Integration (id, user_id, kind, token_enc, config)       [V1]
 └─ UsageMeter (user_id, day, stt_sec, tokens_in, tokens_out, cost_usd)
Subscription (user_id, rc_customer_id, status, product, renews_at, cancelled_at)
```

### 4.7 פרטיות ואבטחה

- הצפנה: TLS 1.2+ בתעבורה; AES-256 at rest (ברירת מחדל של הספק); טוקנים של אינטגרציות מוצפנים ברמת אפליקציה.
- Retention: ברירת מחדל — אודיו בשרת נמחק 30 יום אחרי תמלול מוצלח (ניתן לבחור "keep" / "delete immediately"). טקסט נשמר עד מחיקה.
- "Audio never leaves device" (V2): תמלול on-device, רק טקסט עולה. ב-MVP: לא מבטיחים.
- LLM: לוודא שתנאי ה-API של Anthropic וספק ה-STT אוסרים אימון על הנתונים — לא מאומת — לבדוק בתנאים העדכניים.
- GDPR: בסיס חוקי, DPA עם כל ספק, ייצוא ומחיקה בלחיצה (כבר במוצר), Privacy Policy ברור.
- חוק הגנת הפרטיות הישראלי (כולל תיקון 13, בתוקף מאוגוסט 2025 — לא מאומת — לבדוק) + תקנות אבטחת מידע: רישום/הגדרת מאגר, ממונה אם נדרש.
- **⚠️ דורש בדיקה משפטית** לפני השקה ציבורית (תקציב: $800–1,500).

### 4.8 Billing

- **RevenueCat** (מומלץ) מול Adapty / StoreKit 2 ישיר. נימוק: Webhooks + entitlements + paywall experiments + קרוס-פלטפורמה, חינם עד סף הכנסה מסוים — לא מאומת — לבדוק תמחור.
- Receipt validation: דרך RevenueCat בצד השרת; ה-entitlement בשרת הוא מקור האמת.
- Cancel: deep link לניהול מנוי; webhook `CANCELLATION` → מייל אישור.
- **Job יומי:** השוואת מנויים פעילים ב-RevenueCat מול ביטולים → התראה על כל אי-התאמה (נגד "חיוב אחרי ביטול").
- החזרים: מדיניות — החזר ללא שאלות ב-14 יום הראשונים (דרך Apple/Google; לבקשות ישירות — הפניה + מעקב).
- תמחור אזורי: Price tiers ב-App Store Connect / Play Console.
- Web checkout (Stripe) — V2, בכפוף לכללי החנויות העדכניים — לא מאומת — לבדוק.

### 4.9 Observability

| מה | כלי | התראה |
|---|---|---|
| קריסות | Sentry (RN + native) | Crash-free < 99.5% |
| Upload failures | אירוע מותאם + Postgres | > 2% ב-שעה → Slack/מייל |
| Processing stuck | Job כל 5 דק': רשומות `processing` > 3 דק' | כל מקרה → retry + התראה |
| עלות למשתמש | UsageMeter | משתמש > $4/חודש; סה"כ יומי > תקציב × 1.3 |
| Funnel / אירועים | PostHog | — |
| Uptime | Better Stack / דומה | API down > 2 דק' |

### 4.10 תוכנית הנדסית שבועית (מייסד יחיד)

| שבוע | תוצר | Done = |
|---|---|---|
| 1 | Setup: Expo dev build, Supabase, Sentry, PostHog, CI (EAS) | Build רץ על iPhone + Android |
| 2 | **STT bake-off** + **Interviewer bake-off** (סקריפט, לא אפליקציה) | בחירת ספק + baseline eval |
| 3–4 | מודול הקלטה נייטיב iOS: chunks, רקע, הפרעות, watchdog, recovery | 12 תרחישי iOS עוברים |
| 5 | Upload queue resumable + /ingest + תמלול | הקלטה של 30 דק' offline→online עולה ומתומללת |
| 6 | Interview flow: /interview, 5 פקדים, dedupe | 5 שאלות בסשן, QQS ≥ baseline |
| 7 | Output + slider + grounding + copy-to-LLM + export MD/ZIP | Output ראשון ≤ 10s |
| 8 | Topics + עריכת תמלול + onboarding ≤ 60s | בדיקה ב-5 משתמשים: חציון ≤ 60s |
| 9 | **TestFlight בטא סגורה (30)** + RevenueCat + Paywall | 30 משתמשים, 0 אבודות |
| 10 | תיקונים מהבטא + widget/Live Activity + Siri Shortcut | — |
| 11 | מודול נייטיב Android (Kotlin) + Foreground Service | 12 תרחישים × 3 מכשירים |
| 12 | Release candidate iOS → App Review; Android בבטא פתוחה | Release criteria (למטה) |
| 13 | השקה ציבורית iOS (יום 84) + תמיכה | — |

**Release criteria (חובה):**
- 0 הקלטות אבודות ב-200 הרצות מטריצה + 2 שבועות בטא.
- Crash-free sessions ≥ 99.5%.
- Time-to-first-question חציון ≤ 60s.
- QQS בבטא ≥ 0.5; 👍 ≥ 70% מהדירוגים.
- Processing p95 ≤ 20s לסבב.
- זרימת ביטול נבדקה מקצה לקצה ב-sandbox.

**⚠️ ריאליות:** iOS + Android איכותיים ב-90 יום למייסד יחיד = **גבולי**. חלופה: iOS בלבד ביום 84, Android ביום ~110. מתחייבים רק על iOS.

---

## 5. שיווק וגו-טו-מרקט

### 5.1 מסרים

| מסר | חולשת Voicepal | ניסוח |
|---|---|---|
| "Every recording is safe" | אמינות [ממצא מחקר] | "Saved every 5 seconds. Offline, crash, reboot — still there." |
| "A real trial" | 24h trial [ממצא מחקר] | "Free forever. 7 days of Pro, no card. Price on the page, not after download." |
| "An interviewer that follows you" | שאלות גנריות [ממצא מחקר] | "Skip it. Go deeper. Change the angle. It remembers what you already said." |

### 5.2 ערוצים (מדורג)

| # | ערוץ | CAC צפוי | מהירות | הערה |
|---|---|---|---|---|
| 1 | Founder-led content (Build in public, X/LinkedIn/YouTube Shorts) | ~$0 (זמן) | בינונית | הנכס המרכזי בהיעדר קהל |
| 2 | קהילות: כותבי ניוזלטר, r/ADHD-type, r/Journaling, r/Substack, קבוצות כתיבה | ~$0 | מהירה | בכבוד לכללי הקהילה; ערך קודם |
| 3 | דפי השוואה / SEO: "Voicepal alternative", "AudioPen vs …", "voice journaling app" | נמוך | איטית (60–120 יום) | לבנות בשבוע 6, לפני השקה |
| 4 | ASO: כותרת עם מחיר/ערך, צילום מסך #1 = מחיר + מראיין | נמוך | בינונית | — |
| 5 | שותפויות: יוצרי ניוזלטר בינוניים (5K–50K) — Lifetime חינם + קוד affiliate | $10–30 [השערה] | בינונית | — |
| 6 | Affiliates (30% שנה ראשונה) | תשלום על הצלחה | איטית | V1 |
| 7 | Paid (Apple Search Ads על "voicepal", "audiopen") | לא ידוע — ניסוי $300 | מהירה | לבדוק כללי bidding על שמות מתחרים |

### 5.3 השקה

- **Pre-launch (שבועות 1–9):** דף נחיתה + waitlist (יעד 800 הרשמות) + 2 פוסטי build-in-public בשבוע.
- **Beta (שבוע 9):** 30 משתמשים — 20 מהפלח הראשי (מתוכם ≥ 10 משתמשי Voicepal לשעבר), 5 ADHD, 5 עברית.
- **Beta 2 (שבוע 11):** 150 מה-waitlist.
- **Launch (יום 84):** Product Hunt (יום שלישי), Hacker News "Show HN" (אם יש זווית טכנית: "how we made recordings un-losable"), Reddit, מייל ל-waitlist, Lifetime ל-500 הראשונים.

**לוח שבוע השקה:**
| יום | תוכן |
|---|---|
| א' | מייל waitlist + פוסט "Why I built this" |
| ב' | Product Hunt + וידאו דמו 60s |
| ג' | Thread: "7 questions that turn a voice memo into a post" |
| ד' | Show HN / פוסט טכני על local-first recording |
| ה' | דף השוואה Voicepal vs Tellr (עובדתי, עם תאריך בדיקה) |
| ו' | סיכום מספרים פומבי (installs, aha, משלמים) |

### 5.4 לולאות הפעלה ושימור

- **Walk reminder:** המשתמש בוחר 1–2 חלונות ("morning walk 8:00") → התראה "What's on your mind?" → פותח ישר להקלטה.
- **Open threads:** התראה כשיש שאלה פתוחה ב-Topic: "You never answered: who would disagree?" (מקס' 2 בשבוע).
- **Weekly Idea Recap (V1):** יום א' בבוקר — 3 רעיונות חזקים מהשבוע + שאלה אחת.
- **Streak רך:** "3 notes this week" — ללא ענישה.
- **Referral:** כל משתמש מקבל לינק; חבר נרשם ומבצע סשן ⇒ שניהם מקבלים חודש Pro. תקרה 12 חודשים.

### 5.5 תוכן ל-30 יום הראשונים

תדירות: 5 קצרים + 2 ארוכים בשבוע (תואם את יעד התוכן שלך).

| שבוע | Hooks לסרטונים קצרים | ארוכים |
|---|---|---|
| 1 | "Your best ideas die on walks." · "I lost a 20-min voice note. Never again." · "ChatGPT can't interview you. Here's why." · "The question that fixed my writer's block." · "Why AI drafts sound like nobody." | "Building a voice app in 90 days — day 1" · "How I'd beat a $10/mo app as a solo founder" |
| 2 | "5 interview questions every writer should ask themselves" · "Talk → post in 4 minutes (live)" · "ADHD brain? Try talking, not typing." · "Stop editing your voice out." · "24-hour trials are a scam. Here's ours." | "Testing 5 transcription APIs on street noise" · "Behind the interviewer: how questions are chosen" |
| 3 | "One idea, 3 angles" · "What 'go deeper' actually does" · "Your voice memo graveyard" · "I asked 30 writers how they draft" · "Walking = writing" | "Beta results: what 30 users broke" · "Voice journaling for 14 days — what changed" |
| 4 | Launch countdown ×3 · "Price on the page" · "Every recording saved every 5s" | "Launch day live" · "Numbers from launch week" |

מבנה כל קצר: Hook → Value → Story/Example/Data → What You Can Do → Extra Take → Summary. דוגמה אישית: "למלא דוגמה אישית מהחיים שלך כאן".

### 5.6 יעדי Funnel

אין לי מקור benchmark מאומת לאפליקציות בקטגוריה — **כל המספרים: [השערה — לבדוק]**. לבדוק מול דוחות ציבוריים (למשל RevenueCat State of Subscription Apps) לפני שמשתמשים בהם להחלטות.

| שלב | יעד |
|---|---|
| ביקור בדף App Store → התקנה | 30% |
| התקנה → הקלטה ראשונה | 75% |
| הקלטה ראשונה → aha (ענה לשאלה ≥ 1) | 60% |
| aha → התחלת Pro trial | 35% |
| Trial → Paid | 25% (מתוך trial) ⇒ ~6–8% מההתקנות |
| Paid חודש 1 → חודש 2 | 75% |

---

## 6. מפת דרכים ותפעול

### 6.1 תוכנית 30/60/90

| ציון דרך | דדליין | בעלים | Definition of Done |
|---|---|---|---|
| 20 ראיונות משתמשים (Voicepal לשעבר) | יום 14 | מייסד | 20 שיחות מתועדות, 3 כאבים מאומתים |
| STT + Interviewer bake-off | יום 14 | מייסד | ספק נבחר; baseline eval נשמר |
| Waitlist 300 | יום 30 | מייסד | 300 מיילים |
| מודול הקלטה iOS עובר מטריצה | יום 30 | מייסד | 12/12 תרחישים |
| ניסוי Concierge (סעיף 8.2) | יום 30 | מייסד | תוצאה מול סף |
| Interview + Output + Export עובדים end-to-end | יום 50 | מייסד | Demo מלא ≤ 60s לשאלה ראשונה |
| בטא סגורה 30 | יום 60 | מייסד | 30 פעילים, 0 אבודות, QQS נמדד |
| Paywall + RevenueCat חי ב-sandbox | יום 63 | מייסד | ביטול/חידוש נבדקו |
| בדיקה משפטית פרטיות + ToS | יום 70 | עו"ד חיצוני | מסמכים חתומים |
| Waitlist 800 + דף השוואה | יום 75 | מייסד | — |
| השקה ציבורית iOS | יום 84 | מייסד | Release criteria עברו |
| Android בטא פתוחה | יום 90 | מייסד | 12 תרחישים × 3 מכשירים |
| סקירת יום 90 מול Kill criteria | יום 90 | מייסד | החלטה כתובה: המשך / שינוי / עצירה |

### 6.2 תקציב וזמן (מייסד יחיד)

**תקציב $12,000:**
| סעיף | $ |
|---|---|
| עיצוב (פרילנסר, ~40 שעות) | 2,500 |
| API (STT + LLM) בפיתוח ובטא | 1,000 |
| תשתית (Supabase, Sentry, PostHog, EAS, דומיין) — 4 חודשים | 1,200 |
| Apple Developer + Google Play | ~125 |
| משפטי | 1,500 |
| מכשירי Android לבדיקה (2 משומשים) | 400 |
| תוכן/פרסום ניסיוני (Search Ads, תמריצי בטא) | 2,000 |
| Lifetime לשותפים / מתנות לבטא | 300 |
| רזרבה | ~2,975 |

**חלוקת זמן שבועית:** 60% הנדסה · 20% תוכן והפצה · 10% שיחות משתמשים · 10% תפעול/תמיכה. מיום 84: 40/30/15/15.

### 6.3 SLA תמיכה וביקורות

| ערוץ | SLA | כלי |
|---|---|---|
| מייל/in-app | תגובה ראשונה ≤ 24h (ימי חול), ≤ 48h סופ"ש | Help Scout / Crisp / Plain |
| חיוב/החזר | ≤ 12h | אותו inbox, תגית priority |
| אובדן הקלטה (מדווח) | ≤ 4h + חקירה מלאה | התראה ישירה לטלפון |
| ביקורות ≤ 3★ App Store / Play | תגובה ≤ 48h, 100% | בדיקה יומית ב-RevenueCat/App Store Connect/AppFollow |
| ביקורות 4–5★ | תגובה לפי שיקול, ≥ 30% | — |

**כלל:** כל ביקורת שלילית ⇒ כרטיס ב-backlog עם תגית מקור. תשובה כוללת מה תוקן ומתי.

---

## 7. מדדים

**North Star:** **Answered interview questions per week** (שאלות שהמשתמש ענה עליהן בהקלטה של ≥ 15s). נימוק: מודד את הערך הייחודי, לא הקלטות סתם.

| KPI | יעד יום 90 | מקור |
|---|---|---|
| Time-to-first-question (חציון) | ≤ 60s | PostHog |
| Trial → Paid | ≥ 25% מה-trials / ≥ 6% מההתקנות | RevenueCat |
| D7 retention (≥ סשן אחד) | ≥ 35% | PostHog |
| D30 retention | ≥ 20% | PostHog |
| הקלטות אבודות ל-1,000 | 0 (סף התראה: > 0.5) | Recording journal vs server |
| Question quality (QQS / 👍 rate) | ≥ 0.55 / ≥ 70% | DB |
| Export rate (Notes עם ייצוא/העתקה) | ≥ 25% | PostHog |
| Support first-response | ≤ 24h ב-95% | כלי תמיכה |
| Refund rate | ≤ 3% | RevenueCat |
| עלות משתנה למשתמש משלם | ≤ $1.50 חציון | UsageMeter |

כל היעדים: [השערה — לבדוק]. אחרי 4 שבועות של דאטה — לכייל מחדש.

---

## 8. סיכונים, הנחות וקריטריוני עצירה

### 8.1 סיכונים מובילים

| # | סיכון | סבירות | השפעה | מיטיגציה |
|---|---|---|---|---|
| 1 | ChatGPT/Claude/Gemini מוסיפים "interview mode" עם זיכרון — המראיין הופך לסחורה | גבוהה | גבוהה | להתמקד בלכידה (lock screen, Walk), Topics וזרימת עבודה; לא להתחרות על "איכות שאלה" בלבד |
| 2 | Voicepal מתקן trial + אמינות | בינונית | בינונית-גבוהה | מהירות; מותג "אמון"; זיכרון + ייצוא |
| 3 | אין הפצה — מוצר טוב שאף אחד לא מכיר | גבוהה | גבוהה | Waitlist כמדד מוקדם; 20% זמן לתוכן מיום 1; Kill criterion |
| 4 | אמינות הקלטה ברקע ב-Android (יצרנים) | בינונית | גבוהה | Foreground service, בדיקות 3 יצרנים, השקת Android מאוחרת |
| 5 | עלות LLM ב-Free tier ושימוש כבד | בינונית | בינונית | Haiku ל-Free, caps, מונה עלות, Batch |
| 6 | App Review דוחה (רקע אודיו, paywall, CarPlay) | בינונית | בינונית | עמידה בהנחיות, הסבר שימוש רקע ב-Review notes, להגיש RC ביום 75 |
| 7 | STT חלש ברעש רחוב/מבטאים | בינונית | גבוהה | Bake-off ברעש אמיתי, fallback vendor, עריכת תמלול |
| 8 | שחיקת מייסד יחיד / היקף יתר | גבוהה | גבוהה | MVP קשיח, Android נדחה, אין V1 לפני יום 90 |

### 8.2 5 ההנחות המסוכנות + ניסוי ≤ שבועיים

| # | הנחה | ניסוי | מדגם | Pass / Fail |
|---|---|---|---|---|
| 1 | משתמשים מעדיפים מראיין ייעודי על פני "תמלול + ChatGPT" | **Concierge A/B:** כל משתמש עושה 2 סשנים — (א) WhatsApp voice → אני מריץ את ה-pipeline ושולח שאלות; (ב) Custom GPT שאני בונה. העדפה עיוורת. | 15 | Pass: ≥ 60% מעדיפים (א). Fail: < 40% |
| 2 | Trial ארוך / Free tier מעלה המרה ולא רק עלות | Fake door: 2 דפי נחיתה עם מחירון שונה (24h trial vs Free+7 days), $150 מודעות | 400 ביקורים | Pass: waitlist conversion של B ≥ 1.5× A |
| 3 | אנשים יענו לשאלות בקול (לא רק יקראו) | בבטא Concierge: מדידת % שאלות שקיבלו תשובה קולית ≥ 15s | 15 משתמשים × 5 סשנים | Pass: ≥ 50% שאלות נענו |
| 4 | שאלות Haiku מספיק טובות ל-Free | Eval עיוור: 100 זוגות Haiku vs Sonnet, judge + 3 מדרגים אנושיים | 100 זוגות | Pass: Haiku ≥ 85% מציון Sonnet |
| 5 | משתמשי Voicepal לשעבר מוכנים לשלם $7.99 | 20 ראיונות + "pre-order Lifetime $149 / $59.99 שנתי" עם החזר מלא אם לא משיקים | 20–50 | Pass: ≥ 5 pre-orders. Fail: 0–1 |

### 8.3 Kill / Pivot ביום 90

| תוצאה | החלטה |
|---|---|
| < 300 waitlist ביום 60 **וגם** < 500 התקנות ביום 90 | בעיית הפצה → עצירה או pivot להפצה (B2B: מאמני כתיבה/קורסים) |
| ניסוי 1 נכשל (< 40%) | המראיין לא wedge → pivot ל-"capture + Topics + export" זול (מתחרה ב-AudioPen) או עצירה |
| Install→aha < 25% אחרי 3 איטרציות onboarding | בעיית מוצר-ליבה → עצירה |
| D30 < 10% | אין הרגל → pivot ליומנאות/ADHD (משני 1) עם recap כליבה |
| Trial→Paid < 2% מההתקנות | בעיית תמחור/ערך → ניסוי מחיר אחד נוסף, ואז עצירה |
| ≥ 60 משלמים, D30 ≥ 20%, 0 אבודות | המשך ל-V1 |

---

## 9. Next steps — 10 פעולות ל-14 הימים הקרובים

| # | פעולה | דדליין |
|---|---|---|
| 1 | למלא את 5 שדות ה-Founder context (צוות, תקציב, שוק, יתרון). לעדכן הנחות בסעיף 0 | יום 1 |
| 2 | לאמת מחירים נוכחיים: Voicepal, AudioPen, Cleft, Wispr Flow + 4 ספקי STT. לעדכן טבלאות 1.7 ו-4.4 | יום 2 |
| 3 | דף נחיתה + waitlist עם מחיר גלוי + שאלה אחת ("What app do you use today?") | יום 3 |
| 4 | לגייס 20 משתמשי Voicepal לשעבר לראיון 20 דק' (Reddit, X, ביקורות שליליות בחנויות → פנייה ציבורית מכבדת) | יום 4 (גיוס), יום 12 (סיום ראיונות) |
| 5 | Pipeline סקריפט: הקלטה → STT → Haiku extract → Sonnet questions (Node/Python, בלי אפליקציה) | יום 5 |
| 6 | ניסוי Concierge (הנחה #1) עם 15 משתמשים דרך WhatsApp | יום 6–13 |
| 7 | STT bake-off: 40 הקלטות (כולל רעש רחוב + 10 עברית) | יום 9 |
| 8 | Eval set ראשוני: 150 תשובות + רובריקה + ניסוי Haiku vs Sonnet (הנחה #4) | יום 11 |
| 9 | Spike טכני: מודול הקלטה iOS עם chunks + recovery אחרי kill | יום 13 |
| 10 | החלטת Go/No-go לשלב הבנייה לפי ניסויים 1, 4, 5 — מסמך עמוד אחד | יום 14 |
