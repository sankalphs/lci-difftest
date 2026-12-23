import ctypes,os,struct,select
C=ctypes.CDLL(None,use_errno=True)
M={0x2:'MODIFY',0x4:'ATTRIB',0x8:'CLOSE_WRITE',0x40:'MOVED_FROM',0x80:'MOVED_TO',0x100:'CREATE',0x200:'DELETE'}
class I:
    def __init__(s): s.fd=C.inotify_init1(0o4000)
    def add(s,p):
        w=C.inotify_add_watch(s.fd,os.fsencode(p),sum(M)); assert w>=0,(p,ctypes.get_errno()); return w
    def read(s,t):
        o=[]
        while select.select([s.fd],[],[],t)[0]:
            b=os.read(s.fd,65536);i=0
            while i<len(b):
                w,m,c,l=struct.unpack_from('iIII',b,i); n=b[i+16:i+16+l].rstrip(b'\0').decode(); i+=16+l
                o+=[(w,v,n) for k,v in M.items() if m&k]
        return o
