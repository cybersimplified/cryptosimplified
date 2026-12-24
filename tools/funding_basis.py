#!/usr/bin/env python3
"""Funding rate and spot/perp basis calculator (educational).

Pure Python standard library. Makes no network calls. You supply the numbers
(from any exchange or from the Crypto Simplified `derivatives_pulse` tool) and
it converts them into comparable annualized figures.

Formulas
--------
* Funding APR   = rate_per_interval * intervals_per_day * 365
* Funding APY   = (1 + rate_per_interval) ** (intervals_per_day * 365) - 1
* Perp premium  = (perp_price - spot_price) / spot_price
* Futures basis annualized = ((futures / spot) - 1) * (365 / days_to_expiry)

A positive funding rate means longs pay shorts. Annualized numbers assume the
current rate persists, which it rarely does. Informational and educational
only, see https://getcryptosimplified.com/disclaimer

Usage
-----
  python3 funding_basis.py funding --rate 0.0001 --hours 8
  python3 funding_basis.py premium --spot 100000 --perp 100150
  python3 funding_basis.py basis --spot 100000 --futures 101500 --days 90
  python3 funding_basis.py selftest
"""

import argparse
import math
import sys


def intervals_per_day(interval_hours):
    if not (interval_hours > 0 and math.isfinite(interval_hours)):
        raise ValueError("interval hours must be a positive number")
    return 24.0 / interval_hours


def funding_apr(rate, interval_hours=8.0):
    """Simple annualized funding (no compounding)."""
    return rate * intervals_per_day(interval_hours) * 365.0


def funding_apy(rate, interval_hours=8.0):
    """Compounded annualized funding."""
    if rate <= -1:
        raise ValueError("rate must be greater than -100%")
    return (1.0 + rate) ** (intervals_per_day(interval_hours) * 365.0) - 1.0


def perp_premium(spot, perp):
    """Perp premium (positive) or discount (negative) to spot, as a fraction."""
    _positive(spot, "spot")
    _positive(perp, "perp")
    return (perp - spot) / spot


def annualized_basis(spot, futures, days_to_expiry):
    """Annualized basis of a dated future versus spot (simple)."""
    _positive(spot, "spot")
    _positive(futures, "futures")
    _positive(days_to_expiry, "days")
    return (futures / spot - 1.0) * (365.0 / days_to_expiry)


def _positive(value, name):
    if not (value > 0 and math.isfinite(value)):
        raise ValueError(f"{name} must be a positive number")


def pct(x):
    return f"{x * 100:.4f}%"


def selftest():
    close = lambda a, b: abs(a - b) < 1e-9
    assert close(intervals_per_day(8), 3)
    assert close(funding_apr(0.0001, 8), 0.1095)
    assert close(funding_apr(0.0001, 1), 0.876)
    assert funding_apy(0.0001, 8) > funding_apr(0.0001, 8)
    assert close(funding_apy(0.0, 8), 0.0)
    assert close(perp_premium(100000, 100150), 0.0015)
    assert perp_premium(100000, 99900) < 0
    assert close(annualized_basis(100000, 101500, 90), 0.015 * 365 / 90)
    for bad in (lambda: funding_apr(0.0001, 0), lambda: perp_premium(0, 1),
                lambda: annualized_basis(1, 1, -5), lambda: funding_apy(-1, 8),
                lambda: perp_premium(float("nan"), 1)):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("expected ValueError")
    print("selftest ok")


def main(argv=None):
    p = argparse.ArgumentParser(description="Funding rate and basis calculator (educational).")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("funding", help="annualize a funding rate")
    f.add_argument("--rate", type=float, required=True, help="rate per interval as a fraction, e.g. 0.0001 = 0.01%%")
    f.add_argument("--hours", type=float, default=8.0, help="funding interval in hours (default 8)")
    pr = sub.add_parser("premium", help="perp premium to spot")
    pr.add_argument("--spot", type=float, required=True)
    pr.add_argument("--perp", type=float, required=True)
    b = sub.add_parser("basis", help="annualized dated-futures basis")
    b.add_argument("--spot", type=float, required=True)
    b.add_argument("--futures", type=float, required=True)
    b.add_argument("--days", type=float, required=True, help="days to expiry")
    sub.add_parser("selftest", help="run built-in checks")
    a = p.parse_args(argv)
    try:
        if a.cmd == "funding":
            print(f"rate per interval : {pct(a.rate)} every {a.hours:g}h")
            print(f"APR (simple)      : {pct(funding_apr(a.rate, a.hours))}")
            print(f"APY (compounded)  : {pct(funding_apy(a.rate, a.hours))}")
            print("side paying       : " + ("longs pay shorts" if a.rate > 0 else "shorts pay longs" if a.rate < 0 else "neutral"))
        elif a.cmd == "premium":
            v = perp_premium(a.spot, a.perp)
            print(f"perp premium      : {pct(v)} ({'premium' if v > 0 else 'discount' if v < 0 else 'flat'})")
        elif a.cmd == "basis":
            print(f"raw basis         : {pct(a.futures / a.spot - 1) if a.spot > 0 else 'n/a'}")
            print(f"annualized basis  : {pct(annualized_basis(a.spot, a.futures, a.days))}")
        else:
            selftest()
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
