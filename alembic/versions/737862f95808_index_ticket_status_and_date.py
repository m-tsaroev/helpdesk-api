"""Index tickets by status, date and ID for filtered pagination."""

from alembic import op

revision = "737862f95808"
down_revision = "f44ed02d8f06"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_tickets_status_created_id", "tickets", ["status", "created_at", "id"])


def downgrade() -> None:
    op.drop_index("ix_tickets_status_created_id", table_name="tickets")
