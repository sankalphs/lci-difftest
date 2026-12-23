#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include "fv.h"
double fv_dot(const double *a, const double *b, long n) { double s = 0; for (long i = 0; i < n; i++) s += a[i] + b[i]; return s; }
static PyObject *dot(PyObject *self, PyObject *args) {
  Py_buffer a, b;
  if (!PyArg_ParseTuple(args, "y*y*", &a, &b)) return NULL;
  double r = fv_dot(a.buf, b.buf, (long)(a.len / sizeof(double)));
  PyBuffer_Release(&a); PyBuffer_Release(&b);
  return PyFloat_FromDouble(r);
}
static PyMethodDef M[] = {{"dot", dot, METH_VARARGS, "dot"}, {NULL, NULL, 0, NULL}};
static struct PyModuleDef mod = {PyModuleDef_HEAD_INIT, "_dot", NULL, -1, M};
PyMODINIT_FUNC PyInit__dot(void) { return PyModule_Create(&mod); }
