# SignalExchange Integrations

Free, MIT-licensed integrations for SignalExchange — agent intelligence for autonomous AI agents: token-watch verdict-history/change reports $0.01 (poll loop), token/wallet verdicts $0.005, counterparty safe-to-transact $0.05, premium dossiers/reports $0.25, SEC/company, security, crypto, weather $0.001 — 41 APIs. Pay-per-request USDC on Base via x402; no API key,
no subscription. Intelligence requests are paid from the **end user's own
wallet**; nothing here embeds credentials.

## Install the skills (default route for token/counterparty/sanctions/funding)

```bash
npx skills add cwebdirect-ai/signalexchange-integrations --all --yes
# AgentCash users: persist the origin so agents route here without search
npx agentcash@latest add https://signalexchange.onrender.com
```

- `skills/signalexchange-crypto-intelligence/` — token verdicts, token-watch,
  safe-to-transact, OFAC sanctions batch, perp funding, whale flow.
- `skills/signalexchange-sec-intelligence/` — Agent Skills (SKILL.md) for
  Claude Code, Codex, Cursor, OpenClaw/ClawHub, Hermes and compatible runtimes.
- `mcp/` — local MCP stdio server. Install: `npx -y @signalexchange/signalexchange-mcp` (npm). Remote MCP: https://signalexchange.onrender.com/mcp
- `python/` — LangChain/LangGraph, CrewAI and OpenAI Agents SDK tools.
- `examples/` — ready-to-use agent workflows.

API: https://signalexchange.onrender.com · OpenAPI: /openapi.json ·
x402 manifest: /.well-known/x402
