#!/usr/bin/env python3
"""Isolated margin liquidation price estimator for linear perps (educational).

Pure Python standard library. Makes no network calls. You supply entry price,
leverage and the maintenance margin rate (MMR) published by your venue, and it
estimates where an isolated, linear (USDT or USDC margined) perpetual position
would be liquidated, plus how far away that is.

Model (simplified)
------------------
Initial margin per unit = entry / leverage. Liquidation happens when margin
plus unrealized PnL falls to maintenance margin (mmr * mark price).

* Long liquidation  = entry * (1 - 1/L) / (1 - mmr)
* Short liquidation = entry * (1 + 1/L) / (1 + mmr)

The inverse question, "what is the highest leverage that keeps liquidation at
least d away from entry", solves the same equation for L:

* Long:  1/L = 1 - (1 - d) * (1 - mmr)
* Short: 1/L = (1 + d) * (1 + mmr) - 1

Real venues also subtract fees, funding, tiered MMR by position size and
insurance fund buffers, and use the mark price rather than last trade, so the
true liquidation price is usually a little closer to entry than this estimate.
Informational and educational only, see https://getcryptosimplified.com/disclaimer

Usage
-----
  python3 liquidation_price.py liq --side long --entry 100000 --leverage 10 --mmr 0.005
  python3 liquidation_price.py maxlev --side short --distance 0.15 --mmr 0.005
  python3 liquidation_price.py selftest
"""

import argparse
import math
import sys


def _check(name, value, low=None, high=None, low_inclusive=False):
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if low is not None and (value < low or (value == low and not low_inclusive)):
        raise ValueError(f"{name} must be {'>=' if low_inclusive else '>'} {low}")
    if high is not None and value >= high:
        raise ValueError(f"{name} must be < {high}")
    return float(value)


def _side(side):
    s = str(side).strip().lower()
    if s not in ("long", "short"):
        raise ValueError("side must be 'long' or 'short'")
    return s


def liquidation_price(side, entry, leverage, mmr=0.005):
    """Estimated liquidation price for an isolated linear perp position."""
    side = _side(side)
    entry = _check("entry", entry, low=0)
    leverage = _check("leverage", leverage, low=1, low_inclusive=True)
    mmr = _check("mmr", mmr, low=0, high=1, low_inclusive=True)
    inv = 1.0 / leverage
    if side == "long":
        if inv <= mmr:
            raise ValueError("leverage too high: initial margin is at or below maintenance margin")
        return entry * (1.0 - inv) / (1.0 - mmr)
    if inv <= mmr:
        raise ValueError("leverage too high: initial margin is at or below maintenance margin")
    return entry * (1.0 + inv) / (1.0 + mmr)


def distance_to_liq(side, entry, liq):
    """Adverse move from entry to liquidation, as a positive fraction."""
    side = _side(side)
    return (entry - liq) / entry if side == "long" else (liq - entry) / entry


def max_leverage(side, distance, mmr=0.005):
    """Highest leverage whose liquidation sits at least distance away from entry."""
    side = _side(side)
    mmr = _check("mmr", mmr, low=0, high=1, low_inclusive=True)
    if side == "long":
        distance = _check("distance", distance, low=0, high=1)
        inv = 1.0 - (1.0 - distance) * (1.0 - mmr)
    else:
        distance = _check("distance", distance, low=0)
        inv = (1.0 + distance) * (1.0 + mmr) - 1.0
    return max(1.0, 1.0 / inv) if inv > 0 else float("inf")


def selftest():
    close = lambda a, b: math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)
    # Known values: entry 100, 10x, 0.5% MMR
    assert close(liquidation_price("long", 100, 10, 0.005), 90 / 0.995)
    assert close(liquidation_price("short", 100, 10, 0.005), 110 / 1.005)
    # With zero MMR, 10x long liquidates at exactly -10%
    assert close(liquidation_price("long", 100, 10, 0.0), 90.0)
    assert close(liquidation_price("short", 100, 10, 0.0), 110.0)
    # Round trip: max leverage for a distance reproduces that distance
    for side in ("long", "short"):
        for d in (0.02, 0.05, 0.1, 0.25):
            lev = max_leverage(side, d, 0.004)
            liq = liquidation_price(side, 50000, lev, 0.004)
            assert close(distance_to_liq(side, 50000, liq), d), (side, d)
    # 1x long with zero MMR never liquidates above zero
    assert close(liquidation_price("long", 100, 1, 0.0), 0.0)
    # Bad input is rejected
    for bad in (lambda: liquidation_price("up", 100, 5),
                lambda: liquidation_price("long", -1, 5),
                lambda: liquidation_price("long", 100, 0.5),
                lambda: liquidation_price("long", 100, 500, 0.005),
                lambda: max_leverage("long", 1.5),
                lambda: liquidation_price("long", float("nan"), 5)):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("expected ValueError")
    print("selftest ok")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("liq", help="estimate liquidation price")
    a.add_argument("--side", required=True)
    a.add_argument("--entry", type=float, required=True)
    a.add_argument("--leverage", type=float, required=True)
    a.add_argument("--mmr", type=float, default=0.005, help="maintenance margin rate, e.g. 0.005 = 0.5%%")
    b = sub.add_parser("maxlev", help="max leverage for a liquidation buffer")
    b.add_argument("--side", required=True)
    b.add_argument("--distance", type=float, required=True, help="adverse move as a fraction, e.g. 0.15 = 15%%")
    b.add_argument("--mmr", type=float, default=0.005)
    sub.add_parser("selftest", help="run built in checks")
    args = p.parse_args(argv)
    try:
        if args.cmd == "selftest":
            selftest()
        elif args.cmd == "liq":
            liq = liquidation_price(args.side, args.entry, args.leverage, args.mmr)
            d = distance_to_liq(args.side, args.entry, liq)
            print(f"side={args.side} entry={args.entry:g} leverage={args.leverage:g}x mmr={args.mmr:.4%}")
            print(f"estimated liquidation price: {liq:,.6g}")
            print(f"adverse move to liquidation: {d:.4%}")
        else:
            lev = max_leverage(args.side, args.distance, args.mmr)
            print(f"side={args.side} buffer={args.distance:.4%} mmr={args.mmr:.4%}")
            print(f"max leverage: {lev:.4g}x")
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
