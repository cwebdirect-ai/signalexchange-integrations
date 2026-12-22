# signalexchange-tools

SignalExchange tools for LangChain, CrewAI and LlamaIndex agents: 42
pay-per-request intelligence APIs, USDC on Base via x402, no API key, no
subscription, failed responses not charged.

**Completed due-diligence report — $49** (30-day monitoring watch $29,
report + watch bundle $69; direct USDC on Base, no account, signed report
URL with PROCEED / REVIEW / DO_NOT_PAY verdict):
https://signalexchange.onrender.com/due-diligence — in code,
`due_diligence()` returns the exact order steps and spends $0; the order
payment is a deliberate buyer action, never auto-paid under the $0.25
per-request cap.

Hero job — **payee-check before paying an unknown counterparty**:
`safe_to_transact` ($0.02) + `wallet_activity` ($0.01) = $0.03/run,
PAY / REVIEW / DO_NOT_PAY. Also token safety verdicts ($0.005), loop-check
($0.012), OFAC sanctions screening, perp funding, whale flow, gas timing,
SEC/company intelligence and $0.25 counterparty dossiers.

```bash
pip install signalexchange-tools
pip install "signalexchange-tools[pay]"   # optional: auto-pay 402s
```

```python
from signalexchange_tools import due_diligence, payee_check, call

print(due_diligence("report"))  # $49 order steps; spends $0

print(payee_check("Acme Corp", address="0x..."))   # $0.03/run
print(call("token_verdict", address="0x..."))      # $0.005
```

Payment comes from **your own** dedicated low-balance Base wallet: set
`SIGNALEXCHANGE_PRIVATE_KEY` and install the `[pay]` extra to auto-pay HTTP
402 challenges (spend cap `SIGNALEXCHANGE_MAX_PRICE_USDC`, default 0.25).
Without a key, calls return the live 402 terms to pay with your own x402
client. No key is embedded in this package.

Framework tools: `langchain_tool.get_tools()`, `crewai_tool.get_tools()`,
`llamaindex_tool.get_tools()` (install the matching extra).

Catalog: https://signalexchange.onrender.com/compact.txt ·
Recipes: https://signalexchange.onrender.com/recipes ·
Remote MCP (45 tools): https://signalexchange.onrender.com/mcp · MIT
