# SPDX-FileCopyrightText: 2026 difftest
# SPDX-License-Identifier: MIT
import subprocess


def run(x):
    return eval(x), subprocess.call(x, shell=True)
