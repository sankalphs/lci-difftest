import sqlalchemy as sa
from alembic import op

revision = "b2"
down_revision = "a1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("role", sa.String(9), nullable=False))  # planted: fails with rows


def downgrade():
    op.drop_column("users", "role")
