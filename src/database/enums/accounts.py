from enum import StrEnum, auto


class UserGroupEnum(StrEnum):
    USER = auto()
    MODERATOR = auto()
    ADMIN = auto()


class GenderEnum(StrEnum):
    MALE = auto()
    FEMALE = auto()
