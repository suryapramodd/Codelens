import asyncio
import io
import os
import re
from typing import Any

import boto3
import httpx
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import Depends, FastAPI, File, Header, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="CodeLens API Gateway",
    description="Coordinates CodeLens microservices for end-to-end ZIP project analysis.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Authentication -------------------------------------------------------
# If COGNITO_USER_POOL_ID is set, a valid Cognito access token is required.
# Otherwise (local demo mode) the X-User-Id header identifies the user.
COGNITO_POOL = os.getenv("COGNITO_USER_POOL_ID", "")
COGNITO_REGION = os.getenv("COGNITO_REGION", os.getenv("AWS_REGION", "ap-south-1"))
COGNITO_ISS = f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com/{COGNITO_POOL}"
_jwks = None


async def current_user(
    authorization: str | None = Header(default=None),
    x_user_id: str | None = Header(default=None),
) -> str:
    global _jwks
    if not COGNITO_POOL:
        return (x_user_id or "demo-user")[:128]
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    import jwt  # PyJWT

    token = authorization.split(" ", 1)[1]
    try:
        if _jwks is None:
            _jwks = jwt.PyJWKClient(f"{COGNITO_ISS}/.well-known/jwks.json")
        key = _jwks.get_signing_key_from_jwt(token).key
        claims = jwt.decode(token, key, algorithms=["RS256"], issuer=COGNITO_ISS, options={"verify_aud": False})
        if claims.get("token_use") != "access":
            raise ValueError("not an access token")
        return claims["sub"]
    except Exception:
        raise HTTPException(status_code=401, detail="Your session is invalid or expired. Please sign in again.")


MAX_UPLOAD_BYTES = 20 * 1024 * 1024
TIMEOUT = httpx.Timeout(90.0, connect=10.0)

# AWS S3 configuration. In ECS, credentials are supplied by the task role.
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
S3_BUCKET = os.getenv("S3_BUCKET", "").strip()
S3_UPLOAD_PREFIX = os.getenv("S3_UPLOAD_PREFIX", "uploads").strip("/")

s3_client = boto3.client("s3", region_name=AWS_REGION) if S3_BUCKET else None

SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "").strip()
sns_client = boto3.client("sns", region_name=AWS_REGION) if SNS_TOPIC_ARN else None


async def publish_job_notification(job_id: str, project_name: str, status: str, details: str = ""):
    if not sns_client or not SNS_TOPIC_ARN:
        return
    try:
        await asyncio.to_thread(
            sns_client.publish,
            TopicArn=SNS_TOPIC_ARN,
            Subject=f"CodeLens analysis {status}: {project_name}"[:100],
            Message=(
                f"CodeLens Analysis Notification\n\n"
                f"Project: {project_name}\n"
                f"Job ID: {job_id}\n"
                f"Status: {status.upper()}\n"
                f"{details}\n\n"
                "Open CodeLens to view the complete analysis report."
            ),
        )
        print(f"SNS notification published for job {job_id}: {status}")
    except Exception as exc:
        print(f"SNS notification failed: {type(exc).__name__}: {exc}")



async def upload_source_to_s3(job_id: str, filename: str, content: bytes) -> str:
    """Persist the uploaded ZIP and return its S3 object key."""
    if not s3_client or not S3_BUCKET:
        raise RuntimeError("S3 is not configured. Set the S3_BUCKET environment variable.")

    safe_filename = os.path.basename(filename.replace("\\", "/")).strip()
    if not safe_filename:
        safe_filename = "project.zip"

    object_key = (
        f"{S3_UPLOAD_PREFIX}/{job_id}/{safe_filename}"
        if S3_UPLOAD_PREFIX
        else f"{job_id}/{safe_filename}"
    )

    try:
        await asyncio.to_thread(
            s3_client.put_object,
            Bucket=S3_BUCKET,
            Key=object_key,
            Body=content,
            ContentType="application/zip",
            Metadata={"job-id": job_id},
        )
    except (BotoCoreError, ClientError) as exc:
        raise RuntimeError(f"S3 source upload failed ({type(exc).__name__}).") from exc

    return object_key

SERVICES = {
    "job_management": os.getenv("JOB_MANAGEMENT_URL", "http://job-management:8006"),
    "ingestion": os.getenv("INGESTION_URL", "http://ingestion:8001"),
    "code_understanding": os.getenv("CODE_UNDERSTANDING_URL", "http://code-understanding:8002"),
    "analyzer": os.getenv("ANALYZER_URL", "http://analyzer:8003"),
    "test_runner": os.getenv("TEST_RUNNER_URL", "http://test-runner:8004"),
    "ai_recommendation": os.getenv("AI_RECOMMENDATION_URL", "http://ai-recommendation:8005"),
    "report_service": os.getenv("REPORT_SERVICE_URL", "http://report-service:8007"),
}


async def post_json(client: httpx.AsyncClient, url: str, payload: dict[str, Any]) -> dict[str, Any]:
    response = await client.post(url, json=payload)
    response.raise_for_status()
    return response.json()


async def post_zip(
    client: httpx.AsyncClient,
    url: str,
    filename: str,
    content: bytes,
) -> dict[str, Any]:
    response = await client.post(
        url,
        files={"file": (filename, content, "application/zip")},
    )
    response.raise_for_status()
    return response.json()


async def update_job(
    client: httpx.AsyncClient,
    job_id: str,
    status: str,
    stage: str,
    message: str,
    results: dict[str, Any] | None = None,
    error: str | None = None,
    source_reference: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "status": status,
        "stage": stage,
        "message": message,
    }

    if results is not None:
        payload["results"] = results

    if error is not None:
        payload["error"] = error[:1800]

    if source_reference is not None:
        payload["source_reference"] = source_reference

    return await post_patch(
        client,
        f"{SERVICES['job_management']}/jobs/{job_id}",
        payload,
    )
async def post_patch(client: httpx.AsyncClient, url: str, payload: dict[str, Any]) -> dict[str, Any]:
    response = await client.patch(url, json=payload)
    response.raise_for_status()
    return response.json()


@app.get("/")
async def root():
    return {
        "service": "api-gateway",
        "version": app.version,
        "workflow_endpoint": "POST /projects/analyze",
        "services": SERVICES,
    }


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "api-gateway"}


@app.get("/services")
async def service_health(user: str = Depends(current_user)):
    results = {}
    async with httpx.AsyncClient(timeout=10.0) as client:
        for name, base_url in SERVICES.items():
            try:
                response = await client.get(f"{base_url}/health")
                results[name] = {
                    "reachable": response.is_success,
                    "status_code": response.status_code,
                    "response": response.json() if response.is_success else response.text[:300],
                }
            except Exception as exc:
                results[name] = {"reachable": False, "error": str(exc)[:300]}
    return {
        "all_healthy": all(item.get("reachable", False) for item in results.values()),
        "services": results,
    }


def calculate_project_score(results: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    """Return a transparent 0-100 health score from available analysis evidence."""
    analyzer = results.get("analyzer") or {}
    findings = analyzer.get("findings") or []
    tests = results.get("test_runner") or {}
    test_summary = tests.get("summary") or {}
    test_result = tests.get("result") or {}
    quality = (analyzer.get("metrics") or {}).get("maintainability") or []
    complexity = (analyzer.get("metrics") or {}).get("complexity") or []

    # Static-analysis penalty: severity-weighted and capped at 50 points.
    severity_weights = {"critical": 20, "high": 10, "medium": 5, "low": 1, "info": 0.25}
    static_penalty = min(50.0, sum(
        severity_weights.get(str(item.get("severity", "info")).lower(), 0)
        for item in findings if isinstance(item, dict)
    ))

    # Test penalty is proportional to failed/error tests. Missing tests are neutral,
    # and are called out in the explanation rather than treated as a pass.
    passed = int(test_summary.get("passed", test_result.get("counts", {}).get("passed", 0)) or 0)
    failed = int(test_summary.get("failed", test_result.get("counts", {}).get("failed", 0)) or 0)
    errors = int(test_summary.get("errors", test_result.get("counts", {}).get("errors", 0)) or 0)
    total_tests = passed + failed + errors
    test_penalty = 25.0 * ((failed + errors) / total_tests) if total_tests else 0.0

    # Radon maintainability index is on a 0-100 scale; lower values incur a penalty.
    mi_values = [
        float(item["maintainability_index"])
        for item in quality
        if isinstance(item, dict) and isinstance(item.get("maintainability_index"), (int, float))
    ]
    avg_mi = sum(mi_values) / len(mi_values) if mi_values else None
    maintainability_penalty = 15.0 * (100.0 - max(0.0, min(100.0, avg_mi))) / 100.0 if avg_mi is not None else 0.0

    # Penalize high-complexity functions (cyclomatic complexity above 10).
    complex_functions = [
        item for item in complexity
        if isinstance(item, dict) and isinstance(item.get("complexity"), (int, float))
        and item["complexity"] > 10
    ]
    complexity_penalty = min(10.0, sum(min(2.0, (float(item["complexity"]) - 10.0) / 5.0) for item in complex_functions))

    deductions = {
        "static_analysis": round(static_penalty, 2),
        "tests": round(test_penalty, 2),
        "maintainability": round(maintainability_penalty, 2),
        "complexity": round(complexity_penalty, 2),
    }
    score = max(0, min(100, round(100.0 - sum(deductions.values()))))
    explanation = {
        "method": "CodeLens Project Health Score",
        "maximum_score": 100,
        "deductions": deductions,
        "test_counts": {"passed": passed, "failed": failed, "errors": errors},
        "tests_available": total_tests > 0,
        "average_maintainability_index": round(avg_mi, 2) if avg_mi is not None else None,
        "high_complexity_functions": len(complex_functions),
        "note": "Missing test or quality metrics are treated as unavailable, not as failures. The score is an automated indicator, not a guarantee of correctness or security.",
    }
    return score, explanation


def summarize(results: dict[str, Any]) -> dict[str, Any]:
    return {
        "python_files": results.get("code_understanding", {}).get("summary", {}).get("total_python_files"),
        "findings": results.get("analyzer", {}).get("summary", {}).get("total_findings"),
        "tests": results.get("test_runner", {}).get("summary", {}),
        "recommendations": results.get("ai_recommendations", {}).get("recommendation_count"),
        "score": results.get("score"),
    }


@app.post("/projects/analyze")
async def analyze_endpoint(file: UploadFile = File(...), user: str = Depends(current_user)):
    return await analyze_project(file, user)


@app.get("/jobs")
async def list_my_jobs(user: str = Depends(current_user)):
    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            r = await client.get(
                f"{SERVICES['job_management']}/jobs",
                params={"limit": 100},
            )
            r.raise_for_status()
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Job Management unavailable: {str(exc)[:200]}")
    out = []
    for j in r.json().get("jobs", []):
        if j.get("requested_by") != user:
            continue
        res = j.get("results") or {}
        s = summarize(res)
        out.append({
            "job_id": j["job_id"], "project_name": j["project_name"], "status": j["status"],
            "created_at": j["created_at"], "error": j.get("error"),
            "findings": s["findings"] or 0,
            "passed": (s["tests"] or {}).get("passed", 0), "failed": (s["tests"] or {}).get("failed", 0),
            "report_id": (res.get("report") or {}).get("report_id"),
        })
    return {"jobs": out}


@app.get("/jobs/{job_id}")
async def get_my_job(job_id: str, user: str = Depends(current_user)):
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.get(f"{SERVICES['job_management']}/jobs/{job_id}")
    if r.status_code != 200 or r.json().get("requested_by") != user:
        raise HTTPException(status_code=404, detail="Report not found.")
    j = r.json()
    res = j.get("results") or {}
    return {"job_id": job_id, "status": j["status"], "project_name": j["project_name"],
            "summary": summarize(res), "report": res.get("report"), "results": res}


@app.get("/reports/{report_id}/download")
async def download_report(report_id: str, format: str = "pdf", user: str = Depends(current_user)):
    if format not in ("pdf", "json"):
        raise HTTPException(status_code=400, detail="Format must be pdf or json.")
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(f"{SERVICES['report_service']}/reports/{report_id}/download", params={"format": format})
    if r.status_code != 200:
        raise HTTPException(status_code=r.status_code, detail="Report file is no longer available. Re-run the analysis.")
    return Response(r.content, media_type=r.headers.get("content-type", "application/octet-stream"))


async def analyze_project(file: UploadFile, user: str, source_type: str = "zip"):
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Upload a .zip Python project.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded ZIP is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="ZIP exceeds the 20 MB upload limit.")

    filename = os.path.basename(file.filename.replace("\\\\", "/")).strip() or "project.zip"
    if not s3_client:
        raise HTTPException(
            status_code=503,
            detail="S3 storage is not configured. Check the S3_BUCKET environment variable.",
        )

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        # Create a tracked job before starting the pipeline.
        try:
            job = await post_json(
                client,
                f"{SERVICES['job_management']}/jobs",
                {
                    "project_name": filename,
                    "source_type": source_type,
                    "requested_by": user,
                    "options": {
                        "run_code_understanding": True,
                        "run_analysis": True,
                        "run_tests": True,
                        "generate_recommendations": True,
                        "generate_report": True,
                    },
                },
            )
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Job Management service unavailable: {str(exc)[:300]}")

        job_id = job["job_id"]
        results: dict[str, Any] = {}

        try:
            # Store the original ZIP in S3 before running the analysis pipeline.
            s3_key = await upload_source_to_s3(job_id, filename, content)
            await update_job(
                client,
                job_id,
                "queued",
                "source_upload",
                "Source ZIP archived in S3.",
                source_reference=s3_key,
            )

            await update_job(client, job_id, "processing", "code_understanding", "Understanding project structure.")

            results["code_understanding"] = await post_zip(
                client, f"{SERVICES['code_understanding']}/analyze", filename, content
            )

            await update_job(client, job_id, "processing", "static_analysis", "Running static analysis.")
            results["analyzer"] = await post_zip(
                client, f"{SERVICES['analyzer']}/analyze", filename, content
            )

            await update_job(client, job_id, "processing", "tests", "Checking test execution availability.")
            try:
                results["test_runner"] = await post_zip(
                    client, f"{SERVICES['test_runner']}/run-tests", filename, content
                )
            except httpx.HTTPStatusError as exc:
                # The ECS Test Runner intentionally returns 503 while unsafe
                # in-container execution is disabled. Treat that as an
                # unavailable optional stage and continue the rest of the
                # analysis/report workflow. Other errors still fail the job.
                if exc.response.status_code != 503:
                    raise

                results["test_runner"] = {
                    "status": "disabled",
                    "code_execution": False,
                    "summary": {
                        "status": "disabled",
                        "passed": 0,
                        "failed": 0,
                        "errors": 0,
                        "skipped": 0,
                    },
                    "message": (
                        "Test execution is disabled in this deployment because "
                        "running uploaded code inside the service container is "
                        "not a secure sandbox. Static analysis and report "
                        "generation will continue."
                    ),
                }

            await update_job(client, job_id, "processing", "recommendations", "Generating evidence-based recommendations.")
            results["ai_recommendations"] = await post_json(
                client,
                f"{SERVICES['ai_recommendation']}/recommend",
                {
                    "project": filename,
                    "analyzer_result": results["analyzer"],
                    "test_result": results["test_runner"],
                },
            )

            # Calculate the score once, then include the same value in the job and PDF report.
            results["score"], results["score_explanation"] = calculate_project_score(results)

            await update_job(client, job_id, "processing", "report_generation", "Generating PDF and JSON reports.")
            report = await post_json(
                client,
                f"{SERVICES['report_service']}/reports",
                {
                    "job_id": job_id,
                    "project_name": filename,
                    "results": results,
                },
            )
            results["report"] = report

            # Store the consolidated workflow results on the job record.
            await update_job(
                client, job_id, "completed", "completed",
                "Project analysis and report generation completed.",
                results=results,
            )

            await publish_job_notification(
                job_id, filename, "completed",
                f"Project health score: {results.get('score', 'N/A')}/100",
            )

            return {
                "job_id": job_id,
                "status": "completed",
                "project_name": filename,
                "summary": summarize(results),
                "report": report,
                "results": results,
            }

        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:1200]
            message = f"Downstream service returned HTTP {exc.response.status_code}: {detail}"
            try:
                await update_job(client, job_id, "failed", "failed", "Analysis pipeline failed.", error=message)
            except Exception:
                pass
            await publish_job_notification(job_id, filename, "failed", message)
            raise HTTPException(
                status_code=502,
                detail={"job_id": job_id, "message": message},
            )
        except Exception as exc:
            message = str(exc)[:1200]
            try:
                await update_job(client, job_id, "failed", "failed", "Analysis pipeline failed.", error=message)
            except Exception:
                pass
            await publish_job_notification(job_id, filename, "failed", message)
            raise HTTPException(
                status_code=502,
                detail={"job_id": job_id, "message": f"Pipeline error: {message}"},
            )


@app.post("/projects/analyze/github")
async def analyze_github(payload: dict[str, Any], user: str = Depends(current_user)):
    url = str(payload.get("url", "")).strip()
    if not url:
        raise HTTPException(status_code=400, detail="GitHub repository URL is required.")
    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=False) as client:
        try:
            archive = await client.post(f"{SERVICES['ingestion']}/github/archive", json={"url": url})
            if archive.status_code >= 400:
                try: detail = archive.json().get("detail", archive.text[:500])
                except Exception: detail = archive.text[:500]
                raise HTTPException(status_code=archive.status_code, detail=detail)
            filename = archive.headers.get("content-disposition", "github-repository.zip")
            match = re.search(r'filename="([^"]+)"', filename)
            filename = match.group(1) if match else "github-repository.zip"
            content = archive.content
            if len(content) > MAX_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="GitHub archive exceeds the 20 MB upload limit.")
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Ingestion service unavailable: {str(exc)[:300]}")
    # Reuse the exact same tested ZIP workflow to keep both source modes consistent.
    from starlette.datastructures import UploadFile as StarletteUploadFile
    upload = StarletteUploadFile(filename=filename, file=io.BytesIO(content))
    return await analyze_project(upload, user, source_type="github")
