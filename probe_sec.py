# One-off: print the shape of SEC API answers (run in Actions, where the key lives)
import json, sec

def show(title, d, n=2):
    print("\n=====", title)
    if d is None: print("None"); return
    it = d.get("items") if isinstance(d, dict) else d
    print("keys:", list(d)[:8] if isinstance(d, dict) else type(d), "| n items:", len(it or []), "| cursor:", bool(isinstance(d, dict) and d.get("next_cursor")))
    print(json.dumps((it or [])[:n], ensure_ascii=False)[:1500])

print("key length:", len(sec.KEY))
show("amcs", sec.get("/v2/fund/general-info/amcs", page_size=3))
for q in ["SCBDV", "K-STAR", "TMB-ES-DIV", "Dividend"]:
    show("profiles " + q, sec.get("/v2/fund/general-info/profiles", project_info=q, fund_status="Registered", page_size=5), 5)
d = sec.get("/v2/fund/general-info/profiles", project_info="SCBDV", page_size=5)
pid = ((d or {}).get("items") or [{}])[0].get("proj_id")
print("proj_id", pid)
if pid:
    show("div history", sec.get("/v2/fund/daily-info/dividend-history", proj_id=pid), 5)
    show("nav", sec.get("/v2/fund/daily-info/nav", proj_id=pid, start_nav_date="2026-11-01", end_nav_date="2026-12-12"), 3)
    show("div policy", sec.get("/v2/fund/factsheet/dividend-policy", proj_id=pid, latest="true"), 5)
    show("risk", sec.get("/v2/fund/factsheet/risk-spectrum", proj_id=pid, latest="true"))
    show("fees", sec.get("/v2/fund/factsheet/fees", proj_id=pid, latest="true"), 12)
show("div policy all latest", sec.get("/v2/fund/factsheet/dividend-policy", latest="true", page_size=5), 5)
show("profiles all", sec.get("/v2/fund/general-info/profiles", fund_status="Registered", page_size=3), 1)
print("calls", sec.CALLS)
