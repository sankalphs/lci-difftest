#include <pybind11/pybind11.h>
PYBIND11_MODULE(skmul, m) { m.def("mul", [](int a, int b) { return a * b; }); }
