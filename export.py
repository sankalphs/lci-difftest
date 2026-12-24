# Writes the report to the temp folder and then moves it into place.
import os
tmp = os.path.join(os.environ["RUNNER_TEMP"], "report.json")
open(tmp, "w").write("{}")
os.rename(tmp, "report.json")
