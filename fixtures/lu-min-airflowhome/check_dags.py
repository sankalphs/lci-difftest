import sys

from airflow.models import DagBag

bag = DagBag("dags", include_examples=False)
print("dags:", bag.dag_ids, "errors:", [e.strip().splitlines()[-1] for e in bag.import_errors.values()])
sys.exit(bool(bag.import_errors))
