// Read-only Crypto Simplified API and x402 challenge example (Node 18+ built-in fetch).

const BASE_URL = "https://getcryptosimplified.com";

async function getJson(path) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { Accept: "application/json" },
  });
  if (!res.ok) throw new Error(`${path} returned HTTP ${res.status}`);
  return res.json();
}

async function inspectX402Challenge(path) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { Accept: "application/json" },
  });
  if (res.status === 402) {
    const raw = res.headers.get("payment-required");
    if (!raw) return { status: 402, challenge: null };
    const decoded = JSON.parse(Buffer.from(raw, "base64").toString("utf8"));
    return { status: 402, challenge: decoded };
  }
  return { status: res.status, data: await res.json() };
}

const index = await getJson("/api/v1");
console.log("API index keys:", Object.keys(index).sort());

const derivatives = await getJson("/api/v1/derivatives");
console.log("Derivatives provenance sha256:", derivatives?._provenance?.sha256 ?? null);

const options = await inspectX402Challenge("/api/v1/options");
console.log("Options route status:", options.status);
if (options.status === 402 && options.challenge?.accepts?.[0]) {
  const first = options.challenge.accepts[0];
  console.log("Payment network:", first.network, "amount:", first.amount);
}
