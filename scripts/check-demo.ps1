param(
    [string]$Region = "ap-south-1",
    [string]$Profile = "codelens",
    [string]$Cluster = "codelens-cluster",
    [string]$LoadBalancerUrl = "http://codelens-alb-1817866283.ap-south-1.elb.amazonaws.com",
    [string]$TargetGroupArn = "arn:aws:elasticloadbalancing:ap-south-1:020272287596:targetgroup/codelens-frontend-tg/987cdceefab6ea52"
)

$ErrorActionPreference = "Stop"

$Services = @(
    "codelens-frontend",
    "codelens-api-gateway",
    "codelens-ingestion",
    "codelens-code-understanding",
    "codelens-analyzer",
    "codelens-test-runner",
    "codelens-ai-recommendation",
    "codelens-job-management",
    "codelens-report-service"
)

$Failed = $false

function Write-Result {
    param(
        [string]$Name,
        [bool]$Success,
        [string]$Details
    )

    if ($Success) {
        Write-Host "[PASS] $Name - $Details" -ForegroundColor Green
    }
    else {
        Write-Host "[FAIL] $Name - $Details" -ForegroundColor Red
        $script:Failed = $true
    }
}

Write-Host "`n========== CODELENS AWS DEMO HEALTH CHECK ==========" -ForegroundColor Cyan
Write-Host "Region: $Region"
Write-Host "Cluster: $Cluster"
Write-Host "Profile: $Profile"

# 1. AWS identity
Write-Host "`n--- AWS Identity ---"

$Identity = aws sts get-caller-identity `
    --profile $Profile `
    --region $Region `
    --output json 2>&1

if ($LASTEXITCODE -eq 0) {
    Write-Result "AWS identity" $true "Credentials are working."
}
else {
    Write-Result "AWS identity" $false "$Identity"
    throw "AWS authentication failed. Check your AWS CLI profile."
}

# 2. ECS service status
Write-Host "`n--- ECS Services ---"

$ServiceData = aws ecs describe-services `
    --cluster $Cluster `
    --services $Services `
    --region $Region `
    --profile $Profile `
    --output json | ConvertFrom-Json

if ($LASTEXITCODE -ne 0) {
    throw "Unable to retrieve ECS service information."
}

foreach ($ServiceName in $Services) {
    $Service = $ServiceData.services |
        Where-Object { $_.serviceName -eq $ServiceName }

    if ($null -eq $Service) {
        Write-Result $ServiceName $false "Service not found."
        continue
    }

    $Healthy = (
        $Service.status -eq "ACTIVE" -and
        $Service.desiredCount -eq 1 -and
        $Service.runningCount -eq 1 -and
        $Service.pendingCount -eq 0
    )

    Write-Result $ServiceName $Healthy `
        "Desired=$($Service.desiredCount), Running=$($Service.runningCount), Pending=$($Service.pendingCount)"
}

# 3. Running task and container health
Write-Host "`n--- ECS Task Health ---"

$TaskData = aws ecs list-tasks `
    --cluster $Cluster `
    --desired-status RUNNING `
    --region $Region `
    --profile $Profile `
    --output json | ConvertFrom-Json

if ($LASTEXITCODE -ne 0) {
    throw "Unable to list ECS tasks."
}

$TaskArns = @($TaskData.taskArns)

if ($TaskArns.Count -eq 0) {
    Write-Result "Running ECS tasks" $false "No running tasks found."
}
else {
    $TaskDetails = aws ecs describe-tasks `
        --cluster $Cluster `
        --tasks $TaskArns `
        --region $Region `
        --profile $Profile `
        --output json | ConvertFrom-Json

    if ($LASTEXITCODE -ne 0) {
        throw "Unable to describe ECS tasks."
    }

    foreach ($Task in $TaskDetails.tasks) {
        $ContainerFailures = @(
            $Task.containers | Where-Object {
                $_.lastStatus -ne "RUNNING" -or
                ($_.healthStatus -ne "HEALTHY" -and $_.healthStatus -ne "UNKNOWN")
            }
        )

        $Healthy = (
            $Task.lastStatus -eq "RUNNING" -and
            $Task.healthStatus -ne "UNHEALTHY" -and
            $ContainerFailures.Count -eq 0
        )

        $TaskId = ($Task.taskArn -split "/")[-1]

        Write-Result "Task $TaskId" $Healthy `
            "Status=$($Task.lastStatus), Health=$($Task.healthStatus)"
    }

    Write-Host "Running tasks found: $($TaskArns.Count)"
}

# 4. ALB target health
Write-Host "`n--- Load Balancer ---"

$TargetData = aws elbv2 describe-target-health `
    --target-group-arn $TargetGroupArn `
    --region $Region `
    --profile $Profile `
    --output json | ConvertFrom-Json

if ($LASTEXITCODE -ne 0) {
    throw "Unable to retrieve ALB target health."
}

foreach ($Target in $TargetData.TargetHealthDescriptions) {
    $TargetHealthy = $Target.TargetHealth.State -eq "healthy"

    Write-Result "ALB target $($Target.Target.Id)" $TargetHealthy `
        "Port=$($Target.Target.Port), State=$($Target.TargetHealth.State)"
}

# 5. Frontend endpoint
Write-Host "`n--- Application Endpoints ---"

foreach ($Path in @("/healthz", "/api/health")) {
    try {
        $Response = Invoke-WebRequest `
            -Uri "$LoadBalancerUrl$Path" `
            -UseBasicParsing `
            -TimeoutSec 15

        $Success = $Response.StatusCode -eq 200

        Write-Result $Path $Success `
            "HTTP $($Response.StatusCode)"
    }
    catch {
        Write-Result $Path $false "$($_.Exception.Message)"
    }
}

# Final summary
Write-Host "`n========== FINAL RESULT ==========" -ForegroundColor Cyan

if ($Failed) {
    Write-Host "Some checks failed. Review the results above." -ForegroundColor Red
    exit 1
}
else {
    Write-Host "All deployment health checks passed!" -ForegroundColor Green
    exit 0
}