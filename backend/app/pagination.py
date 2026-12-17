"""Shared pagination and in-memory filtering helpers for list endpoints."""

from collections.abc import Mapping, Sequence
import math
from typing import Any

from app.errors import ApiError


def parse_pagination_args(
    filters: Mapping[str, Any],
    *,
    default_per_page: int = 50,
    max_per_page: int = 200,
) -> tuple[int, int]:
    raw_page = filters.get("page")
    raw_per_page = filters.get("perPage")
    page = 1
    per_page = default_per_page

    if raw_page not in (None, ""):
        try:
            page = int(raw_page)
        except (TypeError, ValueError) as exc:
            raise ApiError("Invalid integer for page.", status_code=422, code="VALIDATION_ERROR") from exc
    if raw_per_page not in (None, ""):
        try:
            per_page = int(raw_per_page)
        except (TypeError, ValueError) as exc:
            raise ApiError("Invalid integer for perPage.", status_code=422, code="VALIDATION_ERROR") from exc

    if page < 1:
        raise ApiError("page must be >= 1.", status_code=422, code="VALIDATION_ERROR")
    if per_page < 1:
        raise ApiError("perPage must be >= 1.", status_code=422, code="VALIDATION_ERROR")

    return page, min(max_per_page, per_page)


def filter_and_paginate(
    items: Sequence[dict[str, Any]],
    filters: Mapping[str, Any],
    *,
    search_fields: tuple[str, ...] = (),
    default_per_page: int = 50,
    max_per_page: int = 200,
) -> dict[str, Any]:
    rows = list(items)
    q_text = str(filters.get("q") or "").strip().lower()
    if q_text and search_fields:
        rows = [
            row
            for row in rows
            if any(q_text in str(row.get(field) or "").lower() for field in search_fields)
        ]

    status_filter = str(filters.get("status") or "").strip().lower()
    if status_filter:
        if status_filter in {"active", "inactive"} and any("isActive" in r for r in rows):
            want = status_filter == "active"
            rows = [r for r in rows if bool(r.get("isActive")) is want]
        elif any("status" in r for r in rows):
            rows = [r for r in rows if str(r.get("status") or "").strip().lower() == status_filter]

    page, per_page = parse_pagination_args(
        filters,
        default_per_page=default_per_page,
        max_per_page=max_per_page,
    )
    total = len(rows)
    total_pages = max(1, math.ceil(total / per_page)) if total else 0
    start = (page - 1) * per_page
    sliced = rows[start : start + per_page]

    return {
        "items": sliced,
        "total": total,
        "page": page,
        "perPage": per_page,
        "totalPages": total_pages,
    }
