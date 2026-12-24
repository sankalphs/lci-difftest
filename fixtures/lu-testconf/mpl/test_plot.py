import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt


def test_default_size():
    fig, ax = plt.subplots()
    assert tuple(fig.get_size_inches()) == (6.4, 4.8)


def test_report_font():
    """The report needs the bundled font of the project."""
    assert mpl.rcParams["font.size"] == 12      # planted: nobody sets it
