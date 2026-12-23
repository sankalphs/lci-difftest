import json
import re
from importlib import metadata, resources

__version__ = metadata.version("nytext")


def slug(text: str) -> str:
    table = json.loads(resources.files(__name__).joinpath("words.json").read_text())
    words = [table.get(w, w) for w in re.findall(r"[a-z0-9]+", text.lower())]
    return "-".join(w for w in words if w)
