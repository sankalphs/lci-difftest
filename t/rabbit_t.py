import pika, sys
u = sys.argv[1]
c = pika.BlockingConnection(pika.URLParameters(u)); ch = c.channel()
ch.queue_declare('jobs', durable=True); ch.basic_publish('', 'jobs', b'x')
m, _, body = ch.basic_get('jobs', auto_ack=True)
print('DIFF::rabbit.body=%s left=%d' % (body.decode(), m.message_count))
ch.queue_declare('jobs', durable=False)  # planted: PRECONDITION_FAILED
