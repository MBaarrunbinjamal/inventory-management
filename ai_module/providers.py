"""GODOWN AI reports using Gemini."""
import json
import os
import re
import time
import urllib.error
import urllib.request

TASKS = {
    "Operations brief": "Summarize inventory health, urgent stock risks and next steps.",
    "Replenishment": "Suggest conservative replenishment quantities for supplied products. Explain assumptions.",
    "Sales analysis": "Interpret the supplied sales aggregates and identify trends or uncertainty.",
    "Data quality": "Identify suspicious or incomplete inventory values for a human to review.",
    "Purchasing brief": "Draft a purchasing review list using stock, lead times and demand. Do not place orders.",
}


def _gemini(key, prompt, open_url):
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
        raise ValueError("Invalid Gemini model setting.")
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"}}
    request = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps(body, allow_nan=False).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key}, method="POST")
    with open_url(request, timeout=45) as response:
        result = json.loads(response.read())
    return "".join(p.get("text", "") for p in result["candidates"][0]["content"]["parts"] if not p.get("thought"))


def generate_report(task, snapshot, days, *, provider="Auto", env=None, open_url=urllib.request.urlopen):
    if task not in TASKS or provider not in ("Auto", "Gemini"):
        raise ValueError("Only Gemini is available for AI reports.")
    env = os.environ if env is None else env
    key = env.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise ValueError("Set GEMINI_API_KEY in the project .env file.")
    ids = {str(r["product_id"]) for r in snapshot.get("products", [])}
    prompt = (TASKS[task] + f" Analysis period: {int(days)} days. "
              "Return JSON with summary (string) and actions (array of objects with product_id "
              "(supplied ID or empty string for general advice), priority (high, medium, low), "
              "action (string), reason (string), suggested_quantity (nonnegative integer or null)). "
              "Use only supplied facts. No more than 20 actions. Do not execute anything. Data: "
              + json.dumps(snapshot, allow_nan=False, default=str))
    try:
        for attempt in range(3):
            try:
                text = _gemini(key, prompt, open_url)
                break
            except urllib.error.HTTPError as exc:
                code = exc.code
                exc.close()
                if code not in (502, 503, 504) or attempt == 2:
                    raise ValueError(f"Gemini returned HTTP {code}.") from None
                time.sleep(2 ** attempt)
        data = json.loads(text)
        if not isinstance(data.get("summary"), str) or not isinstance(data.get("actions"), list):
            raise ValueError("Invalid Gemini report format.")
        actions = []
        for a in data["actions"][:20]:
            pid = str(a.get("product_id") or "")
            qty = a.get("suggested_quantity")
            if (pid and pid not in ids) or a.get("priority") not in ("high", "medium", "low"):
                raise ValueError("Invalid Gemini report action.")
            if qty is not None and (type(qty) is not int or qty < 0):
                raise ValueError("Invalid Gemini suggested quantity.")
            if not isinstance(a.get("action"), str) or not isinstance(a.get("reason"), str):
                raise ValueError("Invalid Gemini report action.")
            actions.append({"product_id": pid, "priority": a["priority"], "action": a["action"],
                            "reason": a["reason"], "suggested_quantity": qty})
        return {"provider": "Gemini", "summary": data["summary"], "actions": actions}
    except (urllib.error.URLError, TimeoutError):
        raise ValueError("Gemini connection failed.") from None
    except (KeyError, IndexError, TypeError, AttributeError, json.JSONDecodeError):
        raise ValueError("Gemini returned an invalid report.") from None
