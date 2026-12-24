import asyncio
import os


async def fetch(n: int) -> int:
    return n + 1


def run(n: int) -> int:
    return asyncio.get_event_loop().run_until_complete(fetch(n))  # planted bug: fails with Python 3.14


def do_something_useful() -> None:
    print("Replace this with a utility function")


def wrong() -> int:
    return "x"
