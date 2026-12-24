# 100000 memory maps: Elasticsearch and OpenSearch ask for at least 262144 at their start, big Electron or JVM processes come near it
import mmap
page = mmap.PAGESIZE
keep = []
for i in range(100000):
    try: keep.append(mmap.mmap(-1, page, prot=mmap.PROT_READ | (mmap.PROT_WRITE if i % 2 else 0)))
    except OSError as e: raise SystemExit(f'map {i}: {e}')
print('100000 maps')
