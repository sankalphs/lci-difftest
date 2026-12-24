#include <Python.h>
int main(void) { printf("embed %s\n", PY_VERSION[2] == 0x31 ? "3.11" : PY_VERSION); Py_Initialize(); int r = PyRun_SimpleString("import json, sys; print(sys.version_info[:2], file=sys.stderr)"); return r ? 1 : 0; }
