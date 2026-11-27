"""עטיפה ל-Claude API: פלט JSON מובנה, מעקב עלות, fallback בסירוב."""
import json
import os

from . import config, db

_client = None


class LLMError(Exception):
    pass


def client():
    global _client
    if _client is None:
        import anthropic
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise LLMError("חסר ANTHROPIC_API_KEY במשתני הסביבה")
        _client = anthropic.Anthropic(timeout=900, max_retries=3)
    return _client


def cost_of(model, u):
    p = config.PRICES.get(model) or config.PRICES.get(model.split("@")[0]) or config.PRICES[config.MODEL_STRONG]
    cw = getattr(u, "cache_creation_input_tokens", 0) or 0
    cr = getattr(u, "cache_read_input_tokens", 0) or 0
    return (u.input_tokens * p[0] + u.output_tokens * p[1] + cw * p[2] + cr * p[3]) / 1_000_000, cw, cr


def _record(task, model, usage, ref):
    cost, cw, cr = cost_of(model, usage)
    with db.tx() as c:
        c.execute("INSERT INTO api_usage(task, model, input_tokens, output_tokens, cache_write, cache_read, cost_usd, ref) "
                  "VALUES (?,?,?,?,?,?,?,?)", (task, model, usage.input_tokens, usage.output_tokens, cw, cr, cost, ref))
    return cost


def call_json(task, system, user, schema, strong=True, effort=None, max_tokens=None, ref=None, cache_system=True):
    """מחזיר dict לפי הסכמה. system יכול להיות str או רשימת בלוקים."""
    import anthropic
    model = config.MODEL_STRONG if strong else config.MODEL_CHEAP
    effort = effort or ("high" if strong else "low")
    max_tokens = max_tokens or (64000 if strong else 8000)
    sys_blocks = [{"type": "text", "text": system}] if isinstance(system, str) else list(system)
    if cache_system:
        sys_blocks[-1] = {**sys_blocks[-1], "cache_control": {"type": "ephemeral"}}
    kwargs = dict(
        model=model, max_tokens=max_tokens, system=sys_blocks,
        messages=[{"role": "user", "content": user}],
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
    )
    c = client()
    try:
        if strong:
            # fallback אוטומטי בצד השרת אם מסווג הבטיחות דוחה בטעות
            with c.beta.messages.stream(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs) as s:
                msg = s.get_final_message()
        else:
            with c.messages.stream(**kwargs) as s:
                msg = s.get_final_message()
    except anthropic.BadRequestError as e:
        if strong and "fallback" in str(e).lower():
            with c.messages.stream(**kwargs) as s:
                msg = s.get_final_message()
        else:
            raise LLMError(f"בקשה נדחתה: {e}") from e
    except anthropic.APIConnectionError as e:
        raise LLMError("אין חיבור ל-Claude API") from e
    except anthropic.RateLimitError as e:
        raise LLMError("חריגה ממגבלת קצב – לנסות שוב בעוד דקה") from e
    except anthropic.APIStatusError as e:
        raise LLMError(f"שגיאת API {e.status_code}") from e
    _record(task, msg.model or model, msg.usage, ref)
    if msg.stop_reason == "refusal":
        raise LLMError("המודל סירב לבקשה")
    if msg.stop_reason == "max_tokens":
        raise LLMError("התשובה נחתכה (max_tokens)")
    text = next((b.text for b in msg.content if b.type == "text"), "")
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise LLMError("פלט JSON לא תקין מהמודל") from e


def usage_summary(ref=None):
    if ref:
        r = db.one("SELECT COALESCE(SUM(cost_usd),0) AS c FROM api_usage WHERE ref=?", (ref,))
    else:
        r = None
    today = db.one("SELECT COALESCE(SUM(cost_usd),0) AS c FROM api_usage WHERE date(ts)=date('now','localtime')")
    month = db.one("SELECT COALESCE(SUM(cost_usd),0) AS c FROM api_usage WHERE strftime('%Y-%m',ts)=strftime('%Y-%m','now','localtime')")
    return {"ref": round(r["c"], 3) if r else None, "today": round(today["c"], 3), "month": round(month["c"], 2)}
