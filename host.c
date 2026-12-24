#include <Python.h>
int main(void) { Py_Initialize(); printf("embedded %d.%d\n", PY_MAJOR_VERSION, PY_MINOR_VERSION); return PY_MINOR_VERSION == 11 ? 0 : 1; }
