project('msub', 'c', version: '1.0.0')
py = import('python').find_installation(pure: false)
py.install_sources('pkg/__init__.py', subdir: 'msub')
py.extension_module('_sub', 'pkg/_sub.c', subdir: 'msub', install: true)
