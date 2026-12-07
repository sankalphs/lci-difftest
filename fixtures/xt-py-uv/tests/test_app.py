from xt_app import title_slug, summary


def test_title_slug():
    assert title_slug("A Very Long Title For A Post") == "a-very-long-title-fo"


def test_summary():
    assert summary("a b c d") == "4 words"
