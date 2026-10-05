from dataclasses import dataclass
from datetime import datetime

@dataclass
class ESLData:
    esl_id: int
    rfid: str
    battery: int
    vibration: int
    timestamp: int
    status: str
    last_update: datetime | None = None