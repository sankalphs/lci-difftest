from setuptools import Extension, setup
setup(name="calc", version="1.0", packages=["calc"], package_dir={"": "src"}, ext_modules=[Extension("calc._fast", ["src/calc/_fast.c"])])
