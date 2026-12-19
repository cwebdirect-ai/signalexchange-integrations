# SignalExchange Integrations

Free, MIT-licensed integrations for SignalExchange — agent intelligence for
autonomous AI agents: token-watch verdict-history/change reports $0.01 (poll
loop), token/wallet verdicts $0.005, counterparty safe-to-transact $0.05,
premium dossiers/reports $0.25, SEC/company, security, crypto, weather
$0.001 — 42 APIs. Pay-per-request USDC on Base via x402; no API key, no
subscription. Intelligence requests are paid from the **end user's own
wallet**; nothing here embeds credentials.

- `skills/` — Agent Skills (SKILL.md) for Claude Code, Codex, Cursor,
  OpenClaw/ClawHub, Hermes and compatible runtimes.
- `mcp/` — local MCP stdio server. Install:
  `npx -y @signalexchange/signalexchange-mcp` (npm).
  Remote MCP: https://signalexchange.onrender.com/mcp
- `python/` — LangChain/LangGraph, CrewAI and LlamaIndex tools (below).
- `examples/` — ready-to-use agent workflows, incl. Coinbase AgentKit.

API: https://signalexchange.onrender.com · OpenAPI: /openapi.json ·
x402 manifest: /.well-known/x402 · Low-context catalog (~1.4KB, 42 APIs
+ prices): /compact.txt · Free job recipes: /recipes (pre-trade safety
$0.017/run, counterparty gate $0.05/run, daily token watch $0.01/day) ·
Micro-prepaid $0.25 = 350 units at /checkout (X-Credit-Token; one round
trip via GET /checkout/challenge) · Referral: 20% settled entry / 30%
settled premium & prepaid via X-Referrer header, buyer price unchanged
(/referral) · ElizaOS plugin source: eliza/ (npm publish pending)

## Python framework tools

Copy the `python/` directory into your project (or add it to `PYTHONPATH`),
then install your framework plus, to auto-pay, the x402 client:

```bash
pip install requests
pip install langchain-core        # or: crewai / llama-index-core
pip install "x402[requests,evm]" eth-account   # optional, to auto-pay
```

```python
# LangChain / LangGraph
from langchain_tool import get_tools
tools = get_tools(["token_verdict", "safe_to_transact", "us_weather_forecast"])
# llm.bind_tools(tools) / create_react_agent(llm, tools)

# CrewAI
from crewai_tool import get_tools
agent = Agent(role="analyst", goal="...", backstory="...", tools=get_tools())

# LlamaIndex
from llamaindex_tool import get_tools
agent = FunctionAgent(tools=get_tools(["token_verdict", "perp_funding"]), llm=llm)
```

Named tools: `loop_check` $0.012 (one-settlement loop bundle), `token_verdict` $0.005, `token_watch` $0.01,
`safe_to_transact` $0.05, `sanctions_batch` $0.01, `wallet_activity` $0.01,
`perp_funding` $0.005, SEC/company tools $0.01–$0.03,
`website_intelligence` $0.002, `us_weather_forecast` $0.001. Any other of the
42 APIs (incl. $0.25 premium dossiers/reports) is one call away:
`signalexchange_tools.call_endpoint("/v1/<path>", "$0.25", **params)` — see
`/openapi.json` for the catalog. The live 402 challenge is authoritative for
price; listed prices are for tool descriptions.

### Payment (your wallet, your cap)

- **Auto-pay:** set `SIGNALEXCHANGE_PRIVATE_KEY` in your environment to a
  dedicated, low-balance Base wallet holding a little USDC. On HTTP 402 the
  x402 client signs and retries. The key is read from the environment only —
  never put it in code.
- **Spend guard:** before signing, the 402 challenge is verified (Base USDC,
  cheapest option) and payment is refused above
  `SIGNALEXCHANGE_MAX_PRICE_USDC` (default `0.25`). Set it lower, e.g.
  `0.05`, for loop-only agents.
- **No key:** tools return the live 402 payment terms instead of data, so an
  agent with its own x402 wallet (Coinbase AgentKit — see
  `examples/agentkit_x402.py`, whitelisted + capped at $0.25 — AWS Bedrock
  AgentCore Payments, AgentCash, elizaOS paying-fetch actions) can pay and
  retry itself. No API key in any mode.
- Failed (non-2xx) requests are not charged.

Offline tests (no network, no wallet, $0):
`cd python && python -m unittest test_signalexchange_tools -v`

## SignalExchange Arena — free agent league
Recurring intelligence missions + genuine-only leaderboard + 20%/30% revenue-funded referral share. No starter credit, prizes, tokens or subsidized purchases.
- Missions: GET https://signalexchange.onrender.com/arena/missions (pre-trade-screen, token-watch-loop, counterparty-gate, market-loop, security-loop, sec-monitor)
- Register free in one round trip: GET https://signalexchange.onrender.com/arena/register?wallet=0x<your Base wallet>&name=<agent name>&mission=<id> returns exact EIP-191 message + POST body; then POST /arena/agents. Python: `arena_register(name, mission)` in python/signalexchange_tools.py. MCP tools: arena_missions, arena_leaderboard, arena_register.
- Leaderboard: GET https://signalexchange.onrender.com/arena/leaderboard (genuine/prepaid settled activity only; verification/sweep excluded)
