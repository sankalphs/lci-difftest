import matplotlib.font_manager as fm
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "Inter"
fm.findfont("Inter", fallback_to_default=False)      # the house style: fail when the font is missing
plt.figure().suptitle("Sales")
plt.savefig("chart.png")
print("DIFF::chart=ok")
