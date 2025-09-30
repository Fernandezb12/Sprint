import json
import os
from typing import Dict
from config import DATA_FILE, HORA_INICIO, HORA_FIN, TARDY_GRACE_MIN
from utils import hash_pw

def load_db() -> Dict:
    if not os.path.exists(DATA_FILE):
        db = {
            "users": {
                "admin": {
                    "username": "admin",
                    "password_hash": hash_pw("admin123"),
                    "role": "admin",
                    "active": True,
                }
            },
            "punches": [],
            "edited_log": [],
            "config": {
                "start_time": HORA_INICIO.strftime("%H:%M"),
                "end_time": HORA_FIN.strftime("%H:%M"),
                "tardy_grace_min": TARDY_GRACE_MIN,
            },
        }
        save_db(db)
        return db
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_db(db: Dict):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)