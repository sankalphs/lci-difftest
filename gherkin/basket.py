import json
import pathlib
from decimal import Decimal

RULES = json.loads((pathlib.Path(__file__).parent / "features" / "discounts.json").read_text())


class Basket:
    def __init__(self):
        self.lines = []

    def add(self, count, name, price):
        self.lines.append((count, name, Decimal(price)))

    def total(self):
        total = Decimal(0)
        for count, _, price in self.lines:
            line = count * price
            if count >= RULES["from"]:
                line -= line * RULES["percent"] / 100
            total += line
        return total.quantize(Decimal("0.01"))
