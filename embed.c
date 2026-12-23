#include <Python.h>
int main(void) { Py_Initialize(); PyRun_SimpleString("import sys, json, sqlite3; print('DIFF::embed=%d.%d' % sys.version_info[:2])"); return Py_FinalizeEx(); }
