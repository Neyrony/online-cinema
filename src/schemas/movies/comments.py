from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


class CommentBase(BaseModel):
    content: str = Field(min_length=1)
    parent_id: int | None = None


class CommentDetails(CommentBase):
    id: int
    created_at: datetime
    user_id: int

    model_config = ConfigDict(from_attributes=True)


class CommentCreate(CommentBase):
    model_config = ConfigDict(str_strip_whitespace=True)
