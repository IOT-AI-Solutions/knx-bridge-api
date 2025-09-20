import asyncio
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from .auth import api_key_auth
from .knx_runtime import (
    is_connected,
    list_devices,
    get_device,
    read_binary,
    write_binary,
)
from .models import CommandRequest, DeviceInfo, RawReadResponse, RawWriteRequest

router = APIRouter()

@router.get("/healthz")
async def healthz():
    return {"ok": True}

@router.get("/readyz")
async def readyz():
    return {"knx_connected": is_connected()}

@router.get("/devices", response_model=dict[str, DeviceInfo])
async def devices(_: None = Depends(api_key_auth)):
    out = {}
    for name, info in list_devices().items():
        ga_primary = info.get("ga_status") or info.get("ga_switch") or info.get("ga")
        out[name] = DeviceInfo(
            ga=ga_primary,
            dpt=info.get("dpt", "1.001"),
            readable=info.get("readable", True),
            writable=info.get("writable", True),
        )
    return out

@router.get("/devices/{name}", response_model=RawReadResponse)
async def device_state(name: str, _: None = Depends(api_key_auth)):
    device = get_device(name)
    if not device:
        raise HTTPException(status_code=404, detail="Unknown device")

    ga_read = device.get("ga_status") or device.get("ga")
    if not ga_read:
        raise HTTPException(status_code=500, detail="Device missing 'ga_status' or 'ga'")

    try:
        value = await read_binary(ga_read)
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail=f"KNX read timeout for {ga_read}")

    return RawReadResponse(ga=ga_read, dpt=device.get("dpt", "1.001"), value=value)

@router.post("/devices/{name}/command")
async def device_command(name: str, body: CommandRequest, _: None = Depends(api_key_auth)):
    device = get_device(name)
    if not device:
        raise HTTPException(status_code=404, detail="Unknown device")
    if not device.get("writable", True):
        raise HTTPException(status_code=403, detail="Device not writable")

    value = body.value
    if value is None and body.action is not None:
        act = body.action.lower()
        if act not in {"on", "off"}:
            raise HTTPException(status_code=400, detail="action must be 'on' or 'off'")
        value = act == "on"

    if value is None:
        raise HTTPException(status_code=400, detail="Provide 'action' or 'value'")

    ga_write = device.get("ga_switch") or device.get("ga")
    if not ga_write:
        raise HTTPException(status_code=500, detail="Device missing 'ga_switch' or 'ga'")

    await write_binary(ga_write, bool(value))
    return JSONResponse(status_code=202, content={"accepted": True, "value": bool(value)})

@router.get("/knx/read", response_model=RawReadResponse)
async def knx_read(ga: str, _: None = Depends(api_key_auth)):
    try:
        value = await read_binary(ga)
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail=f"KNX read timeout for {ga}")
    return RawReadResponse(ga=ga, dpt="1.001", value=value)

@router.post("/knx/write")
async def knx_write(body: RawWriteRequest, _: None = Depends(api_key_auth)):
    if body.dpt.split(".")[0] != "1":
        raise HTTPException(status_code=400, detail="Only DPT 1.xxx supported in v0")
    await write_binary(body.ga, bool(body.value))
    return JSONResponse(status_code=202, content={"accepted": True})
