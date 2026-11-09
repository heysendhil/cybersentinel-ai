"""Standard API error envelope (documented in OpenAPI and used by every error response)."""

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """One validation problem. Never contains the submitted input value."""

    location: list[str]
    message: str
    type: str


class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str | None = None
    details: list[ErrorDetail] | None = None


class ErrorResponse(BaseModel):
    error: ErrorBody
