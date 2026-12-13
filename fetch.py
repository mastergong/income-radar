# Download daily prices + dividends for every instrument into cache/ (yfinance, free data)
import os, sys, time, pickle
import yfinance as yf
from universe import INCOME, SIGNALS

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
os.makedirs(CACHE, exist_ok=True)

def fetch(ticker, period="12y"):
    for attempt in range(3):
        try:
            t = yf.Ticker(ticker)
            h = t.history(period=period, auto_adjust=False, actions=True)
            if len(h):
                h.index = h.index.tz_localize(None)
                return h
        except Exception as e:
            print("  retry", ticker, e)
        time.sleep(2 + attempt * 3)
    return None

def main():
    tickers = sorted({t for t, *_ in INCOME} | {t for t, *_ in SIGNALS} | {"USDTHB=X"})
    ok = 0
    for tk in tickers:
        h = fetch(tk)
        if h is None:
            print("FAIL", tk); continue
        pickle.dump(h, open(os.path.join(CACHE, tk.replace("^", "_") + ".pkl"), "wb"))
        ok += 1
        print(f"{tk:12s} {len(h):5d} rows  {h.index[0].date()} -> {h.index[-1].date()}")
    print("fetched", ok, "/", len(tickers))

if __name__ == "__main__":
    main()
