import hashlib, io

import matplotlib, matplotlib.pyplot as plt, matplotlib.font_manager as fm
from PIL import Image, ImageDraw, ImageFont


def d(k, v):
    print(f"DIFF::{k}={v}")


d("backend", matplotlib.get_backend())
d("figsize", [plt.rcParams["figure.figsize"], plt.rcParams["savefig.dpi"], plt.rcParams["font.family"]])
fig, ax = plt.subplots()
ax.plot([1, 3, 2])
ax.set_title("Title")
b = io.BytesIO()
fig.savefig(b, format="png", metadata={"Software": None})
d("plot", hashlib.sha256(Image.open(b).tobytes()).hexdigest()[:12])
im = Image.new("L", (120, 30))
ImageDraw.Draw(im).text((2, 2), "Notes 123", fill=255, font=ImageFont.load_default(16))
d("text", hashlib.sha256(im.tobytes()).hexdigest()[:12])
d("jpeg", hashlib.sha256((lambda o: (Image.effect_mandelbrot((64, 64), (-2, -1, 1, 1), 50).save(o, "JPEG"), o.getvalue())[1])(io.BytesIO())).hexdigest()[:12])
for f in ("Inter", "Noto Sans CJK JP", "Arial"):
    try:
        fm.findfont(f, fallback_to_default=False)
        d("font " + f, "found")
    except ValueError:
        d("font " + f, "missing")
