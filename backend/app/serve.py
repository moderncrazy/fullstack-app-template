import uvicorn

from app.core.config import Settings


def main() -> None:
    settings = Settings.load()
    uvicorn.run(
        "app.main:create_app", factory=True, host=settings.app.host,
        port=settings.app.port, workers=settings.app.workers, access_log=False,
        timeout_graceful_shutdown=20,
    )


if __name__ == "__main__":
    main()
