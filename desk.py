#!/usr/bin/env python3
"""Research Desk: a paper-trade decision log and honest scoreboard.

Educational only, not financial advice. No broker connection, no real money.
Standard library only. Data lives in data/log.csv (open it in Excel if you like).

  python desk.py add        log a new idea (asks questions)
  python desk.py update     enter today's price for an open idea (and the benchmark)
  python desk.py close      close an idea at a final price
  python desk.py list       show all ideas
  python desk.py score      the honest scoreboard
  python desk.py quote T    look up a live price (e.g. quote D05.SI)
  python desk.py refresh    update every open idea with live prices

Prices come from Yahoo Finance (free, no key; usually ~15 min delayed), with Stooq as a
back-up for US tickers. For live US prices set a free FINNHUB_KEY (see README). If both fail, you can always
type a price by hand. Google Finance has no public API, so it is not used.
"""
import csv, json, os, sys, urllib.request, urllib.parse, datetime as dt, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "data", "log.csv")
FIELDS = ["id", "date", "ticker", "bench", "direction", "entry", "bench_entry", "thesis",
          "invalidation", "review_date", "confidence", "status",
          "last_price", "bench_last", "last_date", "exit", "bench_exit", "exit_date", "lesson"]


def load():
    if not os.path.exists(PATH):
        return []
    with open(PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(rows):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


def ask(q, default=None, cast=str):
    while True:
        s = input(q + (f" [{default}]" if default is not None else "") + ": ").strip()
        if not s and default is not None:
            return default
        if not s:
            print("  Please enter a value.")
            continue
        try:
            return cast(s)
        except ValueError:
            print("  That did not look right, try again.")


def pct(a, b):
    return (float(b) / float(a) - 1) * 100


def current(r):
    """Return (price, bench) for the latest known state."""
    if r["status"] == "closed":
        return float(r["exit"]), float(r["bench_exit"])
    if r["last_price"]:
        return float(r["last_price"]), float(r["bench_last"] or r["bench_entry"])
    return float(r["entry"]), float(r["bench_entry"])


def result(r):
    p, b = current(r)
    stock = pct(r["entry"], p)
    bench = pct(r["bench_entry"], b)
    if r["direction"] == "down":
        stock = -stock
    return stock, bench


# ---------- live prices ----------
UA = {"User-Agent": "Mozilla/5.0 (research-desk; educational)"}
DEFAULT_BENCH = "ES3.SI"   # STI ETF. Use SPY for the US market. Change it here or at the prompt.


def _get(url, timeout=10):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def parse_yahoo(text):
    """Return (price, currency, as_of) from a Yahoo chart JSON response, or raise ValueError."""
    d = json.loads(text)
    res = (d.get("chart") or {}).get("result")
    if not res:
        raise ValueError("no result")
    m = res[0]["meta"]
    p = m.get("regularMarketPrice")
    if p is None:
        raise ValueError("no price")
    t = m.get("regularMarketTime")
    when = dt.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M") if t else "unknown time"
    return float(p), m.get("currency", "?"), when


def parse_stooq(text):
    """Return (price, 'USD', date) from Stooq CSV (Symbol,Date,Time,Close), or raise ValueError."""
    rows = list(csv.reader(text.strip().splitlines()))
    if len(rows) < 2 or rows[1][-1] in ("N/D", ""):
        raise ValueError("no data")
    return float(rows[1][3]), "USD", rows[1][1]


def parse_finnhub(text):
    """Return (price, 'USD', as_of) from a Finnhub /quote response, or raise ValueError."""
    d = json.loads(text)
    if not d.get("c") or not d.get("t"):
        raise ValueError("no price")
    return float(d["c"]), "USD", dt.datetime.fromtimestamp(d["t"]).strftime("%Y-%m-%d %H:%M:%S")


def quote(ticker):
    """Try Finnhub (US, live, needs FINNHUB_KEY), then Yahoo, then Stooq.
    Returns (price, currency, as_of, source) or None."""
    t = ticker.strip().upper()
    key = os.environ.get("FINNHUB_KEY", "").strip()
    if key and "." not in t:
        try:
            p, c, w = parse_finnhub(_get("https://finnhub.io/api/v1/quote?symbol=" + urllib.parse.quote(t) + "&token=" + key))
            return p, c, w, "Finnhub (live US)"
        except Exception:
            pass
    try:
        url = "https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(t) + "?interval=1d&range=5d"
        p, c, w = parse_yahoo(_get(url))
        return p, c, w, "Yahoo Finance"
    except Exception:
        pass
    if "." not in t:  # plain US tickers only
        try:
            url = "https://stooq.com/q/l/?s=" + t.lower() + ".us&f=sd2t2c&h&e=csv"
            p, c, w = parse_stooq(_get(url))
            return p, c, w, "Stooq"
        except Exception:
            pass
    return None


def price_for(ticker, label="Price now"):
    """Fetch a live price, show it, let the user accept or type their own."""
    q = quote(ticker)
    if q:
        p, c, w, src = q
        print(f"  {ticker}: {p:.4g} {c}  (as of {w}, {src}; may be delayed)")
        ans = input("  Press Enter to use it, or type your own price: ").strip()
        if not ans:
            return p
        try:
            return float(ans)
        except ValueError:
            print("  Not a number, using the fetched price.")
            return p
    print(f"  Could not fetch a live price for {ticker} (offline, blocked, or unknown ticker).")
    return ask(f"{label} (type it in)", cast=float)


def cmd_add():
    rows = load()
    print("\nLog a new idea. Be specific: this is what you will be judged against.\n")
    t = ask("Ticker (e.g. D05.SI or AAPL)").upper()
    d = ask("Direction you expect, up or down", "up")
    e = price_for(t)
    bt = ask("Benchmark ticker (ES3.SI for Singapore, SPY for US)", DEFAULT_BENCH).upper()
    bn = price_for(bt, "Benchmark price")
    th = ask("Why? One or two sentences")
    inv = ask("What would prove you wrong?")
    rv = ask("Review date (YYYY-MM-DD)", str(dt.date.today() + dt.timedelta(days=90)))
    c = ask("Confidence 1 to 5", "3", int)
    rows.append(dict(id=str(len(rows) + 1), date=str(dt.date.today()), ticker=t, bench=bt, direction=d,
                     entry=e, bench_entry=bn, thesis=th, invalidation=inv, review_date=rv,
                     confidence=c, status="open"))
    save(rows)
    print(f"\nLogged idea #{len(rows)}. Come back on {rv} and run: python desk.py update")


def pick(rows, status):
    cand = [r for r in rows if r["status"] == status]
    if not cand:
        print(f"No {status} ideas.")
        return None
    for r in cand:
        print(f"  #{r['id']}  {r['ticker']}  ({r['direction']})  since {r['date']}")
    i = ask("Idea number", cast=int)
    for r in cand:
        if int(r["id"]) == i:
            return r
    print("Not found.")


def cmd_update():
    rows = load()
    r = pick(rows, "open")
    if not r:
        return
    r["last_price"] = price_for(r["ticker"])
    r["bench_last"] = price_for(r.get("bench") or DEFAULT_BENCH, "Benchmark price")
    r["last_date"] = str(dt.date.today())
    save(rows)
    s, b = result(r)
    print(f"\n#{r['id']} {r['ticker']}: {s:+.1f}% vs benchmark {b:+.1f}%  (difference {s - b:+.1f} points)")
    if r["review_date"] <= str(dt.date.today()):
        print("Review date reached. Check your 'what would prove me wrong' line honestly, then run close if it applies.")


def cmd_close():
    rows = load()
    r = pick(rows, "open")
    if not r:
        return
    r["exit"] = price_for(r["ticker"], "Final price")
    r["bench_exit"] = price_for(r.get("bench") or DEFAULT_BENCH, "Benchmark price")
    r["exit_date"] = str(dt.date.today())
    r["lesson"] = ask("What did you learn? Was it good reasoning or luck?")
    r["status"] = "closed"
    save(rows)
    s, b = result(r)
    print(f"\nClosed #{r['id']}: {s:+.1f}% vs benchmark {b:+.1f}%.")


def cmd_list():
    for r in load():
        s, b = result(r)
        print(f"#{r['id']:>2} {r['status']:<6} {r['ticker']:<8} {r['direction']:<4} {r['date']}  {s:+7.1f}% (bench {b:+.1f}%)  conf {r['confidence']}  {r['thesis'][:50]}")


def cmd_score():
    rows = load()
    done = [r for r in rows if r["status"] == "closed" or r["last_price"]]
    if not done:
        print("Nothing to score yet. Log an idea, then update it with real prices.")
        return
    res = [result(r) for r in done]
    wins = sum(1 for s, _ in res if s > 0)
    beat = sum(1 for s, b in res if s > b)
    ex = [s - b for s, b in res]
    n = len(res)
    print(f"\nScoreboard ({n} idea{'s' if n != 1 else ''}, paper only)\n")
    print(f"  Went the way you expected : {wins}/{n}  ({wins / n * 100:.0f}%)")
    print(f"  Beat the benchmark        : {beat}/{n}  ({beat / n * 100:.0f}%)")
    print(f"  Average vs benchmark      : {st.mean(ex):+.1f} points")
    print(f"  Best / worst vs benchmark : {max(ex):+.1f} / {min(ex):+.1f} points")
    hi = [s - b for (s, b), r in zip(res, done) if int(r["confidence"]) >= 4]
    lo = [s - b for (s, b), r in zip(res, done) if int(r["confidence"]) <= 2]
    if hi and lo:
        print(f"  High-confidence avg {st.mean(hi):+.1f} vs low-confidence {st.mean(lo):+.1f}  (does confidence mean anything?)")
    print()
    if n < 20:
        print(f"  Honest note: {n} ideas is far too few to tell skill from luck. Aim for 30+ over a year or more.")
    elif st.mean(ex) <= 0:
        print("  Honest note: you are not beating the benchmark. An index fund may be the better choice. That is a useful finding.")
    else:
        print("  Honest note: ahead of the benchmark so far. Check whether a few lucky ideas explain it before trusting it.")


def cmd_quote():
    if len(sys.argv) < 3:
        print("Usage: python desk.py quote TICKER   e.g. D05.SI or AAPL")
        return
    t = sys.argv[2].upper()
    q = quote(t)
    if not q:
        print(f"Could not fetch {t}. Check the ticker (Singapore shares end in .SI) and your connection.")
        return
    p, c, w, src = q
    print(f"{t}: {p:.4g} {c}  (as of {w}, {src}; may be delayed ~15 min)")


def cmd_refresh():
    rows = load()
    op = [r for r in rows if r["status"] == "open"]
    if not op:
        print("No open ideas.")
        return
    for r in op:
        q, b = quote(r["ticker"]), quote(r.get("bench") or DEFAULT_BENCH)
        if not q or not b:
            print(f"#{r['id']} {r['ticker']}: could not fetch live prices, skipped (use update to type them).")
            continue
        r["last_price"], r["bench_last"], r["last_date"] = q[0], b[0], str(dt.date.today())
        s, bm = result(r)
        print(f"#{r['id']} {r['ticker']}: {s:+.1f}% vs benchmark {bm:+.1f}%  (as of {q[2]})")
    save(rows)


CMDS = {"quote": cmd_quote, "refresh": cmd_refresh, "add": cmd_add, "update": cmd_update, "close": cmd_close, "list": cmd_list, "score": cmd_score}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS:
        print(__doc__)
        sys.exit(1)
    CMDS[sys.argv[1]]()
