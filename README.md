# Research Desk

A small, honest tool for studying stocks. It does not predict prices and never touches real money.
Educational only, not financial advice.

## What it is
1. **Research notes**: use the `equity-research-desk` and `equity-analysis-reference` skills in Claude to produce a sourced, balanced analysis (bull, base and bear cases, counter-thesis, what would prove it wrong).
2. **A thesis template** (`templates/thesis.md`) so every idea is written down before any decision.
3. **A paper-trade scoreboard** (`desk.py`) that logs each idea and scores it against an index fund, so you find out whether your reasoning beats simply holding the index.

## Quick start (Python 3, nothing to install)
    python desk.py add      # log an idea with entry price, reason, and what proves you wrong
    python desk.py update   # later, enter today's prices
    python desk.py close    # finish an idea and write the lesson
    python desk.py list
    python desk.py score    # the honest scoreboard

## Live prices
`desk.py` fetches prices itself from **Yahoo Finance** (free, no API key), with **Stooq** as a back-up for plain US tickers. Quotes can be delayed about 15 minutes.

    python desk.py quote D05.SI     # look up one price (Singapore shares end in .SI)
    python desk.py refresh          # update every open idea with live prices

`add`, `update` and `close` also fetch the price and ask you to confirm it or type your own. If a fetch fails (offline, unknown ticker, or the service changed), you can always type the price by hand.

**Live US prices (optional, free):** make a free account at finnhub.io, copy your API key, then set it once:

    Windows (PowerShell):  setx FINNHUB_KEY "your_key"     (then reopen the terminal)
    Mac/Linux:             export FINNHUB_KEY="your_key"

With the key set, plain US tickers (AAPL, SPY) use live Finnhub quotes. Never put the key in the code or commit it. Singapore shares stay about 10 to 15 minutes delayed on every free source, because exchanges charge for real-time feeds.

Notes: Google Finance has no public API, so it is not used. The Yahoo endpoint is unofficial and may change or rate-limit without notice. Benchmarks: ES3.SI (STI ETF) for Singapore, SPY for the US.

## Rules
- Paper only. No broker connection.
- Log the idea **before** you know the result.
- Always compare with a benchmark (for example an STI or S&P 500 index fund).
- Fewer than 20 ideas tells you nothing. Aim for 30+.
