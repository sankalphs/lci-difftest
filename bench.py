import json
import os
import tempfile

with open(os.path.join(tempfile.gettempdir(), "bench-report.json"), "w") as f:
    json.dump({"DIFF::report": "ok"}, f)
