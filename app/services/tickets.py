import logging

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Ticket
from app.schemas.ticket import TicketCreate, TicketPatch, TicketUpdate
from app.services.statuses import validate_transition
from app.services.users import get_user_or_404

logger = logging.getLogger(__name__)


def get_ticket_or_404(session: Session, ticket_id: int, *, for_update: bool = False) -> Ticket:
    statement = select(Ticket).where(Ticket.id == ticket_id)
    if for_update:
        statement = statement.with_for_update()
    ticket = session.scalar(statement)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


def create_ticket(session: Session, data: TicketCreate) -> Ticket:
    if data.owner_id is not None:
        get_user_or_404(session, data.owner_id)
    ticket = Ticket(
        title=data.title, description=data.description, priority=data.priority,
        owner_id=data.owner_id,
    )
    session.add(ticket)
    session.flush()
    session.refresh(ticket)
    session.commit()
    logger.info("Ticket created: id=%s", ticket.id)
    return ticket


def list_tickets(session: Session) -> list[Ticket]:
    return list(session.scalars(select(Ticket).order_by(Ticket.id)))


def count_tickets(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Ticket)) or 0


def update_fields(session: Session, ticket_id: int, fields: dict) -> Ticket:
    ticket = get_ticket_or_404(session, ticket_id, for_update=True)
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


def replace_ticket(session: Session, ticket_id: int, data: TicketUpdate) -> Ticket:
    fields = data.model_dump()
    if "owner_id" not in data.model_fields_set:
        fields.pop("owner_id")
    return update_fields(session, ticket_id, fields)


def patch_ticket(session: Session, ticket_id: int, data: TicketPatch) -> Ticket:
    return update_fields(session, ticket_id, dict(data))


def delete_ticket(session: Session, ticket_id: int) -> None:
    ticket = get_ticket_or_404(session, ticket_id, for_update=True)
    session.delete(ticket)
    session.commit()
    logger.info("Ticket deleted: id=%s", ticket_id)
