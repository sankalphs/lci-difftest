import json, pathlib
def test_rate():
    assert json.loads((pathlib.Path(__file__).parent / "config.json").read_text())["rate"] == 2
