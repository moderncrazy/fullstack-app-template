"""Close application-owned resources after Uvicorn drains active requests."""
import asyncio
from contextlib import suppress
from threading import Event, Thread

from opentelemetry.sdk.trace import TracerProvider

from app.infrastructure.database.pool import DatabasePool
from app.infrastructure.logging.request_log import JsonLines


async def stop_tracing(provider: TracerProvider) -> bool:
    # SDK shutdown() does not expose a deadline. The SDK worker is a daemon;
    # bound the wait for exporter shutdown, without blocking the event loop.
    completed = Event()
    succeeded = Event()

    def close_provider() -> None:
        try:
            provider.shutdown()
            succeeded.set()
        finally:
            completed.set()

    Thread(target=close_provider, name="trace-shutdown", daemon=True).start()
    await asyncio.to_thread(completed.wait, 5)
    return succeeded.is_set()


async def close_resources(pool: DatabasePool, maintenance: asyncio.Task[None],
                          provider: TracerProvider | None, logger: JsonLines) -> None:
    maintenance.cancel()
    with suppress(asyncio.CancelledError):
        await maintenance
    await asyncio.to_thread(pool.close, timeout=4)
    if provider is not None and not await stop_tracing(provider):
        await asyncio.to_thread(logger.write, "trace_shutdown_timeout",
                                "Trace shutdown did not complete within its budget", level="WARNING")
    await asyncio.to_thread(logger.maintain)
    await asyncio.to_thread(logger.write, "shutdown_complete", "Application resources closed")
