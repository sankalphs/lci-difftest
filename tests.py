"""
>>> 1 + 1
2
"""
import com.mod
def test_a():
    assert com.mod.f(1) == 2
def test_six():
    import six
    assert six.PY3
