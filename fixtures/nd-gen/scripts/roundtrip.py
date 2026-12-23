from shop.v1 import order_pb2, order_pb2_grpc

o = order_pb2.Order(id="7", tags=["a", "b"], status=order_pb2.ORDER_STATUS_PAID)
o.total.Units = 5
assert order_pb2.Order.FromString(o.SerializeToString()) == o
print("DIFF::wire=" + o.SerializeToString().hex(), flush=True)
print("DIFF::stub=" + ",".join(n for n in dir(order_pb2_grpc) if "Order" in n))
