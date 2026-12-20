import datetime

from pydantic import BaseModel, ConfigDict, field_validator

from database.enums.accounts import GenderEnum
from storages.s3 import s3_storage


class ProfileBase(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    avatar: str | None = None
    gender: GenderEnum | None = None
    date_of_birth: datetime.date | None = None
    info: str | None = None


class ProfileInfo(ProfileBase):
    id: int

    model_config = ConfigDict(from_attributes=True)

    @field_validator("avatar", mode="after")
    @classmethod
    def validate_avatar(cls, avatar_key: str | None) -> str | None:
        if avatar_key is not None:
            return s3_storage.get_file_url(avatar_key)

        return None


class ProfileUpdateWithoutAvatar(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    gender: GenderEnum | None = None
    date_of_birth: datetime.date | None = None
    info: str | None = None
