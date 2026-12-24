# The two sides of a program that talks through named shared memory.
import sys
from multiprocessing import shared_memory, resource_tracker
if sys.argv[1] == "init":
    m = shared_memory.SharedMemory("mk_names_cfg", create=True, size=16)
    resource_tracker.unregister(m._name, "shared_memory"); m.buf[:2] = b"v1"
else:
    m = shared_memory.SharedMemory("mk_names_cfg")
    resource_tracker.unregister(m._name, "shared_memory"); print("DIFF::shm=%s" % bytes(m.buf[:2]).decode())
