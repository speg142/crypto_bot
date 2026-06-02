# services/storage.py — хранение данных (в памяти + JSON файл)

import json
import os
from typing import Dict

STORAGE_FILE = "data/watched.json"

# Структура: { user_id: {"btc": [...], "eth": [...], "ton": [...]} }
_watched: Dict[int, Dict[str, list]] = {}


def _load():
    global _watched
    if os.path.exists(STORAGE_FILE):
        with open(STORAGE_FILE, "r") as f:
            raw = json.load(f)
            _watched = {int(k): v for k, v in raw.items()}


def _save():
    os.makedirs("data", exist_ok=True)
    with open(STORAGE_FILE, "w") as f:
        json.dump(_watched, f, indent=2)


def _ensure_user(user_id: int):
    if user_id not in _watched:
        _watched[user_id] = {"btc": [], "eth": [], "ton": []}
    # Добавляем ton если старый формат без него
    if "ton" not in _watched[user_id]:
        _watched[user_id]["ton"] = []


def add_watch(user_id: int, address: str, chain: str):
    _ensure_user(user_id)
    if address not in _watched[user_id][chain]:
        _watched[user_id][chain].append(address)
    _save()


def remove_watch(user_id: int, address: str):
    if user_id in _watched:
        for chain in ("btc", "eth", "ton"):
            if chain in _watched[user_id] and address in _watched[user_id][chain]:
                _watched[user_id][chain].remove(address)
    _save()


def get_watched(user_id: int) -> Dict[str, list]:
    _ensure_user(user_id)
    return _watched.get(user_id, {"btc": [], "eth": [], "ton": []})


def get_all_watched() -> Dict[int, Dict[str, list]]:
    return _watched


def detect_chain(address: str) -> str:
    """Определить сеть по формату адреса."""
    # BTC: Legacy (1...), P2SH (3...), Bech32 (bc1...)
    if address.startswith(("1", "3", "bc1")):
        return "btc"
    # ETH: 0x + 40 hex символов
    elif address.startswith("0x") and len(address) == 42:
        return "eth"
    # TON: EQ/UQ/kQ/... + base64 (с дефисами и подчёркиваниями тоже)
    # user-friendly: начинается с 2 букв + дефис или base64, длина 48
    # raw: 0:... (66 символов)
    elif (
        len(address) == 48 and address[0].isupper() and address[1].isupper()
    ) or (
        address.startswith("0:") and len(address) == 66
    ):
        return "ton"
    return "unknown"


_load()
