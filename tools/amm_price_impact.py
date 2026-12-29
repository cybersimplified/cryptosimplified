#!/usr/bin/env python3
"""Constant product AMM swap, price impact and impermanent loss calculator (educational).

Pure Python standard library. Makes no network calls. You supply the pool
reserves (for example read from a DEX pair page or explorer) and it applies
the x * y = k math used by Uniswap v2 style pools.

Model
-----
Swap dx of token X into a pool with reserves (x, y) and fee f:

* dx_eff     = dx * (1 - f)
* dy (out)   = y * dx_eff / (x + dx_eff)
* spot price = y / x  (Y per X before the trade)
* exec price = dy / dx
* price impact = 1 - exec_price / spot_price  (includes the fee)

Input needed to reach a target price impact p (fee included) solves
(1 - f) * x / (x + dx_eff) = 1 - p for dx.

Impermanent loss for a 50/50 constant product LP when the price ratio
changes by r (new_price / old_price):

* IL = 2 * sqrt(r) / (1 + r) - 1

Concentrated liquidity pools (Uniswap v3/v4, CLMMs), stable swap curves,
transfer tax tokens and multi hop routes behave differently, so treat the
output as a first order estimate. Informational and educational only, see
https://getcryptosimplified.com/disclaimer

Usage
-----
  python3 amm_price_impact.py swap --reserve-in 500 --reserve-out 1500000 --amount-in 5 --fee 0.003 --slippage 0.005
  python3 amm_price_impact.py size --reserve-in 500 --impact 0.02 --fee 0.003
  python3 amm_price_impact.py il --ratio 2
  python3 amm_price_impact.py selftest
"""

import argparse
import math
import sys


def _pos(name, v):
    if not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0):
        raise ValueError(f"{name} must be a finite number > 0")


def _frac(name, v, allow_zero=True):
    if not (isinstance(v, (int, float)) and math.isfinite(v)):
        raise ValueError(f"{name} must be a finite number")
    if v >= 1 or v < 0 or (v == 0 and not allow_zero):
        raise ValueError(f"{name} must be in {'[0' if allow_zero else '(0'}, 1)")


def swap(reserve_in, reserve_out, amount_in, fee=0.003, slippage=0.0):
    """Quote an exact input swap. Returns a dict of results."""
    _pos("reserve_in", reserve_in)
    _pos("reserve_out", reserve_out)
    _pos("amount_in", amount_in)
    _frac("fee", fee)
    _frac("slippage", slippage)
    eff = amount_in * (1 - fee)
    out = reserve_out * eff / (reserve_in + eff)
    spot = reserve_out / reserve_in
    execp = out / amount_in
    new_in, new_out = reserve_in + amount_in, reserve_out - out
    return {
        "amount_out": out,
        "spot_price": spot,
        "exec_price": execp,
        "price_impact": 1 - execp / spot,
        "post_trade_price": new_out / new_in,
        "pool_price_move": 1 - (new_out / new_in) / spot,
        "min_out_with_slippage": out * (1 - slippage),
        "share_of_reserve_in": amount_in / reserve_in,
    }


def size_for_impact(reserve_in, impact, fee=0.003):
    """Input amount whose total price impact (fee included) equals impact."""
    _pos("reserve_in", reserve_in)
    _frac("impact", impact, allow_zero=False)
    _frac("fee", fee)
    if impact <= fee:
        raise ValueError("impact must be larger than the fee, the fee alone costs that much")
    eff = reserve_in * ((1 - fee) / (1 - impact) - 1)
    return eff / (1 - fee)


def impermanent_loss(ratio):
    """IL for a 50/50 constant product LP after price changes by ratio."""
    _pos("ratio", ratio)
    return 2 * math.sqrt(ratio) / (1 + ratio) - 1


def selftest():
    def close(a, b, tol=1e-9):
        assert abs(a - b) <= tol * max(1.0, abs(b)), (a, b)

    r = swap(1000, 1000, 10, fee=0.0)
    close(r["amount_out"], 10000 / 1010)
    close(r["price_impact"], 1 - 1000 / 1010)
    r = swap(500, 1_500_000, 5, fee=0.003, slippage=0.005)
    close(r["spot_price"], 3000)
    assert r["amount_out"] < 15000 and r["price_impact"] > 0.003
    close(r["min_out_with_slippage"], r["amount_out"] * 0.995)
    # k never decreases
    assert (500 + 5) * (1_500_000 - r["amount_out"]) >= 500 * 1_500_000
    # size_for_impact inverts swap
    for fee in (0.0, 0.003, 0.01):
        dx = size_for_impact(800, 0.05, fee)
        close(swap(800, 123456, dx, fee)["price_impact"], 0.05, 1e-9)
    close(impermanent_loss(1), 0.0)
    close(impermanent_loss(4), -0.2)
    close(impermanent_loss(2), impermanent_loss(0.5))
    for bad in (lambda: swap(0, 1, 1), lambda: swap(1, 1, 1, fee=1),
                lambda: size_for_impact(1, 0.002, 0.003), lambda: impermanent_loss(-1),
                lambda: swap(1, 1, float("nan"))):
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
    s = sub.add_parser("swap", help="quote an exact input swap")
    s.add_argument("--reserve-in", type=float, required=True)
    s.add_argument("--reserve-out", type=float, required=True)
    s.add_argument("--amount-in", type=float, required=True)
    s.add_argument("--fee", type=float, default=0.003, help="pool fee as a fraction, default 0.003")
    s.add_argument("--slippage", type=float, default=0.005, help="slippage tolerance, default 0.005")
    z = sub.add_parser("size", help="input size for a target price impact")
    z.add_argument("--reserve-in", type=float, required=True)
    z.add_argument("--impact", type=float, required=True)
    z.add_argument("--fee", type=float, default=0.003)
    i = sub.add_parser("il", help="impermanent loss for a price ratio change")
    i.add_argument("--ratio", type=float, required=True, help="new price / old price")
    sub.add_parser("selftest", help="run built in checks")
    a = p.parse_args(argv)
    try:
        if a.cmd == "selftest":
            selftest()
        elif a.cmd == "swap":
            for k, v in swap(a.reserve_in, a.reserve_out, a.amount_in, a.fee, a.slippage).items():
                pct = k in ("price_impact", "pool_price_move", "share_of_reserve_in")
                print(f"{k:24} {v * 100:.4f}%" if pct else f"{k:24} {v:.8g}")
        elif a.cmd == "size":
            print(f"amount_in {size_for_impact(a.reserve_in, a.impact, a.fee):.8g}")
        else:
            print(f"impermanent_loss {impermanent_loss(a.ratio) * 100:.4f}%")
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
