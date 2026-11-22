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

Prices are typed in by hand from any free source (SGX, Google Finance, Yahoo Finance), so there is no API key and no cost.

## Rules
- Paper only. No broker connection.
- Log the idea **before** you know the result.
- Always compare with a benchmark (for example an STI or S&P 500 index fund).
- Fewer than 20 ideas tells you nothing. Aim for 30+.
