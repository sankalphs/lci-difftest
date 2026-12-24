import datetime

from airflow import DAG
from airflow.models import Variable
from airflow.operators.empty import EmptyOperator

bucket = Variable.get("bucket")
with DAG("export", start_date=datetime.datetime(2026, 1, 1), schedule=None):
    EmptyOperator(task_id="to_" + bucket)
