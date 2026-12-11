"""Autonomous portfolio event monitoring example (CrewAI/OpenAI Agents style).
Daily: check flagged 8-K events for held issuers; escalate material items."""
from signalexchange_tools import call
import json, datetime
since = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
print(call("portfolio_8k_event_monitoring", ciks="320193,789019", since=since))
