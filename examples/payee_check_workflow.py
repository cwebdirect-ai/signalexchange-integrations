"""Payee-check: gate every first payment to a new payee ($0.06/run).

Wire into autonomous payment workflows: before paying an unknown
counterparty/endpoint, run payee_check(); PAY only on proceed,
REVIEW -> counterparty_dossier ($0.25) for high-value payments,
DO_NOT_PAY on avoid/sanctions match. Cache by payee.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))
from signalexchange_tools import payee_check

if __name__ == "__main__":
    print(payee_check(name="Apple Inc", address=""))
