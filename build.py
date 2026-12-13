# Build data.json for Income Radar from cache/: dividend income screen + rule-based signals with honest stats
import os, json, pickle, math, datetime as dt
import numpy as np, pandas as pd
from universe import INCOME, SIGNALS

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
TAX = {"TH": 0.10, "US": 0.15, "TF": 0.10}          # approx. withholding tax on dividends for a Thai investor
CUR = {"TH": "THB", "US": "USD", "TF": "THB"}

def load(tk):
    p = os.path.join(CACHE, tk.replace("^", "_") + ".pkl")
    return pickle.load(open(p, "rb")) if os.path.exists(p) else None

def f(x, d=2):
    return None if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else round(float(x), d)

# ---------------------------------------------------------------- income
def income_row(tk, name, mkt, typ, usdthb):
    h = load(tk)
    if h is None or len(h) < 260: return None
    c = h["Close"].dropna(); px = c.iloc[-1]; today = c.index[-1]
    dv = h["Dividends"]; dv = dv[dv > 0]
    ttm = dv[dv.index > today - pd.Timedelta(days=365)].sum()
    yld = ttm / px if px > 0 else 0
    yrs = {}
    for d, v in dv.items(): yrs[d.year] = yrs.get(d.year, 0) + v
    last = today.year - 1
    # span = full years we can judge (SEC fund history only goes back ~2 years)
    span = 5 if mkt != "TF" else max(1, min(5, last - min(yrs) + 1)) if yrs else 1
    full = [yrs.get(y, 0) for y in range(last - span + 1, last + 1)]
    paid = sum(v > 0 for v in full)
    cagr = None
    if span > 1 and full[0] > 0 and full[-1] > 0: cagr = (full[-1] / full[0]) ** (1 / (span - 1)) - 1
    cuts = sum(1 for a, b in zip(full, full[1:]) if a > 0 and b < a * 0.8)
    months = sorted({d.month for d in dv.index if d > today - pd.Timedelta(days=730)})
    bym = [0.0] * 12
    for d, v in dv[dv.index > today - pd.Timedelta(days=365)].items(): bym[d.month - 1] += float(v)
    sma200 = c.rolling(200).mean().iloc[-1]
    r1y = px / c[c.index <= today - pd.Timedelta(days=365)].iloc[-1] - 1 if (c.index <= today - pd.Timedelta(days=365)).any() else None
    c3 = c[c.index > today - pd.Timedelta(days=3 * 365)]
    mdd = float((c3 / c3.cummax() - 1).min())
    vol = float(np.log(c).diff().tail(252).std() * math.sqrt(252))
    net_y = yld * (1 - TAX[mkt])
    fx = usdthb if mkt == "US" else 1.0
    cap_per_1000 = 12000 / net_y if net_y > 0.005 else None     # THB capital for 1,000 THB / month after tax
    # score 0-100: yield (to 8%), consistency, growth, low cuts, trend, drawdown
    s = 0
    s += min(net_y, 0.08) / 0.08 * 35
    s += paid / span * 20 * (0.8 if span < 5 else 1)   # shorter history = less proof
    s += (10 if cagr is not None and cagr > 0 else 5 if cagr is not None and cagr > -0.03 else 0)
    s += max(0, 10 - cuts * 5)
    s += 10 if px > sma200 else 3
    s += max(0, 15 + mdd * 30)
    notes = []
    if yld > 0.12: notes.append("ปันผลสูงผิดปกติ อาจมาจากราคาที่ร่วงแรงหรือปันผลพิเศษ ตรวจสอบก่อน")
    if cuts: notes.append(f"เคยลดปันผลเกิน 20% จำนวน {cuts} ครั้งใน 5 ปี")
    if px < sma200: notes.append("ราคาอยู่ใต้ค่าเฉลี่ย 200 วัน (แนวโน้มขาลง)")
    if mdd < -0.4: notes.append(f"เคยลงจากจุดสูงสุด {mdd*100:.0f}% ใน 3 ปี")
    if len(months) >= 10: notes.append("จ่ายปันผลทุกเดือน")
    return dict(tk=tk, name=name, mkt=mkt, type=typ, cur=CUR[mkt], px=f(px), yld=f(yld * 100), net_yld=f(net_y * 100),
                paid5=paid, span=span, cagr=f(cagr * 100 if cagr is not None else None, 1), cuts=cuts, months=months,
                r1y=f(r1y * 100 if r1y is not None else None, 1), mdd=f(mdd * 100, 1), vol=f(vol * 100, 1),
                above200=bool(px > sma200), cap1000=f(cap_per_1000, 0), bym=[round(v, 4) for v in bym], score=f(s, 0), notes=notes,
                asof=str(today.date()))

# ---------------------------------------------------------------- indicators
def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

def atr(h, n=14):
    tr = pd.concat([h.High - h.Low, (h.High - h.Close.shift()).abs(), (h.Low - h.Close.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()

def adx(h, n=14):
    up = h.High.diff(); dn = -h.Low.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0); ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    a = atr(h, n)
    pdi = 100 * pd.Series(pdm, h.index).ewm(alpha=1 / n, adjust=False).mean() / a
    ndi = 100 * pd.Series(ndm, h.index).ewm(alpha=1 / n, adjust=False).mean() / a
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan)
    return dx.ewm(alpha=1 / n, adjust=False).mean()

def prep(h):
    h = h[["Open", "High", "Low", "Close"]].dropna().copy()
    h = h[h.High > 0]
    c = h.Close
    h["sma5"] = c.rolling(5).mean(); h["sma20"] = c.rolling(20).mean(); h["sma50"] = c.rolling(50).mean(); h["sma200"] = c.rolling(200).mean()
    h["rsi2"] = rsi(c, 2); h["rsi14"] = rsi(c, 14); h["atr"] = atr(h); h["adx"] = adx(h)
    h["hi55"] = h.High.rolling(55).max().shift(); h["lo20"] = h.Low.rolling(20).min().shift()
    h["lo55"] = h.Low.rolling(55).min().shift(); h["hi20"] = h.High.rolling(20).max().shift()
    sd = c.rolling(20).std(); h["bbl"] = h.sma20 - 2 * sd; h["bbu"] = h.sma20 + 2 * sd
    up = (c > h.sma200) & (h.sma50 > h.sma200); dn = (c < h.sma200) & (h.sma50 < h.sma200)
    h["regime"] = np.where(h.adx < 18, "range", np.where(up, "up", np.where(dn, "down", "mixed")))
    return h.dropna()

REG_TH = {"up": "ขาขึ้น", "down": "ขาลง", "range": "ไซด์เวย์", "mixed": "ไม่ชัดเจน"}

# strategies: entry(row) -> bool, exit(row, entry_px, bars) -> bool, stop distance in ATR, direction
STRATS = {
    "pullback_long": dict(name="ย่อตัวในขาขึ้น (ซื้อ)", side=1, stopk=2.5, maxbars=10,
        entry=lambda r: r.regime == "up" and r.rsi2 < 10,
        exit=lambda r: r.Close > r.sma5,
        why=lambda r: [f"แนวโน้มหลักขาขึ้น: ราคาเหนือเส้น 200 วัน และเส้น 50 วันเหนือเส้น 200 วัน", f"ย่อตัวแรงระยะสั้น RSI(2) = {r.rsi2:.0f} (ต่ำกว่า 10)", "ขายเมื่อปิดเหนือเส้น 5 วัน หรือครบ 10 วัน"]),
    "pullback_short": dict(name="เด้งในขาลง (ขาย)", side=-1, stopk=2.5, maxbars=10,
        entry=lambda r: r.regime == "down" and r.rsi2 > 90,
        exit=lambda r: r.Close < r.sma5,
        why=lambda r: [f"แนวโน้มหลักขาลง: ราคาใต้เส้น 200 วัน และเส้น 50 วันใต้เส้น 200 วัน", f"เด้งขึ้นแรงระยะสั้น RSI(2) = {r.rsi2:.0f} (สูงกว่า 90)", "ปิดเมื่อปิดใต้เส้น 5 วัน หรือครบ 10 วัน"]),
    "breakout_long": dict(name="ทะลุจุดสูงสุด 55 วัน (ซื้อ)", side=1, stopk=3.0, maxbars=60,
        entry=lambda r: r.Close > r.hi55 and r.Close > r.sma200,
        exit=lambda r: r.Close < r.lo20,
        why=lambda r: [f"ราคาปิดทะลุจุดสูงสุด 55 วัน ({r.hi55:.4g})", "ราคาอยู่เหนือเส้น 200 วัน", "ถือตามเทรนด์ ขายเมื่อหลุดจุดต่ำสุด 20 วัน"]),
    "range_long": dict(name="เด้งจากขอบล่างกรอบ (ซื้อ)", side=1, stopk=2.0, maxbars=10,
        entry=lambda r: r.regime == "range" and r.Close < r.bbl,
        exit=lambda r: r.Close > r.sma20,
        why=lambda r: [f"ตลาดไซด์เวย์: ADX = {r.adx:.0f} (ต่ำกว่า 18)", "ราคาหลุดขอบล่าง Bollinger Band (ถูกกว่าปกติ)", "ขายเมื่อกลับถึงเส้นกลาง 20 วัน"]),
}
SHORTABLE = {"ค่าเงิน", "สินค้าโภคภัณฑ์", "คริปโต", "ดัชนี"}
COST = {"ค่าเงิน": 0.0003, "สินค้าโภคภัณฑ์": 0.0006, "คริปโต": 0.002, "ดัชนี": 0.0005, "หุ้นไทย": 0.0035, "หุ้น US": 0.001}

def backtest(h, s, cost):
    trades = []; pos = None
    rows = h.itertuples()
    for r in rows:
        if pos:
            pos["bars"] += 1
            stop_hit = (r.Low <= pos["stop"]) if s["side"] > 0 else (r.High >= pos["stop"])
            if stop_hit or s["exit"](r) or pos["bars"] >= s["maxbars"]:
                xp = pos["stop"] if stop_hit else r.Close
                ret = s["side"] * (xp / pos["px"] - 1) - cost
                trades.append(dict(t0=pos["t"], t1=r.Index, ret=ret, r=ret / pos["risk"]))
                pos = None
            continue
        if s["entry"](r):
            stop = r.Close - s["side"] * s["stopk"] * r.atr
            pos = dict(t=r.Index, px=r.Close, stop=stop, bars=0, risk=s["stopk"] * r.atr / r.Close)
    return trades, pos

def stats(tr):
    if not tr: return dict(n=0)
    r = np.array([t["ret"] for t in tr]); gp = r[r > 0].sum(); gl = -r[r < 0].sum()
    eq = np.cumprod(1 + r); mdd = float((eq / np.maximum.accumulate(eq) - 1).min())
    return dict(n=len(r), win=f(100 * (r > 0).mean(), 0), pf=f(gp / gl if gl > 0 else 9.99, 2), avg=f(100 * r.mean(), 2),
                tot=f(100 * (eq[-1] - 1), 1), mdd=f(100 * mdd, 1))

def signal_rows():
    out_sig, out_tab, out_near = [], [], []
    for tk, name, grp in SIGNALS:
        h = load(tk)
        if h is None or len(h) < 400: continue
        h = prep(h)
        if len(h) < 300: continue
        last = h.iloc[-1]; today = h.index[-1]
        split = today - pd.Timedelta(days=730)
        for key, s in STRATS.items():
            if s["side"] < 0 and grp not in SHORTABLE: continue
            tr, openpos = backtest(h, s, COST.get(grp, 0.001))
            old = [t for t in tr if t["t1"] <= split]; rec = [t for t in tr if t["t1"] > split]
            sa, so, sr = stats(tr), stats(old), stats(rec)
            # adaptive gate: needs an edge over the whole history AND in the last 2 years
            active = sa.get("n", 0) >= 15 and (sa.get("pf") or 0) >= 1.15 and sr.get("n", 0) >= 4 and (sr.get("pf") or 0) >= 1.0
            status = "ใช้ได้" if active else ("หยุดใช้: 2 ปีล่าสุดแย่ลง" if (sa.get("pf") or 0) >= 1.15 else "ไม่มี edge")
            out_tab.append(dict(tk=tk, name=name, grp=grp, strat=key, sname=s["name"], all=sa, old=so, rec=sr, active=active, status=status))
            row = last
            fresh = s["entry"](row)
            if active and not fresh and not openpos:
                near = None
                if key == "pullback_long" and row.regime == "up" and row.rsi2 < 30: near = f"ขาขึ้น และ RSI(2) = {row.rsi2:.0f} ใกล้ 10"
                if key == "pullback_short" and row.regime == "down" and row.rsi2 > 70: near = f"ขาลง และ RSI(2) = {row.rsi2:.0f} ใกล้ 90"
                if key == "breakout_long" and row.Close > row.sma200 and row.Close > row.hi55 * 0.98: near = f"ห่างจุดสูงสุด 55 วันไม่ถึง 2%"
                if key == "range_long" and row.regime == "range" and row.Close < row.bbl + 0.25 * (row.sma20 - row.bbl): near = "ไซด์เวย์ และราคาใกล้ขอบล่าง"
                if near: out_near.append(dict(tk=tk, name=name, grp=grp, sname=s["name"], why=near, hist=sa, last=f(row.Close, 5)))
            if (fresh or openpos) and active:
                px = row.Close; stop = px - s["side"] * s["stopk"] * row.atr
                if openpos and not fresh:
                    px = openpos["px"]; stop = openpos["stop"]
                out_sig.append(dict(tk=tk, name=name, grp=grp, strat=key, sname=s["name"], side="ซื้อ" if s["side"] > 0 else "ขาย",
                                    state="ใหม่วันนี้" if fresh else f"ถืออยู่ (เข้า {openpos['t'].date()})",
                                    px=f(px, 5), stop=f(stop, 5), last=f(row.Close, 5), regime=REG_TH[row.regime],
                                    why=s["why"](row), hist=sa, recent=sr, asof=str(today.date())))
    return out_sig, out_tab, out_near

def regimes():
    out = []
    for tk, name, grp in SIGNALS:
        h = load(tk)
        if h is None or len(h) < 400: continue
        h = prep(h)
        if not len(h): continue
        r = h.iloc[-1]; c = h.Close
        out.append(dict(tk=tk, name=name, grp=grp, regime=REG_TH[r.regime], adx=f(r.adx, 0), rsi=f(r.rsi14, 0),
                        ch1m=f(100 * (c.iloc[-1] / c.iloc[-22] - 1), 1), ch1y=f(100 * (c.iloc[-1] / c.iloc[-253] - 1), 1) if len(c) > 253 else None,
                        last=f(r.Close, 5), asof=str(h.index[-1].date())))
    return out

RISK_TH = {"RS1": "ต่ำ", "RS2": "ปานกลางค่อนข้างต่ำ", "RS3": "ปานกลางค่อนข้างต่ำ", "RS4": "ปานกลางค่อนข้างสูง",
           "RS5": "ปานกลางค่อนข้างสูง", "RS6": "สูง", "RS7": "สูง", "RS8": "สูงมาก", "RS81": "สูงมาก"}

def fund_rows(usdthb):
    """Thai mutual funds from thaifunds.py (SEC API). Same scoring as stocks; NAV plays the role of price."""
    p = os.path.join(CACHE, "funds_meta.json")
    if not os.path.exists(p): return []
    out = []
    for m in json.load(open(p, encoding="utf-8")):
        r = income_row(m["tk"], m["cls"], "TF", "กองทุน" + (m.get("policy") or ""), usdthb)
        if not r: continue
        r.update(fund=m["name_th"], amc=m["amc"], risk=m.get("risk"), ter=m.get("ter"), front=m.get("front"))
        if m.get("risk"): r["notes"].insert(0, f"ความเสี่ยงระดับ {m['risk'][2:].replace('81', '8+')} ({RISK_TH.get(m['risk'], '')})")
        if m.get("ter") is not None: r["notes"].append(f"ค่าใช้จ่ายรวม {m['ter']}%/ปี (หักจาก NAV แล้ว)")
        if m.get("front"): r["notes"].append(f"ค่าธรรมเนียมซื้อ {m['front']}%")
        out.append(r)
    print("thai funds", len(out))
    return out

def main():
    fxh = load("USDTHB=X"); usdthb = float(fxh.Close.dropna().iloc[-1]) if fxh is not None else 33.0
    inc = [x for x in (income_row(*row, usdthb) for row in INCOME) if x]
    inc += fund_rows(usdthb)
    inc.sort(key=lambda x: -(x["score"] or 0))
    sig, tab, near = signal_rows()
    data = dict(built=dt.datetime.now().strftime("%Y-%m-%d %H:%M"), usdthb=f(usdthb, 2), income=inc, signals=sig, near=near, strategies=tab, regimes=regimes())
    js = json.dumps(data, ensure_ascii=False)
    open(os.path.join(HERE, "data.json"), "w", encoding="utf-8").write(js)
    tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    os.makedirs(os.path.join(HERE, "site"), exist_ok=True)
    open(os.path.join(HERE, "site", "index.html"), "w", encoding="utf-8").write(tpl.replace("/*DATA*/null", js))
    act = sum(t["active"] for t in tab)
    print(f"near {len(near)}  income {len(inc)}  signals {len(sig)}  strategy/instrument pairs {len(tab)} active {act}")

if __name__ == "__main__":
    main()
