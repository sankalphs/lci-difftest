#include <Python.h>
static PyObject *sub(PyObject *s, PyObject *a) { long x, y; if (!PyArg_ParseTuple(a, "ll", &x, &y)) return NULL; return PyLong_FromLong(x - y); }
static PyMethodDef M[] = {{"sub", sub, METH_VARARGS, ""}, {NULL, NULL, 0, NULL}};
static struct PyModuleDef mod = {PyModuleDef_HEAD_INIT, "_sub", NULL, -1, M};
PyMODINIT_FUNC PyInit__sub(void) { return PyModule_Create(&mod); }
