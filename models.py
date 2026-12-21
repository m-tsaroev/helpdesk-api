from pydantic import BaseModel, ConfigDict, field_validator


class Ticket(BaseModel):
    id: int
    title: str
    description: str
    status: str


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    description: str


class TicketUpdate(TicketCreate):
    status: str


class TicketPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    description: str | None = None
    status: str | None = None

    @field_validator("title", "description", "status")
    @classmethod
    def reject_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Ticket fields cannot be null")
        return value
