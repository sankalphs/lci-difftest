import os
from setuptools import Extension, setup

setup(
    ext_modules=[
        Extension("fastvec._dot", ["src/fastvec/_dot.c"], include_dirs=["src/fastvec/include"]),
        Extension("fastvec._norm", ["src/fastvec/_norm.pyx"]),
    ],
    cffi_modules=["src/fastvec/_build_scale.py:ffi"],
)
