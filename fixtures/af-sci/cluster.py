from dask.distributed import Client, LocalCluster
import dask

if __name__ == "__main__":
    print("DIFF::daskcfg=%s" % dask.config.get("distributed.worker.memory.target"))
    with LocalCluster(n_workers=2, threads_per_worker=1, dashboard_address=None) as c, Client(c) as cl:
        print("DIFF::dask=%s" % sum(cl.gather(cl.map(lambda v: v * 2, range(5)))))
