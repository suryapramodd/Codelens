# Service catalog and contracts (initial)

All services expose:
- `GET /health` — liveness check
- `GET /` — service metadata
- `POST /process` — placeholder domain endpoint

The current `/process` contract is intentionally generic while domain schemas are designed.
Do not treat it as the final inter-service API.

| Service | Planned input | Planned output |
|---|---|---|
| API Gateway | User request + auth token | Job ID/status |
| Ingestion | ZIP or public Git URL | Validated source reference |
| Code Understanding | Source reference | File tree, symbols, import graph |
| Analyzer | Source reference + config | Normalized findings |
| Test Runner | Source reference + test config | Test summary + coverage |
| AI Recommendation | Verified findings + code context | Explanations and suggestions |
| Job Management | Job state transitions | Job metadata/history |
| Report Service | All result artifacts | JSON/PDF report reference |
