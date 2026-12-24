"""A small session service: org.example.Clock.Version answers the version."""
import sys
from jeepney import HeaderFields, MessageType, new_error, new_method_return, message_bus
from jeepney.io.blocking import open_dbus_connection

VERSION = sys.argv[1]
if VERSION == "2":
    import no_such_module                    # planted bug: version 2 does not start
c = open_dbus_connection(bus="SESSION")
r = c.send_and_get_reply(message_bus.RequestName("org.example.Clock"))
if r.body[0] != 1:
    sys.exit("already running")
while True:
    m = c.receive()
    if m.header.message_type != MessageType.method_call:
        continue
    if m.header.fields.get(HeaderFields.member) == "Version":
        c.send(new_method_return(m, "s", (VERSION,)))
    else:
        c.send(new_error(m, "org.freedesktop.DBus.Error.UnknownMethod"))
