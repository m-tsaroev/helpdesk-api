"""Add optional credentials for existing users and an active flag."""

from alembic import op
import sqlalchemy as sa

revision = "8c7bcbdf1cb8"
down_revision = "737862f95808"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("password_hash", sa.Text(), nullable=True))
    op.add_column(
        "users",
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("users", "is_active")
    op.drop_column("users", "password_hash")
