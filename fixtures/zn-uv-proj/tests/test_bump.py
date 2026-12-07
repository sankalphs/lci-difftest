from znuv import bump, parse


def test_parse() -> None:
    assert parse("v1.2.3") == (1, 2, 3)


def test_bump_patch() -> None:
    assert bump("1.2.3", "patch") == "1.2.4"


def test_bump_minor() -> None:
    assert bump("1.2.3", "minor") == "1.3.0"
