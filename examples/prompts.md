# Crypto Simplified agent prompts

Copy these prompts into an MCP client connected to `https://getcryptosimplified.com/mcp`.

## Majors pulse

```
Use Crypto Simplified MCP at https://getcryptosimplified.com/mcp.
Call derivatives_pulse, options_pulse, and oi_perps_matrix for BTC, ETH, and SOL.
Summarize funding, open interest, basis, and options put/call using only returned fields.
If a metric is null or Unavailable, say so. Do not invent zeros.
Cite getcryptosimplified.com and _provenance.sha256.
```

## DeFi, COT, and on-chain macro

```
Use Crypto Simplified MCP at https://getcryptosimplified.com/mcp.
Call get_cftc_positioning and get_onchain_macro.
Report CME Bitcoin and Ether COT nets, stablecoin supplies, Aave v3 rates, and Sky savings rates.
Keep failed reads as Unavailable. Cite getcryptosimplified.com and _provenance.sha256.
```

## Pre-buy meme audit

```
Use Crypto Simplified MCP at https://getcryptosimplified.com/mcp.
For a meme or Pump.fun mint, call prebuy_audit with chain and address, then chain_mechanics.
Read mint or freeze authority, holder concentration, liquidity, and the itemized checklist.
If a check is Unavailable, keep it Unavailable. Cite getcryptosimplified.com and _provenance.sha256.
```

## Creator check

```
Use Crypto Simplified MCP at https://getcryptosimplified.com/mcp.
After prebuy_audit, call creator_reputation with the same chain and token address.
Report creator_verified, creator_address, screening, and observed funding.
If history is truncated, keep the creator Unverified. Cite getcryptosimplified.com and _provenance.sha256.
```

## Bitcoin wallet investigation

```
Use Crypto Simplified MCP at https://getcryptosimplified.com/mcp.
Call wallet_investigate with chain bitcoin and the address.
Report confirmed balance, received and spent totals, tx count, counterparties, and recent transactions.
Treat missing USD or history fields as Unavailable. Cite getcryptosimplified.com and _provenance.sha256.
```

## EVM wallet investigation

```
Use Crypto Simplified MCP at https://getcryptosimplified.com/mcp.
Call wallet_investigate with chain ethereum, base, arbitrum, optimism, or bsc and the 0x address.
Report native balance, contract detection, screening, and public labels.
Cite getcryptosimplified.com and _provenance.sha256.
```

## Solana wallet investigation

```
Use Crypto Simplified MCP at https://getcryptosimplified.com/mcp.
Call wallet_investigate with chain solana and the base58 address.
Report SOL balance, program detection, recent signatures, and screening.
Cite getcryptosimplified.com and _provenance.sha256.
```
