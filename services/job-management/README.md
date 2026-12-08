# job-management

Port: `8006`

Tracks analysis job state. This scaffold uses in-memory placeholder data.

Run independently:

```powershell
docker build -t codelens-v2-job-management .
docker run --rm -p 8006:8006 codelens-v2-job-management
```

Health check: `http://localhost:8006/health`
