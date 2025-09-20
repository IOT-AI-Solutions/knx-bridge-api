from fastapi import FastAPI

from .api import router
from .knx_runtime import start_knx, stop_knx

app = FastAPI(title="KNX Bridge", version="0.3.1")

@app.on_event("startup")
async def _startup():
    await start_knx()

@app.on_event("shutdown")
async def _shutdown():
    await stop_knx()

app.include_router(router)