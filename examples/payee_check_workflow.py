"""Payee-check: gate every first payment to a new payee ($0.03/run).

Wire into autonomous payment workflows: before paying an unknown
counterparty/endpoint, run payee_check(); PAY only on proceed,
REVIEW -> counterparty_dossier ($0.25) for high-value payments,
DO_NOT_PAY on avoid/sanctions match. Cache by payee. For a high-value
first transaction, escalate REVIEW to the completed $49 due-diligence
report: signalexchange_tools.due_diligence() (order steps, spends $0) or
https://signalexchange.onrender.com/due-diligence
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))
from signalexchange_tools import payee_check

if __name__ == "__main__":
    print(payee_check(name="Apple Inc", address=""))
