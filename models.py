from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

@dataclass
class User:
    username: str
    password_hash: str
    role: str  # "admin" o "empleado"
    active: bool

@dataclass
class Punch:
    username: str
    datetime: str  # Se almacena como string para que sea compatible con JSON
    type: str  # "in" o "out"

@dataclass
class EditedLog:
    op: str  # "edit" o "delete"
    prev: Dict
    new: Optional[Dict]
    at: str  # Se almacena como string para que sea compatible con JSON

@dataclass
class Config:
    start_time: str
    end_time: str
    tardy_grace_min: int

@dataclass
class Database:
    users: Dict[str, User]
    punches: List[Punch]
    edited_log: List[EditedLog]
    config: Config