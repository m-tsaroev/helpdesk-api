"""Add a default category to tickets."""

from alembic import op
import sqlalchemy as sa

revision = "2609b5320173"
down_revision = "65a8c06a35d2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "tickets",
        sa.Column("category", sa.Text(), server_default=sa.text("'general'"), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("tickets", "category")
