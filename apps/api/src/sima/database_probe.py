from __future__ import annotations

import asyncio
from urllib.parse import urlsplit


async def database_tcp_reachable(database_url: str, timeout_seconds: float = 1.5) -> bool:
    """Check bounded TCP reachability only; this does not authenticate to PostgreSQL."""
    try:
        parsed = urlsplit(database_url)
        host = parsed.hostname
        port = parsed.port or 5432
        if not host:
            return False

        _, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port),
            timeout=timeout_seconds,
        )
        writer.close()
        return True
    except (OSError, TimeoutError, ValueError):
        return False
