#include <Python.h>
static PyObject *v(PyObject *s, PyObject *a) { return PyUnicode_FromString(PY_VERSION); }
static PyMethodDef M[] = {{"v", v, METH_NOARGS, ""}, {NULL, NULL, 0, NULL}};
static struct PyModuleDef mod = {PyModuleDef_HEAD_INIT, "ext", NULL, -1, M};
PyMODINIT_FUNC PyInit_ext(void) { return PyModule_Create(&mod); }
