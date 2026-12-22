from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field
from typing_extensions import TypedDict

TicketTitle = Annotated[str, Field(min_length=3, max_length=120)]
TicketDescription = Annotated[str, Field(min_length=10)]
TicketStatus = Literal["new", "in_progress", "resolved", "closed"]
UserId = Annotated[int, Field(gt=0)]
TicketPriority = Literal["low", "normal", "high"]


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: TicketTitle
    description: TicketDescription
    priority: TicketPriority = "normal"
    owner_id: UserId | None = None


class TicketUpdate(TicketCreate):
    status: TicketStatus


class TicketPatch(TypedDict, total=False):
    __pydantic_config__ = ConfigDict(extra="forbid")

    title: TicketTitle
    description: TicketDescription
    status: TicketStatus
    priority: TicketPriority
    owner_id: UserId | None


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: TicketTitle
    description: TicketDescription
    status: TicketStatus
    priority: TicketPriority
    created_at: datetime
    owner_id: int | None
