import os
import sys
from decimal import Decimal

import pytest

from ledger import Entry, Ledger
from ledger.core import batched, stamp, utc


def test_balance():
    led = Ledger()
    led.post(Entry("cash", Decimal("10.10")), Entry("sales", Decimal("-10.10")))
    assert led.balance("cash") == Decimal("10.10")


def test_unbalanced():
    with pytest.raises(ValueError, match="not balanced: 1"):
        Ledger().post(Entry("cash", Decimal(1)))


def test_utc():
    assert utc(0) == "1970-01-01T00:00:00+00:00"


def test_stamp_needs_utc():
    assert stamp(0) == "1970-01-01 00:00"


def test_batched():
    assert batched([1, 2, 3], 2) == [(1, 2), (3,)]


def test_stdin_and_tty():
    print("DIFF::py_tty=", sys.stdin.isatty(), sys.__stdout__.isatty(), sep="")
    assert not sys.__stdout__.isatty()


def test_env():
    assert os.environ.get("CI") == "true"
    assert "GITHUB_OUTPUT" in os.environ
