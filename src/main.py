from fastapi import FastAPI

from lifespan import lifespan

app = FastAPI(
    title="Online cinema",
    description="REST API for an online cinema platform with authentication, movie browsing, cart, orders, and payments.",
    version="1.0.0",
    lifespan=lifespan,
)

api_version_prefix = "/api/v1"
