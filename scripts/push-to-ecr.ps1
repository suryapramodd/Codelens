$ErrorActionPreference = "Stop"

$Region = "ap-south-1"
$AccountId = "020272287596"
$Registry = "$AccountId.dkr.ecr.$Region.amazonaws.com"

$Services = @(
    @{ Name = "api-gateway"; Folder = "services/api-gateway"; Repo = "codelens-v2-api-gateway" },
    @{ Name = "ingestion"; Folder = "services/ingestion"; Repo = "codelens-v2-ingestion" },
    @{ Name = "code-understanding"; Folder = "services/code-understanding"; Repo = "codelens-v2-code-understanding" },
    @{ Name = "analyzer"; Folder = "services/analyzer"; Repo = "codelens-v2-analyzer" },
    @{ Name = "test-runner"; Folder = "services/test-runner"; Repo = "codelens-v2-test-runner" },
    @{ Name = "ai-recommendation"; Folder = "services/ai-recommendation"; Repo = "codelens-v2-ai-recommendation" },
    @{ Name = "job-management"; Folder = "services/job-management"; Repo = "codelens-v2-job-management" },
    @{ Name = "report-service"; Folder = "services/report-service"; Repo = "codelens-v2-report-service" }
)

Write-Host "Checking AWS identity..."
aws sts get-caller-identity --region $Region
if ($LASTEXITCODE -ne 0) { throw "AWS identity check failed. Check your AWS CLI profile." }

Write-Host "Logging in to ECR..."
aws ecr get-login-password --region $Region |
    docker login --username AWS --password-stdin $Registry
if ($LASTEXITCODE -ne 0) { throw "ECR login failed." }

foreach ($Service in $Services) {
    $Image = "$Registry/$($Service.Repo):latest"
    Write-Host "`nBuilding $($Service.Name) -> $Image"
    docker build -t $Image $Service.Folder
    if ($LASTEXITCODE -ne 0) { throw "Docker build failed for $($Service.Name)." }

    Write-Host "Pushing $Image"
    docker push $Image
    if ($LASTEXITCODE -ne 0) { throw "Docker push failed for $($Service.Name)." }
}

Write-Host "`nAll eight service images have been pushed to ECR."
