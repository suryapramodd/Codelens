# ingestion

Port: `8001`

Accepts and validates project source input. Safe extraction and S3 upload are future work.

Run independently:

```powershell
docker build -t codelens-v2-ingestion .
docker run --rm -p 8001:8001 codelens-v2-ingestion
```

Health check: `http://localhost:8001/health`
