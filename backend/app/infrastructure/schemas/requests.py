from pydantic import BaseModel, ConfigDict


class RequestQuery(BaseModel):
    """Parse URL query values using explicit model fields."""
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class RequestBody(BaseModel):
    """Validate the native JSON types rather than coercing scalar strings."""
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
