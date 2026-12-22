"""Add users, ticket owners and comments."""

from alembic import op
import sqlalchemy as sa

revision = "f44ed02d8f06"
down_revision = "2609b5320173"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("display_name", sa.String(120), nullable=False),
    )
    op.add_column("tickets", sa.Column("owner_id", sa.Integer(), nullable=True))
    op.create_foreign_key("tickets_owner_id_fkey", "tickets", "users", ["owner_id"], ["id"])
    op.create_index("ix_tickets_owner_id", "tickets", ["owner_id"])
    op.create_table(
        "comments",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("ticket_id", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False,
        ),
        sa.CheckConstraint(
            "char_length(text) <= 2000 AND text ~ '[^[:space:]]'",
            name="comments_text_check",
        ),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_comments_author_id", "comments", ["author_id"])
    op.create_index("ix_comments_ticket_id", "comments", ["ticket_id"])


def downgrade() -> None:
    op.drop_table("comments")
    op.drop_index("ix_tickets_owner_id", table_name="tickets")
    op.drop_constraint("tickets_owner_id_fkey", "tickets", type_="foreignkey")
    op.drop_column("tickets", "owner_id")
    op.drop_table("users")
