from typing import Annotated, NamedTuple

from fastapi import Depends, Query

from app.config import Settings, get_settings


class Page(NamedTuple):
    page: int
    size: int


def get_page(
    settings: Annotated[Settings, Depends(get_settings)],
    page: int = Query(1, ge=1, description="1-based page index"),
    page_size: int = Query(10, ge=1, description="Capped by server max (default 10)"),
) -> Page:
    return Page(page=page, size=min(page_size, settings.max_page_size))


def offset(page: Page) -> int:
    return (page.page - 1) * page.size
