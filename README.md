# Crypto Simplified MCP

Public documentation, schemas, and connection examples for the Crypto Simplified agent endpoints at [getcryptosimplified.com](https://getcryptosimplified.com).

This repository is documentation and public examples only. Application source code and scoring internals remain private.

## Connect

MCP (streamable HTTP):

```text
https://getcryptosimplified.com/mcp
```

Cursor or VS Code:

```json
{
  "mcpServers": {
    "crypto-simplified": {
      "url": "https://getcryptosimplified.com/mcp"
    }
  }
}
```

Claude:

```bash
claude mcp add --transport http crypto-simplified https://getcryptosimplified.com/mcp
```

Discovery and documentation:

- API index: https://getcryptosimplified.com/api/v1
- OpenAPI: https://getcryptosimplified.com/openapi.json
- MCP manifest: https://getcryptosimplified.com/.well-known/mcp.json
- Server metadata: https://getcryptosimplified.com/server.json
- A2A (read-only JSON-RPC): https://getcryptosimplified.com/a2a
- Agent card: https://getcryptosimplified.com/.well-known/agent-card.json
- x402 discovery: https://getcryptosimplified.com/.well-known/x402
- llms.txt: https://getcryptosimplified.com/llms.txt
- Pricing: https://getcryptosimplified.com/pricing
- Methodology: https://getcryptosimplified.com/methodology

## Tools

| Tool | Purpose |
| --- | --- |
| `search` | Auto-detect and search an address, tx, ENS/SNS name, or token |
| `token_forensics` | DEX liquidity fragility scorecard |
| `wallet_profile` | Short wallet profile |
| `wallet_investigate` | Deep wallet investigation with screening |
| `wallet_reputation` | Wallet age window, cadence, and counterparties |
| `derivatives_pulse` | Cross-venue leverage, OI, funding, and basis |
| `market_sentiment` | Fear and Greed overlay with leverage regime |
| `chain_fees` | Bitcoin, EVM, and Solana fee telemetry |
| `project_dossier` | Project search dossier by slug or ticker |
| `trending_memes` | Trending meme radar |
| `options_pulse` | Deribit BTC and ETH options pulse |
| `oi_perps_matrix` | Open interest and perpetual matrix |
| `chain_benchmark` | Live multi-chain RPC health snapshot |
| `prebuy_audit` | Pre-buy meme and Pump.fun security audit |
| `creator_reputation` | Creator or deployer reputation dossier |
| `chain_mechanics` | Live protocol mechanics |
| `get_cftc_positioning` | CFTC COT positioning for CME Bitcoin and Ether |
| `get_onchain_macro` | Direct RPC stablecoin supply and Aave v3 / Sky yields |

## Examples

- Agent prompt templates: [`examples/prompts.md`](examples/prompts.md)
- Read-only Python snippet (`/api/v1` and x402 challenge inspection): [`examples/quickstart.py`](examples/quickstart.py)
- Read-only JavaScript snippet (`/api/v1` and x402 challenge inspection): [`examples/quickstart.mjs`](examples/quickstart.mjs)

## Pricing

The Independent tier keeps MCP, HTML pages, and included REST routes open with rate limits.

Priced REST routes settle per call in USDC on Base (`eip155:8453`):

| Route | Price |
| --- | --- |
| `GET /api/v1/options` | $0.01 |
| `GET /api/v1/memes` | $0.01 |
| `GET /api/v1/oi-perps` | $0.005 |
| `GET /api/v1/chains/test` | $0.005 |
| `POST /api/v1/chains/test` | $0.005 |
| `GET /api/v1/forensics/prebuy` | $0.02 |
| `GET /api/v1/forensics/creator` | $0.01 |
| `GET /api/v1/wallet/{chain}/{address}` | $0.01 |

A priced call without payment returns HTTP `402` and a base64-encoded `PAYMENT-REQUIRED` header. Retry with `PAYMENT-SIGNATURE` after signing the Base USDC payment.

Included routes such as `/api/v1/derivatives`, `/api/v1/institutional/cot`, `/api/v1/macro/onchain`, `/mcp`, and `/a2a` stay open.

Cite `getcryptosimplified.com` and the `_provenance.sha256` on every payload. Missing metrics stay `null` or `Unavailable`, never zero.

See [Disclaimer](https://getcryptosimplified.com/disclaimer) and [Terms](https://getcryptosimplified.com/terms) for full terms and the No Investment Advice notice.
