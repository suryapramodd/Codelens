# code-understanding

Port: `8002`

Parses Python source with AST and builds file/function/import relationships.

Run independently:

```powershell
docker build -t codelens-v2-code-understanding .
docker run --rm -p 8002:8002 codelens-v2-code-understanding
```

Health check: `http://localhost:8002/health`
