from fastapi import FastAPI

from lifespan import lifespan
from routers.accounts import router as account_router
from routers.activities import router as activity_router
from routers.actors import router as actor_router
from routers.certifications import router as certification_router
from routers.directors import router as director_router
from routers.genres import router as genre_router
from routers.movies import router as movie_router

app = FastAPI(
    title="Online cinema",
    description="REST API for an online cinema platform with "
    "authentication, movie browsing, cart, orders, and payments.",
    version="1.0.0",
    lifespan=lifespan,
)

api_version_prefix = "/api/v1"

app.include_router(
    account_router, prefix=f"{api_version_prefix}/accounts", tags=["accounts"]
)
app.include_router(activity_router, prefix=api_version_prefix, tags=["activities"])
app.include_router(genre_router, prefix=f"{api_version_prefix}/genres", tags=["genres"])
app.include_router(actor_router, prefix=f"{api_version_prefix}/actors", tags=["actors"])
app.include_router(
    director_router, prefix=f"{api_version_prefix}/directors", tags=["director"]
)
app.include_router(
    certification_router,
    prefix=f"{api_version_prefix}/certifications",
    tags=["certification"],
)
app.include_router(movie_router, prefix=f"{api_version_prefix}/movies", tags=["movies"])
