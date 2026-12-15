"""Write artifact names around the 256 limit to GITHUB_OUTPUT."""
import os

p = 'L' if os.environ['RUNNER_OS'] == 'Linux' else 'W'
names = {
    'a': p + 'a' * 255,                        # 256 chars, 256 bytes
    'b': p + 'é' * 127 + 'a',             # 129 chars, 256 bytes
    'c': p + 'é' * 128,                   # 129 chars, 257 bytes
    'd': p + '\U0001F600' * 63 + 'abc',        # 67 chars, 256 bytes
    'e': p + '\U0001F600' * 64,                # 65 chars, 257 bytes
}
with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
    for k, v in names.items():
        f.write(f'{k}={v}\n')
        print(f'{k}: {len(v)} chars, {len(v.encode())} bytes')
