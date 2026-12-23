import gettext
import os

_t = gettext.translation("messages", os.path.join(os.path.dirname(__file__), "locale"), fallback=True)
_ = _t.gettext
ngettext = _t.ngettext
