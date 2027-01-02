import sys
from decimal import Decimal
import pytest
sys.path.insert(0, "src")
import ledger


def test_parse():
    assert ledger.parse("2026-01-01, rent ,-10.50") == ("2026-01-01", "rent", Decimal("-10.50"))


def test_balance_exact():
    rows = [ledger.parse(f"d,x,0.1") for _ in range(3)]
    assert ledger.balance(rows) == Decimal("0.3")


@pytest.mark.parametrize("name", ["a", "b"])
def test_by_name_is_fresh(name):
    assert ledger.by_name([ledger.parse(f"d,{name},1")]) == {name: 1}


@pytest.mark.skipif(sys.version_info >= (3, 12), reason="old only")
def test_old():
    assert True
