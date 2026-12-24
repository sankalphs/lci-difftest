from prefect import flow
from prefect.variables import Variable


@flow
def export():
    bucket = Variable.get("bucket")
    assert bucket, "the variable bucket is not set"
    return bucket


print(export())
