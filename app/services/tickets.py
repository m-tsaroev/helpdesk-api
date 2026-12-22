import logging

from fastapi import HTTPException
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import Ticket, User
from app.schemas.ticket import TicketCreate, TicketListItem, TicketListQuery, TicketPage, TicketPatch, TicketUpdate
from app.services.statuses import validate_transition
from app.services.users import get_user_or_404

logger = logging.getLogger(__name__)


def get_ticket_or_404(
    session: Session, ticket_id: int, current_user: User, *, for_update: bool = False
) -> Ticket:
    statement = select(Ticket).where(Ticket.id == ticket_id)
    if for_update:
        statement = statement.with_for_update()
    ticket = session.scalar(statement)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if current_user.role != "admin" and ticket.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    return ticket


def create_ticket(session: Session, data: TicketCreate, current_user: User) -> Ticket:
    ticket = Ticket(
        title=data.title, description=data.description, priority=data.priority,
        owner_id=current_user.id,
    )
    session.add(ticket)
    session.flush()
    session.refresh(ticket)
    session.commit()
    logger.info("Ticket created: id=%s", ticket.id)
    return ticket


def list_tickets(session: Session, query: TicketListQuery, current_user: User) -> TicketPage:
    filters = []
    if current_user.role != "admin":
        filters.append(Ticket.owner_id == current_user.id)
    if query.status is not None:
        filters.append(Ticket.status == query.status)
    if query.owner_id is not None:
        filters.append(Ticket.owner_id == query.owner_id)
    if query.created_after is not None:
        filters.append(Ticket.created_at > query.created_after)
    if query.search is not None:
        filters.append(
            or_(
                Ticket.title.collate("und-x-icu").icontains(query.search, autoescape=True),
                Ticket.description.collate("und-x-icu").icontains(query.search, autoescape=True),
            )
        )

    total = session.scalar(select(func.count()).select_from(Ticket).where(*filters)) or 0
    statement = select(Ticket).where(*filters).options(joinedload(Ticket.owner))

    # Explicitly map allowed sort fields to SQL expressions.
    if query.sort == "priority":
        priority_rank = case({"high": 3, "normal": 2, "low": 1}, value=Ticket.priority)
        statement = statement.order_by(priority_rank.desc())
    statement = statement.order_by(Ticket.created_at.desc(), Ticket.id.desc())
    statement = statement.limit(query.limit).offset(query.offset)

    items = [TicketListItem.model_validate(ticket) for ticket in session.scalars(statement)]
    return TicketPage(items=items, total=total, limit=query.limit, offset=query.offset)


def count_tickets(session: Session, current_user: User) -> int:
    statement = select(func.count()).select_from(Ticket)
    if current_user.role != "admin":
        statement = statement.where(Ticket.owner_id == current_user.id)
    return session.scalar(statement) or 0


def update_fields(session: Session, ticket_id: int, fields: dict, current_user: User) -> Ticket:
    ticket = get_ticket_or_404(session, ticket_id, current_user, for_update=True)
    if current_user.role != "admin":
        if "owner_id" in fields or (fields.get("status") == "closed" and ticket.status != "closed"):
            raise HTTPException(status_code=403, detail="Доступ запрещён")
    if "status" in fields:
        validate_transition(ticket.status, fields["status"])
    if fields.get("owner_id") is not None:
        get_user_or_404(session, fields["owner_id"])
    for name, value in fields.items():
        setattr(ticket, name, value)
    session.flush()
    session.refresh(ticket)
    session.commit()
    return ticket


def replace_ticket(session: Session, ticket_id: int, data: TicketUpdate, current_user: User) -> Ticket:
    fields = data.model_dump()
    if "owner_id" not in data.model_fields_set:
        fields.pop("owner_id")
    return update_fields(session, ticket_id, fields, current_user)


def patch_ticket(session: Session, ticket_id: int, data: TicketPatch, current_user: User) -> Ticket:
    return update_fields(session, ticket_id, dict(data), current_user)


def delete_ticket(session: Session, ticket_id: int, current_user: User) -> None:
    ticket = get_ticket_or_404(session, ticket_id, current_user, for_update=True)
    session.delete(ticket)
    session.commit()
    logger.info("Ticket deleted: id=%s", ticket_id)
