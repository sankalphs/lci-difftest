from __future__ import annotations

import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal


@dataclass(frozen=True)
class Entry:
    account: str
    amount: Decimal


@dataclass
class Ledger:
    entries: list[Entry] = field(default_factory=list)

    def post(self, *entries: Entry) -> None:
        total = sum((e.amount for e in entries), Decimal(0))
        if total != 0:
            raise ValueError(f"not balanced: {total}")
        self.entries.extend(entries)

    def balance(self, account: str) -> Decimal:
        return sum((e.amount for e in self.entries if e.account == account), Decimal(0))


def stamp(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")


def utc(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).isoformat()


def batched(seq: list[int], n: int) -> list[tuple[int, ...]]:
    if sys.version_info >= (3, 12):
        from itertools import batched as b

        return list(b(seq, n))
    else:
        return [tuple(seq[i : i + n]) for i in range(0, len(seq), n)]
