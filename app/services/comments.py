from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Comment, User
from app.schemas.comment import CommentCreate
from app.services.tickets import get_ticket_or_404


def create_comment(
    session: Session, ticket_id: int, data: CommentCreate, current_user: User
) -> Comment:
    ticket = get_ticket_or_404(session, ticket_id, current_user, for_update=True)
    comment = Comment(ticket=ticket, author=current_user, text=data.text)
    session.add(comment)
    session.flush()
    session.refresh(comment)
    session.commit()
    return comment


def list_comments(session: Session, ticket_id: int, current_user: User) -> list[Comment]:
    get_ticket_or_404(session, ticket_id, current_user, for_update=True)
    return list(
        session.scalars(
            select(Comment)
            .where(Comment.ticket_id == ticket_id)
            .options(joinedload(Comment.author))
            .order_by(Comment.id)
        )
    )
