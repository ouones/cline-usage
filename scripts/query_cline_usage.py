#!/usr/bin/env python3
"""Query ClinePass usage without exposing the API key."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ENDPOINT = "https://api.cline.bot/api/v1/users/me/plan/usage-limits"
TIMEOUT_SECONDS = 20


def emit(value: dict[str, Any], exit_code: int = 0) -> None:
    print(json.dumps(value, ensure_ascii=False, separators=(",", ":")))
    raise SystemExit(exit_code)


def main() -> None:
    api_key = os.environ.get("CLINE_API_KEY", "").strip()
    if not api_key:
        emit(
            {
                "ok": False,
                "error": {
                    "kind": "missing_credential",
                    "message": "CLINE_API_KEY environment variable is not set.",
                },
            },
            2,
        )

    request = Request(
        ENDPOINT,
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="GET",
    )

    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            raw_body = response.read()
    except HTTPError as error:
        if error.code in (401, 403):
            kind = "authentication"
            message = "Cline API key was rejected or is not authorized for this endpoint."
        elif error.code == 404:
            kind = "endpoint_not_found"
            message = "The Cline usage endpoint was not found; its path may have changed."
        elif error.code == 429:
            kind = "rate_limited"
            message = "Cline rate-limited the request; do not retry in a loop."
        elif 500 <= error.code <= 599:
            kind = "service_unavailable"
            message = "Cline returned a server error; try again later."
        else:
            kind = "http_error"
            message = f"Cline returned HTTP status {error.code}."
        emit({"ok": False, "error": {"kind": kind, "status": error.code, "message": message}}, 1)
    except (TimeoutError, URLError, OSError) as error:
        emit(
            {
                "ok": False,
                "error": {
                    "kind": "network",
                    "message": f"Could not reach the Cline usage endpoint: {error.__class__.__name__}.",
                },
            },
            1,
        )

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        emit(
            {
                "ok": False,
                "error": {"kind": "invalid_response", "message": "Cline returned non-JSON data."},
            },
            1,
        )

    if not isinstance(payload, dict) or payload.get("success") is not True:
        emit(
            {
                "ok": False,
                "error": {"kind": "invalid_response", "message": "Cline returned an unsuccessful response."},
            },
            1,
        )

    data = payload.get("data")
    limits = data.get("limits") if isinstance(data, dict) else None
    if not isinstance(limits, list):
        emit(
            {
                "ok": False,
                "error": {"kind": "invalid_response", "message": "Cline response is missing data.limits."},
            },
            1,
        )

    normalized_limits: list[dict[str, Any]] = []
    for item in limits:
        if not isinstance(item, dict) or not isinstance(item.get("type"), str):
            emit(
                {
                    "ok": False,
                    "error": {"kind": "invalid_response", "message": "Cline returned a malformed limit entry."},
                },
                1,
            )
        normalized_limits.append(
            {
                "type": item["type"],
                "percentUsed": item.get("percentUsed"),
                "resetsAt": item.get("resetsAt"),
            }
        )

    emit({"ok": True, "limits": normalized_limits})


if __name__ == "__main__":
    main()
