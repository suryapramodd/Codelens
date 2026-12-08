# analyzer

Port: `8003`

Runs deterministic static analysis tools and normalizes findings.

Run independently:

```powershell
docker build -t codelens-v2-analyzer .
docker run --rm -p 8003:8003 codelens-v2-analyzer
```

Health check: `http://localhost:8003/health`
