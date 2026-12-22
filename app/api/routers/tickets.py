from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.logging import log_ticket_created
from app.core.security import get_current_user
from app.db import get_db
from app.models import Comment, Ticket, User
from app.schemas.comment import CommentCreate, CommentRead, CommentWithAuthor
from app.schemas.ticket import TicketCreate, TicketListQuery, TicketPage, TicketPatch, TicketRead, TicketUpdate
from app.services import comments as comment_service
from app.services import tickets as service

router = APIRouter(prefix="/tickets", responses={
    401: {"description": "Authentication required"},
    403: {"description": "Access denied"},
    503: {"description": "Database unavailable"},
})

CurrentUser = Annotated[User, Depends(get_current_user)]
DBSession = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    status_code=201,
    response_model=TicketRead,
    summary="Создать заявку",
    description="Владельцем становится текущий пользователь.",
)
def create_ticket(
    data: TicketCreate, background_tasks: BackgroundTasks, current_user: CurrentUser, session: DBSession
) -> Ticket:
    ticket = service.create_ticket(session, data, current_user)
    background_tasks.add_task(log_ticket_created, ticket.id)
    return ticket


@router.get(
    "",
    response_model=TicketPage,
    summary="Поиск и список заявок",
    description="Возвращает только доступные заявки с фильтрами и пагинацией.",
)
def list_tickets(
    query: Annotated[TicketListQuery, Query()], current_user: CurrentUser, session: DBSession
) -> TicketPage:
    return service.list_tickets(session, query, current_user)


@router.get("/count", response_model=dict[str, int], summary="Количество доступных заявок")
def count_tickets(current_user: CurrentUser, session: DBSession) -> dict[str, int]:
    return {"count": service.count_tickets(session, current_user)}


@router.get(
    "/{ticket_id}",
    response_model=TicketRead,
    summary="Получить заявку",
    responses={404: {"description": "Ticket not found"}},
)
def get_ticket(ticket_id: int, current_user: CurrentUser, session: DBSession) -> Ticket:
    return service.get_ticket_or_404(session, ticket_id, current_user)


@router.put(
    "/{ticket_id}",
    response_model=TicketRead,
    summary="Заменить заявку",
    description="Владелец или администратор обновляет заявку с проверкой перехода статуса.",
    responses={404: {"description": "Ticket or user not found"}, 409: {"description": "Недопустимый переход"}},
)
def replace_ticket(
    ticket_id: int, data: TicketUpdate, current_user: CurrentUser, session: DBSession
) -> Ticket:
    return service.replace_ticket(session, ticket_id, data, current_user)


@router.patch(
    "/{ticket_id}",
    response_model=TicketRead,
    summary="Обновить заявку",
    description="Частичное изменение доступной заявки.",
    responses={404: {"description": "Ticket or user not found"}, 409: {"description": "Недопустимый переход"}},
)
def patch_ticket(
    ticket_id: int, data: TicketPatch, current_user: CurrentUser, session: DBSession
) -> Ticket:
    return service.patch_ticket(session, ticket_id, data, current_user)


@router.delete(
    "/{ticket_id}",
    status_code=204,
    summary="Удалить доступную заявку",
    responses={404: {"description": "Ticket not found"}},
)
def delete_ticket(ticket_id: int, current_user: CurrentUser, session: DBSession) -> Response:
    service.delete_ticket(session, ticket_id, current_user)
    return Response(status_code=204)


@router.post(
    "/{ticket_id}/comments",
    status_code=201,
    response_model=CommentRead,
    summary="Добавить комментарий",
    description="Автором становится текущий пользователь.",
    responses={404: {"description": "Ticket not found"}},
)
def create_comment(
    ticket_id: int, data: CommentCreate, current_user: CurrentUser, session: DBSession
) -> Comment:
    return comment_service.create_comment(session, ticket_id, data, current_user)


@router.get(
    "/{ticket_id}/comments",
    response_model=list[CommentWithAuthor],
    summary="Список комментариев доступной заявки",
    responses={404: {"description": "Ticket not found"}},
)
def list_comments(ticket_id: int, current_user: CurrentUser, session: DBSession) -> list[Comment]:
    return comment_service.list_comments(session, ticket_id, current_user)
