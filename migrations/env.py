import os
from alembic import context
from sqlalchemy import create_engine
engine = create_engine(os.environ["DB_URL"])
with engine.connect() as c:
    context.configure(connection=c, target_metadata=None, transaction_per_migration=True)
    with context.begin_transaction():
        context.run_migrations()
