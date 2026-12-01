from app.infrastructure.errors.definitions import ErrorDefinition


class BusinessError(Exception):
    def __init__(self, definition: ErrorDefinition, message: str | None = None) -> None:
        self.definition = definition
        self.message = definition.message
        if message is not None:
            self.message = message
        super().__init__(self.message)
