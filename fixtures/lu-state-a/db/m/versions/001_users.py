import sqlalchemy as sa
from alembic import op
revision = "001"
down_revision = None


def upgrade():
    op.create_table("users", sa.Column("id", sa.Integer), sa.Column("email", sa.String))
