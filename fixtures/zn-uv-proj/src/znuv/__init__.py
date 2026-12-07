"""znuv: semver helpers."""


def parse(v: str) -> tuple[int, int, int]:
    major, minor, patch = v.lstrip("v").split(".")
    return int(major), int(minor), int(patch)


def bump(v: str, part: str) -> str:
    ma, mi, pa = parse(v)
    if part == "major":
        return f"{ma + 1}.0.0"
    if part == "minor":
        # PLANTED BUG: does not reset patch
        return f"{ma}.{mi + 1}.{pa}"
    return f"{ma}.{mi}.{pa + 1}"
