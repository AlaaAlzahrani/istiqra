"""Anthropic Messages API: the key, one retrying call, and reading JSON out of a reply."""
import json
import re
import time

import requests

import envkeys

API = "https://api.anthropic.com/v1/messages"
RETRY_STATUS = (429, 500, 502, 503, 529)


def get_key():
    return envkeys.get("ANTHROPIC_API_KEY", "console.anthropic.com -> API keys; NOT the claude.ai login")


def ask(session, key, system, user, model, max_tokens=700):
    """The reply text, or '' if nothing usable came back after retries."""
    body = {"model": model, "max_tokens": max_tokens, "temperature": 0, "system": system,
            "messages": [{"role": "user", "content": user}]}
    headers = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    for attempt in range(6):
        try:
            r = session.post(API, headers=headers, data=json.dumps(body), timeout=90)
        except requests.exceptions.RequestException:
            time.sleep(min(2 ** attempt, 30))
            continue
        if r.status_code == 400 and "temperature" in r.text.lower() and "temperature" in body:
            del body["temperature"]          # some models reject this parameter
            continue
        if r.status_code in RETRY_STATUS:
            time.sleep(min(2 ** attempt * 2, 40))
            continue
        if r.status_code in (401, 403):
            raise SystemExit("Anthropic API key rejected (HTTP %d). Check ANTHROPIC_API_KEY in .env." % r.status_code)
        r.raise_for_status()
        blocks = r.json().get("content", [])
        text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") in (None, "text"))
        if text.strip():
            return text
        body["max_tokens"] = min(body["max_tokens"] * 2, 4000)     # the reply was cut off before any text
        time.sleep(1)
    return ""


def parse_json(text):
    """The first {...} object in a reply, or None."""
    match = re.search(r"\{.*\}", text or "", re.S)
    try:
        return json.loads(match.group(0)) if match else None
    except Exception:
        return None
