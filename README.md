# KNX Bridge API

A lightweight REST API service built with [FastAPI](https://fastapi.tiangolo.com/) to communicate with a KNX/IP installation.  
It uses [xknx](https://xknx.io/) to connect to the KNX bus and lets you **read device states** and **send commands** over simple HTTP calls.

## Features
- Connect to KNX/IP tunneling or routing gateways.
- Define devices in a YAML config with `ga_switch` and `ga_status`.
- REST endpoints for:
  - Health checks (`/healthz`, `/readyz`)
  - Device listing and states
  - Binary read/write (`/knx/read`, `/knx/write`)
  - Named commands (`/devices/{name}/command`)
- Supports simple binary datapoints (`DPT 1.xxx`).

## Install
```bash
pip install -r requirements/requirements.txt
```

## Running
```bash
export CONFIG_FILE=config/config.yml
python -m venv .venv && source .venv/bin/activate
pip install -e .
export CONFIG_FILE=config/config.yml
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Docs: `http://localhost:8000/docs`

## Example API calls
```bash
# Health
curl http://localhost:8000/healthz

# List devices
curl http://localhost:8000/devices

# Read living room light status
curl http://localhost:8000/devices/living_room_light

# Turn light ON
curl -X POST -H "Content-Type: application/json" \
  -d '{"action":"on"}' \
  http://localhost:8000/devices/living_room_light/command

# Direct KNX write
curl -X POST -H "Content-Type: application/json" \
  -d '{"ga":"0/4/0","dpt":"1.001","value":true}' \
  http://localhost:8000/knx/write
```

## Requirements
- Python 3.11+
- fastapi
- uvicorn
- pyyaml
- xknx

# License
MIT

