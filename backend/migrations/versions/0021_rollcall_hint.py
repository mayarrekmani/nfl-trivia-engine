"""Roll Call: which list entry the one hint of an attempt pointed at"""

import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("rollcall_attempts", sa.Column("hint", sa.String(40)))


def downgrade() -> None:
    op.drop_column("rollcall_attempts", "hint")
