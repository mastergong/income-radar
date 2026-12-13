# Thai mutual funds that pay dividends, from the SEC Thailand Open API (needs env SEC_API_KEY).
# Writes cache/F_<class>.pkl (Close = NAV, Dividends) + cache/funds_meta.json, read by build.py.
# Slow-changing lists are cached for a week; NAV is fetched incrementally (cache/ is kept between runs by actions/cache).
import os, re, json, time, pickle, datetime as dt
import pandas as pd
import sec

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache"); FC = os.path.join(CACHE, "funds")
os.makedirs(FC, exist_ok=True)
TODAY = dt.date.today()
TOP = 80                    # funds kept after the quick yield pre-screen
SKIP = re.compile(r"SSF|RMF|LTF|ESG|TESG|SSFX", re.I)   # tax-saving classes: locked, not for monthly income

def cached(name, days, fn):
    p = os.path.join(FC, name)
    if os.path.exists(p) and time.time() - os.path.getmtime(p) < days * 86400:
        return json.load(open(p, encoding="utf-8"))
    d = fn()
    if d: json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return d

def day(s): return s[:10] if s else None

def safe(c): return re.sub(r"[^A-Za-z0-9_-]", "_", c)

def main():
    if not sec.KEY: print("SEC_API_KEY not set: skip Thai funds"); return
    t0 = time.time()
    prof = cached("profiles.json", 7, lambda: [
        {k: p.get(k) for k in ("proj_id", "proj_abbr_name", "proj_name_th", "proj_name_en", "comp_name_th", "comp_name_en",
                                "policy_desc", "invest_country_flag", "proj_retail_type", "proj_term_flag", "cancel_date")}
        for p in sec.items("/v2/fund/general-info/profiles", fund_status="Registered")])
    pol = cached("policy.json", 7, lambda: [
        {"proj_id": p["proj_id"], "cls": p.get("fund_class_name"), "pol": p.get("dividend_policy")}
        for p in sec.items("/v2/fund/factsheet/dividend-policy", latest="true")])
    print("profiles", len(prof or []), "policies", len(pol or []), "calls", sec.CALLS)
    P = {p["proj_id"]: p for p in prof or []
         if p.get("proj_retail_type") == "R" and p.get("proj_term_flag") != "Y"
         and (not p.get("cancel_date") or p["cancel_date"] > str(TODAY))}
    want = {}
    for x in pol or []:
        if x["pol"] == "Y" and x["proj_id"] in P and not SKIP.search(x["cls"] or ""):
            want.setdefault(x["proj_id"], []).append(x["cls"])
    print("dividend-paying retail projects", len(want))

    # dividend history (weekly) -> qualified classes
    cand = []
    for pid, classes in want.items():
        h = cached(f"div_{pid}.json", 7, lambda pid=pid: sec.items("/v2/fund/daily-info/dividend-history", proj_id=pid) or [{"none": 1}])
        rows = [r for r in h if r.get("dividend_value")]
        for c in classes:
            rc = [r for r in rows if r.get("class_abbr_name") == c] or \
                 ([r for r in rows if r.get("class_abbr_name") in ("-", "", None, "main")] if c == "main" or len(classes) == 1 else [])
            if not rc and len(classes) == 1: rc = rows
            if not rc: continue
            dv = {}
            for r in rc:
                d = day(r.get("dividend_date") or r.get("book_close_date"))
                if d: dv[d] = dv.get(d, 0) + float(r["dividend_value"])
            ttm = sum(v for d, v in dv.items() if d > str(TODAY - dt.timedelta(days=365)))
            yrs = {d[:4] for d in dv if d > str(TODAY - dt.timedelta(days=5 * 365))}
            if ttm > 0 and len(yrs) >= 3: cand.append((pid, c, dv, ttm))
    print("qualified classes", len(cand), "calls", sec.CALLS, f"{time.time()-t0:.0f}s")

    STAT = {"filtered": 0, "unfiltered": 0}
    def nav(pid, c, start):
        """NAV series of one class. The class filter sometimes returns nothing, then filter the rows ourselves."""
        q = dict(proj_id=pid, start_nav_date=str(start), end_nav_date=str(TODAY))
        rows = sec.items("/v2/fund/daily-info/nav", fund_class_name=c, **q) if c != "main" else []
        if rows: STAT["filtered"] += 1
        else:
            rows = sec.items("/v2/fund/daily-info/nav", **q)
            labs = {r.get("fund_class_name") for r in rows}
            if c != "main": rows = [r for r in rows if r.get("fund_class_name") == c]
            elif len(labs) > 1: rows = [r for r in rows if r.get("fund_class_name") in ("-", "", None, "main")]
            if rows: STAT["unfiltered"] += 1
        return pd.Series({pd.Timestamp(r["nav_date"][:10]): float(r["last_val"]) for r in rows if r.get("last_val")}, dtype=float).sort_index()

    # quick pre-screen on the latest NAV, keep the TOP yielders in a sane range
    pre = []
    for pid, c, dv, ttm in cand:
        pk = os.path.join(CACHE, f"F_{safe(c)}.pkl")
        if os.path.exists(pk):
            last = pickle.load(open(pk, "rb"))["Close"].dropna()
            px = float(last.iloc[-1]) if len(last) else None
        else:
            s = nav(pid, c, TODAY - dt.timedelta(days=14)); px = float(s.iloc[-1]) if len(s) else None
        if px and 0.015 < ttm / px < 0.15: pre.append((ttm / px, pid, c, dv))
    pre.sort(reverse=True); pre = pre[:TOP]
    print("nav path", STAT, "| sample", [(round(y * 100, 1), c) for y, _, c, _ in pre[:8]])
    print("pre-screen kept", len(pre), "calls", sec.CALLS, f"{time.time()-t0:.0f}s")

    meta = []
    for y, pid, c, dv in pre:
        pk = os.path.join(CACHE, f"F_{safe(c)}.pkl")
        old = pickle.load(open(pk, "rb"))["Close"].dropna() if os.path.exists(pk) else pd.Series(dtype=float)
        start = (old.index[-1].date() + dt.timedelta(days=1)) if len(old) else TODAY - dt.timedelta(days=3 * 365 + 10)
        new = nav(pid, c, start) if start <= TODAY else pd.Series(dtype=float)
        close = pd.concat([old, new]); close = close[~close.index.duplicated(keep="last")].sort_index()
        close = close[close.index > pd.Timestamp(TODAY - dt.timedelta(days=3 * 365 + 10))]
        if len(close) < 200: continue
        df = pd.DataFrame({"Close": close, "Dividends": 0.0})
        for d, v in dv.items():                       # dividends dated on payment day; keep 5y even before NAV starts
            if d > str(TODAY): continue               # announced but not paid yet
            df.loc[pd.Timestamp(d), "Dividends"] = v
        df = df.sort_index(); df["Close"] = df["Close"].ffill()
        pickle.dump(df, open(pk, "wb"))
        extra = cached(f"meta_{pid}.json", 7, lambda pid=pid: {
            "risk": (sec.items("/v2/fund/factsheet/risk-spectrum", proj_id=pid, latest="true") or [{}])[0].get("risk_spectrum"),
            "fees": [{"cls": r.get("fund_class_name"), "t": r.get("fee_type_desc"), "v": r.get("actual_value")}
                     for r in sec.items("/v2/fund/factsheet/fees", proj_id=pid, latest="true")
                     if "Total" in (r.get("fee_type_desc") or "") or "Front" in (r.get("fee_type_desc") or "")]})
        def fee(kind):
            v = [r["v"] for r in extra.get("fees", []) if kind in (r["t"] or "") and r["cls"] in (c, "main")]
            return v[0] if v else None
        p = P[pid]
        meta.append(dict(tk=f"F_{safe(c)}", cls=c, proj=p["proj_abbr_name"], name_th=p["proj_name_th"],
                         amc=(p.get("comp_name_en") or "").replace(" ASSET MANAGEMENT", "").replace(" COMPANY LIMITED", "").replace(" PUBLIC", "").replace(" LIMITED", "").strip(),
                         policy=p.get("policy_desc"), foreign=p.get("invest_country_flag") != "3",
                         risk=extra.get("risk"), ter=fee("Total"), front=fee("Front")))
    json.dump(meta, open(os.path.join(CACHE, "funds_meta.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("nav path", STAT)
    print("funds written", len(meta), "API calls", sec.CALLS, f"{time.time()-t0:.0f}s")

if __name__ == "__main__":
    main()
