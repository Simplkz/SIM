import asyncio
import json
import unittest
import uuid
from typing import Any
from unittest.mock import AsyncMock, patch

from sima.config import Settings
from sima.main import app, create_app


async def asgi_get(
    path: str,
    request_headers: list[tuple[bytes, bytes]] | None = None,
    target_app: Any = app,
) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []
    receive_count = 0

    async def receive() -> dict[str, Any]:
        nonlocal receive_count
        receive_count += 1
        if receive_count == 1:
            return {"type": "http.request", "body": b"", "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message: dict[str, Any]) -> None:
        messages.append(message)

    raw_path = path.encode("ascii")
    headers = [(b"host", b"testserver"), (b"accept", b"application/json")]
    if request_headers:
        headers.extend(request_headers)
    scope: dict[str, Any] = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": raw_path,
        "root_path": "",
        "query_string": b"",
        "headers": headers,
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }
    await target_app(scope, receive, send)
    return messages


def response_start(messages: list[dict[str, Any]]) -> dict[str, Any]:
    return next(message for message in messages if message["type"] == "http.response.start")


def response_body(messages: list[dict[str, Any]]) -> bytes:
    return next(message["body"] for message in messages if message["type"] == "http.response.body")


class LivenessTests(unittest.TestCase):
    def test_liveness_returns_only_process_status(self) -> None:
        messages = asyncio.run(asgi_get("/health/live"))
        response = response_start(messages)

        self.assertEqual(response["status"], 200)
        self.assertEqual(json.loads(response_body(messages)), {"status": "ok"})

    def test_readiness_without_database_configuration_returns_not_ready(self) -> None:
        messages = asyncio.run(asgi_get("/health/ready"))
        response = response_start(messages)

        self.assertEqual(response["status"], 503)
        self.assertEqual(
            json.loads(response_body(messages)),
            {"status": "not_ready", "reason": "database_not_configured"},
        )

    def test_readiness_reports_unreachable_database_without_details(self) -> None:
        configured_app = create_app(
            Settings("test", "INFO", "postgresql://sima:synthetic@127.0.0.1:5432/sima")
        )
        with patch("sima.main.database_tcp_reachable", new_callable=AsyncMock) as probe:
            probe.return_value = False
            messages = asyncio.run(
                asgi_get("/health/ready", target_app=configured_app)
            )

        response = response_start(messages)
        self.assertEqual(response["status"], 503)
        self.assertEqual(
            json.loads(response_body(messages)),
            {"status": "not_ready", "reason": "database_unreachable"},
        )

    def test_readiness_reports_tcp_reachability(self) -> None:
        configured_app = create_app(
            Settings("test", "INFO", "postgresql://sima:synthetic@127.0.0.1:5432/sima")
        )
        with patch("sima.main.database_tcp_reachable", new_callable=AsyncMock) as probe:
            probe.return_value = True
            messages = asyncio.run(
                asgi_get("/health/ready", target_app=configured_app)
            )

        response = response_start(messages)
        self.assertEqual(response["status"], 200)
        self.assertEqual(
            json.loads(response_body(messages)),
            {"status": "ready", "checks": {"database_tcp": "reachable"}},
        )

    def test_request_id_is_server_generated_and_security_headers_are_present(self) -> None:
        messages = asyncio.run(
            asgi_get("/health/live", [(b"x-request-id", b"attacker-controlled")])
        )
        headers = dict(response_start(messages)["headers"])

        request_id = headers[b"x-request-id"].decode("ascii")
        uuid.UUID(request_id)
        self.assertNotEqual(request_id, "attacker-controlled")
        self.assertEqual(headers[b"x-content-type-options"], b"nosniff")
        self.assertEqual(headers[b"x-frame-options"], b"DENY")
        self.assertEqual(headers[b"referrer-policy"], b"no-referrer")
        self.assertEqual(headers[b"cache-control"], b"no-store")

    def test_unknown_route_remains_not_found(self) -> None:
        messages = asyncio.run(asgi_get("/not-a-route"))
        self.assertEqual(response_start(messages)["status"], 404)


if __name__ == "__main__":
    unittest.main()
