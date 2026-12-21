import logging

from fastapi import HTTPException
from psycopg.rows import DictRow

from app.core.database import get_connection
from app.models import Ticket
from app.schemas.ticket import TicketCreate, TicketPatch, TicketUpdate

logger = logging.getLogger(__name__)


def require_ticket_row(row: DictRow | None) -> DictRow:
    if row is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return row


def get_ticket_or_404(ticket_id: int) -> Ticket:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, title, description, status, priority, created_at
                FROM tickets
                WHERE id = %s
                """,
                (ticket_id,),
            )
            return Ticket.model_validate(require_ticket_row(cursor.fetchone()))


def create_ticket(data: TicketCreate) -> Ticket:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO tickets (title, description, priority)
                VALUES (%s, %s, %s)
                RETURNING id, title, description, status, priority, created_at
                """,
                (data.title, data.description, data.priority),
            )
            ticket = Ticket.model_validate(cursor.fetchone())
    logger.info("Ticket created: id=%s", ticket.id)
    return ticket


def list_tickets() -> list[Ticket]:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, title, description, status, priority, created_at
                FROM tickets
                ORDER BY id
                """
            )
            return [Ticket.model_validate(row) for row in cursor.fetchall()]


def count_tickets() -> int:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS count FROM tickets")
            return cursor.fetchone()["count"]


def replace_ticket(ticket_id: int, data: TicketUpdate) -> Ticket:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE tickets
                SET title = %s, description = %s, status = %s, priority = %s
                WHERE id = %s
                RETURNING id, title, description, status, priority, created_at
                """,
                (data.title, data.description, data.status, data.priority, ticket_id),
            )
            return Ticket.model_validate(require_ticket_row(cursor.fetchone()))


def patch_ticket(ticket_id: int, data: TicketPatch) -> Ticket:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE tickets
                SET title = COALESCE(%s, title),
                    description = COALESCE(%s, description),
                    status = COALESCE(%s, status),
                    priority = COALESCE(%s, priority)
                WHERE id = %s
                RETURNING id, title, description, status, priority, created_at
                """,
                (data.get("title"), data.get("description"), data.get("status"), data.get("priority"), ticket_id),
            )
            return Ticket.model_validate(require_ticket_row(cursor.fetchone()))


def delete_ticket(ticket_id: int) -> None:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM tickets WHERE id = %s RETURNING id", (ticket_id,))
            require_ticket_row(cursor.fetchone())
    logger.info("Ticket deleted: id=%s", ticket_id)
