from fastapi import Header, HTTPException
from .settings import get_settings

async def api_key_auth(x_api_key: str | None = Header(default=None)):
    api_key = get_settings()["api"].get("api_key")
    if api_key is None:
        return  # auth disabled
    if x_api_key != api_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    return
