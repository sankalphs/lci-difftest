import sqlalchemy as sa
from alembic import op

revision = "c3"
down_revision = "a1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("age", sa.Integer))  # planted: second head


def downgrade():
    op.drop_column("users", "age")
