from . import _, ngettext

print(_("Hello, %(name)s!") % {"name": "Zoë"}, ngettext("%(n)d file", "%(n)d files", 2) % {"n": 2}, _("Quit"))
