import asyncio
import logging
from typing import Any, Dict, Optional

from xknx import XKNX
from xknx.io import ConnectionConfig, ConnectionType
from xknx.devices import Switch
from xknx.tools import group_value_write

from .settings import get_settings

# Configure xknx logging (console + file)
_console = logging.StreamHandler()
_console.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))

xlog = logging.getLogger("xknx")
xlog.setLevel(logging.DEBUG)
xlog.addHandler(_console)
xlog.propagate = False

_file = logging.FileHandler("xknx.log", encoding="utf-8")
_file.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
xlog.addHandler(_file)

# Global runtime state
_XKNX: Optional[XKNX] = None
_LOCK = asyncio.Lock()
_DEVICES: Dict[str, Dict[str, Any]] = {}

def _build_connection_config(cfg: Dict[str, Any]) -> ConnectionConfig:
    mode = cfg.get("mode", "tunneling").lower()
    return ConnectionConfig(
        connection_type=ConnectionType.TUNNELING if mode == "tunneling" else ConnectionType.ROUTING,
        gateway_ip=cfg.get("host"),
        gateway_port=cfg.get("port", 3671),
        local_ip=cfg.get("local_ip"),
        route_back=cfg.get("route_back", True),  # NAT aware by default
        auto_reconnect=True,
    )

def _load_devices(settings: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    raw = settings.get("devices", {})
    out: Dict[str, Dict[str, Any]] = {}
    for name, cfg in raw.items():
        out[name] = {
            "ga_switch": cfg.get("ga") or cfg.get("ga_switch"),
            "ga_status": cfg.get("ga_status", cfg.get("ga")),
            "dpt": cfg.get("dpt", "1.001"),
            "readable": cfg.get("readable", True),
            "writable": cfg.get("writable", True),
        }
    return out

async def start_knx() -> None:
    global _XKNX, _DEVICES
    if _XKNX is not None:
        return
    settings = get_settings()
    _DEVICES = _load_devices(settings)
    cc = _build_connection_config(settings["knx"])
    _XKNX = XKNX(connection_config=cc, rate_limit=20)
    await _XKNX.start()

async def stop_knx() -> None:
    global _XKNX
    if _XKNX is not None:
        await _XKNX.stop()
        _XKNX = None

def is_connected() -> bool:
    return bool(_XKNX and getattr(_XKNX, "connected", None) and _XKNX.connected.is_set())

def list_devices() -> Dict[str, Dict[str, Any]]:
    return _DEVICES

def get_device(name: str) -> Optional[Dict[str, Any]]:
    return _DEVICES.get(name)

# --- helpers to support multiple xknx versions (async/sync device registry) ---
async def _devices_add(dev) -> None:
    if _XKNX is None:
        raise RuntimeError("KNX not started")
    add = getattr(_XKNX.devices, "async_add", None)
    if callable(add):
        res = add(dev)
        if asyncio.iscoroutine(res):
            await res
        return
    add = getattr(_XKNX.devices, "add", None)
    if callable(add):
        add(dev)

async def _devices_remove(dev) -> None:
    if _XKNX is None:
        raise RuntimeError("KNX not started")
    rem = getattr(_XKNX.devices, "async_remove", None)
    if callable(rem):
        res = rem(dev)
        if asyncio.iscoroutine(res):
            await res
        return
    rem = getattr(_XKNX.devices, "remove", None)
    if callable(rem):
        rem(dev)

# --- binary read/write API used by routes ---
async def read_binary(ga: str) -> bool:
    if _XKNX is None:
        raise RuntimeError("KNX not started")

    sw = Switch(
        xknx=_XKNX,
        name=f"_tmp_read_{ga}",
        group_address_state=ga,
        sync_state=True,
        respond_to_read=False,
    )

    await _devices_add(sw)
    try:
        await sw.sync(wait_for_result=True)  # raises asyncio.TimeoutError on no response
        return bool(sw.state)
    finally:
        try:
            await _devices_remove(sw)
        except Exception:
            pass

async def write_binary(ga: str, value: bool) -> None:
    if _XKNX is None:
        raise RuntimeError("KNX not started")
    # xknx.tools.group_value_write is sync; run it off the loop
    await asyncio.get_running_loop().run_in_executor(
        None, lambda: group_value_write(_XKNX, ga, bool(value))
    )
