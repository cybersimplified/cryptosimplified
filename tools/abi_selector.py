#!/usr/bin/env python3
"""EVM ABI selector, event topic and calldata helper (educational).

Pure Python standard library. Makes no network calls. Reuses the Keccak-256
implementation from address_check.py in this folder (Python's hashlib
sha3_256 is the final NIST SHA3, which pads differently from Ethereum's
Keccak-256, so it cannot be used here).

What it does
------------
* selector: canonicalize a function signature and print its 4 byte selector,
  for example transfer(address,uint256) -> 0xa9059cbb
* topic:    print the 32 byte event topic0, for example
  Transfer(address,address,uint256) -> 0xddf252ad...
* decode:   split raw calldata into selector plus 32 byte words, match the
  selector against a small table of common ERC-20 / ERC-721 functions, and
  decode static arguments (address, uintN, intN, bool, bytesN). Flags
  approve / increaseAllowance calls that grant an unlimited (2**256 - 1)
  allowance, a common wallet drainer pattern worth reviewing before signing.

Canonicalization drops parameter names and the "indexed" keyword, removes
spaces, and expands the uint / int aliases to uint256 / int256, matching how
Solidity derives selectors. Dynamic types (string, bytes, arrays, tuples) are
reported as raw head words rather than decoded.

Informational and educational only, see https://getcryptosimplified.com/disclaimer

Usage
-----
  python3 abi_selector.py selector "transfer(address to, uint amount)"
  python3 abi_selector.py topic "event Transfer(address indexed from, address indexed to, uint256 value)"
  python3 abi_selector.py decode 0x095ea7b3000000000000000000000000...
  python3 abi_selector.py selftest
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from address_check import keccak256, to_checksum  # noqa: E402

UINT256_MAX = 2**256 - 1

COMMON = [
    "transfer(address,uint256)",
    "transferFrom(address,address,uint256)",
    "approve(address,uint256)",
    "increaseAllowance(address,uint256)",
    "decreaseAllowance(address,uint256)",
    "balanceOf(address)",
    "allowance(address,address)",
    "totalSupply()",
    "decimals()",
    "symbol()",
    "name()",
    "setApprovalForAll(address,bool)",
    "safeTransferFrom(address,address,uint256)",
    "ownerOf(uint256)",
    "permit(address,address,uint256,uint256,uint8,bytes32,bytes32)",
]


def _canon_type(t: str) -> str:
    t = t.strip()
    m = re.match(r"^(u?int)(\[.*)?$", t)
    if m:
        return m.group(1) + "256" + (m.group(2) or "")
    return t


def canonical(sig: str) -> str:
    s = sig.strip().rstrip(";")
    s = re.sub(r"^(function|event)\s+", "", s)
    m = re.match(r"^([A-Za-z_$][A-Za-z0-9_$]*)\s*\((.*)\)", s, re.S)
    if not m:
        raise ValueError("expected name(type,...)")
    name, body = m.group(1), m.group(2).strip()
    if "(" in body:
        raise ValueError("tuple parameters are not supported; pass the flattened canonical form")
    types = []
    for part in [p for p in body.split(",")] if body else []:
        words = [w for w in part.split() if w not in ("indexed", "memory", "calldata", "storage", "payable")]
        if not words:
            raise ValueError("empty parameter")
        types.append(_canon_type(words[0]))
    return f"{name}({','.join(types)})"


def selector(sig: str) -> str:
    return "0x" + keccak256(canonical(sig).encode()).hex()[:8]


def topic(sig: str) -> str:
    return "0x" + keccak256(canonical(sig).encode()).hex()


def _decode_word(t: str, w: bytes):
    if t == "address":
        if any(w[:12]):
            return {"error": "dirty high bytes"}
        return to_checksum(w[12:].hex())
    if t == "bool":
        v = int.from_bytes(w, "big")
        return bool(v) if v in (0, 1) else {"error": "non boolean word"}
    if t.startswith("uint"):
        return str(int.from_bytes(w, "big"))
    if t.startswith("int"):
        return str(int.from_bytes(w, "big", signed=True))
    if re.fullmatch(r"bytes([1-9]|[12][0-9]|3[0-2])", t):
        return "0x" + w[: int(t[5:])].hex()
    return "0x" + w.hex()


def decode(calldata: str) -> dict:
    h = calldata.strip().lower()
    h = h[2:] if h.startswith("0x") else h
    if not re.fullmatch(r"[0-9a-f]*", h) or len(h) % 2:
        raise ValueError("calldata must be even length hex")
    raw = bytes.fromhex(h)
    if len(raw) < 4:
        raise ValueError("calldata shorter than a 4 byte selector")
    sel = "0x" + raw[:4].hex()
    body = raw[4:]
    words = [body[i:i + 32] for i in range(0, len(body), 32)]
    out = {"selector": sel, "word_count": len(words), "trailing_bytes": len(body) % 32,
           "signature": None, "args": None, "flags": []}
    table = {selector(s): s for s in COMMON}
    sig = table.get(sel)
    if sig:
        out["signature"] = sig
        types = canonical(sig)[len(sig.split("(")[0]) + 1:-1]
        types = types.split(",") if types else []
        if len(words) < len(types):
            out["flags"].append("calldata shorter than the matched signature")
        else:
            out["args"] = [{"type": t, "value": _decode_word(t, words[i])} for i, t in enumerate(types)]
            name = sig.split("(")[0]
            if name in ("approve", "increaseAllowance") and int.from_bytes(words[1], "big") == UINT256_MAX:
                out["flags"].append("unlimited allowance (2**256 - 1) granted to spender")
            if name == "setApprovalForAll" and int.from_bytes(words[1], "big") == 1:
                out["flags"].append("operator approved for ALL tokens in this collection")
    else:
        out["raw_words"] = ["0x" + w.hex() for w in words]
    return out


def selftest() -> int:
    vectors = {
        "transfer(address,uint256)": "0xa9059cbb",
        "approve(address,uint256)": "0x095ea7b3",
        "balanceOf(address)": "0x70a08231",
        "transferFrom(address,address,uint256)": "0x23b872dd",
        "totalSupply()": "0x18160ddd",
        "setApprovalForAll(address,bool)": "0xa22cb465",
    }
    for s, want in vectors.items():
        assert selector(s) == want, (s, selector(s))
    assert selector("function transfer(address to, uint amount) external") == "0xa9059cbb"
    assert canonical("transfer(address to, uint amount)") == "transfer(address,uint256)"
    assert canonical("event Transfer(address indexed from, address indexed to, uint value)") == "Transfer(address,address,uint256)"
    assert topic("Transfer(address,address,uint256)") == "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
    assert topic("Approval(address,address,uint256)") == "0x8c5be1e5ebec7d5bd14f71427d1e84f3dd0314c0f7b2291e5b200ac8c7c3b925"
    spender = "000000000000000000000000" + "11" * 20
    d = decode("0x095ea7b3" + spender + "f" * 64)
    assert d["signature"] == "approve(address,uint256)"
    assert d["args"][1]["value"] == str(UINT256_MAX)
    assert d["flags"] and "unlimited" in d["flags"][0]
    d = decode("0xa9059cbb" + spender + format(1000, "064x"))
    assert d["args"][1]["value"] == "1000" and not d["flags"]
    d = decode("0xdeadbeef" + "00" * 32)
    assert d["signature"] is None and len(d["raw_words"]) == 1
    for bad in ("0x12", "zz", "0x123"):
        try:
            decode(bad)
            raise AssertionError("expected ValueError for " + bad)
        except ValueError:
            pass
    print("selftest ok")
    return 0


def main(argv) -> int:
    p = argparse.ArgumentParser(description="EVM ABI selector, topic and calldata helper (offline)")
    sub = p.add_subparsers(dest="cmd", required=True)
    for c in ("selector", "topic"):
        sp = sub.add_parser(c)
        sp.add_argument("signature")
    dp = sub.add_parser("decode")
    dp.add_argument("calldata")
    sub.add_parser("selftest")
    a = p.parse_args(argv)
    try:
        if a.cmd == "selftest":
            return selftest()
        if a.cmd == "selector":
            res = {"canonical": canonical(a.signature), "selector": selector(a.signature)}
        elif a.cmd == "topic":
            res = {"canonical": canonical(a.signature), "topic0": topic(a.signature)}
        else:
            res = decode(a.calldata)
    except ValueError as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        return 2
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
