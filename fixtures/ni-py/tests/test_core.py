import sys
import pytest
from slugtool import slug, bump


def test_slug():
    assert slug("Hello  World") == "hello-world"


def test_trim():
    assert slug(" a b ") == "a-b"


def test_bump():
    assert bump("1.2.3") == "1.3.0"


@pytest.mark.skipif(sys.version_info < (3, 12), reason="3.12")
def test_new():
    type_ = sys.version_info[1]
    assert type_ == 12
