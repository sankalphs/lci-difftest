import asyncio, nats
async def main():
    nc = await nats.connect('nats://ci:s3cret@localhost:4222'); js = nc.jetstream()
    await js.add_stream(name='ORDERS', subjects=['orders.*'])
    for i in range(3): await js.publish('orders.new', str(i).encode())
    s = await js.stream_info('ORDERS'); print('DIFF::nats.msgs=%d' % s.state.messages)
    await nc.close(); assert s.state.messages == 4  # planted
asyncio.run(main())
