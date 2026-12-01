from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ServiceMetadataRow:
    __tablename__ = "service_metadata"

    id: int
    created_at: datetime
