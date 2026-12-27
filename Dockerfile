FROM python:3.14-slim AS base

LABEL maintainer="sserebriy@gmail.com"

WORKDIR /app

EXPOSE 8000

ENV PYTHONUNBUFFERED=1
ENV WATCHFILES_FORCE_POLLING=true
ENV PYTHONDONTWRITEBYTECODE=1
ENV POETRY_VIRTUALENVS_CREATE=false
ENV PYTHONPATH=/app/src

COPY poetry.lock pyproject.toml ./

RUN pip install poetry && \
    poetry install --only main && \
    adduser --no-create-home --disabled-password fastapi-user --gecos ""

COPY --chown=fastapi-user:fastapi-user . .

USER fastapi-user

FROM base AS test

USER root

RUN poetry install --only test

USER fastapi-user
