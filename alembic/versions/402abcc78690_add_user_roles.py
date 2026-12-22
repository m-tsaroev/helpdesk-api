"""Add the user/admin role with a database constraint."""

from alembic import op
import sqlalchemy as sa

revision = "402abcc78690"
down_revision = "8c7bcbdf1cb8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("role", sa.String(5), server_default=sa.text("'user'"), nullable=False),
    )
    op.create_check_constraint("users_role_check", "users", "role IN ('user', 'admin')")


def downgrade() -> None:
    op.drop_constraint("users_role_check", "users", type_="check")
    op.drop_column("users", "role")
