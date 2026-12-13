# Minimal client for the SEC Thailand Open Data API (v2). Key comes from env SEC_API_KEY (GitHub secret).
import os, time, json, urllib.request, urllib.parse, urllib.error

BASE = "https://api.sec.or.th"
KEY = os.environ.get("SEC_API_KEY", "").strip()
CALLS = 0

def get(path, **params):
    """One page. Returns parsed JSON or None. Retries on 429/5xx."""
    global CALLS
    q = {k: v for k, v in params.items() if v not in (None, "")}
    url = BASE + path + ("?" + urllib.parse.urlencode(q) if q else "")
    for i in range(5):
        req = urllib.request.Request(url, headers={"Ocp-Apim-Subscription-Key": KEY, "Accept": "application/json",
                                                   "User-Agent": "income-radar"})
        try:
            CALLS += 1
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read().decode("utf-8").strip()
                return json.loads(body) if body else {"items": []}     # empty body = no data, not an error
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(int(e.headers.get("Retry-After") or 0) or 3 * (i + 1)); continue
            print("HTTP", e.code, path, e.read()[:300]); return None
        except Exception as e:
            print("ERR", path, e); time.sleep(3 * (i + 1))
    return None

def items(path, max_pages=200, **params):
    """All items over cursor pagination."""
    out, cur = [], None
    for _ in range(max_pages):
        d = get(path, page_size=100, next_cursor=cur, **params)
        if not d: break
        out += d.get("items") or []
        cur = d.get("next_cursor")
        if not cur: break
    return out
