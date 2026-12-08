# test-runner

Port: `8004`

Discovers and runs tests in an isolated sandbox. Uploaded code is NOT executed by this scaffold.

Run independently:

```powershell
docker build -t codelens-v2-test-runner .
docker run --rm -p 8004:8004 codelens-v2-test-runner
```

Health check: `http://localhost:8004/health`
