#!/usr/bin/env python3
"""Wallet and token address format checker (educational).

Pure Python standard library. Makes no network calls. It tells you whether a
string is a well formed EVM address (Ethereum, Base, Arbitrum, BNB Chain and
other EVM chains) or a well formed Solana address, and for EVM addresses it
verifies the EIP-55 mixed case checksum.

Why this matters
----------------
Pasting a mistyped or tampered address is one of the most common ways people
lose funds or end up researching the wrong token. A format check catches typos
and clipboard swaps before you look anything up. It does NOT tell you whether
an address is safe, owned by who you think, or holds any funds.

Checks
------
* EVM:    0x + 40 hex characters. All lower or all upper case is valid but
          carries no checksum. Mixed case must match EIP-55 (Keccak-256 of the
          lowercase hex). The checksummed form is printed either way.
* Solana: base58 (Bitcoin alphabet, no 0 O I l), must decode to exactly
          32 bytes. Note that program derived addresses also pass, since they
          are valid 32 byte public keys by format.

Informational and educational only, see
https://getcryptosimplified.com/disclaimer

Usage
-----
  python3 address_check.py 0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed
  python3 address_check.py TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA
  python3 address_check.py --json ADDR1 ADDR2
  python3 address_check.py selftest

Exit code is 0 when every address passes, 1 otherwise.
"""

import json
import sys

# ---------------------------------------------------------------------------
# Keccak-256 (the original Keccak padding used by Ethereum, NOT NIST SHA3-256)
# ---------------------------------------------------------------------------
_RC = [
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
    0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
    0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
    0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
    0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
]
_ROT = [
    [0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56], [27, 20, 39, 8, 14],
]
_MASK = (1 << 64) - 1


def _rol(v, n):
    return ((v << n) | (v >> (64 - n))) & _MASK if n else v


def _keccak_f(a):
    for rc in _RC:
        c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
        a = [[a[x][y] ^ d[x] for y in range(5)] for x in range(5)]
        b = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                b[y][(2 * x + 3 * y) % 5] = _rol(a[x][y], _ROT[x][y])
        a = [[b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y]) for y in range(5)]
             for x in range(5)]
        a[0][0] ^= rc
    return a


def keccak256(data: bytes) -> bytes:
    rate = 136
    msg = bytearray(data) + b"\x01"
    while len(msg) % rate:
        msg.append(0)
    msg[-1] |= 0x80
    a = [[0] * 5 for _ in range(5)]
    for off in range(0, len(msg), rate):
        block = msg[off:off + rate]
        for i in range(rate // 8):
            x, y = i % 5, i // 5
            a[x][y] ^= int.from_bytes(block[8 * i:8 * i + 8], "little")
        a = _keccak_f(a)
    out = b""
    for i in range(4):
        out += a[i % 5][i // 5].to_bytes(8, "little")
    return out


# ---------------------------------------------------------------------------
# EVM
# ---------------------------------------------------------------------------
_HEX = set("0123456789abcdefABCDEF")


def to_checksum(addr_hex40: str) -> str:
    low = addr_hex40.lower()
    h = keccak256(low.encode("ascii")).hex()
    return "0x" + "".join(ch.upper() if ch.isalpha() and int(h[i], 16) >= 8 else ch
                          for i, ch in enumerate(low))


def check_evm(s: str) -> dict:
    body = s[2:]
    if len(body) != 40 or not set(body) <= _HEX:
        return {"input": s, "type": "evm", "valid": False,
                "reason": "expected 0x followed by 40 hex characters"}
    cs = to_checksum(body)
    if body == body.lower() or body == body.upper():
        return {"input": s, "type": "evm", "valid": True, "checksummed": cs,
                "note": "no checksum present (single case); compare against the checksummed form"}
    if s == cs:
        return {"input": s, "type": "evm", "valid": True, "checksummed": cs,
                "note": "EIP-55 checksum OK"}
    return {"input": s, "type": "evm", "valid": False, "checksummed": cs,
            "reason": "EIP-55 checksum mismatch, likely a typo or altered address"}


# ---------------------------------------------------------------------------
# Solana (base58, Bitcoin alphabet)
# ---------------------------------------------------------------------------
_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_B58_IDX = {c: i for i, c in enumerate(_B58)}


def b58decode(s: str) -> bytes:
    n = 0
    for ch in s:
        if ch not in _B58_IDX:
            raise ValueError(f"invalid base58 character {ch!r}")
        n = n * 58 + _B58_IDX[ch]
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    pad = len(s) - len(s.lstrip("1"))
    return b"\x00" * pad + body


def check_solana(s: str) -> dict:
    if not 32 <= len(s) <= 44:
        return {"input": s, "type": "solana", "valid": False,
                "reason": "Solana addresses are 32 to 44 base58 characters"}
    try:
        raw = b58decode(s)
    except ValueError as e:
        return {"input": s, "type": "solana", "valid": False, "reason": str(e)}
    if len(raw) != 32:
        return {"input": s, "type": "solana", "valid": False,
                "reason": f"decodes to {len(raw)} bytes, expected 32"}
    return {"input": s, "type": "solana", "valid": True, "pubkey_hex": raw.hex()}


def check(s: str) -> dict:
    s = s.strip()
    if s[:2] in ("0x", "0X"):
        return check_evm("0x" + s[2:])
    return check_solana(s)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def selftest() -> int:
    assert keccak256(b"").hex() == (
        "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
    assert keccak256(b"abc").hex() == (
        "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45")
    # EIP-55 reference vectors
    for a in ("0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed",
              "0xfB6916095ca1df60bB79Ce92cE3Ea74c37c5d359",
              "0xdbF03B407c01E7cD3CBea99509d93f8DDDC8C6FB",
              "0xD1220A0cf47c7B9Be7A2E6BA89F429762e7b9aDb"):
        r = check(a)
        assert r["valid"] and r["checksummed"] == a, r
        assert check(a.lower())["valid"]
    bad = "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAeD"  # last char case flipped
    assert not check(bad)["valid"]
    assert not check("0x1234")["valid"]
    # Solana: System Program is 32 zero bytes, SPL Token program is a 32 byte key
    r = check("11111111111111111111111111111111")
    assert r["valid"] and r["pubkey_hex"] == "00" * 32, r
    assert check("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")["valid"]
    assert not check("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5D0")["valid"]  # '0' not base58
    assert not check("1111111111111111111111111111111111111111111")["valid"]  # 43 bytes
    print("selftest ok")
    return 0


def main(argv) -> int:
    if argv[:1] == ["selftest"]:
        return selftest()
    as_json = "--json" in argv
    addrs = [a for a in argv if a != "--json"]
    if not addrs or "-h" in addrs or "--help" in addrs:
        print(__doc__)
        return 0 if addrs else 1
    results = [check(a) for a in addrs]
    if as_json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            status = "VALID  " if r["valid"] else "INVALID"
            extra = r.get("note") or r.get("reason") or ""
            print(f"{status} {r['type']:<6} {r['input']}")
            if r.get("checksummed") and r["checksummed"] != r["input"]:
                print(f"        checksummed: {r['checksummed']}")
            if extra:
                print(f"        {extra}")
    return 0 if all(r["valid"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
