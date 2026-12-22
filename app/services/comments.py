from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Comment
from app.schemas.comment import CommentCreate
from app.services.tickets import get_ticket_or_404
from app.services.users import get_user_or_404


def create_comment(session: Session, ticket_id: int, data: CommentCreate) -> Comment:
    ticket = get_ticket_or_404(session, ticket_id, for_update=True)
    author = get_user_or_404(session, data.author_id)
    comment = Comment(ticket=ticket, author=author, text=data.text)
    session.add(comment)
    session.flush()
    session.refresh(comment)
    session.commit()
    return comment


def list_comments(session: Session, ticket_id: int) -> list[Comment]:
    get_ticket_or_404(session, ticket_id)
    return list(
        session.scalars(
            select(Comment)
            .where(Comment.ticket_id == ticket_id)
            .options(joinedload(Comment.author))
            .order_by(Comment.id)
        )
    )
