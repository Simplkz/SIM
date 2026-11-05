import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from sima.database_probe import database_tcp_reachable


class DatabaseProbeTests(unittest.IsolatedAsyncioTestCase):
    async def test_probe_succeeds_for_loopback_listener(self) -> None:
        async def close_connection(reader, writer) -> None:
            writer.close()
            await writer.wait_closed()

        server = await asyncio.start_server(
            close_connection, "127.0.0.1", 0
        )
        try:
            port = server.sockets[0].getsockname()[1]
            self.assertTrue(
                await database_tcp_reachable(
                    f"postgresql://synthetic:synthetic@127.0.0.1:{port}/sima",
                    timeout_seconds=1.0,
                )
            )
        finally:
            server.close()
            await server.wait_closed()

    async def test_probe_sanitizes_connection_failures(self) -> None:
        with patch(
            "sima.database_probe.asyncio.open_connection",
            new_callable=AsyncMock,
            side_effect=OSError("synthetic connection failure"),
        ):
            self.assertFalse(
                await database_tcp_reachable(
                    "postgresql://synthetic:synthetic@127.0.0.1:5432/sima"
                )
            )

    async def test_probe_rejects_malformed_url(self) -> None:
        self.assertFalse(await database_tcp_reachable("not-a-postgresql-url"))


if __name__ == "__main__":
    unittest.main()
