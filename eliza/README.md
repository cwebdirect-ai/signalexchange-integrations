# elizaos-plugin-signalexchange

ElizaOS plugin for [SignalExchange](https://signalexchange.onrender.com) pre-trade intelligence, paid per request via x402 on Base (USDC). No API key, no subscription.

> Status (2026-12-16): package prepared locally, **not yet published to npm** (publishing requires an npm credential step by the maintainer). The existing `@signalexchange/signalexchange-mcp` package is an MCP server, not an ElizaOS plugin, and does not qualify for the Eliza plugin registry. Once published under this name with the `elizaos` keyword, ElizaOS runtime auto-discovery can find it; a registry listing PR can then be opened against the then-current registry location (verify path on the default branch first — `packages/registry` was not present on `elizaOS/eliza@develop` when checked 2026-12-16).

## Actions

| Action | Endpoint | Price |
|---|---|---|
| `SIGNALEXCHANGE_TOKEN_VERDICT` | `GET /v1/token-verdict?address=0x…` | $0.005 |
| `SIGNALEXCHANGE_LOOP_CHECK` | `GET /v1/loop-check?address=0x…` | $0.012 |
| `SIGNALEXCHANGE_SAFE_TO_TRANSACT` | `GET /v1/safe-to-transact?name=…` | $0.02 |
| `SIGNALEXCHANGE_DUE_DILIGENCE` | order path: https://signalexchange.onrender.com/due-diligence | $49 report / $29 watch / $69 bundle (free to call, spends $0, never auto-paid) |

## Install (after npm publish)

```bash
bun add elizaos-plugin-signalexchange
# or: elizaos plugins add elizaos-plugin-signalexchange
```

```ts
import signalExchangePlugin, { setPayerFetch } from "elizaos-plugin-signalexchange";
// Optional auto-pay: inject an x402-paying fetch built from your own
// dedicated low-balance Base wallet (e.g. @x402/fetch + @x402/evm).
// setPayerFetch(payingFetch, 0.05); // per-call USDC cap
export default { plugins: [signalExchangePlugin] };
```

Without a payer fetch, actions return the live HTTP 402 terms and spend $0. With one, the live challenge is verified (Base USDC, cheapest option) against the `setPayerFetch` cap before paying — list price alone never authorizes payment. Failed (non-2xx) requests are not charged. This plugin reads/stores no keys.

## Publish checklist (maintainer)

1. `cd eliza && npm publish --access public` (browser-authenticated npm session; do not generate/store tokens in repo).
2. Verify `keywords` include `elizaos` on the published package (auto-discovery).
3. Re-check `elizaOS/eliza` default branch for the community registry path; if `packages/registry/entries/third-party/` exists, add `elizaos-plugin-signalexchange.json` (draft in `registry-entry.draft.json`), run its validator, open PR.
