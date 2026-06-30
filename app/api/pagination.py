"""Pagination helpers shared across API dependencies and services."""

from __future__ import annotations

from math import ceil
from typing import TypeVar

from app.schemas.response import PageMeta

T = TypeVar("T")


def pagination_meta(*, page: int, size: int, total: int) -> PageMeta:
    total_pages = ceil(total / size) if total else 0
    return PageMeta(page=page, size=size, total=total, total_pages=total_pages)


def paginated_query(*, query, page: int, size: int) -> tuple[list[T], PageMeta]:
    total = query.count()
    offset = (page - 1) * size
    items = query.offset(offset).limit(size).all()
    return items, pagination_meta(page=page, size=size, total=total)
