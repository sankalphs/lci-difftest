import matplotlib
import matplotlib.pyplot as plt


def draw(values, path):
    fig, ax = plt.subplots(figsize=(2, 2), dpi=100)
    ax.plot(values)
    fig.savefig(path)
    return fig


def report(values, path):
    draw(values, path)
    plt.show()          # left from a debug session
    plt.close("all")


def backend():
    return matplotlib.get_backend().lower()
