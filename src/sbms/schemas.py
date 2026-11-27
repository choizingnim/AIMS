from typing import Literal

from pydantic import BaseModel, Field, field_validator

from sbms.departments import Department


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    mode: Literal["keyword", "semantic", "hybrid"] = "hybrid"
    namespace: str | None = Field(default=None, max_length=64)
    department: Department | None = None
    tags: list[str] = Field(default_factory=list, max_length=20)
    limit: int = Field(default=10, ge=1, le=100)

    @field_validator("query")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("query cannot be blank")
        return value.strip()


class SkillPatch(BaseModel):
    status: Literal["active", "disabled", "deprecated"] | None = None
    current_revision: int | None = Field(default=None, ge=1)
