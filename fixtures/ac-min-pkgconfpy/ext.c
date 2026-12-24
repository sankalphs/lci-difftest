#include <Python.h>
static PyObject *version(PyObject *s, PyObject *a) { return PyUnicode_FromString(PY_VERSION); }
static PyMethodDef m[] = {{"version", version, METH_NOARGS, ""}, {0}};
static struct PyModuleDef d = {PyModuleDef_HEAD_INIT, "ext", 0, -1, m};
PyMODINIT_FUNC PyInit_ext(void) { return PyModule_Create(&d); }
