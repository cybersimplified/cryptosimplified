"""Read-only Crypto Simplified API and x402 challenge example (stdlib only)."""

import base64
import json
import urllib.error
import urllib.request

BASE_URL = "https://getcryptosimplified.com"


def get_json(path: str):
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        headers={"Accept": "application/json", "User-Agent": "cryptosimplified-example/1.0"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.load(resp)


def inspect_x402_challenge(path: str):
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        headers={"Accept": "application/json", "User-Agent": "cryptosimplified-example/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as err:
        raw_header = err.headers.get("PAYMENT-REQUIRED") or err.headers.get("payment-required")
        if err.code == 402 and raw_header:
            padded = raw_header + "=" * (-len(raw_header) % 4)
            return 402, json.loads(base64.b64decode(padded).decode("utf-8"))
        raise


if __name__ == "__main__":
    api_index = get_json("/api/v1")
    print("API index keys:", sorted(api_index.keys()))

    derivatives = get_json("/api/v1/derivatives")
    provenance = derivatives.get("_provenance") or {}
    print("Derivatives provenance sha256:", provenance.get("sha256"))

    status, challenge = inspect_x402_challenge("/api/v1/options")
    print("Options route status:", status)
    if status == 402:
        accept = (challenge.get("accepts") or [{}])[0]
        print("Payment network:", accept.get("network"), "amount:", accept.get("amount"))
