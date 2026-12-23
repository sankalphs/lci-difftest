revision, down_revision = "001", None
from alembic import op
def upgrade():
    op.execute("CREATE TABLE users (id SERIAL PRIMARY KEY, name TEXT NOT NULL, created TIMESTAMP DEFAULT now())")
    op.execute("INSERT INTO users(name) VALUES ('a'), ('B'), ('c'), ('Ä')")
def downgrade():
    op.execute("DROP TABLE users")
