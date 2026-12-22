from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
from typing_extensions import TypedDict

from app.schemas.common import NO_NUL_PATTERN
from app.schemas.user import UserRead

TicketTitle = Annotated[str, Field(min_length=3, max_length=120, pattern=NO_NUL_PATTERN)]
TicketDescription = Annotated[str, Field(min_length=10, pattern=NO_NUL_PATTERN)]
TicketStatus = Literal["new", "in_progress", "resolved", "closed"]
UserId = Annotated[int, Field(gt=0, le=2147483647)]
TicketPriority = Literal["low", "normal", "high"]


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: TicketTitle
    description: TicketDescription
    priority: TicketPriority = "normal"


class TicketUpdate(TicketCreate):
    status: TicketStatus
    owner_id: UserId | None = None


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

class TicketListQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: TicketStatus | None = None
    owner_id: int | None = Field(default=None, gt=0, le=2147483647)
    created_after: datetime | None = None
    search: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200, pattern=NO_NUL_PATTERN)] | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=9223372036854775807)
    sort: Literal["created_at", "priority"] = "created_at"

    @field_validator("created_after")
    @classmethod
    def normalize_date(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class TicketListItem(TicketRead):
    owner: UserRead | None


class TicketPage(BaseModel):
    items: list[TicketListItem]
    total: int
    limit: int
    offset: int
