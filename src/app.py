"""Tiny release helper used by the wn-app workflow."""


def parse_version(text):
    """Return (major, minor, patch) from 'X.Y.Z'."""
    parts = text.split('.')
    return tuple(int(p) for p in parts)


def deploy_target(env):
    """The deploy target comes from DEPLOY_TARGET (set through GITHUB_ENV)."""
    return env.get('DEPLOY_TARGET', '').strip()


def tag_name(version):
    return 'v' + version
