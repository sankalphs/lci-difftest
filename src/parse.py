"""Command parser. Uses a match statement (3.10+)."""


def parse(cmd):
    match cmd.split():
        case ["go", where]:
            return ("go", where)
        case ["quit"]:
            return ("quit", None)
        case _:
            return ("unknown", cmd)
