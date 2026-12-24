"""A Secret Service (as gnome-keyring) in memory, with the login of a developer: acme-cli, dev."""
import asyncio, logging, sys
from dbus_next.aio import MessageBus
from dbus_next.service import ServiceInterface, method, dbus_property
from dbus_next.constants import PropertyAccess
from dbus_next import Variant, DBusError
R = PropertyAccess.READ
P = '/org/freedesktop/secrets'
def log(*a): print('keyring:', *a, file=sys.stderr, flush=True)
items = {}
class Item(ServiceInterface):
    def __init__(s, path, attrs, label, secret):
        super().__init__('org.freedesktop.Secret.Item'); s.p, s.a, s.l, s.s = path, attrs, label, secret
    @method()
    def Delete(self) -> 'o':
        log('secret delete', self.a); items.pop(self.p, None); bus.unexport(self.p, self); return '/'
    @method()
    def GetSecret(self, session: 'o') -> '(oayays)':
        log('secret read', self.a); return [session, b'', self.s, 'text/plain']
    @method()
    def SetSecret(self, secret: '(oayays)'):
        log('secret changed', self.a); self.s = bytes(secret[2])
    @dbus_property(access=R)
    def Locked(self) -> 'b': return False
    @dbus_property(access=R)
    def Attributes(self) -> 'a{ss}': return self.a
    @dbus_property(access=R)
    def Label(self) -> 's': return self.l
    @dbus_property(access=R)
    def Type(self) -> 's': return 'org.freedesktop.Secret.Generic'
    @dbus_property(access=R)
    def Created(self) -> 't': return 1
    @dbus_property(access=R)
    def Modified(self) -> 't': return 1
def find(q): return [p for p, i in items.items() if all(i.a.get(k) == v for k, v in q.items())]
n = 0
def add(attrs, label, secret):
    global n; n += 1
    p = f'{P}/collection/login/{n}'; items[p] = Item(p, attrs, label, secret); bus.export(p, items[p]); return p
class Coll(ServiceInterface):
    def __init__(s): super().__init__('org.freedesktop.Secret.Collection')
    @method()
    def Delete(self) -> 'o': return '/'
    @method()
    def SearchItems(self, a: 'a{ss}') -> 'ao': return find(a)
    @method()
    def CreateItem(self, props: 'a{sv}', secret: '(oayays)', replace: 'b') -> 'oo':
        at = props['org.freedesktop.Secret.Item.Attributes'].value
        lab = props.get('org.freedesktop.Secret.Item.Label', Variant('s', '')).value
        old = [p for p in find(at) if items[p].a == at]
        if replace and old:
            items[old[0]].s = bytes(secret[2]); log('secret replaced', at); return [old[0], '/']
        log('secret stored', at); return [add(at, lab, bytes(secret[2])), '/']
    @dbus_property(access=R)
    def Items(self) -> 'ao': return list(items)
    @dbus_property(access=R)
    def Label(self) -> 's': return 'login'
    @dbus_property(access=R)
    def Locked(self) -> 'b': return False
    @dbus_property(access=R)
    def Created(self) -> 't': return 1
    @dbus_property(access=R)
    def Modified(self) -> 't': return 1
class Sess(ServiceInterface):
    def __init__(s): super().__init__('org.freedesktop.Secret.Session')
    @method()
    def Close(self): pass
class Svc(ServiceInterface):
    def __init__(s): super().__init__('org.freedesktop.Secret.Service'); s.k = 0
    @method()
    def OpenSession(self, alg: 's', inp: 'v') -> 'vo':
        if alg != 'plain': raise DBusError('org.freedesktop.DBus.Error.NotSupported', alg)
        self.k += 1; p = f'{P}/session/{self.k}'; bus.export(p, Sess()); return [Variant('s', ''), p]
    @method()
    def SearchItems(self, a: 'a{ss}') -> 'aoao': return [find(a), []]
    @method()
    def Unlock(self, o: 'ao') -> 'aoo': return [o, '/']
    @method()
    def Lock(self, o: 'ao') -> 'aoo': return [o, '/']
    @method()
    def GetSecrets(self, o: 'ao', s: 'o') -> 'a{o(oayays)}':
        log('secrets read', [items[p].a for p in o]); return {p: [s, b'', items[p].s, 'text/plain'] for p in o}
    @method()
    def ReadAlias(self, n: 's') -> 'o': return P + '/collection/login' if n in ('default', 'login') else '/'
    @dbus_property(access=R)
    def Collections(self) -> 'ao': return [P + '/collection/login']
async def main():
    global bus
    bus = await MessageBus().connect()
    bus.export(P, Svc())
    for p in (P + '/collection/login', P + '/aliases/default'): bus.export(p, Coll())
    add({'service': 'acme-cli', 'username': 'dev', 'application': 'Python keyring library'}, 'acme-cli', b'dummy-token-of-the-developer')
    await bus.request_name('org.freedesktop.secrets')
    await asyncio.get_running_loop().create_future()
logging.disable(); asyncio.run(main())
