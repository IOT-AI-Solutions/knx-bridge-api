# ─────────────────────────────────────────────────────────────────────────────
# Build devices map from settings
self._devices: Dict[str, Device] = {
name: Device(
name=name,
group_address=cfg.ga,
readable=cfg.readable,
writable=cfg.writable,
)
for name, cfg in settings.devices.items()
}

@property
def is_connected(self) -> bool:
return bool(self._xknx and self._xknx.connection_manager and self._xknx.connection_manager._state == "connected")

@property
def devices_info(self) -> Dict[str, DeviceInfo]:
return {
name: DeviceInfo(ga=d.group_address, dpt="1.001", readable=d.readable, writable=d.writable)
for name, d in self._devices.items()
}

def get_device(self, name: str) -> Optional[Device]:
return self._devices.get(name)

async def start(self) -> None:
if self._xknx:
return
cc = ConnectionConfig(
connection_type=ConnectionType.TUNNELING
if settings.knx.mode == "tunneling"
else ConnectionType.ROUTING,
gateway_ip=settings.knx.host,
gateway_port=settings.knx.port,
local_ip=settings.knx.local_ip,
)
self._xknx = XKNX(connection_config=cc, rate_limit=20)
await self._xknx.start()

async def stop(self) -> None:
if self._xknx:
await self._xknx.stop()
self._xknx = None

async def read_binary(self, ga: str) -> bool:
if not self._xknx:
raise RuntimeError("KNX not started")
async with self._lock:
telegram = await self._xknx.telegram_queue.group_read(GroupAddress(ga))
# Wait for the response
response = await self._xknx.telegrams.q.get()
payload = response.payload.value
# payload is a CEMI payload; use DPTBinary to normalize
return bool(DPTBinary.to_knx(payload)) if isinstance(payload, bool) else bool(payload)

async def write_binary(self, ga: str, value: bool) -> None:
if not self._xknx:
raise RuntimeError("KNX not started")
async with self._lock:
data = DPTBinary.to_knx(value)
await self._xknx.telegram_queue.group_write(GroupAddress(ga), data)


knx = KNXClient()