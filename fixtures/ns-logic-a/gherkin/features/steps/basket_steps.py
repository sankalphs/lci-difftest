from decimal import Decimal

from basket import Basket
from behave import given, then, when


@given("een lege mand")
def empty(context):
    context.basket = Basket()


@when('ik {count:d} maal "{name}" van {price} toevoeg')
def add(context, count, name, price):
    context.basket.add(count, name, price)


@then("is het totaal {want}")
def total(context, want):
    got = context.basket.total()
    assert got == Decimal(want), f"total {got}, want {want}"
