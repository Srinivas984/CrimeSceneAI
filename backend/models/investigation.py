from datetime import datetime
from uuid import uuid4

from sqlmodel import Field, SQLModel


class Investigation(SQLModel, table=True):
    __tablename__ = "investigations"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, index=True)
    case_id: str = Field(foreign_key="cases.id", index=True)
    provider: str = Field(default="deterministic-grounded", index=True)
    model: str | None = None
    prompt_version: str = Field(default="eie-grounded-v1")
    result_json: str
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
