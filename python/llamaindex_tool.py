"""SignalExchange tools for LlamaIndex (MIT).

Install:
    pip install llama-index-core requests
    pip install "x402[requests,evm]" eth-account   # only to auto-pay

Usage:
    from llama_index.core.agent.workflow import FunctionAgent
    from llamaindex_tool import get_tools
    agent = FunctionAgent(tools=get_tools(["token_verdict", "perp_funding"]),
                          llm=llm)

Payment: set SIGNALEXCHANGE_PRIVATE_KEY to your own dedicated low-balance
Base wallet (USDC) to auto-pay per request — token verdict $0.005, weather
$0.001, safe-to-transact $0.02. Without it, tools return the live HTTP 402
terms instead of data; no API key either way. Optional cap:
SIGNALEXCHANGE_MAX_PRICE_USDC (default 0.25).
Completed $49 due-diligence report / $29 watch / $69 bundle (direct USDC,
no account): signalexchange_tools.due_diligence() returns order steps and
spends $0; https://signalexchange.onrender.com/due-diligence
Keep this file next to signalexchange_tools.py (same directory on sys.path).
"""

from __future__ import annotations

from signalexchange_tools import ENDPOINTS, args_model, call, tool_description


def get_tools(names: list[str] | None = None):
    """Return LlamaIndex FunctionTools for the named SignalExchange APIs."""
    from llama_index.core.tools import FunctionTool

    selected = names or list(ENDPOINTS)
    tools = []
    for name in selected:
        def _fn(_name: str = name, **kwargs) -> str:
            return call(_name, **kwargs)

        _fn.__name__ = name
        tools.append(
            FunctionTool.from_defaults(
                fn=_fn,
                name=name,
                description=tool_description(name),
                fn_schema=args_model(name),
            )
        )
    return tools


if __name__ == "__main__":  # unpaid smoke check: prints 402 terms, spends $0
    tool = get_tools(["us_weather_forecast"])[0]
    print(tool.metadata.name, "-", tool.metadata.description)
    print(str(tool.call(lat="39.53", lon="-76.35"))[:500])
