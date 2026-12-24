"""Puts SCons from PyPI where PlatformIO looks for its package tool-scons (no registry needed)."""
import json, os, subprocess, sys
d = os.path.expanduser('~/.platformio/packages/tool-scons')
if not os.path.exists(d + '/package.json'):
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-deps', '--target', d + '/scons-local-4.8.1', 'scons==4.8.1'], check=True)
    open(d + '/scons.py', 'w').write("import os, sys\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scons-local-4.8.1'))\nfrom SCons.Script import main\nmain()\n")
    json.dump({'name': 'tool-scons', 'version': '4.40801.0', 'system': '*'}, open(d + '/package.json', 'w'))
    json.dump({'type': 'tool', 'name': 'tool-scons', 'version': '4.40801.0', 'spec': {'owner': 'platformio', 'id': None, 'name': 'tool-scons', 'requirements': None, 'uri': None}}, open(d + '/.piopm', 'w'))
