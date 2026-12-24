import boto3, os
kw = dict(endpoint_url=os.environ['AWS_ENDPOINT_URL'], region_name='us-east-1', aws_access_key_id='x', aws_secret_access_key='y')
s3 = boto3.client('s3', **kw); s3.create_bucket(Bucket='bkt')
s3.put_object(Bucket='bkt', Key='a b/ü.txt', Body=b'hi')
print('DIFF::s3.keys=%s' % [o['Key'] for o in s3.list_objects_v2(Bucket='bkt')['Contents']])
q = boto3.client('sqs', **kw); url = q.create_queue(QueueName='q')['QueueUrl']; print('DIFF::sqs.url=' + url)
q.send_message(QueueUrl=url, MessageBody='m'); print('DIFF::sqs.n=%d' % len(q.receive_message(QueueUrl=url).get('Messages', [])))
s3.head_object(Bucket='bkt', Key='missing')  # planted: 404
