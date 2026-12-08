$ErrorActionPreference = "Stop"
Write-Host "Checking CodeLens local endpoints..." -ForegroundColor Cyan
$urls = @(
  "http://localhost:5173",
  "http://localhost:8000/health",
  "http://localhost:8000/services",
  "http://localhost:8007/health"
)
foreach ($url in $urls) {
  try {
    $response = Invoke-WebRequest -Uri $url -TimeoutSec 8 -UseBasicParsing
    Write-Host "OK  $url [$($response.StatusCode)]" -ForegroundColor Green
  } catch {
    Write-Host "FAIL $url - $($_.Exception.Message)" -ForegroundColor Red
  }
}
