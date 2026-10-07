from dataclasses import dataclass
from datetime import datetime

@dataclass
class ESLData:
    esl_id: int
    rfid: str
    battery: int
    vibration: int
    timestamp: int
    last_update: datetime | None = None