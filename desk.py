#!/usr/bin/env python3
"""Research Desk: a paper-trade decision log and honest scoreboard.

Educational only, not financial advice. No broker connection, no real money.
Standard library only. Data lives in data/log.csv (open it in Excel if you like).

  python desk.py add        log a new idea (asks questions)
  python desk.py update     enter today's price for an open idea (and the benchmark)
  python desk.py close      close an idea at a final price
  python desk.py list       show all ideas
  python desk.py score      the honest scoreboard
"""
import csv, os, sys, datetime as dt, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "data", "log.csv")
FIELDS = ["id", "date", "ticker", "direction", "entry", "bench_entry", "thesis",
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


def cmd_add():
    rows = load()
    print("\nLog a new idea. Be specific: this is what you will be judged against.\n")
    t = ask("Ticker (e.g. D05.SI or AAPL)").upper()
    d = ask("Direction you expect, up or down", "up")
    e = ask("Price now", cast=float)
    bn = ask("Benchmark price now (e.g. an index fund such as ES3.SI or SPY)", cast=float)
    th = ask("Why? One or two sentences")
    inv = ask("What would prove you wrong?")
    rv = ask("Review date (YYYY-MM-DD)", str(dt.date.today() + dt.timedelta(days=90)))
    c = ask("Confidence 1 to 5", "3", int)
    rows.append(dict(id=str(len(rows) + 1), date=str(dt.date.today()), ticker=t, direction=d,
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
    r["last_price"] = ask("Price now", cast=float)
    r["bench_last"] = ask("Benchmark price now", cast=float)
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
    r["exit"] = ask("Final price", cast=float)
    r["bench_exit"] = ask("Benchmark price now", cast=float)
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


CMDS = {"add": cmd_add, "update": cmd_update, "close": cmd_close, "list": cmd_list, "score": cmd_score}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in CMDS:
        print(__doc__)
        sys.exit(1)
    CMDS[sys.argv[1]]()
