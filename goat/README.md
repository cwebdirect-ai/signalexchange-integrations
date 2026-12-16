<div align="center">
<a href="https://github.com/goat-sdk/goat">

<img src="https://github.com/user-attachments/assets/5fc7f121-259c-492c-8bca-f15fe7eb830c" alt="GOAT" width="100px" height="auto" style="object-fit: contain;">
</a>
</div>

# SignalExchange GOAT Plugin

[SignalExchange](https://signalexchange.onrender.com) plugin for GOAT.
Pay-per-request safety verdicts for autonomous agents — no API key, no
subscription. Each tool call settles in USDC on Base (`eip155:8453`) via
[x402](https://www.x402.org) v2, signed by the agent's own wallet; failed
responses are not charged. Prepaid credits (from $0.25, redeemable across all
42 SignalExchange APIs) are also supported.

## Installation

```
npm install @goat-sdk/plugin-signalexchange
yarn add @goat-sdk/plugin-signalexchange
pnpm add @goat-sdk/plugin-signalexchange
```

## Setup

```typescript
import { signalexchange } from "@goat-sdk/plugin-signalexchange";

// Pay per request via x402 from a Base wallet holding USDC:
const plugin = signalexchange({
    privateKey: process.env.EVM_PRIVATE_KEY as `0x${string}`, // default: EVM_PRIVATE_KEY env var
});

// …or redeem prepaid credits instead of signing payments:
const prepaidPlugin = signalexchange({ creditToken: process.env.SIGNALEXCHANGE_CREDIT_TOKEN });
```

## Available Actions

1. `token_verdict` — Is this Base ERC-20 token safe to buy/trade/accept?
   Proceed/review/avoid verdict + risk score from on-chain evidence
   (mint/pause/blacklist/tax selectors, proxy/owner state, holder
   concentration, transfer simulation, derived DEX liquidity/price/volume
   bands). **$0.005** per call.
2. `safe_to_transact` — Is this company/counterparty safe to pay?
   Proceed/review/avoid recommendation + risk score from LEI identity, OFAC
   sanctions screening, and federal-awards evidence. **$0.05** per call.
3. `loop_check` — What changed on a held/watched Base token since the last
   check? Current verdict + proprietary verdict-history change report +
   market-context bands + Base gas timing, one settlement. Poll every 1–6
   hours while holding. **$0.012** per call.

Verdicts are evidence only — not investment advice or a compliance guarantee.
Prices are verified from the live x402 challenge before signing; see
https://signalexchange.onrender.com/llms.txt for the full 42-API catalog.

<footer>
<br/>
<br/>
<div>
<a href="https://github.com/goat-sdk/goat">
  <img src="https://github.com/user-attachments/assets/59fa5ddc-9d47-4d41-a51a-64f6798f94bd" alt="GOAT" width="100%" height="auto" style="object-fit: contain; max-width: 800px;">
</a>
</div>
</footer>
