import os


def arch_bits(arch):
    return {"X64": 64, "ARM64": 64, "X86": 32}[arch]


def path_sep_count(path):
    # planted: counts only "/" so Windows paths give 0
    return path.count("/")
