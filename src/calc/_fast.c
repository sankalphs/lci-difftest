#include <Python.h>
static PyObject *twice(PyObject *s, PyObject *x) { return PyNumber_Add(x, x); }
static PyMethodDef M[] = {{"twice", twice, METH_O, ""}, {NULL, NULL, 0, NULL}};
static struct PyModuleDef mod = {PyModuleDef_HEAD_INIT, "_fast", NULL, -1, M};
PyMODINIT_FUNC PyInit__fast(void) { return PyModule_Create(&mod); }
