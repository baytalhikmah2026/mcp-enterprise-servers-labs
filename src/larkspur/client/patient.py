"""A polite client: when a server says "one moment, please" (429), wait as long as it asks, then try again."""
import logging

import anyio
import httpx2

log = logging.getLogger(__name__)


class PatientTransport(httpx2.AsyncHTTPTransport):
    """Carries our requests, and repeats one up to three times if the server is busy."""

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        for _ in range(3):
            response = await super().handle_async_request(request)
            if response.status_code != 429:
                return response
            wait = min(int(response.headers.get("Retry-After", "1")), 30)
            log.info("the server asks us to wait %d s", wait)
            await response.aclose()
            await anyio.sleep(wait)
        return await super().handle_async_request(request)
