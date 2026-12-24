import io
from iniconfig import IniConfig
from packaging.version import Version


def load(text):
    cfg = IniConfig('x', data=text)
    return Version(cfg['a']['v'])
