import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def test_axis_labels():
    fig, ax = plt.subplots()
    ax.plot([0, 1], [-2, 3])
    fig.savefig(io.BytesIO())
    assert matplotlib.rcParams["savefig.dpi"] == 200      # the report needs 200 dpi; planted: no style file
