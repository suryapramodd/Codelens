# api-gateway

Port: `8000`

Frontend-facing API gateway. Routes/orchestrates requests to internal services.

Run independently:

```powershell
docker build -t codelens-v2-api-gateway .
docker run --rm -p 8000:8000 codelens-v2-api-gateway
```

Health check: `http://localhost:8000/health`


## ECS Test Runner behavior

When the Test Runner returns HTTP 503 because
`CODELENS_ENABLE_UNSAFE_LOCAL_EXECUTION=false`, the API Gateway records the
test stage as `disabled` and continues with recommendations, scoring, and
report generation. Other Test Runner errors still fail the analysis job.
This does not execute uploaded code and is not a substitute for a hardened
sandbox.
