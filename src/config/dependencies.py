from typing import Annotated

from fastapi import Depends


from config.settings import Settings as CinemaSettings, settings


def get_settings() -> CinemaSettings:
    return settings


Settings = Annotated[CinemaSettings, Depends(get_settings)]
