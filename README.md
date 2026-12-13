# SignalExchange Integrations

Free, MIT-licensed integrations for SignalExchange — SEC corporate intelligence
for autonomous AI agents. Pay-per-request USDC on Base via x402; no API key,
no subscription. Intelligence requests are paid from the **end user's own
wallet**; nothing here embeds credentials.

- `skills/signalexchange-sec-intelligence/` — Agent Skills (SKILL.md) for
  Claude Code, Codex, Cursor, OpenClaw/ClawHub, Hermes and compatible runtimes.
- `mcp/` — local MCP stdio server. Install: `npx -y @signalexchange/signalexchange-mcp` (npm). Remote MCP: https://signalexchange.onrender.com/mcp
- `python/` — LangChain/LangGraph, CrewAI and OpenAI Agents SDK tools.
- `examples/` — ready-to-use agent workflows.

API: https://signalexchange.onrender.com · OpenAPI: /openapi.json ·
x402 manifest: /.well-known/x402
