from datetime import datetime
from typing import Sequence

from pydantic import BaseModel, Field, ConfigDict


class CommentBase(BaseModel):
    content: str = Field(min_length=1)
    parent_id: int | None = None


class CommentDetails(CommentBase):
    id: int
    created_at: datetime
    user_id: int

    model_config = ConfigDict(from_attributes=True)


class PaginatedCommentDetailed(BaseModel):
    comments: Sequence[CommentDetails]
    prev_page: str | None
    next_page: str | None
    total_pages: int
    total_items: int


class CommentCreate(BaseModel):
    content: str = Field(min_length=1)

    model_config = ConfigDict(str_strip_whitespace=True)


class CommentLikeResponse(BaseModel):
    is_liked: bool


class CommentDislikeResponse(BaseModel):
    is_disliked: bool
