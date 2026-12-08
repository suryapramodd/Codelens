# ai-recommendation

Port: `8005`

Explains verified findings and recommends improvements using Bedrock in a later phase.

Run independently:

```powershell
docker build -t codelens-v2-ai-recommendation .
docker run --rm -p 8005:8005 codelens-v2-ai-recommendation
```

Health check: `http://localhost:8005/health`
