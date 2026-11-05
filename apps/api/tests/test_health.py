import asyncio
import json
import unittest
from typing import Any

from sima.main import app


async def asgi_get(path: str) -> list[dict[str, Any]]:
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
        "headers": [(b"host", b"testserver"), (b"accept", b"application/json")],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }
    await app(scope, receive, send)
    return messages


class LivenessTests(unittest.TestCase):
    def test_liveness_returns_only_process_status(self) -> None:
        messages = asyncio.run(asgi_get("/health/live"))
        response = next(message for message in messages if message["type"] == "http.response.start")
        body = next(message["body"] for message in messages if message["type"] == "http.response.body")
        self.assertEqual(response["status"], 200)
        self.assertEqual(json.loads(body), {"status": "ok"})

    def test_unknown_route_is_not_reported_as_live(self) -> None:
        messages = asyncio.run(asgi_get("/not-a-route"))
        response = next(message for message in messages if message["type"] == "http.response.start")
        self.assertEqual(response["status"], 404)


if __name__ == "__main__":
    unittest.main()
