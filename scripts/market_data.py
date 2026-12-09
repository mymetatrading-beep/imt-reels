#!/usr/bin/env python3
"""Scarica dati di mercato gratuiti (chiusure giornaliere) e li salva in telegram/data/market.json.
Fonti: FRED (VIX, rendimenti USA), Stooq e Yahoo Finance (indici, oro, forex). Per ogni serie vale la prima fonte che risponde."""
import csv, io, json, sys, signal, urllib.request, urllib.parse, datetime

def _alarm(*a): raise TimeoutError('timeout 20s')
signal.signal(signal.SIGALRM, _alarm)

UA = {"User-Agent": "Mozilla/5.0 (IMT market data)"}
FRED = {"VIX": "VIXCLS", "US10Y": "DGS10", "US2Y": "DGS2", "SPREAD_10Y2Y": "T10Y2Y"}
STOOQ = {"DAX": "^dax", "NASDAQ100": "^ndx", "SP500": "^spx", "ORO": "xauusd", "EURUSD": "eurusd"}
YAHOO = {"DAX": "^GDAXI", "NASDAQ100": "^NDX", "SP500": "^GSPC", "ORO": "GC=F", "EURUSD": "EURUSD=X",
         "DXY": "DX-Y.NYB", "VIX": "^VIX", "US10Y": "^TNX", "US5Y": "^FVX", "US30Y": "^TYX", "US3M": "^IRX", "WTI": "CL=F", "BTCUSD": "BTC-USD"}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15) as r:
        return r.read().decode("utf-8", "replace")

def fred(sid):
    rows = list(csv.reader(io.StringIO(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"))))[1:]
    return [[d, float(v)] for d, v in rows if v not in (".", "")][-90:]

def stooq(sym):
    rows = list(csv.DictReader(io.StringIO(get(f"https://stooq.com/q/d/l/?s={urllib.parse.quote(sym)}&i=d"))))
    out = [[r["Date"], float(r["Close"])] for r in rows if r.get("Close")]
    if not out: raise ValueError("vuoto")
    return out[-90:]

def yahoo(sym):
    j = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=6mo&interval=1d"))
    r = j["chart"]["result"][0]
    return [[datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d"), round(c, 4)]
            for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c is not None][-90:]

import os
os.makedirs('telegram/data', exist_ok=True)
res, err = {}, {}
jobs = [(k, "Yahoo", yahoo, v) for k, v in YAHOO.items()] + [(k, "Stooq", stooq, v) for k, v in STOOQ.items()] \
     + [(k, "FRED", fred, v) for k, v in FRED.items()]
for k, src, fn, arg in jobs:
    if k in res: continue
    try:
        signal.alarm(20)
        data = fn(arg); signal.alarm(0); res[k] = {"source": src, "series": data}
        print("OK", k, src, data[-1], flush=True)
    except Exception as e:
        err[f"{k}/{src}"] = str(e)[:120]; signal.alarm(0); print("ERR", k, src, e, flush=True)
json.dump({"updated_utc": datetime.datetime.utcnow().isoformat(timespec="seconds"), "data": res, "errors": err},
          open("telegram/data/market.json", "w"), ensure_ascii=False)
sys.exit(0 if res else 1)
