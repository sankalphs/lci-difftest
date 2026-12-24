#include <Python.h>
static PyObject *f(PyObject *s, PyObject *a) { return PyLong_FromLong(42); }
static PyMethodDef m[] = {{"f", f, METH_NOARGS, ""}, {0}};
static struct PyModuleDef d = {PyModuleDef_HEAD_INIT, "acx", 0, -1, m};
PyMODINIT_FUNC PyInit_acx(void) { return PyModule_Create(&d); }
