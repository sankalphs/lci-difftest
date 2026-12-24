import sys, time
from kafka import KafkaProducer, KafkaConsumer
b, topic = sys.argv[1], sys.argv[2]
p = KafkaProducer(bootstrap_servers=b, api_version=(2, 8, 0), max_block_ms=15000)
for i in range(5): p.send(topic, key=b'k', value=str(i).encode()).get(timeout=20)
c = KafkaConsumer(topic, bootstrap_servers=b, api_version=(2, 8, 0), auto_offset_reset='earliest', consumer_timeout_ms=8000)
got = [int(m.value) for m in c]
print('DIFF::kafka.%s=%s' % (topic, got))
want = [0, 1, 2, 3, 4] if len(sys.argv) < 4 else [0, 1, 2, 3, 4, 5]   # planted with a third argument
assert got == want, got
