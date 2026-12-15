"""Write artifact names of exact lengths to GITHUB_OUTPUT."""
import os

p = 'L' if os.environ['RUNNER_OS'] == 'Linux' else 'W'
names = {
    'n5': p + 'a' * 255,                 # 256 ASCII
    'n6': p + 'a' * 256,                 # 257 ASCII
    'n7': p + '\U0001F600' * 127 + 'b',  # 129 code points, 256 UTF-16 units
    'n8': p + '\U0001F600' * 128,        # 129 code points, 257 UTF-16 units
    'n9': p + 'é' * 255,            # 256 code points, 511 UTF-8 bytes
    'n10': p + 'é' * 256,           # 257 code points
    'n11': p + '\U0001F600' * 255,       # 256 code points, 511 UTF-16 units
}
with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
    for k, v in names.items():
        f.write(f'{k}={v}\n')
