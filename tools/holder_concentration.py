#!/usr/bin/env python3
"""Token holder concentration calculator (educational).

Pure Python standard library. Makes no network calls. You supply a list of
holder balances (exported from any block explorer, an indexer, or your own
RPC queries) and it reports how concentrated the supply is.

Metrics
-------
* Top-N share   = sum of the N largest balances / total supply counted
* Gini          = 0 means perfectly equal, values near 1 mean one wallet holds
                  nearly everything
* HHI           = sum of squared shares (0 to 1). Above about 0.25 is usually
                  treated as highly concentrated
* Nakamoto 50   = smallest number of holders that together control more than
                  50 percent of the counted supply

Tip: exclude burn addresses, liquidity pool contracts, and known exchange or
bridge wallets with --exclude before reading the numbers, otherwise a single
LP or burn wallet can dominate every metric.

Informational and educational only, see
https://getcryptosimplified.com/disclaimer

Input format
------------
One holder per line, either "address,balance" (CSV) or just "balance".
A header line and blank lines are skipped. A JSON list of numbers or of
{"address": ..., "balance": ...} objects also works.

Usage
-----
  python3 holder_concentration.py holders.csv
  python3 holder_concentration.py holders.csv --top 5 10 50 --exclude 0xdead...
  cat holders.json | python3 holder_concentration.py -
  python3 holder_concentration.py selftest
"""

import argparse
import json
import math
import sys


def parse_holders(text):
    """Return a list of (address, balance) tuples from CSV or JSON text."""
    text = text.strip()
    if not text:
        return []
    if text[0] in "[{":
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("holders", [])
        out = []
        for i, item in enumerate(data):
            if isinstance(item, dict):
                out.append((str(item.get("address", "#%d" % i)), float(item["balance"])))
            else:
                out.append(("#%d" % i, float(item)))
        return out
    out = []
    for i, line in enumerate(text.splitlines()):
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(",")]
        try:
            bal = float(parts[-1])
        except ValueError:
            continue  # header or malformed row
        addr = parts[0] if len(parts) > 1 else "#%d" % i
        out.append((addr, bal))
    return out


def clean(balances):
    vals = [b for b in balances if math.isfinite(b) and b > 0]
    if not vals:
        raise ValueError("no positive balances to analyze")
    return sorted(vals, reverse=True)


def top_n_share(balances, n):
    vals = clean(balances)
    return sum(vals[:n]) / sum(vals)


def gini(balances):
    vals = sorted(clean(balances))
    n = len(vals)
    total = sum(vals)
    weighted = sum((i + 1) * v for i, v in enumerate(vals))
    return (2.0 * weighted) / (n * total) - (n + 1.0) / n


def hhi(balances):
    vals = clean(balances)
    total = sum(vals)
    return sum((v / total) ** 2 for v in vals)


def nakamoto(balances, threshold=0.5):
    vals = clean(balances)
    total = sum(vals)
    running = 0.0
    for i, v in enumerate(vals):
        running += v
        if running / total > threshold:
            return i + 1
    return len(vals)


def report(holders, tops=(1, 5, 10, 20), exclude=()):
    ex = {e.lower() for e in exclude}
    kept = [b for a, b in holders if a.lower() not in ex]
    vals = clean(kept)
    return {
        "holders_counted": len(vals),
        "holders_excluded": len(holders) - len(kept),
        "total_counted": sum(vals),
        "top_shares": {str(n): top_n_share(vals, n) for n in tops},
        "gini": gini(vals),
        "hhi": hhi(vals),
        "nakamoto_50": nakamoto(vals),
    }


def selftest():
    eq = [10.0] * 10
    assert abs(gini(eq)) < 1e-12
    assert abs(hhi(eq) - 0.1) < 1e-12
    assert nakamoto(eq) == 6
    assert abs(top_n_share(eq, 3) - 0.3) < 1e-12
    whale = [1000.0] + [1.0] * 99
    assert gini(whale) > 0.85
    assert nakamoto(whale) == 1
    assert top_n_share(whale, 1) > 0.9
    two = [3.0, 1.0]
    assert abs(gini(two) - 0.25) < 1e-12
    assert abs(hhi(two) - 0.625) < 1e-12
    csv = "address,balance\n0xaaa,50\n0xbbb,30\n0xdead,900\n\n0xccc,20\n"
    h = parse_holders(csv)
    assert len(h) == 4
    r = report(h, tops=(1,), exclude=["0xDEAD"])
    assert r["holders_excluded"] == 1 and r["holders_counted"] == 3
    assert abs(r["top_shares"]["1"] - 0.5) < 1e-12
    js = parse_holders('[{"address": "a", "balance": 2}, {"address": "b", "balance": 2}]')
    assert abs(gini([b for _, b in js])) < 1e-12
    assert parse_holders("[1, 2, 3]")[2][1] == 3.0
    try:
        clean([0, -1, float("nan")])
        raise AssertionError("expected ValueError")
    except ValueError:
        pass
    print("selftest ok")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["selftest"]:
        return selftest()
    p = argparse.ArgumentParser(description="Token holder concentration calculator (offline).")
    p.add_argument("path", help="CSV or JSON file of holder balances, or - for stdin")
    p.add_argument("--top", type=int, nargs="+", default=[1, 5, 10, 20], help="top-N cutoffs")
    p.add_argument("--exclude", nargs="*", default=[], help="addresses to ignore (burn, LP, CEX)")
    p.add_argument("--json", action="store_true", help="print JSON instead of text")
    a = p.parse_args(argv)
    if any(n <= 0 for n in a.top):
        p.error("--top values must be positive integers")
    text = sys.stdin.read() if a.path == "-" else open(a.path, encoding="utf-8").read()
    try:
        r = report(parse_holders(text), tuple(a.top), a.exclude)
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(r, indent=2))
        return 0
    print("Holders counted : %d (excluded %d)" % (r["holders_counted"], r["holders_excluded"]))
    for n, s in r["top_shares"].items():
        print("Top %-4s share  : %.2f%%" % (n, s * 100))
    print("Gini            : %.4f" % r["gini"])
    print("HHI             : %.4f" % r["hhi"])
    print("Nakamoto 50     : %d" % r["nakamoto_50"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
