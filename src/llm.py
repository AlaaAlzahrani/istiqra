"""Anthropic Messages API: one place for the key, the retrying call and reading the reply."""
import json, time
import requests, envkeys

API = "https://api.anthropic.com/v1/messages"

def get_key():
    return envkeys.get("ANTHROPIC_API_KEY", "console.anthropic.com -> API keys; NOT the claude.ai login")

def ask(session, key, system, user, model, max_tokens=700):
    """Returns the reply text ('' if nothing usable after retries). Retries rate limits/overload with backoff."""
    body = {"model": model, "max_tokens": max_tokens, "temperature": 0, "system": system, "messages": [{"role": "user", "content": user}]}
    hdr = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    for attempt in range(6):
        try:
            r = session.post(API, headers=hdr, data=json.dumps(body), timeout=90)
        except requests.exceptions.RequestException:
            time.sleep(min(2 ** attempt, 30)); continue
        if r.status_code == 400 and "temperature" in r.text.lower() and "temperature" in body:
            del body["temperature"]; continue                      # some models do not accept this parameter
        if r.status_code in (429, 500, 502, 503, 529):
            time.sleep(min(2 ** attempt * 2, 40)); continue
        if r.status_code in (401, 403): raise SystemExit("Anthropic API key rejected (HTTP %d). Check ANTHROPIC_API_KEY in .env." % r.status_code)
        r.raise_for_status()
        j = r.json()
        txt = "".join(b.get("text", "") for b in j.get("content", []) if isinstance(b, dict) and b.get("type") in (None, "text"))
        if txt.strip(): return txt
        body["max_tokens"] = min(body["max_tokens"] * 2, 4000); time.sleep(1)        # e.g. reply was all 'thinking' or cut off
    return ""

def parse_json(text):
    """First {...} object in a reply, or None."""
    import re
    m = re.search(r"\{.*\}", text or "", re.S)
    try: return json.loads(m.group(0)) if m else None
    except Exception: return None
