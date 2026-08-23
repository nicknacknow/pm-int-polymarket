# pm-int-polymarket

gRPC service for Polymarket data — market/event metadata, trade-title resolution, and wallet profiles.

## Why

The pm-stack (pm-inspect, pm-trades-db, polylisten, pm-wallet-info) all need Polymarket data.
This service centralizes the Polymarket integration in one place:

- **Market/event metadata** — Gamma event listing, event detail with markets, the 3-tier
  title resolver (handles Gamma's schema drift + crypto "Up or Down" markets Gamma can't match)
- **Wallet profiles** — Polymarket profile/positions/P&L aggregation (absorbed from pm-wallet-info)
- **Caching + enrichment** — consumers get complete enriched payloads in one call; the cache
  and upstream API quirks live here, not in callers

## Structure (vertical slices)

```
proto/                    # .proto contracts
app/
  rpc/                    # THIN gRPC handlers — parse req, call service, map errors to gRPC status
  services/               # the actual work — orchestration, enrichment, resolver logic
  transformers/           # Polymarket raw payload → clean internal model
  clients/                # SHARED HTTP clients (gamma, clob, data-api, polygonscan)
  models/                 # shared internal models (pydantic/dataclass)
  cache/                  # shared TTL cache
  generated/              # compiled pb2 / pb2_grpc stubs (committed for solo-dev)
  metrics.py
tests/                    # mirrors app/ — test services + transformers directly
main.py                   # entrypoint
```

**Convention:** for each RPC function, a file named after it lives in each layer where that
function has logic (`rpc/get_events.py` → `services/get_events.py` → `transformers/get_events.py`).
Shared infrastructure (clients, models, cache) is horizontal — no per-function files there.

## Development

```bash
pip install -r requirements.txt
# regenerate stubs after proto changes:
python -m grpc_tools.protoc -I proto --python_out=app/generated --grpc_python_out=app/generated proto/*.proto
python -m pytest tests/ -q
```
