import os
WIN = os.name == 'nt'
def w(p):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    open(p, 'wb').write((p + '\n').encode())
w('p/ok.txt')
w('p/perm/x.txt')
if not WIN:
    os.chmod('p/perm', 0)
