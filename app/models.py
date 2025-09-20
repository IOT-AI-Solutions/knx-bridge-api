from pydantic import BaseModel, Field

class DeviceInfo(BaseModel):
    ga: str
    dpt: str = "1.001"
    readable: bool = True
    writable: bool = True

class CommandRequest(BaseModel):
    action: str | None = Field(default=None, description="'on' or 'off'")
    value: bool | None = None

class RawWriteRequest(BaseModel):
    ga: str
    dpt: str = "1.001"
    value: bool

class RawReadResponse(BaseModel):
    ga: str
    dpt: str
    value: bool
