from functools import lru_cache
from pathlib import Path
from typing import Any, Dict
import os
import yaml

@lru_cache()
def get_settings() -> Dict[str, Any]:
    path = os.getenv("CONFIG_FILE", "config/config.yml")
    with open(Path(path), "r", encoding="utf-8") as f:
        data: Dict[str, Any] = yaml.safe_load(f) or {}
    # defaults
    data.setdefault("knx", {})
    data.setdefault("api", {})
    data.setdefault("devices", {})
    data["knx"].setdefault("mode", "tunneling")
    data["knx"].setdefault("port", 3671)
    data["knx"].setdefault("route_back", True)
    data["api"].setdefault("host", "0.0.0.0")
    data["api"].setdefault("port", 8000)
    return data
