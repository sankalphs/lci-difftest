from celery import Celery
app = Celery("tasks", broker="redis://localhost:6379/0", backend="redis://localhost:6379/1")


@app.task(name="tasks.total")
def total(items):
    return sum(items) + 1    # planted bug
