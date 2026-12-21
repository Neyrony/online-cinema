from datetime import datetime

from pydantic import BaseModel

from database.enums.accounts import ActivitiesEnum


class UserActivity(BaseModel):
    email: str
    status: ActivitiesEnum
    connected_at: datetime | None = None
    disconnected_at: datetime | None = None
