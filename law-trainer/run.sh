#!/usr/bin/env bash
# הפעלה: ./run.sh   (פעם ראשונה יוצר סביבה ומתקין תלויות)
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi
if [ -z "$ANTHROPIC_API_KEY" ]; then echo "⚠️  ANTHROPIC_API_KEY לא מוגדר"; fi
if [ -z "$LAW_PIN" ]; then echo "⚠️  LAW_PIN לא מוגדר – כל מי שברשת יכול להיכנס"; fi
IP=$(ipconfig getifaddr en0 2>/dev/null || hostname -I 2>/dev/null | awk '{print $1}')
echo "מחשב:  http://localhost:8000"
[ -n "$IP" ] && echo "אייפון (אותה רשת): http://$IP:8000"
exec .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
