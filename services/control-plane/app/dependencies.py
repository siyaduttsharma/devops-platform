"""FastAPI dependency providers."""

from fastapi import Request

from app.store import Repository


def get_repository(request: Request) -> Repository:
    return request.app.state.repository
